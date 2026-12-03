"""검색 지표: nDCG@k, Recall@k, MRR@k.

입력
    ranking:   질의 하나의 검색 결과. 순위 순서로 놓인 문단 ID 목록이다.
    judgments: 그 질의의 판정. {문단 ID: 관련도}이고 관련도는 0 이상의 정수다.
               관련도가 1 이상이면 관련 문단이다. 판정이 없는 문단은 관련도 0으로 본다.
    qrels:     질의 전체의 판정. {질의 ID: judgments}이다.
    run:       질의 전체의 검색 결과. {질의 ID: ranking}이다.

계산식
    nDCG@k   = DCG@k / 이상적인 DCG@k
               DCG@k = 1위부터 k위까지 (관련도 / log2(순위 + 1))의 합
               이득은 관련도 값 그대로이고, 할인은 log2(순위 + 1)이다.
               이상적인 순위는 그 질의의 관련 문단 전부를 관련도가 높은 순서로 놓고
               k위에서 자른 것이다. 검색되지 않은 관련 문단도 포함한다.
    Recall@k = k위 안에 있는 관련 문단의 수 / 그 질의의 관련 문단 전체의 수
    MRR@k    = 1 / (k위 안에서 처음 나오는 관련 문단의 순위). k위 안에 없으면 0.
    관련 문단이 하나도 없는 질의는 세 지표 모두 0으로 정한다.
    평균은 판정이 있는 질의 전체에 대해 낸다. 검색 결과가 없는 질의는 0으로 센다.

공개 평가 도구와 값이 일치하는지는 별도의 검사로 확인한다(계획 7절 검사 5).
"""

from collections.abc import Mapping, Sequence
from math import log2


def _dcg(gains: Sequence[int]) -> float:
    return sum(gain / log2(rank + 1) for rank, gain in enumerate(gains, start=1))


def ndcg_at_k(ranking: Sequence[str], judgments: Mapping[str, int], k: int) -> float:
    gains = [judgments.get(passage, 0) for passage in ranking[:k]]
    ideal_gains = sorted(judgments.values(), reverse=True)[:k]
    ideal_dcg = _dcg(ideal_gains)
    return _dcg(gains) / ideal_dcg if ideal_dcg > 0 else 0.0


def recall_at_k(ranking: Sequence[str], judgments: Mapping[str, int], k: int) -> float:
    relevant = {passage for passage, relevance in judgments.items() if relevance > 0}
    if not relevant:
        return 0.0
    return len(relevant.intersection(ranking[:k])) / len(relevant)


def mrr_at_k(ranking: Sequence[str], judgments: Mapping[str, int], k: int) -> float:
    for rank, passage in enumerate(ranking[:k], start=1):
        if judgments.get(passage, 0) > 0:
            return 1 / rank
    return 0.0


def evaluate(
    qrels: Mapping[str, Mapping[str, int]], run: Mapping[str, Sequence[str]]
) -> tuple[dict[str, dict[str, float]], dict[str, float]]:
    """질의별 지표 값과, 판정이 있는 질의 전체에 대한 평균을 돌려준다."""
    per_query = {}
    for query, judgments in qrels.items():
        ranking = run.get(query, ())  # 검색 결과가 없는 질의는 세 지표 모두 0이 된다
        per_query[query] = {
            "ndcg@10": ndcg_at_k(ranking, judgments, 10),
            "recall@100": recall_at_k(ranking, judgments, 100),
            "mrr@10": mrr_at_k(ranking, judgments, 10),
        }
    mean = {
        metric: sum(values[metric] for values in per_query.values()) / len(per_query)
        for metric in ("ndcg@10", "recall@100", "mrr@10")
    }
    return per_query, mean
