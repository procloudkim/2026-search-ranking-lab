"""직접 만든 지표 코드와 공개 평가 도구(ir_measures)의 값을 대조한다(계획 7절 검사 5).

기대값은 공개 평가 도구가 계산한 값이다. 같은 판정과 같은 검색 결과를 양쪽에 넣는다.
도구는 순위를 점수로 정하므로, 순위가 높을수록 큰 점수를 주고 같은 점수는 만들지 않는다.
작은 예제 하나와, 저장소에 둔 검색 결과 파일(artifacts/runs/*.trec) 하나하나를 대조한다.
결과 표의 줄마다 도구의 질의별 nDCG@10으로 따로 센 오른 · 내린 · 같은 질의의 수도 make eval의 수와 대조한다(이슈 #26).
판정 표의 지켜볼 지표(Recall@100 등)가 오른 · 내린 · 같은 질의의 수도 도구의 질의별 값으로 따로 세어 대조한다(이슈 #28).
"""

from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import ir_measures
import pytest
from ir_measures import RR, R, nDCG

from corpus.subset import REPO, read_qrels
from eval.metrics import evaluate
from eval.run_file import read_run
from eval.table import rows

# 이 예제에서 잰 차이는 질의별 값이 0, 평균이 2.8e-17이다(docs/log.md의 2026-12-04 기록).
# 그보다 넉넉하게 두었다.
TOLERANCE = 1e-12

TOOL_MEASURES = {"ndcg@10": nDCG @ 10, "recall@100": R @ 100, "mrr@10": RR @ 10}
RUN_FILES = sorted((REPO / "artifacts" / "runs").glob("*.trec"))  # 저장소에 둔 검색 결과 파일 모두

QRELS = {
    "관련 문단이 3위": {"a": 1},
    "관련 문단이 10위": {"a": 1},
    "관련 문단이 11위": {"a": 1},
    "검색 결과가 없음": {"a": 1},
    "관련 문단이 없음": {"n1": 0},
    "관련 문단이 12개": {f"r{i}": 1 for i in range(12)},
    "비관련과 판정 없는 문단이 섞임": {"n1": 0, "n2": 0, "a": 1, "b": 1, "c": 1},
    "관련 문단이 100위와 101위": {"a": 1, "b": 1},
}
RUN = {
    "관련 문단이 3위": ["x", "y", "a"],
    "관련 문단이 10위": [f"x{i}" for i in range(1, 10)] + ["a"],
    "관련 문단이 11위": [f"x{i}" for i in range(1, 11)] + ["a"],
    "관련 문단이 없음": ["n1", "x"],
    "관련 문단이 12개": ["r0", "x", "r1"],
    "비관련과 판정 없는 문단이 섞임": ["n1", "u1", "a", "n2", "u2", "u3", "b"],
    "관련 문단이 100위와 101위": [f"x{i}" for i in range(1, 100)] + ["a", "b"],
}


def _assert_matches_tool(
    qrels: Mapping[str, Mapping[str, int]],
    run: Mapping[str, Sequence[str]],
    tool_qrels: Any,
    tool_run: Any,
) -> None:
    """직접 만든 코드에 qrels와 run을, 도구에 tool_qrels와 tool_run을 넣어 질의별 값과 평균을 대조한다."""
    measures = list(TOOL_MEASURES.values())
    tool_per_query = {
        (metric.query_id, metric.measure): metric.value
        for metric in ir_measures.iter_calc(measures, tool_qrels, tool_run)
    }
    tool_mean = ir_measures.calc_aggregate(measures, tool_qrels, tool_run)

    per_query, mean = evaluate(qrels, run)

    for name, measure in TOOL_MEASURES.items():
        for query in qrels:
            assert per_query[query][name] == pytest.approx(
                tool_per_query[query, measure], abs=TOLERANCE
            ), f"{query}: {name}"
        assert mean[name] == pytest.approx(tool_mean[measure], abs=TOLERANCE), f"평균: {name}"


def test_evaluate_matches_public_tool() -> None:
    scored_run = {
        query: {passage: float(len(ranking) - rank) for rank, passage in enumerate(ranking)}
        for query, ranking in RUN.items()
    }
    _assert_matches_tool(QRELS, RUN, QRELS, scored_run)


@pytest.mark.parametrize("run_path", RUN_FILES, ids=[path.name for path in RUN_FILES])
def test_run_file_matches_public_tool(run_path: Path) -> None:
    qrels_path = REPO / "data" / "miracl-ko-dev" / "qrels.miracl-v1.0-ko-dev.tsv"
    # 도구는 판정 파일과 검색 결과 파일을 직접 읽는다. 직접 만든 코드의 읽기 함수를 거치지 않는다.
    # 두 읽기 함수에는 ir_measures 0.4.3이 타입 표기를 달지 않았다
    tool_qrels = list(ir_measures.read_trec_qrels(str(qrels_path)))  # type: ignore[no-untyped-call]
    tool_run = list(ir_measures.read_trec_run(str(run_path)))  # type: ignore[no-untyped-call]

    qrels = read_qrels(qrels_path)
    _assert_matches_tool(qrels, read_run(run_path, qrels.keys()), tool_qrels, tool_run)


def test_counts_of_each_row_match_counts_from_public_tool_values() -> None:
    # 이슈 #26: 결과 표의 줄마다, 도구가 낸 질의별 nDCG@10으로 따로 센 세 수가 make eval의 세 수와 같다.
    # 이슈 #28: 판정 표의 줄마다, 그 줄의 지켜볼 지표를 도구의 질의별 값으로 따로 센 세 수가 make eval의 세 수와 같다.
    qrels_path = REPO / "data" / "miracl-ko-dev" / "qrels.miracl-v1.0-ko-dev.tsv"
    tool_qrels = list(ir_measures.read_trec_qrels(str(qrels_path)))  # type: ignore[no-untyped-call]

    def tool_values(run: str, metric: str) -> dict[str, float]:
        tool_run = list(ir_measures.read_trec_run(str(REPO / run)))  # type: ignore[no-untyped-call]
        measure = TOOL_MEASURES[metric]
        return {value.query_id: value.value for value in ir_measures.iter_calc([measure], tool_qrels, tool_run)}

    measured = rows()
    runs = {path: config["run"] for path, config, *_ in measured}
    checked = []
    for path, config, _, _, counts, judgment in measured:
        if counts is None or judgment is None:  # 기준선 줄
            continue
        _, _, _, watch_counts = judgment
        for metric, found in (("ndcg@10", counts), (config["rule"]["watch"], watch_counts)):
            after, before = tool_values(runs[path], metric), tool_values(runs[config["previous"]], metric)
            assert after.keys() == before.keys() == {qrel.query_id for qrel in tool_qrels}
            diffs = [after[query] - before[query] for query in after]
            expected = (
                sum(d > TOLERANCE for d in diffs), sum(d < -TOLERANCE for d in diffs), sum(abs(d) <= TOLERANCE for d in diffs)
            )
            assert found == expected, (path, metric)
            assert sum(found) == len(after), (path, metric)
            checked.append(metric)
    assert len(checked) == 2 * (len(measured) - 1)
