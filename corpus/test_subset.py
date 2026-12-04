"""말뭉치 부분집합을 만드는 코드의 검사."""

import gzip
import hashlib
import json
from pathlib import Path

import pytest

from corpus.subset import build_subset, select_passages


def test_selects_judged_passages_and_n_others_by_smallest_hash() -> None:
    # 문단 ID를 「시드:문단 ID」로 SHA-256 해시한 값이 작은 순서다. 시드는 7이다.
    # 순서는 sha256sum 명령으로 따로 구했다: printf '7:p0' | sha256sum (p0 ~ p9)
    #   p2 < p7 < p9 < p6 < p0 < p1 < p3 < p8 < p5 < p4
    passage_ids = [f"p{i}" for i in range(10)]
    judged_ids = {"p7", "p4"}

    # 판정된 p7, p4는 모두 들어간다. 나머지에서 해시가 작은 세 개는 p2, p9, p6이다.
    assert select_passages(passage_ids, judged_ids, n=3, seed=7) == {"p7", "p4", "p2", "p9", "p6"}


def test_selection_does_not_depend_on_input_order() -> None:
    passage_ids = [f"p{i}" for i in range(10)]

    forward = select_passages(passage_ids, {"p7"}, n=4, seed=7)
    backward = select_passages(reversed(passage_ids), {"p7"}, n=4, seed=7)

    assert forward == backward


def test_larger_n_keeps_the_passages_of_smaller_n() -> None:
    # N은 1단계에서 바뀐다. N을 키워도 앞서 뽑은 문단은 그대로 남는다.
    passage_ids = [f"p{i}" for i in range(10)]

    small = select_passages(passage_ids, {"p7"}, n=3, seed=7)
    large = select_passages(passage_ids, {"p7"}, n=6, seed=7)

    assert len(small) == 1 + 3
    assert len(large) == 1 + 6
    assert small < large


def test_different_seed_selects_different_passages() -> None:
    passage_ids = [f"p{i}" for i in range(100)]

    assert select_passages(passage_ids, set(), n=10, seed=1) != select_passages(
        passage_ids, set(), n=10, seed=2
    )


def test_rejects_n_larger_than_the_remaining_passages() -> None:
    # 판정된 문단 하나를 빼면 두 개가 남는데 세 개를 뽑으라고 했다.
    with pytest.raises(ValueError, match="N"):
        select_passages(["a", "b", "c"], {"a"}, n=3, seed=7)


def test_rejects_judged_passage_missing_from_corpus() -> None:
    with pytest.raises(ValueError, match="z"):
        select_passages(["a", "b", "c"], {"a", "z"}, n=1, seed=7)


def test_rejects_duplicate_passage_ids() -> None:
    with pytest.raises(ValueError, match="b"):
        select_passages(["a", "b", "b", "c"], {"a"}, n=1, seed=7)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _small_inputs(folder: Path) -> tuple[list[Path], list[Path]]:
    """말뭉치 파일 두 개(p0 ~ p4, p5 ~ p9)와 정답 파일 두 개를 만든다."""
    lines = [
        json.dumps({"docid": f"p{i}", "title": "제목", "text": f"본문 {i}"}, ensure_ascii=False)
        for i in range(10)
    ]
    corpus_files = [folder / "docs-0.jsonl.gz", folder / "docs-1.jsonl.gz"]
    # 첫 파일은 마지막 줄에 줄바꿈이 없다. 다음 파일의 첫 줄과 붙지 않아야 한다.
    corpus_files[0].write_bytes(gzip.compress("\n".join(lines[:5]).encode()))
    corpus_files[1].write_bytes(gzip.compress(("\n".join(lines[5:]) + "\n").encode()))
    qrels_files = [folder / "qrels-dev.tsv", folder / "qrels-train.tsv"]
    qrels_files[0].write_text("1\tQ0\tp7\t1\n1\tQ0\tp4\t0\n")
    qrels_files[1].write_text("2\tQ0\tp7\t1\n2\tQ0\tp0\t1\n3\tQ0\tp5\t0\n")
    return corpus_files, qrels_files


def test_build_writes_subset_in_corpus_order_and_returns_manifest(tmp_path: Path) -> None:
    corpus_files, qrels_files = _small_inputs(tmp_path)
    out_path = tmp_path / "subset" / "passages.jsonl"

    manifest = build_subset(corpus_files, qrels_files, n=2, seed=7, out_path=out_path)

    # 판정된 문단은 p7, p4, p0, p5다. 나머지에서 시드 7로 해시가 작은 두 개는 p2, p9다
    # (순서는 첫 검사의 주석에 있다). 파일에는 말뭉치의 순서대로 쓴다.
    written = [json.loads(line) for line in out_path.read_text(encoding="utf-8").splitlines()]
    assert [passage["docid"] for passage in written] == ["p0", "p2", "p4", "p5", "p7", "p9"]
    assert written[0] == {"docid": "p0", "title": "제목", "text": "본문 0"}
    assert manifest == {
        "output": "subset/passages.jsonl",
        "sha256": _sha256(out_path),
        "n": 2,
        "seed": 7,
        "inputs": {path.name: _sha256(path) for path in corpus_files + qrels_files},
        "passages": {"corpus": 10, "judged": 4, "subset": 6},
        "qrels": {
            "qrels-dev.tsv": {"queries": 1, "judgments": 2, "relevant": 1},
            "qrels-train.tsv": {"queries": 2, "judgments": 3, "relevant": 2},
        },
    }


def test_build_twice_gives_the_same_file(tmp_path: Path) -> None:
    corpus_files, qrels_files = _small_inputs(tmp_path)

    first = build_subset(corpus_files, qrels_files, n=2, seed=7, out_path=tmp_path / "a" / "s.jsonl")
    second = build_subset(corpus_files, qrels_files, n=2, seed=7, out_path=tmp_path / "b" / "s.jsonl")

    assert first["sha256"] == second["sha256"]
