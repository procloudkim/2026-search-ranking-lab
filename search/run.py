"""검색: dev 질의를 queries/의 검색 질의로 검색해 검색 결과 파일과 목록 파일을 만든다.

실행: python -m search.run queries/opensearch/search/baseline.json   (make search, make search INDEX=nori|vector)
색인 이름, 색인 설정 파일, 결과 파일의 이름은 검색 질의 파일의 이름(예: baseline)을 따른다.
검색 질의 파일의 "{{query}}" 자리에 질의문을, "{{vector}}" 자리에 질의의 임베딩을 넣는다(벡터 검색, 이슈 #13).
질의의 임베딩은 embed/model.toml의 목록 파일이 가리키는 벡터 파일에서 읽고, 그 목록 파일을 입력으로 적는다.
점수가 같은 문단의 순서는 검색 질의 파일의 sort가 정한다.
검색하기 전에 색인 매핑의 _meta에 적힌 입력 해시(make index가 쓴다)를 지금 파일과 대조하고, 다르면 멈춘다(이슈 #27).
"""

import json
import sys
import time
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from corpus.subset import REPO, file_sha256
from eval.run_file import format_run
from embed.vectors import vector_file
from search.index import SUBSET_MANIFEST, index_inputs, request

TOPICS = REPO / "data" / "miracl-ko-dev" / "topics.miracl-v1.0-ko-dev.tsv"
PLACEHOLDER = '"{{query}}"'
VECTOR = '"{{vector}}"'


def read_topics(path: Path) -> dict[str, str]:
    """질의 파일(질의 ID, 질의문을 탭으로 나눈 줄)을 {질의 ID: 질의문}으로 읽는다."""
    topics = {}
    with path.open(encoding="utf-8") as lines:
        for line in lines:
            query, text = line.rstrip("\n").split("\t")
            topics[query] = text
    return topics


def msearch_body(template: str, placeholder: str, values: Iterable[Any]) -> str:
    """_msearch 요청 본문. 값 하나마다 검색 질의 하나를 두고, placeholder 자리에 그 값을 JSON으로 넣는다."""
    return "".join(
        "{}\n" + template.replace(placeholder, json.dumps(value, ensure_ascii=False)) + "\n" for value in values
    )


def changed_inputs(meta: dict[str, Any], current: dict[str, str]) -> list[str]:
    """색인 매핑의 _meta에 적힌 입력 해시와 지금의 입력 해시(index_inputs)가 다른 파일. 한쪽에만 있는 파일도 다르다고 본다.
    _meta가 없는 색인(이슈 #27 전에 만든 색인)이면 모든 입력이다."""
    recorded = meta.get("inputs", {})
    return sorted(path for path in recorded.keys() | current.keys() if recorded.get(path) != current.get(path))


# 설정 파일에 적지 않은 knn_vector의 method 값으로 서버가 채워 넣는 기본값(계획 4.1절 24번, docs/log.md의 이슈 #13)
KNN_SERVER_DEFAULTS = {"space_type": "l2", "parameters": {}}


def _without_server_defaults(server: dict[str, Any], expected: dict[str, Any]) -> dict[str, Any]:
    """knn_vector 필드의 method에서, 설정 파일에 없고 값이 KNN_SERVER_DEFAULTS와 같은 열쇠를 뺀 매핑.
    기본값이 바뀌었으면 그 열쇠가 남아서 설정 파일과 달라진다. 다른 필드는 그대로다."""
    properties = dict(server.get("properties", {}))
    for field, wanted in expected.get("properties", {}).items():
        if wanted.get("type") == "knn_vector" and field in properties:
            method = {
                key: value for key, value in properties[field].get("method", {}).items()
                if key in wanted["method"] or KNN_SERVER_DEFAULTS.get(key, object()) != value
            }
            properties[field] = {**properties[field], "method": method}
    return {**server, "properties": properties}


