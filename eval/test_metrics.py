"""지표 코드를 손으로 계산한 예제와 대조한다(계획 7절 검사 1).

기대값은 모두 아래 표와 주석의 계산에서 나온 값이고, 코드로 다시 계산하지 않는다.
소수는 다섯째 자리까지 적었으므로 1e-5의 오차를 허용한다.

할인값 1 / log2(순위 + 1):
    1위: 1 / log2(2) = 1
    2위: 1 / log2(3) = 0.63093
    3위: 1 / log2(4) = 1/2
    7위: 1 / log2(8) = 1/3
"""

import pytest

from eval.metrics import evaluate, mrr_at_k, ndcg_at_k, recall_at_k


def approx(value: float) -> object:
    return pytest.approx(value, abs=1e-5)


def test_single_relevant_passage_at_rank_3() -> None:
    # 관련 문단은 a 하나이고 3위에 있다.
    ranking = ["x", "y", "a", "z"]
    judgments = {"a": 1}

    # DCG = 1/2 (3위의 할인값), 이상적인 DCG = 1 (a가 1위일 때) -> 1/2
    assert ndcg_at_k(ranking, judgments, 10) == approx(0.5)
    # 관련 문단 1개 가운데 1개가 100위 안에 있다 -> 1/1
    assert recall_at_k(ranking, judgments, 100) == approx(1.0)
    # 처음 나오는 관련 문단이 3위다 -> 1/3
    assert mrr_at_k(ranking, judgments, 10) == approx(1 / 3)


def test_relevant_passage_outside_top_10() -> None:
    # 관련 문단 a가 11위에 있다. 10위 안에는 관련 문단이 없다.
    ranking = [f"x{i}" for i in range(1, 11)] + ["a"]
    judgments = {"a": 1}

    # 10위 안의 이득이 모두 0이다 -> DCG = 0 -> 0
    assert ndcg_at_k(ranking, judgments, 10) == approx(0.0)
    # 10위 안에 관련 문단이 없다 -> 0
    assert mrr_at_k(ranking, judgments, 10) == approx(0.0)
    # 100위 안에는 관련 문단 1개 가운데 1개가 있다 -> 1/1
    assert recall_at_k(ranking, judgments, 100) == approx(1.0)


def test_fewer_than_10_results() -> None:
    # 검색 결과가 3건뿐이다. 관련 문단은 a, b 두 개이고 a만 2위에 있다.
    ranking = ["x", "a", "y"]
    judgments = {"a": 1, "b": 1}

    # DCG = 0.63093 (2위)
    # 이상적인 DCG = 1 + 0.63093 = 1.63093 (a, b가 1위와 2위일 때)
    # 0.63093 / 1.63093 = 0.38685
    assert ndcg_at_k(ranking, judgments, 10) == approx(0.38685)
    # 처음 나오는 관련 문단이 2위다 -> 1/2
    assert mrr_at_k(ranking, judgments, 10) == approx(0.5)
    # 관련 문단 2개 가운데 1개만 검색되었다 -> 1/2
    assert recall_at_k(ranking, judgments, 100) == approx(0.5)


def test_several_relevant_passages() -> None:
    # 관련 문단은 a, b, c 세 개이고 1위, 3위, 7위에 있다.
    ranking = ["a", "x1", "b", "x2", "x3", "x4", "c"]
    judgments = {"a": 1, "b": 1, "c": 1}

    # DCG = 1 + 1/2 + 1/3 = 1.83333
    # 이상적인 DCG = 1 + 0.63093 + 1/2 = 2.13093 (세 문단이 1, 2, 3위일 때)
    # 1.83333 / 2.13093 = 0.86034
    assert ndcg_at_k(ranking, judgments, 10) == approx(0.86034)
    # 처음 나오는 관련 문단이 1위다 -> 1
    assert mrr_at_k(ranking, judgments, 10) == approx(1.0)
    # 관련 문단 3개가 모두 검색되었다 -> 3/3
    assert recall_at_k(ranking, judgments, 100) == approx(1.0)


