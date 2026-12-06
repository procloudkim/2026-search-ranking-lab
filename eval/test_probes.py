"""탐침: `make eval`의 출력이 알아보아야 하는 변화를 임시 폴더의 검색 결과 파일로 만들고, 출력에서 그 변화가 읽히는지 본다.

이슈 #26(평가 출력 개선 1회차. 옛 이름은 재귀적 자가 개선)의 검사 지점이다. 탐침마다 직전 줄은 기준선이고, 탐침은 저장소의 검색 결과 파일
(기준선, nori)을 질의 단위로 섞거나 순위를 뒤집거나 잘라 만든다.
판정 규칙
    탐침 줄의 사실이 출력(make eval이 쓴 README)의 표에 숫자로 적혀 있고 참값과 같으면 「드러냄」이다.
    평균이나 구간에서 개수를 짐작하는 것은 세지 않는다. 참값은 이 파일이 evaluate로 따로 낸다.
탐침 하나가 검사 하나다. 코드를 바꾸기 전에 통과한 수와 바꾼 뒤에 통과한 수를 docs/log.md의 이슈 #26 절에 적는다.
"""

import shutil
from collections.abc import Callable
from pathlib import Path

import pytest

from corpus.subset import REPO, read_qrels
from eval import table
from eval.bootstrap import paired_bootstrap
from eval.metrics import evaluate
from eval.run_file import format_run, read_run

QRELS = read_qrels(table.QRELS)
QUERIES = sorted(QRELS)  # 질의 ID의 문자열 순서. 결과 표가 질의별 값을 놓는 순서와 같다
BASELINE = read_run(REPO / "artifacts" / "runs" / "baseline.trec", QRELS.keys())
NORI = read_run(REPO / "artifacts" / "runs" / "nori.trec", QRELS.keys())
SAME = 1e-12  # 질의별 차이의 절댓값이 이 값 이하이면 「같음」이다(eval/test_public_tool.py의 허용 오차와 같다)

Run = dict[str, list[str]]


def _per_query(run: Run, metric: str = "ndcg@10") -> list[float]:
    per_query, _ = evaluate(QRELS, run)
    return [per_query[query][metric] for query in QUERIES]


def _counts(probe: Run, metric: str = "ndcg@10") -> dict[str, int]:
    """기준선과 비교해 그 지표가 오른 질의, 내린 질의, 같은 질의의 수(참값)."""
    diffs = [a - b for a, b in zip(_per_query(probe, metric), _per_query(BASELINE, metric), strict=True)]
    return {
        "오른 질의": sum(d > SAME for d in diffs),
        "내린 질의": sum(d < -SAME for d in diffs),
        "같은 질의": sum(abs(d) <= SAME for d in diffs),
    }


def _reversed(run: Run) -> Run:
    return {query: ranking[::-1] for query, ranking in run.items()}


def _ndcg(query: str, ranking: list[str]) -> float:
    return _per_query({query: ranking})[QUERIES.index(query)]


def cancelling() -> Run:
    """P2: 질의 ID 순서로, 그때까지의 차이 합이 0 이하면 nori를, 아니면 기준선을 뒤집은 결과를 고른다."""
    probe: Run = {}
    total = 0.0
    for query in QUERIES:
        before = BASELINE.get(query, [])
        ranking = NORI.get(query, []) if total <= 0 else before[::-1]
        if ranking:
            probe[query] = ranking
        total += _ndcg(query, ranking) - _ndcg(query, before)
    return probe


def one_query_down() -> Run:
    """P3: 뒤집으면 nDCG@10이 내리는 첫 질의(ID 순)만 기준선의 순위를 뒤집는다."""
    query = next(q for q in QUERIES if _ndcg(q, BASELINE.get(q, [])[::-1]) < _ndcg(q, BASELINE.get(q, [])))
    return {**BASELINE, query: BASELINE[query][::-1]}


def cut_at_10() -> Run:
    """P5: 관련 문단이 11 ~ 100위에 있는 질의의 결과를 10위에서 자른다. nDCG@10과 MRR@10은 그대로다."""
    def relevant_after_10(query: str, ranking: list[str]) -> bool:
        return any(QRELS[query].get(passage, 0) > 0 for passage in ranking[10:100])

    return {q: r[:10] if relevant_after_10(q, r) else r for q, r in BASELINE.items()}


def _readme_after_make_eval(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, probe: Run) -> str:
    """임시 폴더를 저장소로 삼아 기준선과 탐침의 두 줄로 make eval(table.main)을 실행하고, 쓴 README를 돌려준다."""
    (tmp_path / "baseline.trec").write_text(format_run(BASELINE, "baseline"), encoding="utf-8")
    (tmp_path / "probe.trec").write_text(format_run(probe, "probe"), encoding="utf-8")
    experiments = tmp_path / "eval" / "experiments"
    experiments.mkdir(parents=True)
    (experiments / "1-baseline.toml").write_text('name = "기준선"\nrun = "baseline.trec"\n', encoding="utf-8")
    (experiments / "2-probe.toml").write_text(
        'name = "탐침"\nrun = "probe.trec"\nprevious = "eval/experiments/1-baseline.toml"\n', encoding="utf-8"
    )
    readme = tmp_path / "README.md"
    shutil.copy(table.README, readme)  # 진짜 README를 덮어쓰지 않도록 사본에 쓴다
    monkeypatch.setattr(table, "REPO", tmp_path)
    monkeypatch.setattr(table, "EXPERIMENTS", experiments)
    monkeypatch.setattr(table, "README", readme)
    table.main()
    return readme.read_text(encoding="utf-8")


