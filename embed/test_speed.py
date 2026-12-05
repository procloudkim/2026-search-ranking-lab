"""CPU 임베딩 속도 측정의 검사. 모델을 실행하지 않는 부분(표본, 추정)만 본다."""

import json
from pathlib import Path

import pytest

from embed.speed import estimate, sample_texts


def test_estimate_gives_hours_and_vector_size_for_each_n() -> None:
    # 1초에 10문단: 판정된 12,601 + N 100,000 = 112,601문단 → 11,260.1초 = 3.12781시간.
    # 벡터: 112,601 × 384차원 × 4바이트 = 172,955,136바이트.
    [(n, passages, hours, size)] = estimate(rate=10.0, dims=384, n_values=[100_000], judged=12_601)
    assert (n, passages, size) == (100_000, 112_601, 172_955_136)
    assert hours == pytest.approx(3.12781, abs=1e-5)


def test_sample_texts_joins_title_and_text_and_depends_on_the_seed(tmp_path: Path) -> None:
    path = tmp_path / "passages.jsonl"
    lines = [json.dumps({"docid": f"p{i}", "title": f"제목{i}", "text": f"본문{i}"}, ensure_ascii=False) for i in range(20)]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    first = sample_texts(path, size=5, seed=1)

    assert len(first) == 5
    assert all(text.startswith("제목") and "\n본문" in text for text in first)
    assert sample_texts(path, size=5, seed=1) == first
    assert sample_texts(path, size=5, seed=2) != first
