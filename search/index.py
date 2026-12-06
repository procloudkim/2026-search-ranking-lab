"""OpenSearch 색인: queries/의 설정 파일로 색인을 새로 만들고 말뭉치 부분집합을 넣는다.

실행: python -m search.index queries/opensearch/index/baseline.json   (make index, make index INDEX=nori|vector)
색인 이름은 설정 파일의 이름(예: baseline)이다. 다시 실행하면 색인을 지우고 새로 만든다(계획 4.1절 16번).
매핑에 knn_vector 필드가 있으면 문단마다 문단 ID와 임베딩만 넣는다(벡터 검색, 이슈 #13). 임베딩은 부분집합 파일과
같은 줄 순서이고, embed/model.toml의 목록 파일이 가리키는 벡터 파일에서 해시를 대조한 뒤 읽는다.
벡터 색인은 다시 만들어도 같은 HNSW 그래프가 되도록 세그먼트의 경계를 시간이 아니라 문서 수로 정한다:
SEGMENT_DOCS개마다 새로 고치고(색인 설정 파일이 자동 새로 고침과 백그라운드 병합을 막는다), 세그먼트의 크기를
기대와 대조한 뒤 한 세그먼트로 병합한다. 그래프는 세그먼트마다 고정된 시드로 만들어지고, 병합은 입력 세그먼트에
따라 정해진다(docs/log.md의 이슈 #13 절).
색인을 만들 때 그 색인을 만든 입력 파일의 해시(index_inputs)를 색인 매핑의 _meta에 쓴다. make search가 지금 파일과
대조해, 입력을 다시 만들고 색인을 다시 만들지 않은 경우에 멈춘다(이슈 #27). 설정 파일에는 _meta를 적지 않는다.
설정 파일을 고치면 검색 결과의 목록 파일(artifacts/runs/*.json)에 적힌 설정 파일의 해시가 맞지 않게 된다.
"""

import itertools
import json
import sys
import time
import tomllib
import urllib.error
import urllib.request
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from corpus.subset import CACHE, REPO, file_sha256
from embed.vectors import EMBEDDINGS, manifest_path, vector_file

URL = "http://127.0.0.1:9200"
SUBSET_MANIFEST = REPO / "artifacts" / "subset.json"
BULK_SIZE = 5000  # 요청 하나에 넣는 문단의 수
# 임베딩을 넣는 문서는 JSON이 문단보다 훨씬 커서(384개의 실수) 요청을 작게 나눈다. 서버의 힙은 1GB다
VECTOR_BULK_SIZE = 500
# 벡터 색인의 세그먼트 하나에 넣는 문서 수. 서버의 메모리 버퍼가 이 수에서 차지 않아 서버가 중간에 세그먼트를 쓰지 않는다
# (docs/log.md의 이슈 #13 절의 실험)
SEGMENT_DOCS = 10_000


def index_inputs(settings_path: Path) -> dict[str, str]:
    """색인을 만든 입력 파일의 해시({저장소 기준 경로: SHA-256}): 색인 설정 파일, 부분집합의 목록 파일, 그리고 벡터 색인이면
    넣은 임베딩의 목록 파일. 부분집합 파일과 벡터 파일의 해시는 각 목록 파일에 적혀 있다."""
    paths = [settings_path.resolve(), SUBSET_MANIFEST]
    if settings_path.stem in EMBEDDINGS:
        config = tomllib.loads(EMBEDDINGS[settings_path.stem].read_text(encoding="utf-8"))
        paths.append(manifest_path(config))
    return {path.relative_to(REPO).as_posix(): file_sha256(path) for path in paths}


def bulk_body(lines: Iterable[bytes]) -> bytes:
    """문서 줄들(부분집합 파일의 줄, 또는 문단 ID와 임베딩의 JSON 줄)을 _bulk 요청 본문으로 바꾼다. 문단 ID를 _id로 쓴다."""
    parts = []
    for line in lines:
        action = {"index": {"_id": json.loads(line)["docid"]}}
        parts.append(json.dumps(action, separators=(",", ":")).encode() + b"\n" + line)
    return b"".join(parts)


def segment_sizes(total: int, size: int) -> list[int]:
    """문서 total개를 앞에서부터 size개씩 나눈 세그먼트의 크기 목록."""
    return [min(size, total - start) for start in range(0, total, size)]


def _bulk(index: str, batch: Iterable[bytes]) -> None:
    response = request("POST", f"/{index}/_bulk", bulk_body(batch))
    if response["errors"]:  # 요청이 200이어도 문서별 오류가 있을 수 있다
        failed = [item["index"] for item in response["items"] if "error" in item["index"]]
        raise SystemExit(f"색인하지 못한 문서가 있다: {failed[0]}")


def _segment_doc_counts(index: str) -> list[int]:
    return [int(segment["docs.count"]) for segment in request("GET", f"/_cat/segments/{index}?format=json&h=docs.count")]