def cell(text: str, row: str, column: str) -> str | None:
    """글의 마크다운 표 가운데 머리글에 column이 있는 표에서, 첫 칸이 row인 줄의 그 칸. 없으면 None."""
    lines = text.splitlines()
    for i, line in enumerate(lines[:-1]):
        if not (line.startswith("|") and lines[i + 1].startswith("|---")):
            continue
        header = [c.strip() for c in line.strip("|").split("|")]
        if column not in header:
            continue
        for body in lines[i + 2:]:
            if not body.startswith("|"):
                break
            cells = [c.strip() for c in body.strip("|").split("|")]
            if cells[0] == row:
                return cells[header.index(column)]
    return None


def _shows_counts(text: str, truth: dict[str, int], columns: tuple[str, ...]) -> bool:
    return all(cell(text, "탐침", column) == str(truth[column]) for column in columns)


def _shows_significant_drop(text: str) -> bool:
    found = cell(text, "탐침", "직전 줄과의 차이 [95% 구간]")
    if not found:
        return False
    mean, interval = found.split(" [")
    high = interval.rstrip("]").split(", ")[1]
    return float(mean) < 0 and float(high) < 0


# (탐침, 판정). 판정은 make eval이 쓴 README의 글을 받아 탐침의 사실이 읽히면 참을 돌려준다.
PROBES: dict[str, tuple[Callable[[], Run], Callable[[str], bool]]] = {
    "P1 평균은 오르고 내린 질의가 있음": (
        lambda: NORI, lambda text: _shows_counts(text, _counts(NORI), ("내린 질의",))),
    "P2 오름과 내림이 상쇄됨": (
        cancelling, lambda text: _shows_counts(text, _counts(cancelling()), ("오른 질의", "내린 질의"))),
    "P3 질의 하나만 내림": (
        one_query_down, lambda text: _shows_counts(text, _counts(one_query_down()), ("내린 질의", "같은 질의"))),
    "P4 대조: 모든 질의를 뒤집음": (lambda: _reversed(BASELINE), _shows_significant_drop),
    "P5 Recall@100만 내림": (
        cut_at_10,
        lambda text: cell(text, "탐침", "Recall@100이 내린 질의") == str(_counts(cut_at_10(), "recall@100")["내린 질의"])),
}
MISSED = {"P5 Recall@100만 내림"}  # 1회차에서 바꾼 뒤에도 놓칠 것으로 정한 탐침. 다음 회차의 목표다


@pytest.mark.parametrize("name", [
    # raises를 두어, 판정이 예외로 멈춘 것을 「놓침」으로 세지 않는다
    pytest.param(name, marks=pytest.mark.xfail(strict=True, raises=AssertionError, reason="1회차가 다루지 않는 변화"))
    if name in MISSED
    else name
    for name in PROBES
])
def test_make_eval_output_reveals_the_probe(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, name: str) -> None:
    make, judge = PROBES[name]
    assert judge(_readme_after_make_eval(tmp_path, monkeypatch, make()))


def test_probes_are_built_as_specified() -> None:
    # 탐침이 정의대로 만들어졌는지 본다. 판정과 별개로, 탐침이 틀리게 만들어지면 위 검사의 수가 뜻을 잃는다.
    nori = _counts(NORI)
    assert nori["내린 질의"] > 0 and nori["오른 질의"] > nori["내린 질의"]
    p2 = cancelling()
    p2_counts = _counts(p2)
    mean, low, high = paired_bootstrap(_per_query(p2), _per_query(BASELINE))
    assert abs(mean) < 0.005 and low <= 0 <= high
    assert p2_counts["오른 질의"] > 0 and p2_counts["내린 질의"] > 0
    assert _counts(one_query_down()) == {"오른 질의": 0, "내린 질의": 1, "같은 질의": 212}
    assert _counts(cut_at_10()) == {"오른 질의": 0, "내린 질의": 0, "같은 질의": 213}
    assert _counts(cut_at_10(), "recall@100")["내린 질의"] > 0


def test_cell_reads_a_column_of_the_named_row_from_the_table_that_has_the_column() -> None:
    text = "| 줄 | 가 |\n|---|---|\n| 탐침 | 1 |\n\n| 줄 | 나 |\n|---|---|\n| 기준선 | 2 |\n| 탐침 | 3 |\n"
    assert cell(text, "탐침", "나") == "3"
    assert cell(text, "탐침", "다") is None
    assert cell(text, "없음", "가") is None


def test_p5_judge_is_true_only_when_the_output_has_the_true_recall_count() -> None:
    # P5를 놓친 것이 판정의 실수가 아니라 출력에 그 수가 없어서임을 보인다. 84는 docs/log.md 이슈 #26 절의 참값이다
    _, judge = PROBES["P5 Recall@100만 내림"]
    assert judge("| 줄 | Recall@100이 내린 질의 |\n|---|---|\n| 탐침 | 84 |\n")
    assert not judge("| 줄 | Recall@100이 내린 질의 |\n|---|---|\n| 탐침 | 83 |\n")
