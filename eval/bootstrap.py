"""질의 단위 paired bootstrap: 두 검색 결과의 nDCG@10 평균 차이와 그 95% 신뢰구간(계획 7절 검사 4).

입력
    after, before: 같은 질의를 같은 순서로 놓은 두 검색 결과의 질의별 값. 차이는 after - before다.
계산
    1. 질의별 차이 n개를 만든다. 평균 차이는 이 n개의 평균이다(재표본 평균의 평균이 아니다).
    2. 차이 n개에서 중복을 허락해 n개를 뽑아 평균을 내는 일을 RESAMPLES번 한다. 질의 하나의 두 값은 함께 뽑힌다.
       하나를 뽑을 때는 int(random() × n)번째를 고른다. Python 문서가 판 사이에 같은 수열을 보장하는 것은
       random()뿐이어서 random.choices를 쓰지 않는다.
    3. 구간의 양 끝은 재표본 평균 RESAMPLES개의 2.5% 분위수와 97.5% 분위수다(백분위 방법).
       분위수는 statistics.quantiles의 inclusive 방법으로 낸다: 오름차순으로 놓은 값의
       (RESAMPLES - 1) × p 위치를 앞뒤 두 값으로 선형 보간한다.
재현
    재표본 수와 시드는 아래 두 상수에만 있다(계획 원칙 5). 비교마다 같은 시드로 난수 생성기를 새로 만들므로,
    표에 줄이 늘어도 다른 줄의 구간은 바뀌지 않는다.
"""

import random
from collections.abc import Sequence
from math import fsum
from statistics import quantiles

RESAMPLES = 10_000
SEED = 2026

# (평균 차이, 95% 구간의 하한, 상한)
Difference = tuple[float, float, float]


def paired_bootstrap(after: Sequence[float], before: Sequence[float]) -> Difference:
    diffs = [a - b for a, b in zip(after, before, strict=True)]
    n = len(diffs)
    rng = random.Random(SEED)
    means = [fsum(diffs[int(rng.random() * n)] for _ in range(n)) / n for _ in range(RESAMPLES)]
    cuts = quantiles(means, n=40, method="inclusive")  # 2.5%, 5%, …, 97.5%의 39개
    return fsum(diffs) / n, cuts[0], cuts[-1]
