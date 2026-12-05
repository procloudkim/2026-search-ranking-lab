"""검색 결과의 목록 파일 검사. 서버 없이 저장소 안의 파일만 본다.

검색을 다시 실행하지 않으므로, 입력 파일을 고치고 make search를 다시 실행하지 않은 경우를 잡는다.
"""

import json

import pytest

from corpus.subset import REPO, file_sha256

TOPICS = "data/miracl-ko-dev/topics.miracl-v1.0-ko-dev.tsv"


# search.run이 만든 목록 파일만 이름으로 적는다. search.run으로 새 색인을 검색하면 여기에 이름을 더한다.
@pytest.mark.parametrize("name", ["baseline", "nori"])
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
    }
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
