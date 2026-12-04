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

## 2026-12-04

### 이슈 #2: 공개 평가 도구의 선정과 대조 검사 (검사 5)

**확인한 후보 도구와 설치 결과**

후보마다 빈 가상 환경을 따로 만들어 `uv venv`와 `uv pip install <패키지>`로 설치했다. 네 개 모두 설치되었고, 그 가운데 pytrec_eval 0.5는 import에 실패했다. 걸린 시간은 WSL 쪽 파일 시스템의 임시 폴더에서 잰 값이다. 이 절의 후보 비교와 동점 실험은 저장소 밖의 임시 가상 환경에서 손으로 한 번 실행한 것이고, 저장소의 명령으로 남기지는 않았다.

| 후보 | 설치된 버전 | 함께 설치된 패키지 | 걸린 시간 | 확인한 것 |
|---|---|---|---|---|
| pytrec_eval-terrier | 0.5.11 | numpy, scipy (모두 3개) | 0.5초 | 패키지 설명은 「trec_eval에 구현된 지표의 Python 바인딩」이다. `recip_rank`에 순위 제한이 없고, 검색 결과가 없는 질의를 결과에서 뺀다(아래 「값이 달랐던 경우」) |
| pytrec_eval | 0.5 | 없음 (1개) | 7.2초 | 소스에서 빌드되어 설치는 되었지만, numpy가 함께 설치되지 않아 `import pytrec_eval`이 `ModuleNotFoundError: No module named 'numpy'`로 실패했다 |
| ir_measures | 0.4.3 | pytrec_eval-terrier, numpy, scipy (모두 4개) | 0.4초 | 세 지표를 순위 제한과 함께 계산한다(`nDCG@10`, `R@100`, `RR@10`). TREC 형식의 판정 파일과 검색 결과 파일을 직접 읽는다 |
| ranx | 0.3.21 | numba, pandas, matplotlib 등 (모두 37개) | 3.8초 | 질의 5개짜리 예제에서 세 지표의 값이 ir_measures와 같았다. 파일 읽기와 동점 처리는 확인하지 않았다 |

**고른 도구: ir_measures 0.4.3**

- pytrec_eval-terrier만으로는 MRR@10을 바로 계산할 수 없고, 검색 결과가 없는 질의를 평균에 넣으려면 호출하는 쪽에서 0을 채워야 한다. ir_measures는 둘 다 스스로 처리한다.
- ranx는 설치되는 패키지가 37개이고 가상 환경의 크기가 533MB였다. ir_measures는 4개에 165MB였다.
- ir_measures가 TREC 형식의 파일을 직접 읽는 것을 확인했다. MIRACL과 같은 모양의 문단 ID(`317339#6`)가 들어 있는 작은 판정 파일과 검색 결과 파일을 `read_trec_qrels`, `read_trec_run`과 명령줄(`ir_measures <판정 파일> <검색 결과 파일> nDCG@10 R@100 RR@10`)로 읽었고, 두 방법의 값이 같았다.
- 지표를 실제로 계산하는 쪽은 둘이다. `nDCG@10`과 `R@100`은 ir_measures가 pytrec_eval-terrier 0.5.11을 불러서 계산하고, `RR@10`은 ir_measures에 들어 있는 `msmarco` 계산기가 계산한다. `ir_measures`의 `providers`에서 지표마다 어느 쪽이 쓰이는지 확인했다.

**대조 검사**

`eval/test_public_tool.py`는 같은 판정과 같은 검색 결과를 `eval.metrics.evaluate`와 ir_measures에 넣고, 질의별 값과 평균을 비교한다. 허용 오차는 1e-12이고 검사 파일에 `TOLERANCE`로 적었다. 실제로 잰 차이는 질의별 값 24개에서 모두 0이었고, 평균에서는 nDCG@10이 2.8e-17만큼 달랐다(Recall@100과 MRR@10의 평균은 차이가 0이었다). 도구가 낸 값은 다음과 같다.

