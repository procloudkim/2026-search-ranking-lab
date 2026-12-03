# 작업 기록

날짜별로 실행한 명령과 출력, 막힌 곳과 푼 방법, 지표가 오르지 않은 실험을 적는다.
명령 출력에 들어 있던 저장소의 경로는 `<저장소>`로 바꾸어 적었다.

## 2026-12-03

### 이슈 #1: 지표 코드와 손으로 계산한 예제 (검사 1)

**만든 것**

- `eval/metrics.py`: 질의 하나의 지표 함수 `ndcg_at_k`, `recall_at_k`, `mrr_at_k`와, 질의 전체를 받아 질의별 값과 평균을 돌려주는 `evaluate`. 계산식은 이 파일의 맨 위에 적었다.
- `eval/test_metrics.py`: 손으로 계산한 예제 7개와 `evaluate`의 검사 2개. 예제마다 계산 과정을 주석으로 적었다.
- 프로젝트 골격: `pyproject.toml`과 `uv.lock`(pytest 9.2.0, mypy 2.4.1), `Makefile`(`make test`, `make typecheck`), `LICENSE`(MIT).

**실행한 명령과 출력**

```
$ make test
uv run pytest
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0
rootdir: <저장소>
configfile: pyproject.toml
testpaths: eval
collected 9 items

eval/test_metrics.py .........                                           [100%]

============================== 9 passed in 0.11s ===============================
$ make typecheck
uv run mypy eval
Success: no issues found in 3 source files
```

**검사가 틀린 코드를 잡는지 확인한 것**

`eval/`의 사본을 만들어 `eval/metrics.py`를 한 군데씩 틀리게 바꾸고 같은 검사를 실행했다. 여덟 가지 모두에서 검사가 실패했다. 이 확인은 손으로 한 번 실행한 것이고, 저장소의 명령으로 남기지는 않았다.

| 틀리게 바꾼 곳 | 결과 |
|---|---|
| nDCG: 검색 결과를 k위에서 자르지 않는다 | 3 failed, 6 passed |
| nDCG: 이상적인 순위를 k위에서 자르지 않는다 | 1 failed, 8 passed |
| nDCG: 이상적인 순위를 검색된 문단으로만 만든다 | 2 failed, 7 passed |
| Recall: 분모를 판정된 문단의 수로 둔다 | 1 failed, 8 passed |
| Recall: 검색 결과를 k위에서 자르지 않는다 | 1 failed, 8 passed |
| MRR: 검색 결과를 k위에서 자르지 않는다 | 2 failed, 7 passed |
| MRR: 판정된 문단을 모두 관련 문단으로 본다 | 2 failed, 7 passed |
| 평균: 분모를 검색 결과가 있는 질의의 수로 둔다 | 1 failed, 8 passed |

**막힌 곳과 정한 것**

- 관련 문단이 하나도 없는 질의에서 nDCG와 Recall이 0으로 나누는 오류를 냈다. 검사를 먼저 쓰자 드러났고, 이런 질의는 세 지표 모두 0으로 정했다. dev 질의 213개에는 이런 질의가 없다(계획 4.2절).
- 판정 파일을 확인하니 관련도 값은 0과 1뿐이다. dev에는 관련 문단이 10개를 넘는 질의가 2개 있어서(가장 많은 질의는 12개), 이상적인 순위를 k위에서 자르는 예제를 따로 두었다.
- 검색 결과의 중복 문단과 판정에 없는 질의 ID는 이 코드에서 검사하지 않는다. 검색 결과 파일의 형식을 정하는 이슈 #5에서 다룬다.
- 계산식이 공개 평가 도구와 일치하는지는 아직 확인하지 않았다. 이슈 #2에서 확인한다.

**기록해 둘 것**

- `uv`가 가상 환경(`.venv/`)을 만들 때 하드링크를 만들지 못해 파일을 복사했고, 패키지 11개를 설치하는 데 36.62초가 걸렸다. 프로젝트 폴더가 Windows 드라이브(`/mnt/d`)에 있어서 `uv`의 캐시와 파일 시스템이 다르기 때문이다. 검사 9개를 실행하는 데는 0.11초가 걸렸다. `.venv/`의 위치는 계획 4.1절 14번이 다루지 않으므로 그대로 두었다.
