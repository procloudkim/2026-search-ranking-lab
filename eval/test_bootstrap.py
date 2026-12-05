"""paired bootstrap 신뢰구간의 검사: 이슈 #11의 완료 조건 2와 계획 7절 검사 4."""

import os
import random
import subprocess
import sys

from corpus.subset import REPO, read_qrels
from eval.bootstrap import paired_bootstrap
from eval.metrics import evaluate
from eval.run_file import read_run
from eval.table import QRELS


def test_identical_results_give_zero_difference_and_zero_interval() -> None:
    values = [0.0, 0.3, 1.0, 0.5, 0.25]
    assert paired_bootstrap(values, values) == (0.0, 0.0, 0.0)


def test_equal_differences_give_that_value_as_difference_and_both_ends() -> None:
    # 0.25는 이진수로 정확히 나타나므로 합과 나눗셈과 분위수의 보간에서 오차가 생기지 않는다
    before = [0.0, 0.25, 0.5, 0.75]
    assert paired_bootstrap([value + 0.25 for value in before], before) == (0.25, 0.25, 0.25)


def test_same_seed_gives_same_values_twice() -> None:
    after, before = [0.9, 0.1, 0.4, 0.7, 0.0, 0.3], [0.5, 0.2, 0.4, 0.1, 0.6, 0.0]
    first = paired_bootstrap(after, before)
    random.random()  # 전역 난수 상태가 바뀌어도 값이 같아야 한다
    assert paired_bootstrap(after, before) == first


def test_two_queries_with_differences_one_and_zero() -> None:
    # 질의 두 개의 재표본 평균은 0, 0.5, 1이고 확률은 1/4, 1/2, 1/4다. 재표본 평균의 약 4분의 1씩이
    # 0과 1이므로 2.5% 분위수는 0이고 97.5% 분위수는 1이다.
    assert paired_bootstrap([1.0, 0.0], [0.0, 0.0]) == (0.5, 0.0, 1.0)


def baseline_and_reversed() -> tuple[list[float], list[float]]:
    """기준선의 질의별 nDCG@10과, 기준선의 질의마다 순위를 뒤집은 결과의 질의별 nDCG@10. 질의 ID 순서다."""
    qrels = read_qrels(QRELS)
    run = read_run(REPO / "artifacts" / "runs" / "baseline.trec", qrels.keys())
    baseline, _ = evaluate(qrels, run)
    reversed_, _ = evaluate(qrels, {query: ranking[::-1] for query, ranking in run.items()})
    return [baseline[q]["ndcg@10"] for q in sorted(qrels)], [reversed_[q]["ndcg@10"] for q in sorted(qrels)]


def test_real_baseline_against_reversed_rankings() -> None:
    # 지금 결과 표에는 기준선 한 줄뿐이어서 두 칸이 비어 있다. 실제 dev 질의 213개로 값이 있는 경우를 만든다.
    after, before = baseline_and_reversed()
    assert len(after) == 213
    mean, low, high = paired_bootstrap(after, before)
    assert low < mean < high


def test_same_values_in_two_processes_with_different_hash_seeds() -> None:
    # 검사 3: 질의 ID의 집합을 도는 순서가 달라지도록 문자열의 해시 시드를 다르게 준다
    code = (
        "from eval.bootstrap import paired_bootstrap\n"
        "from eval.test_bootstrap import baseline_and_reversed\n"
        "print(paired_bootstrap(*baseline_and_reversed()))"
    )
    outputs = []
    for hash_seed in ("1", "2"):
        env = {**os.environ, "PYTHONHASHSEED": hash_seed}
        done = subprocess.run([sys.executable, "-c", code], cwd=REPO, env=env, capture_output=True, text=True)
        assert done.returncode == 0, done.stderr
        outputs.append(done.stdout)
    assert outputs[0] == outputs[1]