def test_non_relevant_and_unjudged_passages_in_results() -> None:
    # n1, n2는 비관련으로 판정된 문단이고 u1, u2, u3은 판정이 없는 문단이다.
    # 관련 문단은 a, b 두 개이고 3위와 7위에 있다.
    ranking = ["n1", "u1", "a", "n2", "u2", "u3", "b"]
    judgments = {"n1": 0, "n2": 0, "a": 1, "b": 1}

    # 비관련 문단과 판정이 없는 문단의 이득은 0이다.
    # DCG = 1/2 + 1/3 = 5/6 = 0.833333
    # 이상적인 DCG = 1 + 0.63093 = 1.63093 (관련 문단 두 개만 센다)
    # 0.833333 / 1.63093 = 0.51096
    assert ndcg_at_k(ranking, judgments, 10) == approx(0.51096)
    # 1위와 2위는 관련 문단이 아니다. 처음 나오는 관련 문단이 3위다 -> 1/3
    assert mrr_at_k(ranking, judgments, 10) == approx(1 / 3)
    # 분모는 판정된 문단 4개가 아니라 관련 문단 2개다 -> 2/2
    assert recall_at_k(ranking, judgments, 100) == approx(1.0)


def test_more_relevant_passages_than_k() -> None:
    # k = 2인데 관련 문단은 a, b, c 세 개다. a만 2위 안에 있다.
    ranking = ["a", "x", "b"]
    judgments = {"a": 1, "b": 1, "c": 1}

    # DCG@2 = 1 (1위)
    # 이상적인 DCG@2 = 1 + 0.63093 = 1.63093 (이상적인 순위도 2위에서 자른다)
    # 1 / 1.63093 = 0.61315
    assert ndcg_at_k(ranking, judgments, 2) == approx(0.61315)
    # 분모는 k가 아니라 관련 문단 전체의 수다 -> 1/3
    assert recall_at_k(ranking, judgments, 2) == approx(1 / 3)
    # 처음 나오는 관련 문단이 1위다 -> 1
    assert mrr_at_k(ranking, judgments, 2) == approx(1.0)


def test_query_without_relevant_passages() -> None:
    # 판정은 있지만 관련 문단이 하나도 없는 질의다. 세 지표 모두 0으로 정한다.
    ranking = ["n1", "x"]
    judgments = {"n1": 0}

    assert ndcg_at_k(ranking, judgments, 10) == approx(0.0)
    assert recall_at_k(ranking, judgments, 100) == approx(0.0)
    assert mrr_at_k(ranking, judgments, 10) == approx(0.0)


def test_evaluate_returns_per_query_values_and_means() -> None:
    # q1: 관련 문단 a가 3위에 있다 -> nDCG@10 = 1/2, Recall@100 = 1, MRR@10 = 1/3
    # q2: 관련 문단 b가 11위에 있다 -> nDCG@10 = 0, Recall@100 = 1, MRR@10 = 0
    qrels = {"q1": {"a": 1}, "q2": {"b": 1}}
    run = {
        "q1": ["x", "y", "a"],
        "q2": [f"x{i}" for i in range(1, 11)] + ["b"],
    }

    per_query, mean = evaluate(qrels, run)

    assert per_query == {
        "q1": {"ndcg@10": approx(0.5), "recall@100": approx(1.0), "mrr@10": approx(1 / 3)},
        "q2": {"ndcg@10": approx(0.0), "recall@100": approx(1.0), "mrr@10": approx(0.0)},
    }
    # 평균: (1/2 + 0) / 2 = 0.25, (1 + 1) / 2 = 1, (1/3 + 0) / 2 = 1/6
    assert mean == {"ndcg@10": approx(0.25), "recall@100": approx(1.0), "mrr@10": approx(1 / 6)}


def test_evaluate_counts_query_without_results_as_zero() -> None:
    # q2는 판정이 있지만 검색 결과가 없다. 평균의 분모에 넣고 값은 0으로 센다.
    qrels = {"q1": {"a": 1}, "q2": {"b": 1}}
    run = {"q1": ["a"]}

    per_query, mean = evaluate(qrels, run)

    assert per_query["q2"] == {"ndcg@10": 0.0, "recall@100": 0.0, "mrr@10": 0.0}
    # q1은 세 지표 모두 1이다. 평균: (1 + 0) / 2 = 0.5
    assert mean == {"ndcg@10": approx(0.5), "recall@100": approx(0.5), "mrr@10": approx(0.5)}
