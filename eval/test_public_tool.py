"""직접 만든 지표 코드와 공개 평가 도구(ir_measures)의 값을 대조한다(계획 7절 검사 5).

기대값은 공개 평가 도구가 계산한 값이다. 같은 판정과 같은 검색 결과를 양쪽에 넣는다.
도구는 순위를 점수로 정하므로, 순위가 높을수록 큰 점수를 주고 같은 점수는 만들지 않는다.
"""

import ir_measures
import pytest
from ir_measures import RR, R, nDCG

from eval.metrics import evaluate

# 이 예제에서 잰 차이는 질의별 값이 0, 평균이 2.8e-17이다(docs/log.md의 2026-12-04 기록).
# 그보다 넉넉하게 두었다.
TOLERANCE = 1e-12

TOOL_MEASURES = {"ndcg@10": nDCG @ 10, "recall@100": R @ 100, "mrr@10": RR @ 10}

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


def test_evaluate_matches_public_tool() -> None:
    scored_run = {
        query: {passage: float(len(ranking) - rank) for rank, passage in enumerate(ranking)}
        for query, ranking in RUN.items()
    }
    measures = list(TOOL_MEASURES.values())
    tool_per_query = {
        (metric.query_id, metric.measure): metric.value
        for metric in ir_measures.iter_calc(measures, QRELS, scored_run)
    }
    tool_mean = ir_measures.calc_aggregate(measures, QRELS, scored_run)

    per_query, mean = evaluate(QRELS, RUN)

    for name, measure in TOOL_MEASURES.items():
        for query in QRELS:
            assert per_query[query][name] == pytest.approx(
                tool_per_query[query, measure], abs=TOLERANCE
            ), f"{query}: {name}"
        assert mean[name] == pytest.approx(tool_mean[measure], abs=TOLERANCE), f"평균: {name}"
