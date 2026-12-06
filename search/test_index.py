"""색인 코드와 색인 설정 파일의 검사. OpenSearch 서버가 필요한 확인은 `make index`가 실행할 때 스스로 한다."""

import json
import tomllib
from typing import Any

from corpus.subset import REPO, file_sha256
from embed.vectors import CONFIG
from search.index import bulk_body, index_inputs, segment_sizes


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


def test_vector_files_use_the_model_dimension_and_set_only_the_engine() -> None:
    # 이슈 #13: 샤드 · 복제본은 기준선과 같고, 차원은 모델 설정과 같다. 매개변수는 기본값을 쓰므로(원칙 6) 엔진만 적는다.
    # 엔진을 적지 않은 색인은 faiss의 네이티브 라이브러리를 찾지 못해 서버가 멈췄다(docs/log.md의 이슈 #13 절).
    dims = tomllib.loads(CONFIG.read_text(encoding="utf-8"))["dims"]
    index = _read_query_json("index", "vector")
    # 다시 만들어도 같은 그래프가 되도록 시간에 따라 세그먼트를 만드는 세 가지를 끈다(이슈 #13을 다시 연 뒤):
    # 자동 새로 고침, 백그라운드 병합(티어마다 세그먼트 100개까지 둔다), translog 크기로 하는 플러시
    assert index["settings"]["index"] == {
        "knn": True, "number_of_shards": 1, "number_of_replicas": 0, "refresh_interval": "-1",
        "merge": {"policy": {"segments_per_tier": 100, "max_merge_at_once": 100}},
        "translog": {"flush_threshold_size": "10gb"},
    }
    assert index["mappings"]["properties"]["vector"] == {
        "type": "knn_vector", "dimension": dims, "method": {"name": "hnsw", "engine": "lucene"}
    }
    search, baseline = _read_query_json("search", "vector"), _read_query_json("search", "baseline")
    assert (search["size"], search["sort"], search["_source"]) == (baseline["size"], baseline["sort"], baseline["_source"])
    assert search["query"] == {"knn": {"vector": {"vector": "{{vector}}", "k": baseline["size"]}}}


def test_segment_sizes_split_the_documents_into_fixed_chunks() -> None:
    # 이슈 #13(다시 연 뒤): 벡터 색인은 문서를 이 크기로 나눠 세그먼트의 경계를 클라이언트가 정한다
    assert segment_sizes(112_601, 10_000) == [10_000] * 11 + [2_601]
    assert segment_sizes(20_000, 10_000) == [10_000, 10_000]  # 나누어떨어지면 끝에 0이 없다
    assert segment_sizes(9_999, 10_000) == [9_999]


def test_onnx_vector_index_and_search_files_are_the_same_as_the_torch_ones() -> None:
    # 이슈 #14: ONNX Runtime 줄은 PyTorch 벡터 줄과 임베딩만 다르다(원칙 2). 어느 임베딩을 넣는지는 embed/vectors.py의 EMBEDDINGS가 정한다
    for kind in ("index", "search"):
        assert _read_query_json(kind, "vector_onnx") == _read_query_json(kind, "vector"), kind


def test_index_inputs_are_the_settings_file_the_subset_and_the_embedding_of_a_vector_index() -> None:
    # 이슈 #27: make index가 색인 매핑의 _meta에 쓰고 make search가 대조하는 입력. 벡터 색인은 넣은 임베딩의 목록 파일도 입력이다
    shared = {"artifacts/subset.json"}
    expected = {
        "baseline": shared,
        "nori": shared,
        "vector": shared | {"artifacts/embeddings/e5-small-torch.json"},
        "vector_onnx": shared | {"artifacts/embeddings/e5-small-onnx.json"},
    }
    for name, others in expected.items():
        settings = f"queries/opensearch/index/{name}.json"
        inputs = index_inputs(REPO / settings)
        assert set(inputs) == {settings} | others, name
        assert inputs == {path: file_sha256(REPO / path) for path in inputs}, name