| 질의 | nDCG@10 | Recall@100 | MRR@10 |
|---|---|---|---|
| 관련 문단이 3위 | 0.500000 | 1.000000 | 0.333333 |
| 관련 문단이 10위 | 0.289065 | 1.000000 | 0.100000 |
| 관련 문단이 11위 | 0.000000 | 1.000000 | 0.000000 |
| 검색 결과가 없음 | 0.000000 | 0.000000 | 0.000000 |
| 관련 문단이 없음 | 0.000000 | 0.000000 | 0.000000 |
| 관련 문단이 12개 | 0.330138 | 0.166667 | 1.000000 |
| 비관련과 판정 없는 문단이 섞임 | 0.391066 | 0.666667 | 0.333333 |
| 관련 문단이 100위와 101위 | 0.000000 | 0.500000 | 0.000000 |
| 평균 | 0.188784 | 0.541667 | 0.220833 |

이슈 #1에서 묻지 않고 정한 두 정의(관련 문단이 없는 질의는 0, 평균은 판정이 있는 질의 전체에 대해 내고 검색 결과가 없는 질의는 0)는 ir_measures의 값과 일치했다.

이 검사는 도구를 설치하기 전에는 `ModuleNotFoundError: No module named 'ir_measures'`로 실패했고, 설치한 뒤 처음 실행에서 통과했다. 검사가 틀린 코드를 잡는지는 이슈 #1 때와 같은 방법으로 확인했다. `eval/`의 사본에서 `eval/metrics.py`를 한 군데씩 틀리게 바꾸었을 때, 열 가지 모두에서 이 검사가 실패했다.

| 틀리게 바꾼 곳 | 결과 |
|---|---|
| nDCG: 검색 결과를 k위에서 자르지 않는다 | 1 failed |
| nDCG: 이상적인 순위를 k위에서 자르지 않는다 | 1 failed |
| nDCG: 이상적인 순위를 검색된 문단으로만 만든다 | 1 failed |
| Recall: 분모를 판정된 문단의 수로 둔다 | 1 failed |
| Recall: 검색 결과를 k위에서 자르지 않는다 | 1 failed |
| `evaluate`: Recall의 순위 제한을 1000으로 둔다 | 1 failed |
| MRR: 검색 결과를 k위에서 자르지 않는다 | 1 failed |
| MRR: 판정된 문단을 모두 관련 문단으로 본다 | 1 failed |
| 평균: 분모를 검색 결과가 있는 질의의 수로 둔다 | 1 failed |
| `evaluate`: nDCG와 MRR의 순위 제한을 9로 둔다 | 1 failed |

마지막 줄은 코드 검토에서 나온 지적이다. 처음의 예제에는 관련 문단이 10위에 있는 질의가 없어서, 순위 제한을 9로 바꾼 코드가 이 검사와 `eval/test_metrics.py`를 모두 통과했다. 「관련 문단이 10위」 질의를 예제에 넣은 뒤에는 실패한다. 관련도가 2 이상인 판정은 예제에 없으므로, 이득을 관련도 값 그대로 쓰는지는 이 검사로 확인되지 않는다(dev의 관련도는 0과 1뿐이다).

**값이 달랐던 경우와 맞춘 방법**

점수가 모두 다른 질의 8개의 예제에서는 직접 만든 코드와 ir_measures 사이에 허용 오차를 넘는 차이가 없었다. 후보를 살펴보는 동안 값이 달랐던 경우는 세 가지다.

