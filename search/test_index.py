"""색인 코드와 색인 설정 파일의 검사. OpenSearch 서버가 필요한 확인은 `make index`가 실행할 때 스스로 한다."""

import json
from typing import Any

from corpus.subset import REPO
from search.index import bulk_body


def test_bulk_body_pairs_each_passage_line_with_an_action_line() -> None:
    lines = [
        '{"docid": "5#0", "title": "지미 카터", "text": "첫 문단"}\n'.encode(),
        '{"docid": "5#1", "title": "지미 카터", "text": "둘째 문단"}\n'.encode(),
    ]

    # 문단마다 두 줄이다: 문단 ID를 _id로 주는 줄, 그리고 부분집합 파일의 줄 그대로.
    assert bulk_body(lines) == (
        b'{"index":{"_id":"5#0"}}\n'
        + lines[0]
        + b'{"index":{"_id":"5#1"}}\n'
        + lines[1]
    )


def _read_query_json(kind: str, name: str) -> Any:
    return json.loads((REPO / "queries" / "opensearch" / kind / f"{name}.json").read_text(encoding="utf-8"))


def test_nori_files_differ_from_baseline_only_in_the_analyzer() -> None:
    # 계획 원칙 2와 4.1절 16 · 21번: 샤드 · 복제본 · 필드 · BM25 기본값 · 검색 질의는 기준선과 같고 분석기만 다르다.
    # 분석기의 설정(analysis)이 없어야 기준선과 같아지므로, nori의 설정은 플러그인의 기본값이다.
    nori = _read_query_json("index", "nori")
    properties = nori["mappings"]["properties"]
    for field in ("title", "text", "contents"):
        assert properties[field]["analyzer"] == "nori", field
        properties[field]["analyzer"] = "standard"

    assert nori == _read_query_json("index", "baseline")
    assert _read_query_json("search", "nori") == _read_query_json("search", "baseline")
