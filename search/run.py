"""키워드 검색: dev 질의를 queries/의 검색 질의로 검색해 검색 결과 파일과 목록 파일을 만든다.

실행: python -m search.run queries/opensearch/search/baseline.json   (make search, make search INDEX=nori)
색인 이름, 색인 설정 파일, 결과 파일의 이름은 검색 질의 파일의 이름(예: baseline)을 따른다.
검색 질의 파일의 "{{query}}" 자리에 질의문을 넣는다. 점수가 같은 문단의 순서는 그 파일의 sort가 정한다.
"""

import json
import sys
import time
from pathlib import Path

from corpus.subset import REPO, file_sha256
from eval.run_file import format_run
from search.index import request

TOPICS = REPO / "data" / "miracl-ko-dev" / "topics.miracl-v1.0-ko-dev.tsv"
SUBSET_MANIFEST = REPO / "artifacts" / "subset.json"
PLACEHOLDER = '"{{query}}"'


def read_topics(path: Path) -> dict[str, str]:
    """질의 파일(질의 ID, 질의문을 탭으로 나눈 줄)을 {질의 ID: 질의문}으로 읽는다."""
    topics = {}
    with path.open(encoding="utf-8") as lines:
        for line in lines:
            query, text = line.rstrip("\n").split("\t")
            topics[query] = text
    return topics


def _check_index(index: str, settings_path: Path) -> None:
    # 매핑에 없는 필드를 match로 검색하면 오류 없이 0건이 나왔으므로, 색인이 설정 파일대로 만들어졌는지 먼저 본다.
    mapping = request("GET", f"/{index}/_mapping")[index]["mappings"]
    if mapping != json.loads(settings_path.read_text(encoding="utf-8"))["mappings"]:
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
    if template.count(PLACEHOLDER) != 1:
        raise SystemExit(f"{search_path.name}에 {PLACEHOLDER}가 한 번 있어야 한다.")
    topics = read_topics(TOPICS)
    body = "".join(
        "{}\n" + template.replace(PLACEHOLDER, json.dumps(text, ensure_ascii=False)) + "\n"
        for text in topics.values()
    )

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
        "inputs": {
            path.relative_to(REPO).as_posix(): file_sha256(path)
            for path in (TOPICS, settings_path, search_path.resolve(), SUBSET_MANIFEST)
        },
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