1. **pytrec_eval-terrier의 `recip_rank`에는 순위 제한이 없다.** 관련 문단이 11위에 있는 질의에서 0.0909(1/11)가 나왔다. 직접 만든 MRR@10은 0이다. 순위 제한이 있는 ir_measures의 `RR@10`과 대조하는 것으로 맞추었다.
2. **pytrec_eval-terrier는 검색 결과가 없는 질의를 결과에서 뺀다.** 그대로 평균을 내면 분모가 달라진다. ir_measures는 이런 질의를 0으로 채우고 판정이 있는 질의 전체로 평균을 내므로, 직접 만든 코드의 정의와 같다.
3. **점수가 같은 문단의 순서가 지표에 따라 다르다.** 문단 `b`, `a`, `c`의 점수가 모두 같고 `a`만 관련 문단일 때, ir_measures의 `nDCG@10`은 0.5(`a`가 3위)이고 `RR@10`은 1.0(`a`가 1위)이었다. 입력 순서를 `c`, `b`, `a`로 바꾸어도 같았다. 같은 입력에서 `R@1`과 `R@2`는 0이고 `R@3`은 1이어서, Recall도 nDCG와 같은 순서(`a`가 3위)를 쓴다. `msmarco` 계산기의 소스는 점수가 같으면 문단 ID의 오름차순으로 정렬한다. 대조 검사의 예제에는 같은 점수를 만들지 않는 것으로 맞추었다.
   - 점수가 거의 같은 경우도 확인했다. `a`의 점수만 1e-9만큼 클 때(1.000000001과 1.0) `nDCG@10`은 여전히 0.5였고 `RR@10`은 1.0이었다. 1e-5만큼 클 때와, 12.345679와 12.345678처럼 1e-6만큼 다를 때는 둘 다 1.0이었다.
   - 기준선의 검색 결과 파일(이슈 #5)에 점수가 같거나 거의 같은 문단이 있으면, 파일에 어떤 순서로 적어도 두 지표를 동시에 맞출 수 없는 경우가 생길 수 있다. 이 문제는 이 이슈에서 풀지 않았다.

**실행한 명령과 출력**

```
$ make test
uv run pytest
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0
rootdir: <저장소>
configfile: pyproject.toml
testpaths: eval
collected 10 items

eval/test_metrics.py .........                                           [ 90%]
eval/test_public_tool.py .                                               [100%]

============================== 10 passed in 1.52s ==============================
$ make typecheck
uv run mypy eval
Success: no issues found in 4 source files
```

**기록해 둘 것**

- ir_measures와 함께 패키지 4개를 프로젝트의 가상 환경(`.venv/`, Windows 드라이브)에 설치하는 데 27.71초가 걸렸다. 같은 패키지를 WSL 쪽 파일 시스템의 임시 가상 환경에 설치할 때는 0.4초였다. 가상 환경을 옮기는 결정은 계획 4.1절 18번에 있다.

### 이슈 #3: 데이터 옮기기와 말뭉치 부분집합

**옮긴 파일**

기획 때 받아 둔 MIRACL 한국어 파일 9개를 다시 내려받지 않고 옮겼다. 옮기기 전과 옮긴 뒤에 `sha256sum`으로 잰 해시가 9개 모두 같았다.

```
$ cd ~/.cache/search-ranking-lab/2026-12-03-interview-scratchpad
$ sha256sum miracl-ko/* miracl-ko-corpus/* > <임시 폴더>/before.sha256
$ mv miracl-ko ~/.cache/search-ranking-lab/miracl-ko
$ mv miracl-ko-corpus ~/.cache/search-ranking-lab/miracl-ko-corpus
$ mv ~/.cache/search-ranking-lab/miracl-ko/{topics,qrels}.miracl-v1.0-ko-dev.tsv <저장소>/data/miracl-ko-dev/
$ (옮긴 곳에서 같은 9개 파일에 sha256sum을 실행) > <임시 폴더>/after.sha256
$ diff <(sort before.sha256) <(sort after.sha256)
$ cut -c1-16,65- before.sha256
88827ccc5b64e531  miracl-ko/qrels.miracl-v1.0-ko-dev.tsv
7719e296a61f599a  miracl-ko/qrels.miracl-v1.0-ko-train.tsv
a365552cfc997a89  miracl-ko/topics.miracl-v1.0-ko-dev.tsv
4e7d8544a23aa657  miracl-ko/topics.miracl-v1.0-ko-test-a.tsv
2cc504df1daaebd1  miracl-ko/topics.miracl-v1.0-ko-test-b.tsv
552c5fe3c6d71fa3  miracl-ko/topics.miracl-v1.0-ko-train.tsv
c56a31883a291504  miracl-ko-corpus/docs-0.jsonl.gz
fecd2886124e78c3  miracl-ko-corpus/docs-1.jsonl.gz
93e90d098d78f50a  miracl-ko-corpus/docs-2.jsonl.gz
```

`diff`는 아무것도 내지 않았다.

| 파일 | 옮긴 곳 |
|---|---|
| dev의 질의와 정답 (2개) | 저장소의 `data/miracl-ko-dev/` |
| train의 질의와 정답, test-a · test-b의 질의 (4개) | `~/.cache/search-ranking-lab/miracl-ko/` |
| 말뭉치 `docs-0.jsonl.gz` ~ `docs-2.jsonl.gz` (3개) | `~/.cache/search-ranking-lab/miracl-ko-corpus/` |

받은 파일 9개가 원본과 같은지도 확인했다. Hugging Face의 파일 목록(`https://huggingface.co/api/datasets/<데이터셋>/tree/main/<폴더>`)을 `curl`로 받아, 거기에 있는 객체 ID를 대조했다.

- dev의 질의와 정답: 목록의 git 객체 ID가 `git hash-object`의 값과 같았고, `git add` 뒤에 `git ls-files -s`로 본 값과도 같았다(질의 `b8d7a91d…`, 정답 `a8cb5029…`). git에 저장된 바이트가 원본과 같다는 뜻이다. 줄바꿈이 바뀌지 않도록 `.gitattributes`에 `-text`를 적었다.
- 말뭉치 3개: 목록의 SHA-256이 `sha256sum`의 값과 같았다.
- train의 질의와 정답, test-a · test-b의 질의 4개: 목록의 git 객체 ID가 `git hash-object`의 값과 같았다.

**출처와 라이선스 표기**

`data/miracl-ko-dev/README.md`에 출처, 받은 날, 해시, 라이선스 표기를 적었다. 데이터셋 카드의 메타데이터에 표기된 라이선스는 두 데이터셋(`miracl/miracl`, `miracl/miracl-corpus`) 모두 Apache-2.0이었다(2026-12-04에 Hugging Face의 API로 확인). Apache-2.0의 4절 (a)는 받는 사람에게 라이선스의 사본을 주라고 정하므로, 라이선스 전문을 `data/miracl-ko-dev/LICENSE`로 함께 두었다.

**부분집합을 만드는 방법**

- 판정된 문단(dev와 train의 정답 파일에 나오는 문단) 전부에, 나머지에서 뽑은 N개를 더한다. N과 시드는 `corpus/subset.toml` 한 곳에 있다(N = 100,000은 임시 값, 시드 = 2026).
- 뽑는 방법: 문단 ID를 「시드:문단 ID」로 SHA-256 해시하고, 해시 값이 작은 순서로 N개를 고른다. 결과가 말뭉치 파일 안의 순서와 무관하고, N을 키우면 작은 N으로 뽑은 문단을 그대로 포함한다. 표준 라이브러리의 `random.sample`은 Python 문서가 버전 사이의 같은 결과를 보장하지 않아서 쓰지 않았다. SHA-256만 쓰므로 Python 버전에 기대지 않게 만든 것이고, 두 가지 Python 버전에서 실행해 확인하지는 않았다.
- 부분집합 파일은 말뭉치의 줄을 고치지 않고 말뭉치의 순서대로 쓴 JSONL이다. 압축하지 않았다(gzip은 기본 설정에서 머리말에 압축한 시각을 넣으므로, 같은 내용이라도 해시가 달라질 수 있다).
- 문단 ID가 겹치거나, 판정된 문단이 말뭉치에 없거나, N이 나머지보다 크면 오류로 멈춘다.

**실행한 명령과 출력**

`make subset`은 10.5초가 걸렸다(`time`의 real 값). 출력은 목록 파일(`artifacts/subset.json`)의 내용과 같다.

```
$ make subset
uv run python -m corpus.subset
{
  "output": "subset/passages.jsonl",
  "sha256": "15b511b1efaa531952e64e5468952bb5ea46576ec96cbdf7c36f8dbac3ee3f5e",
  "n": 100000,
  "seed": 2026,
  "inputs": {
    "docs-0.jsonl.gz": "c56a31883a291504aa9c97968fb7a5fbcc9ea1099ee1810200249e1afb7fc55d",
    "docs-1.jsonl.gz": "fecd2886124e78c3aa87c59604ac9909c23165415c70a96f4edb95677b5ed0cd",
    "docs-2.jsonl.gz": "93e90d098d78f50a9e76dd2e64608d65e0563787954f848da9b04286f81b75d9",
    "qrels.miracl-v1.0-ko-dev.tsv": "88827ccc5b64e531b25f70eef30202d33daa9bfa3ac8cceadf5cdbd5ca5034df",
    "qrels.miracl-v1.0-ko-train.tsv": "7719e296a61f599a64fd102f62a1ce0d257199c8da2aca90e1c66ddcb9644a93"
  },
  "passages": {
    "corpus": 1486752,
    "judged": 12601,
    "subset": 112601
  },
  "qrels": {
    "qrels.miracl-v1.0-ko-dev.tsv": {
      "queries": 213,
      "judgments": 3057,
      "relevant": 547
    },
    "qrels.miracl-v1.0-ko-train.tsv": {
      "queries": 868,
      "judgments": 12767,
      "relevant": 1973
    }
  }
}
```

수는 계획 4.2절의 값과 모두 같다: 말뭉치 1,486,752문단, 판정된 문단 12,601개, dev 질의 213개와 판정 3,057건(관련 547건), train 질의 868개와 판정 12,767건(관련 1,973건). 부분집합은 112,601문단(12,601 + 100,000)이고 파일 크기는 54,427,907바이트다.

`make subset`을 한 번 더 실행했을 때(별도의 프로세스) 목록 파일이 첫 실행과 같았고, `sha256sum`으로 잰 부분집합 파일의 해시도 목록 파일의 값과 같았다.

```
$ cp artifacts/subset.json <임시 폴더>/subset.run1.json
$ make subset > /dev/null
$ diff <임시 폴더>/subset.run1.json artifacts/subset.json
$ sha256sum ~/.cache/search-ranking-lab/subset/passages.jsonl
15b511b1efaa531952e64e5468952bb5ea46576ec96cbdf7c36f8dbac3ee3f5e  ~/.cache/search-ranking-lab/subset/passages.jsonl
```

`diff`는 아무것도 내지 않았다. 코드 검토에서도 `build_subset`을 `PYTHONHASHSEED`가 다른 두 프로세스에서 실행했고, 두 해시가 같았다.

```
$ make test
uv run pytest
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0
rootdir: <저장소>
configfile: pyproject.toml
testpaths: eval, corpus
collected 22 items

eval/test_metrics.py .........                                           [ 40%]
eval/test_public_tool.py .                                               [ 45%]
corpus/test_data_counts.py ...                                           [ 59%]
corpus/test_subset.py .........                                          [100%]

============================== 22 passed in 1.64s ==============================
$ make typecheck
uv run mypy eval corpus
Success: no issues found in 8 source files
```

**검사가 보는 것**

- `corpus/test_subset.py`의 뽑는 규칙 검사 7개: 첫 검사의 기대값은 `sha256sum` 명령으로 따로 구한 순서다. 나머지는 입력 순서와 무관한지, N을 키우면 앞서 뽑은 문단이 남는지, 시드가 다르면 결과가 다른지, 잘못된 입력 세 가지에서 멈추는지를 본다. 이 가운데 입력 순서, N, 시드의 검사 3개는 처음 실행에서 바로 통과했다.
- 같은 파일의 만들기 검사 2개: 임시 폴더의 작은 말뭉치 파일 2개와 정답 파일 2개로 부분집합과 목록 파일의 내용을 본다. 두 번 만들어 해시를 비교하는 검사는 한 프로세스 안에서 문단 10개로 하는 것이어서, 프로세스마다 달라지는 순서에 기대는 오류는 잡지 못한다. 그 확인은 위의 두 번째 `make subset`이 맡는다.
- `corpus/test_data_counts.py`의 3개: dev의 수는 저장소 안의 파일을 직접 읽어 대조한다. 말뭉치와 train의 수는 저장소 밖에 있으므로, `make subset`이 세어 목록 파일에 적은 수를 대조한다. 그래서 이 검사는 말뭉치가 없는 곳에서도 통과하며, 그때 확인하는 것은 목록 파일에 기록된 수다. 말뭉치나 train의 정답 파일이 바뀌어도 이 검사는 알아차리지 못하고, `make subset`을 다시 실행해 목록 파일의 해시와 비교해야 드러난다. 목록 파일이 지금의 설정(N, 시드)과 dev 정답 파일로 만들어졌는지도 본다. `corpus/subset.toml`의 N을 99,999로 바꾸면 이 검사가 실패하는 것을 확인했다.

**말뭉치 파일이 커밋되지 않게 막은 것**

`.gitignore`에 `*.jsonl`과 `*.jsonl.gz`를 넣었다. 프로젝트 폴더에는 이런 파일이 없고(`find`로 0개), 추적되는 파일에도 없다.

```
$ git check-ignore -v docs-0.jsonl.gz subset/passages.jsonl
.gitignore:7:*.jsonl.gz	docs-0.jsonl.gz
.gitignore:6:*.jsonl	subset/passages.jsonl
```

dev의 TSV 파일, 목록 파일, 설정 파일은 이 규칙에 걸리지 않는다(`git check-ignore`가 아무것도 내지 않았다). 이 규칙은 저장소 전체에 적용되므로, 저장소 안에 두는 검색 결과 파일(이슈 #5)의 형식을 JSONL로 정하면 그 파일도 무시된다. 그때는 예외를 추가해야 한다.
