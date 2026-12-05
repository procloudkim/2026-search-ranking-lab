"""OpenSearch 색인: queries/의 설정 파일로 색인을 새로 만들고 말뭉치 부분집합을 넣는다.

실행: python -m search.index queries/opensearch/index/baseline.json   (make index, make index INDEX=nori)
색인 이름은 설정 파일의 이름(예: baseline)이다. 다시 실행하면 색인을 지우고 새로 만든다(계획 4.1절 16번).
"""

import itertools
import json
import sys
import time
import urllib.error
import urllib.request
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from corpus.subset import CACHE, REPO, file_sha256

URL = "http://127.0.0.1:9200"
BULK_SIZE = 5000  # 요청 하나에 넣는 문단의 수


def bulk_body(lines: Iterable[bytes]) -> bytes:
    """부분집합 파일의 줄들을 _bulk 요청 본문으로 바꾼다. 문단 ID를 문서의 _id로 쓴다."""
    parts = []
    for line in lines:
        action = {"index": {"_id": json.loads(line)["docid"]}}
        parts.append(json.dumps(action, separators=(",", ":")).encode() + b"\n" + line)
    return b"".join(parts)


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
    manifest = json.loads((REPO / "artifacts" / "subset.json").read_text(encoding="utf-8"))
    subset_path = CACHE / manifest["output"]
    if file_sha256(subset_path) != manifest["sha256"]:
        raise SystemExit("부분집합 파일의 해시가 artifacts/subset.json과 다르다. make subset을 다시 실행한다.")

    index = settings_path.stem
    settings = settings_path.read_bytes()
    started = time.perf_counter()
    request("DELETE", f"/{index}?ignore_unavailable=true")
    request("PUT", f"/{index}", settings)
    with subset_path.open("rb") as lines:
        for batch in itertools.batched(lines, BULK_SIZE):
            response = request("POST", f"/{index}/_bulk", bulk_body(batch))
            if response["errors"]:  # 요청이 200이어도 문서별 오류가 있을 수 있다
                failed = [item["index"] for item in response["items"] if "error" in item["index"]]
                raise SystemExit(f"색인하지 못한 문서가 있다: {failed[0]}")
    request("POST", f"/{index}/_refresh")
    seconds = time.perf_counter() - started

    count = request("GET", f"/{index}/_count")["count"]
    if count != manifest["passages"]["subset"]:
        raise SystemExit(f"색인의 문서 수({count})가 부분집합의 문단 수와 다르다.")
    wanted = json.loads(settings)["settings"]["index"]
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