def _stop(index: str, message: str) -> None:
    """색인을 지우고 멈춘다. 절차대로 만들어지지 않은 색인을 make search가 쓰지 못하게 한다."""
    request("DELETE", f"/{index}")
    raise SystemExit(message)


def request(method: str, path: str, body: bytes | None = None) -> Any:
    http_request = urllib.request.Request(
        URL + path, data=body, method=method, headers={"Content-Type": "application/x-ndjson"}
    )
    try:
        with urllib.request.urlopen(http_request) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        raise SystemExit(f"{method} {path}: HTTP {error.code} {error.read().decode()}") from error
    except urllib.error.URLError as error:
        raise SystemExit(f"OpenSearch가 응답하지 않는다({URL}). make opensearch-start로 띄운다.") from error


def main(settings_path: Path) -> None:
    manifest = json.loads(SUBSET_MANIFEST.read_text(encoding="utf-8"))
    subset_path = CACHE / manifest["output"]
    if file_sha256(subset_path) != manifest["sha256"]:
        raise SystemExit("부분집합 파일의 해시가 artifacts/subset.json과 다르다. make subset을 다시 실행한다.")

    index = settings_path.stem
    settings = json.loads(settings_path.read_bytes())
    settings["mappings"]["_meta"] = {"inputs": index_inputs(settings_path)}
    fields = settings["mappings"]["properties"]
    vector_fields = [name for name, field in fields.items() if field["type"] == "knn_vector"]
    vectors = vector_file(index, "passages")[1] if vector_fields else []  # 벡터를 읽는 시간은 아래에서 재는 시간에 넣지 않는다
    if vector_fields:
        # 그래프 병합이 한 스레드여야 병합한 그래프가 입력 세그먼트로만 정해진다(docs/log.md의 이슈 #13 절)
        # persistent · transient로 바꾼 값과 기본값이 모두 나온다. 하나라도 1이 아니면 멈춘다
        knn = request("GET", "/_cluster/settings?include_defaults=true&filter_path=*.knn.algo_param.index_thread_qty")
        threads = {group["knn"]["algo_param"]["index_thread_qty"] for group in knn.values()}
        if threads != {"1"}:
            raise SystemExit(f"knn.algo_param.index_thread_qty가 1이 아니다: {threads}. 다시 만들 때 같은 그래프가 되지 않는다.")
    started = time.perf_counter()
    request("DELETE", f"/{index}?ignore_unavailable=true")
    request("PUT", f"/{index}", json.dumps(settings).encode())
    with subset_path.open("rb") as lines:
        if vector_fields:
            [field] = vector_fields
            documents = (
                json.dumps({"docid": json.loads(line)["docid"], field: vector}).encode() + b"\n"
                for line, vector in zip(lines, vectors, strict=True)  # 벡터 파일은 부분집합 파일의 줄 순서다
            )
            for segment in itertools.batched(documents, SEGMENT_DOCS):
                for batch in itertools.batched(segment, VECTOR_BULK_SIZE):
                    _bulk(index, batch)
                request("POST", f"/{index}/_refresh")  # 세그먼트의 경계를 클라이언트가 정한다
        else:
            for batch in itertools.batched(lines, BULK_SIZE):
                _bulk(index, batch)
    request("POST", f"/{index}/_refresh")
    if vector_fields:
        expected, actual = segment_sizes(manifest["passages"]["subset"], SEGMENT_DOCS), _segment_doc_counts(index)
        if sorted(actual) != sorted(expected):
            _stop(index, f"병합 전 세그먼트의 크기가 기대({expected})와 달라 색인을 지웠다: {actual}")
        request("POST", f"/{index}/_forcemerge?max_num_segments=1")
        request("POST", f"/{index}/_refresh")
        if len(merged := _segment_doc_counts(index)) != 1:
            _stop(index, f"한 세그먼트로 병합되지 않아 색인을 지웠다: {merged}")
    seconds = time.perf_counter() - started

    count = request("GET", f"/{index}/_count")["count"]
    if count != manifest["passages"]["subset"]:
        raise SystemExit(f"색인의 문서 수({count})가 부분집합의 문단 수와 다르다.")
    wanted = settings["settings"]["index"]
    actual = request("GET", f"/{index}/_settings")[index]["settings"]["index"]
    for name in ("number_of_shards", "number_of_replicas"):
        if int(actual[name]) != wanted[name]:
            raise SystemExit(f"{name}이 설정 파일({wanted[name]})과 다르다: {actual[name]}")

    print(
        f"색인 {index}: 문서 {count:,}개, 샤드 {actual['number_of_shards']}개, "
        f"복제본 {actual['number_of_replicas']}개, "
        f"색인을 만들고 넣고 새로 고치는 데 {seconds:.1f}초"
    )


if __name__ == "__main__":
    main(Path(sys.argv[1]))
