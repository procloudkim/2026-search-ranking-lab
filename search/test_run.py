"""검색 결과의 목록 파일 검사. 서버 없이 저장소 안의 파일만 본다.

검색을 다시 실행하지 않으므로, 입력 파일을 고치고 make search를 다시 실행하지 않은 경우를 잡는다.
"""

import json

import pytest

from corpus.subset import REPO, file_sha256
from search.run import changed_inputs, msearch_body

TOPICS = "data/miracl-ko-dev/topics.miracl-v1.0-ko-dev.tsv"


# search.run이 만든 목록 파일만 이름으로 적는다. search.run으로 새 색인을 검색하면 여기에 이름을 더한다.
# 벡터 검색은 질의 벡터를 임베딩 목록 파일이 가리키는 파일에서 읽으므로, 그 목록 파일도 입력이다(이슈 #13).
# 두 벡터 줄은 실행 방식이 다른 임베딩을 쓴다: vector는 PyTorch, vector_onnx는 ONNX Runtime이다(이슈 #14)
EXTRA_INPUTS = {
    "vector": {"artifacts/embeddings/e5-small-torch.json"},
    "vector_onnx": {"artifacts/embeddings/e5-small-onnx.json"},
}


@pytest.mark.parametrize("name", ["baseline", "nori", "vector", "vector_onnx"])
def test_manifest_matches_run_file_and_inputs(name: str) -> None:
    manifest = json.loads((REPO / "artifacts" / "runs" / f"{name}.json").read_text(encoding="utf-8"))
    run_path = REPO / manifest["output"]

    assert manifest["output"] == f"artifacts/runs/{name}.trec"
    assert file_sha256(run_path) == manifest["sha256"]
    assert set(manifest["inputs"]) == {
        TOPICS,
        f"queries/opensearch/index/{name}.json",
        f"queries/opensearch/search/{name}.json",
        "artifacts/subset.json",
    } | EXTRA_INPUTS.get(name, set())
    for path, sha256 in manifest["inputs"].items():
        assert file_sha256(REPO / path) == sha256, path

    with (REPO / TOPICS).open(encoding="utf-8") as lines:
        topics = {line.split("\t")[0] for line in lines}
    with run_path.open(encoding="utf-8") as lines:
        queries_with_results = {line.split()[0] for line in lines}
    assert manifest["queries"] == {
        "searched": len(topics),
        "no_results": sorted(topics - queries_with_results),
    }


def test_msearch_body_puts_each_value_in_its_query_in_order() -> None:
    # 이슈 #13: "{{vector}}" 자리에 질의마다 그 질의의 벡터가 JSON 배열로 들어간다. 줄 순서가 질의 순서다
    template = '{"size":100,"query":{"knn":{"vector":{"vector":"{{vector}}","k":100}}}}'
    body = msearch_body(template, '"{{vector}}"', [[0.5, -1.0], [0.25, 2.0]])
    lines = body.splitlines()
    assert lines[0] == lines[2] == "{}"
    assert [json.loads(line)["query"]["knn"]["vector"]["vector"] for line in lines[1::2]] == [[0.5, -1.0], [0.25, 2.0]]
    assert msearch_body('{"q":"{{query}}"}', '"{{query}}"', ["따옴표\"가 든 질의"]) == '{}\n{"q":"따옴표\\"가 든 질의"}\n'


def test_changed_inputs_compares_the_hashes_in_the_index_meta_with_the_current_files() -> None:
    # 이슈 #27: make search가 색인 매핑의 _meta와 지금의 입력 해시를 대조한다. 다른 파일이 있으면 멈춘다
    current = {"queries/opensearch/index/vector.json": "a1", "artifacts/subset.json": "b2", "artifacts/embeddings/e5-small-torch.json": "c3"}
    assert changed_inputs({"inputs": dict(current)}, current) == []
    assert changed_inputs({"inputs": current | {"artifacts/subset.json": "old"}}, current) == ["artifacts/subset.json"]
    # 이 대조를 넣기 전에 만든 색인에는 _meta가 없다. 적힌 열쇠만 돌면 통과해 버린다
    assert changed_inputs({}, current) == sorted(current)
    # 한쪽에만 있는 파일: 임베딩 목록 파일을 적지 않고 만든 벡터 색인, 지금은 입력이 아닌 파일이 적힌 색인
    recorded = {"queries/opensearch/index/vector.json": "a1", "artifacts/subset.json": "b2", "gone.json": "d4"}
    assert changed_inputs({"inputs": recorded}, current) == ["artifacts/embeddings/e5-small-torch.json", "gone.json"]
