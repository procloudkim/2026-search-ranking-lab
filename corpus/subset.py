"""말뭉치 부분집합: 판정된 문단 전부 + 나머지에서 고정된 시드로 뽑은 N개(계획 4.1절 3번).

뽑는 규칙
    나머지 문단의 ID를 「시드:문단 ID」로 SHA-256 해시하고, 해시 값이 작은 순서로 N개를 고른다.
    Python의 난수 생성기를 쓰지 않고, 결과가 말뭉치 파일 안의 순서와 무관하며,
    N을 키우면 작은 N으로 뽑은 문단을 그대로 포함한다.
"""

import gzip
import hashlib
import json
import tomllib
from collections import Counter
from collections.abc import Collection, Iterable, Iterator, Sequence
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parent.parent
CACHE = Path.home() / ".cache" / "search-ranking-lab"


def select_passages(
    passage_ids: Iterable[str], judged_ids: Collection[str], n: int, seed: int
) -> set[str]:
    counts = Counter(passage_ids)
    duplicated = sorted(passage for passage, count in counts.items() if count > 1)
    if duplicated:
        raise ValueError(f"문단 ID가 겹친다: {duplicated[:5]}")
    missing = sorted(set(judged_ids) - counts.keys())
    if missing:
        raise ValueError(f"판정된 문단이 말뭉치에 없다: {missing[:5]}")
    rest = [passage for passage in counts if passage not in judged_ids]
    if n > len(rest):
        raise ValueError(f"N({n})이 판정되지 않은 문단의 수({len(rest)})보다 크다")
    rest.sort(key=lambda passage: hashlib.sha256(f"{seed}:{passage}".encode()).digest())
    return set(judged_ids) | set(rest[:n])


def read_qrels(path: Path) -> dict[str, dict[str, int]]:
    """TREC 형식의 정답 파일(질의 ID, Q0, 문단 ID, 관련도)을 {질의 ID: {문단 ID: 관련도}}로 읽는다."""
    qrels: dict[str, dict[str, int]] = {}
    with path.open(encoding="utf-8") as lines:
        for line in lines:
            query, _, passage, relevance = line.split()
            qrels.setdefault(query, {})[passage] = int(relevance)
    return qrels


def _corpus_lines(corpus_files: Sequence[Path]) -> Iterator[bytes]:
    for path in corpus_files:
        with gzip.open(path, "rb") as lines:
            yield from lines


def file_sha256(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def build_subset(
    corpus_files: Sequence[Path], qrels_files: Sequence[Path], n: int, seed: int, out_path: Path
) -> dict[str, Any]:
    """부분집합 파일을 쓰고, 목록 파일에 적을 내용(입력 해시, 시드, N, 산출물 해시, 수)을 돌려준다."""
    qrels_by_file = {path.name: read_qrels(path) for path in qrels_files}
    judged_ids = {
        passage
        for qrels in qrels_by_file.values()
        for judgments in qrels.values()
        for passage in judgments
    }
    passage_ids = [str(json.loads(line)["docid"]) for line in _corpus_lines(corpus_files)]
    selected = select_passages(passage_ids, judged_ids, n, seed)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("wb") as out:
        # 말뭉치의 줄을 고치지 않고 말뭉치의 순서대로 쓴다. 압축하지 않는다(gzip은 기본 설정에서 머리말에 시각을 넣는다).
        for line, passage in zip(_corpus_lines(corpus_files), passage_ids, strict=True):
            if passage in selected:
                out.write(line if line.endswith(b"\n") else line + b"\n")

    return {
        "output": f"{out_path.parent.name}/{out_path.name}",
        "sha256": file_sha256(out_path),
        "n": n,
        "seed": seed,
        "inputs": {path.name: file_sha256(path) for path in [*corpus_files, *qrels_files]},
        "passages": {
            "corpus": len(passage_ids),
            "judged": len(judged_ids),
            "subset": len(selected),
        },
        "qrels": {
            name: {
                "queries": len(qrels),
                "judgments": sum(len(judgments) for judgments in qrels.values()),
                "relevant": sum(
                    relevance > 0 for judgments in qrels.values() for relevance in judgments.values()
                ),
            }
            for name, qrels in qrels_by_file.items()
        },
    }


def main() -> None:
    config = tomllib.loads((REPO / "corpus" / "subset.toml").read_text(encoding="utf-8"))
    corpus_files = sorted((CACHE / "miracl-ko-corpus").glob("docs-*.jsonl.gz"))
    if not corpus_files:
        raise SystemExit("말뭉치 파일이 없다: ~/.cache/search-ranking-lab/miracl-ko-corpus/docs-*.jsonl.gz")
    manifest = build_subset(
        corpus_files,
        [
            REPO / "data" / "miracl-ko-dev" / "qrels.miracl-v1.0-ko-dev.tsv",
            CACHE / "miracl-ko" / "qrels.miracl-v1.0-ko-train.tsv",
        ],
        n=config["n"],
        seed=config["seed"],
        out_path=CACHE / "subset" / "passages.jsonl",
    )
    text = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    manifest_path = REPO / "artifacts" / "subset.json"
    manifest_path.parent.mkdir(exist_ok=True)
    manifest_path.write_text(text, encoding="utf-8")
    print(text, end="")


if __name__ == "__main__":
    main()
