# 한국어 검색 순위화 실험실

한국어 문서 검색에 기법을 하나씩 더하면서, 같은 평가 세트로 지표가 얼마나 움직이는지 잰다. 계획은 [`docs/00-PLAN.md`](docs/00-PLAN.md)에 있고, 실행한 명령과 출력은 [`docs/log.md`](docs/log.md)에 있다.

## 결과 표

MIRACL 한국어 dev 질의 213개와 그 정답으로 잰 값이다. 줄마다 `eval/experiments/`에 실험 설정 파일이 하나 있고, 그 파일이 줄의 검색 결과 파일(`artifacts/runs/`)을 가리킨다.

<!-- make eval이 이 줄부터 「결과 표 끝」까지 다시 쓴다 -->
| 줄 | 설정 파일 | nDCG@10 | 직전 줄과의 차이 [95% 구간] | 기준선과의 차이 [95% 구간] | Recall@100 | MRR@10 | 비고 |
|---|---|---|---|---|---|---|---|
| BM25 기준선 (형태소 분석 없음) | [`eval/experiments/baseline.toml`](eval/experiments/baseline.toml) | 0.3401 |  |  | 0.6099 | 0.3871 |  |
| BM25 + nori 형태소 분석 | [`eval/experiments/nori.toml`](eval/experiments/nori.toml) | 0.5801 | +0.2400 [+0.1950, +0.2863] | +0.2400 [+0.1950, +0.2863] | 0.9546 | 0.5759 |  |
<!-- 결과 표 끝 -->

- 검색 대상은 MIRACL 한국어 말뭉치 전체(1,486,752문단)가 아니라 부분집합이다. 사람이 판정한 문단 12,601개 전부에, 나머지 문단에서 고정된 시드로 뽑은 N = 100,000개를 더해 모두 112,601문단이다. N과 시드는 [`corpus/subset.toml`](corpus/subset.toml)에 있다.
- 부분집합에서 잰 값이어서 공개 순위표의 수치와 비교할 수 없다.
- 두 차이 칸은 nDCG@10의 차이이고, 그 줄의 값에서 비교하는 줄의 값을 뺀 것이다. 「직전 줄」은 그 줄의 기법을 넣기 직전의 줄로, 실험 설정 파일의 `previous`가 가리킨다. 표에서 바로 위의 줄이 아닐 수 있다. 괄호 안은 dev 질의 213개의 질의별 차이를 질의 단위로 재표본추출(paired bootstrap)해 백분위 방법으로 낸 95% 신뢰구간이다. 재표본 수와 시드, 구간을 내는 방법은 [`eval/bootstrap.py`](eval/bootstrap.py)에 있다. 기준선 줄의 두 칸은 비어 있다.
- 기준선은 OpenSearch 3.10.1의 BM25(매개변수는 기본값)로 제목과 본문을 합친 한 필드를 검색한다. 형태소 분석을 하지 않는 `standard` 분석기를 쓴다.
- nori 줄은 기준선과 같은 색인 구성(샤드 1개, 제목과 본문을 합친 필드, BM25 기본값, 검색 질의)에서 분석기만 OpenSearch nori 플러그인의 `nori` 분석기로 바꾼 것이다. 분해 방식과 품사 필터 등 nori의 설정은 플러그인의 기본값이다. 두 색인의 설정 파일은 [`queries/opensearch/`](queries/opensearch/)에 있다.

## 다시 돌리는 방법

```
make eval
```

`make eval`은 저장소 안의 검색 결과 파일과 dev 정답(`data/miracl-ko-dev/`)에서 위의 표를 다시 만든다. OpenSearch를 띄우지 않고, 입력으로 저장소 안의 파일만 읽는다. [uv](https://docs.astral.sh/uv/)와 `make`가 필요하다.

## 라이선스

코드는 MIT 라이선스다(`LICENSE`). `data/miracl-ko-dev/`의 파일은 MIRACL에서 받은 것이어서 이 라이선스가 적용되지 않는다. 출처와 라이선스는 그 폴더의 `README.md`에 있다.