def _check_index(index: str, settings_path: Path) -> None:
    # 매핑에 없는 필드를 match로 검색하면 오류 없이 0건이 나왔으므로, 색인이 설정 파일대로 만들어졌는지 먼저 본다.
    mapping = request("GET", f"/{index}/_mapping")[index]["mappings"]
    # _meta는 make index가 코드로 넣고 설정 파일에는 없으므로, 떼어 낸 뒤에 아래에서 매핑을 설정 파일과 대조한다
    if changed := changed_inputs(mapping.pop("_meta", {}), index_inputs(settings_path)):
        raise SystemExit(f"색인 {index}에 적힌 입력 해시가 지금 파일과 다르거나 빠졌다: {changed}. 다시 만든다: make index INDEX={index}")
    expected = json.loads(settings_path.read_text(encoding="utf-8"))["mappings"]
    if _without_server_defaults(mapping, expected) != expected:
        raise SystemExit(f"색인 {index}의 매핑이 {settings_path.name}과 다르다. make index로 다시 만든다.")
    # 막 띄운 서버는 응답하더라도 색인이 아직 red일 수 있다. 60초 안에 green이 되지 않으면 서버가 HTTP 408로 답하고 request가 멈춘다.
    request("GET", f"/_cluster/health/{index}?wait_for_status=green&timeout=60s")
    count = request("GET", f"/{index}/_count")["count"]
    expected = json.loads(SUBSET_MANIFEST.read_text(encoding="utf-8"))["passages"]["subset"]
    if count != expected:
        raise SystemExit(f"색인의 문서 수({count})가 부분집합의 문단 수({expected})와 다르다.")


def main(search_path: Path) -> None:
    name = search_path.stem
    settings_path = REPO / "queries" / "opensearch" / "index" / f"{name}.json"
    out_path = REPO / "artifacts" / "runs" / f"{name}.trec"
    _check_index(name, settings_path)

    search = json.loads(search_path.read_text(encoding="utf-8"))
    template = json.dumps(search, ensure_ascii=False, separators=(",", ":"))
    topics = read_topics(TOPICS)
    inputs = [TOPICS, settings_path, search_path.resolve(), SUBSET_MANIFEST]
    if template.count(VECTOR) == 1 and PLACEHOLDER not in template:
        embedding_manifest, vectors = vector_file(name, "queries")
        values: list[Any] = vectors
        if len(vectors) != len(topics):  # 질의 벡터는 질의 파일의 줄 순서다
            raise SystemExit(f"질의 벡터 {len(vectors)}개와 질의 {len(topics)}개의 수가 다르다.")
        placeholder = VECTOR
        inputs.append(embedding_manifest)
    elif template.count(PLACEHOLDER) == 1 and VECTOR not in template:
        values, placeholder = list(topics.values()), PLACEHOLDER
    else:
        raise SystemExit(f"{search_path.name}에 {PLACEHOLDER}나 {VECTOR} 가운데 하나가 한 번 있어야 한다.")
    body = msearch_body(template, placeholder, values)

    started = time.perf_counter()
    responses = request("POST", f"/{name}/_msearch", body.encode())["responses"]
    seconds = time.perf_counter() - started
    run = {}
    for query, response in zip(topics, responses, strict=True):
        # _msearch는 질의 하나가 실패해도 HTTP 200으로 답한다
        if "error" in response or response["timed_out"] or response["_shards"]["failed"]:
            raise SystemExit(f"질의 {query}의 검색이 실패했다: {response}")
        run[query] = [hit["_id"] for hit in response["hits"]["hits"]]

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(format_run(run, name).encode())
    no_results = sorted(query for query, ranking in run.items() if not ranking)
    server = request("GET", "/")["version"]
    manifest = {
        "output": out_path.relative_to(REPO).as_posix(),
        "sha256": file_sha256(out_path),
        "opensearch": {"version": server["number"], "lucene": server["lucene_version"]},
        "inputs": {path.relative_to(REPO).as_posix(): file_sha256(path) for path in inputs},
        "queries": {
            "searched": len(topics),
            "no_results": no_results,
        },
    }
    out_path.with_suffix(".json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    short = sum(len(ranking) < search["size"] for ranking in run.values())
    print(
        f"검색 결과 {name}: 질의 {len(topics)}개, 결과가 {search['size']}건보다 적은 질의 {short}개 "
        f"(결과가 없는 질의 {no_results}), 검색 {seconds:.1f}초"
    )


if __name__ == "__main__":
    main(Path(sys.argv[1]))
