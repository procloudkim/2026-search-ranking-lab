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

### 이슈 #4: OpenSearch 기동과 기준선 색인 (검사 6)

**옮긴 것과 새 데이터 폴더**

- 기획 때 받아 nori 플러그인을 설치해 둔 OpenSearch 3.10.1 배포본을 다시 내려받지 않고 옮겼다: `mv ~/.cache/search-ranking-lab/2026-12-03-interview-scratchpad/opensearch ~/.cache/search-ranking-lab/opensearch`. 함께 있는 `os.tar.gz`의 SHA-256이 옮기기 전과 뒤에 같았다(`21fea77a2802be9b…`).
- 색인 데이터와 로그는 새 폴더 `~/.cache/search-ranking-lab/opensearch-run/`에 둔다. 배포본 안의 `data/`에는 기동을 확인할 때 만든 시험용 색인이 남아 있지만, 새 폴더로 처음 띄웠을 때 색인 목록이 비어 있었다(`_cat/indices`에 머리말 줄만 나왔다).
- 서버가 답한 버전은 OpenSearch 3.10.1, Lucene 10.6.0이고, 플러그인 목록에는 `analysis-nori 3.10.1`이 있다.

**띄우고, 상태를 보고, 내리는 명령**

`Makefile`에 세 명령을 두었다. 접속 주소는 `http://127.0.0.1:9200`이고 이 PC 안에서만 열린다.

```
$ make opensearch-start
떴다: http://127.0.0.1:9200
$ make opensearch-status
{
  "status" : "green",
  "number_of_nodes" : 1,
  "unassigned_shards" : 0
}
health status index    pri rep docs.count store.size
green  open   baseline   1   0     112601     63.5mb
$ make opensearch-start
이미 떠 있다: http://127.0.0.1:9200
$ make opensearch-stop
내렸다
$ make opensearch-status
응답하지 않는다: http://127.0.0.1:9200
make: *** [Makefile:33: opensearch-status] Error 1
$ make opensearch-stop
떠 있지 않다
```

띄우는 데 10.1초, 내리는 데 1.0초가 걸렸다(`time`의 real 값, 각각 한 번 잰 값). 띄우는 명령은 서버가 응답할 때까지 최대 60초를 기다리고, 그 안에 응답하지 않으면 띄울 때의 출력과 로그의 끝을 보여 주고 실패한다. 배포본의 경로를 없는 폴더로 바꾸어 실행했을 때(`make opensearch-start OPENSEARCH_HOME=/nonexistent`) 60.1초 뒤에 그렇게 끝났다. 서버가 뜨다가 실패하는 경우는 겪지 못해서 확인하지 못했다.

내리는 명령은 코드 검토의 지적을 받아 고쳤다. 처음에는 pid 파일에 적힌 번호를 그대로 끝냈는데, 서버가 비정상으로 끝나 pid 파일이 남고 그 번호를 다른 프로세스가 쓰게 되면 무관한 프로세스를 끝낼 수 있었다. 지금은 그 번호의 프로세스가 OpenSearch인지 확인한 뒤에만 끝낸다. 세 경우를 실제로 만들어 확인했다.

| 경우 | 결과 |
|---|---|
| 서버를 내린 뒤, pid 파일에 무관한 프로세스(`tail -f /dev/null`)의 번호를 적었다 | 「떠 있지 않다」로 끝났고 그 프로세스는 살아 있었다 |
| 서버가 떠 있는데 pid 파일을 잠시 치웠다 | 「pid 파일로 OpenSearch를 찾지 못했는데 … 응답한다. 직접 확인한다.」로 실패했다 |
| 정상적으로 내렸다 | 「내렸다」로 끝났고 pid 파일이 지워져 있었다 |

**막힌 곳: 띄우는 명령이 끝나지 않았다**

처음에 `bin/opensearch -d`의 출력을 파이프로 받았더니, 서버는 떴는데 명령이 180초가 지나도 끝나지 않았다. 데몬으로 떠 있는 프로세스가 파이프를 붙잡고 있어서 받는 쪽이 끝을 보지 못한 것으로 보인다. `Makefile`에서는 데몬의 출력을 파일(`opensearch-run/start.out`)로 보내게 했고, 그 뒤로는 `make opensearch-start`가 서버가 응답하는 대로 끝난다. 명령을 멈춘 뒤에도 서버는 계속 떠 있었다.

**기준선 색인**

색인 설정과 매핑은 `queries/opensearch/index/baseline.json`에 있고, 코드는 이 파일을 읽어 그대로 보낸다. `make index`는 색인을 지우고 새로 만든 뒤 부분집합을 5,000문단씩 넣는다.

```
$ make index
uv run python -m search.index queries/opensearch/index/baseline.json
색인 baseline: 문서 112,601개, 샤드 1개, 복제본 0개, 색인을 만들고 넣고 새로 고치는 데 6.7초
```

- **색인에 걸린 시간**: 처음 실행에서 6.7초, 바로 다시 실행했을 때 4.7초였다. 색인을 지우고 만드는 것부터 문단을 모두 넣고 새로 고치는 것까지의 시간이고, 부분집합 파일의 해시를 재는 시간은 들어 있지 않다. 명령 전체는 7.3초가 걸렸다(`time`의 real 값).
- **문서 수**: 112,601개로 목록 파일(`artifacts/subset.json`)의 부분집합 문단 수와 같다.
- **다시 색인할 때 새로 만드는지**: 다시 실행하기 전과 뒤에 색인의 uuid가 달랐고(`n__5dIr1…`에서 `YAhs7Nvy…`로), 문서 수는 112,601개 그대로였으며 지워진 문서 수는 0이었다.
- **서버에서 다시 읽은 설정과 매핑**:

```
$ curl -s http://127.0.0.1:9200/baseline/_settings | jq -c '.baseline.settings.index | {number_of_shards, number_of_replicas}'
{"number_of_shards":"1","number_of_replicas":"0"}
$ curl -s http://127.0.0.1:9200/baseline/_mapping | jq -c '.baseline.mappings'
{"dynamic":"strict","properties":{"docid":{"type":"keyword"},"text":{"type":"text","analyzer":"standard"},"title":{"type":"text","analyzer":"standard"}}}
```

`make index`는 실행할 때마다 다음을 확인하고, 틀리면 오류로 멈춘다. 서버가 필요한 확인이어서 `make test`에는 넣지 않았다. 다섯 가지 가운데 앞의 두 가지는 `make index`가 멈추는 것을 실제로 보았다. 나머지 세 가지는 이 세션에서 `make index`가 멈추는 것까지 보지 못했다.

| 확인하는 것 | 실제로 만들어 본 경우 | 결과 |
|---|---|---|
| 부분집합 파일의 해시가 목록 파일과 같다 | 목록 파일의 해시를 잠시 다른 값으로 바꾸었다 | 「부분집합 파일의 해시가 artifacts/subset.json과 다르다」로 멈추었다 |
| 서버가 응답한다 | 서버를 내린 채 실행했다 | 「OpenSearch가 응답하지 않는다」로 멈추었다 |
| 넣지 못한 문서가 없다 | 임시 색인에 매핑에 없는 필드가 있는 문서를 넣었다 | 서버의 응답에서 `errors`가 `true`였고 실패한 문서의 오류는 `strict_dynamic_mapping_exception`이었다. 응답까지만 보았다 |
| 색인의 문서 수가 목록 파일과 같다 | 만들어 보지 않았다 | 확인하지 못했다 |
| 샤드와 복제본의 수가 설정 파일과 같다 | 만들어 보지 않았다 | 확인하지 못했다 |

코드 검토에서는 서버에 보내는 요청을 가짜 응답으로 바꾸어, 뒤의 세 가지(넣지 못한 문서, 문서 수, 샤드와 복제본)에서도 멈추는 것을 확인했다. 이 확인은 저장소의 검사로 남아 있지 않다.

**분석기: `standard`**

형태소 분석을 쓰지 않는 기준선이므로 언어별 처리가 없는 분석기 가운데에서 골랐다. 사용자가 `standard`로 정했다(계획 4.1절 20번). 세 분석기가 dev 질의 하나를 나눈 결과는 다음과 같다.

```
$ curl -s -H 'Content-Type: application/json' http://127.0.0.1:9200/_analyze -d '{"analyzer":"<분석기>","text":"룩셈부르크의 수도는 어디인가?"}' | jq -c '[.tokens[].token]'
standard:   ["룩셈부르크의","수도는","어디인가"]
whitespace: ["룩셈부르크의","수도는","어디인가?"]
nori:       ["룩셈부르크","수도","어디","이"]
```

- `standard`는 이 질의를 띄어쓰기에서 나누고 물음표를 버렸다. 조사가 붙은 어절이 그대로 토큰 하나가 되었다. 모든 문장 부호에서 나누는 것은 아니다. `3.14 1,000 example.com 大韓民國 OpenSearch`는 `["3.14","1,000","example.com","大","韓","民","國","opensearch"]`가 되어, 숫자와 주소 안의 문장 부호는 남고 한자는 글자마다 나뉘며 영문은 소문자가 되었다.
- `whitespace`는 이 질의의 물음표를 토큰에 남겼다. 전체 말뭉치의 첫 문단(부분집합에는 들어 있지 않다)에서는 `"지미"`, `주니어(,`, `1981년)이다.`처럼 따옴표와 괄호, 마침표가 붙은 토큰이 나왔다.
- `nori`는 형태소 분석기이고 1단계에서 쓴다. 위의 토큰 4개는 `nori` 분석기의 결과다. 계획 5절에 적힌 토큰 7개(룩셈부르크 / 의 / 수도 / 는 / 어디 / 이 / ㄴ가)는 `nori_tokenizer`만 썼을 때 같은 문장에서 다시 나왔다.
- OpenSearch의 문서는 `standard`를 기본 분석기라고 적는다: "The `standard` analyzer is the built-in default analyzer used for general-purpose full-text search in OpenSearch." (문서 저장소의 `_analyzers/supported-analyzers/standard.md`)

**BM25 매개변수는 기본값이다**

설정 파일에 similarity를 적지 않았다. OpenSearch의 문서는 "OpenSearch uses BM25 as the default similarity for all fields."라고 적는다(`_im-plugin/similarity.md`). 매개변수의 값은 서버에서 확인했다. 「대통령」을 본문에서 찾는 질의의 1위 문단에 `_explain`을 실행한 결과다.

```
4.1709847 | score(freq=5.0), computed as boost * idf * tf from:
4.942522 | idf, computed as log(1 + (N - n + 0.5) / (n + 0.5)) from:
803 | n, number of documents containing term
112588 | N, total number of documents with field
0.84389806 | tf, computed as freq / (freq + k1 * (1 - b + b * dl / avgdl)) from:
5.0 | freq, occurrences of term within document
1.2 | k1, term saturation parameter
0.75 | b, length normalization parameter
29.0 | dl, length of field
41.767612 | avgdl, average length of field
```

k1은 1.2, b는 0.75다. N은 112,588로 색인의 문서 수 112,601보다 13 작다. 부분집합 파일에서 본문에 글자나 숫자가 하나도 없는 문단을 세면 13개다(`----`, `]`, `}}`, 폭이 없는 공백 문자 등). 이 문단들에서는 토큰이 나오지 않는다.

**샤드 수와 점수의 관계 (계획 4.1절 16번)**

OpenSearch 문서 저장소(`opensearch-project/documentation-website`)의 원문 파일을 받아 확인했다. 확인한 시점의 `main` 커밋은 `ce66698d6ca4`(2026-12-03)이다.

- 검색 API의 `search_type` 매개변수(`_api-reference/search-apis/search.md`): "Whether OpenSearch should use global term and document frequencies when calculating relevance scores. Valid values are `query_then_fetch` and `dfs_query_then_fetch`. `query_then_fetch` scores documents using local term and document frequencies for the shard. It's usually faster but less accurate. `dfs_query_then_fetch` scores documents using global term and document frequencies across all shards. It's usually slower but more accurate. Default is `query_then_fetch`."
- 색인 설정(`_install-and-configure/configuring-opensearch/index-settings.md`): "`index.number_of_shards` (Final, integer): The number of primary shards in the index. Default is 1." 그리고 "`index.number_of_replicas` (Dynamic, integer): ... If not set, defaults to `cluster.default_number_of_replicas` (which is `1` by default)."

문서가 말하는 것은 기본 검색 방식이 점수를 샤드 안의 단어 빈도와 문서 빈도로 계산한다는 것이다. 여기서부터는 추론이다. 샤드가 여러 개이면 같은 문단이라도 어느 샤드에 들어갔는지에 따라 빈도가 달라지고, 샤드가 1개이면 샤드 안의 빈도가 곧 색인 전체의 빈도다. 위 `_explain`의 N(112,588)이 색인 전체의 문서 수에 가까운 것은 이 추론과 맞는다. 샤드를 2개로 만들어 점수가 달라지는지 직접 비교하지는 않았다. 복제본의 기본값이 1이므로, 노드 하나에서 색인의 상태가 green이 되도록 설정 파일에 0을 명시했다.

**검사 6: 색인 문서와 실제 파일의 대조**

`search/test_queries_readme.py`가 `queries/README.md`의 표에 적힌 경로와 `queries/` 아래의 실제 파일을 양쪽 방향으로 대조한다. 임시 폴더로 두 방향(적지 않은 파일, 적혀 있지만 없는 파일)을 검사하고, 실제 폴더가 일치하는지도 검사한다. 실제 폴더에 적지 않은 파일을 하나 넣으면 실패하는 것도 확인했다. 대조에서 빼는 것은 맨 위의 `queries/README.md` 하나뿐이다(처음에는 하위 폴더의 `README.md`도 빠졌고, 코드 검토의 지적으로 고쳤다). 이 검사가 읽는 것은 표의 첫 칸에 백틱으로 적은 경로뿐이어서, 같은 파일을 두 번 적거나 표 밖에 적은 경로는 잡지 못한다.

```
$ echo '{}' > queries/opensearch/index/unlisted.json
$ uv run pytest search/test_queries_readme.py -q
E       AssertionError: assert ({'opensearch...json'}, set()) == (set(), set())
E         At index 0 diff: {'opensearch/index/unlisted.json'} != set()
1 failed, 2 passed in 1.84s
$ rm queries/opensearch/index/unlisted.json
$ uv run pytest search/test_queries_readme.py -q
3 passed in 0.13s
```

검사는 실패를 먼저 보고 구현했다. 대조 검사 3개와 bulk 요청 본문 검사 1개는 모두 구현하기 전에 실패했다. 하위 폴더의 `README.md`를 보는 단언은 코드 검토 뒤에 고치면서 함께 넣었다.

**실행한 명령과 출력**

```
$ make test
uv run pytest
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0
rootdir: <저장소>
configfile: pyproject.toml
testpaths: eval, corpus, search
collected 26 items

eval/test_metrics.py .........                                           [ 34%]
eval/test_public_tool.py .                                               [ 38%]
corpus/test_data_counts.py ...                                           [ 50%]
corpus/test_subset.py .........                                          [ 84%]
search/test_index.py .                                                   [ 88%]
search/test_queries_readme.py ...                                        [100%]

============================== 26 passed in 1.86s ==============================
$ make typecheck
uv run mypy eval corpus search
Success: no issues found in 12 source files
```

## 2026-12-05

### 이슈 #5: BM25 기준선 검색과 검색 결과 파일

**정한 것 (사용자, 2026-12-05)**

| 정할 것 | 고른 것 |
|---|---|
| 검색할 필드 | 제목과 본문을 합친 한 필드. 필드 가중치나 필드의 결합 방식처럼 새 조정값이 생기는 방법은 쓰지 않는다 |
| 합친 필드를 만드는 방법 | 색인 설정 파일의 `copy_to` |
| 점수가 같은 문단과 점수 칸 | 순서는 BM25 점수의 내림차순, 점수가 같으면 문단 ID의 오름차순이다. 점수 칸에는 순위로 만든 값을 적는다 |
| 결과가 없는 질의 | 완료 조건 1번의 상자를 비우고 이유를 적는다(아래 「결과가 100건보다 적은 질의」) |
| 검사를 둘 곳과 새 이름 | 아래 「만든 것」과 「검사가 보는 것」 |

앞의 세 가지는 계획 4.1절 21 · 22번에 옮겨 적었다.

**만든 것**

- `queries/opensearch/index/baseline.json`: `title`과 `text`를 `copy_to`로 새 필드 `contents`(`standard` 분석기)에도 넣는다. 고친 뒤 `make index`로 색인을 다시 만들었다.
- `queries/opensearch/search/baseline.json`: 기준선 검색 질의. `contents`를 `match`로 검색해 질의마다 100건을 받고, `sort`로 순서를 BM25 점수의 내림차순, 문단 ID의 오름차순으로 정한다.
- `search/run.py`와 `make search`: dev 질의 213개를 `_msearch` 요청 하나로 검색해 검색 결과 파일 `artifacts/runs/baseline.trec`과 목록 파일 `artifacts/runs/baseline.json`을 쓴다.
- `eval/run_file.py`: 검색 결과 파일을 쓰는 `format_run`과 읽는 `read_run`. 이슈 #1에서 미룬 검증(한 질의 안의 중복 문단, 판정에 없는 질의 ID)은 `read_run`이 한다.
- 검사 세 파일(아래 「검사가 보는 것」), `queries/README.md`의 두 줄, `.gitattributes`의 규칙(결과 파일과 그 입력 파일 가운데 저장소 안의 파일은 해시를 목록 파일과 대조하므로 줄바꿈을 바꾸지 않는다. dev 질의 파일에는 이미 같은 규칙이 있다).

**검색할 필드: 공개 기준선의 정의**

Anserini 저장소(`castorini/anserini`)의 원문 파일을 받아 확인했다. 확인한 시점의 `master` 커밋은 `60fd9a071d22`(2026-12-05)이다.

- MIRACL 한국어의 재현 문서는 `docs/reproduce/from-document-collection/miracl-v1.0-ko.md`이고, 그 문서가 가리키는 재현 설정(`src/main/resources/reproduce/from-document-collection/configs/miracl-v1.0-ko.yaml`)은 `collection_class: MrTyDiCollection`으로 말뭉치를 읽는다. 색인 옵션은 `-storePositions -storeDocvectors -storeRaw -language ko`이고, 검색 옵션은 `-bm25 -hits 100 -language ko`다.
- `MrTyDiCollection`(`src/main/java/io/anserini/collection/MrTyDiCollection.java`)의 `contents()`는 제목과 본문을 한 문자열로 합친다: `return fields.get("title") + "\n" + fields.get("text");`
- 그 문자열을 색인에 넣는 곳은 `DefaultLuceneDocumentGenerator`(`src/main/java/io/anserini/index/generator/DefaultLuceneDocumentGenerator.java`)다: `document.add(new Field(Constants.CONTENTS, contents, fieldType));`. `Constants.CONTENTS`의 값은 `"contents"`다.
- 같은 설정 파일에 적힌 수치(nDCG@10 0.4533, R@100 0.8579)는 전체 말뭉치(설정 파일의 문서 수 1,486,752)에서 `-language ko`가 정하는 분석기로 잰 값이다. 그 분석기가 무엇인지는 확인하지 않았다. 이 프로젝트의 수치와 비교할 수 없고, 겹치는 것은 필드를 만드는 방법과 질의당 100건이다.

이 서버에서 합친 필드를 만드는 방법 두 가지를 비교했다. `copy_to`로 만든 필드와, 코드에서 Anserini와 같은 문자열(`title + "\n" + text`)을 만들어 넣은 필드를 각각 임시 색인에 만들었다. 두 색인 모두 부분집합 112,601문단을 넣었고, 매핑은 기준선 색인의 설정에 `contents` 필드(`standard` 분석기)를 더한 것이다. dev 질의 213개를 `contents`에서 검색해 질의마다 1,000건을 받았을 때, 213개 질의 모두에서 문단의 순서와 점수 문자열이 같았다. 이 부분집합과 이 서버(3.10.1)에서 본 결과이고, 비교한 뒤 임시 색인은 지웠다.

**매핑에 없는 필드를 `match`로 검색했을 때 오류가 나지 않았다**

매핑을 고치기 전의 `baseline` 색인에서 `contents`를 `match`로 검색했더니 오류 없이 0건이 나왔다. 없는 필드로 정렬했을 때는 오류가 났다(아래 「`make search`가 멈추는 경우」).

```
$ curl -s -H 'Content-Type: application/json' 'http://127.0.0.1:9200/baseline/_search?filter_path=hits.total,_shards,error' -d '{"query":{"match":{"contents":"대통령"}}}'
{"_shards":{"total":1,"successful":1,"skipped":0,"failed":0},"hits":{"total":{"value":0,"relation":"eq"}}}
```

`make index`를 하지 않고 `make search`를 실행하면 빈 검색 결과 파일이 만들어질 수 있다. 그래서 `make search`는 검색하기 전에 서버의 매핑이 색인 설정 파일과 같은지 확인한다.

**합친 필드에는 토큰이 없는 문단이 없다**

이슈 #4의 기록에서 `_explain`의 N이 112,588이었던 것은 `text` 필드의 값이다. 다시 만든 색인의 `contents` 필드에서 같은 질의(「대통령」)의 1위 문단에 `_explain`을 실행하면 N이 112,601로 색인의 문서 수와 같다. 그러므로 본문에서 토큰이 나오지 않던 문단 13개도 이 필드에서는 토큰을 가진다. k1은 1.2, b는 0.75 그대로이고 avgdl은 43.697044다.

**점수가 같은 문단**

OpenSearch가 돌려주는 점수는 32비트 실수다. OpenSearch 3.10.1 태그(커밋 `8f41a7a09efd`)의 `server/src/main/java/org/opensearch/search/SearchHit.java`에 `private float score = DEFAULT_SCORE;`가 있다. 동점은 이 점수가 32비트 실수로 같은 것으로 셌다. 응답의 점수 문자열 가운데, 서로 다른 문자열이 32비트 실수로 바꾸었을 때 같아지는 경우는 없었다.

다시 만든 `baseline` 색인에서 dev 질의 213개를 질의마다 1,000건씩 받아 셌다. 정렬은 검색 질의 파일과 같다. 지표를 바꾸는 동점은 두 가지로 나누어 셌다. 아래 수는 이 부분집합과 이 색인, dev 질의에서 잰 것이다.

| 센 것 | 질의 수 |
|---|---|
| 상위 100건 안에 동점 묶음이 있는 질의 | 206 (묶음 3,514개) |
| ① 10위 안에 걸친 묶음에 관련 문단과 그 밖의 문단(비관련 판정, 판정 없음)이 섞인 질의 | 3 (573, 1010, 1491. 묶음 3개) |
| 100위와 101위가 같은 묶음에 있는 질의 | 98 |
| ② 그 묶음에 관련 문단이 있는 질의 | 0 |

100위와 101위에 걸친 묶음 가운데, 받은 1,000건의 끝까지 이어진 것은 없었다.

점수 칸을 적는 방법마다 검사 5의 결과를 재었다. 임시 색인(`copy_to`, 지금의 매핑과 같다)에서 질의마다 100건을 받아, 파일을 거치지 않고 두 지표 코드에 넣었다. 표의 값은 차이가 1e-12를 넘는 질의의 수다.

| 점수 칸 | nDCG@10 | Recall@100 | MRR@10 |
|---|---|---|---|
| 순위로 만든 값 (고른 것) | 0 | 0 | 0 |
| Anserini 방식: BM25 점수를 1e-4로 반올림하고 동점마다 1e-6씩 뺀다 | 0 | 0 | 0 |
| BM25 점수 그대로, 동점은 문단 ID의 오름차순 | 3 | 0 | 0 |
| BM25 점수 그대로, 동점은 문단 ID의 내림차순 | 0 | 0 | 1 |

- 오름차순에서 nDCG@10이 다른 질의 세 개는 위 ①의 질의와 같고, 내림차순에서 MRR@10이 다른 질의는 573이다. BM25 점수를 그대로 적으면 두 순서 모두에서 검사 5가 맞지 않았다.
- 두 번째 줄은 Anserini의 `ScoreTiesAdjusterReranker`(`src/main/java/io/anserini/rerank/lib/ScoreTiesAdjusterReranker.java`, 위와 같은 커밋)를 옮긴 것이다. 원문의 주석은 목적을 "we want to perturb the scores in a small way such that the scores give us the exact sort order we want, independent of how any external evaluation tool (e.g., trec_eval) breaks ties."라고 적는다. 이 방식은 점수를 반올림하므로, 사용자는 첫 줄을 골랐다.

**결과가 100건보다 적은 질의**

검색 결과 파일에는 질의 212개, 19,874줄이 있다. 190개 질의가 100건이고, 22개 질의가 1 ~ 99건(합계 874줄)이며, 질의 1202 「ATP란?」은 결과가 없다. 100건보다 적은 질의는 모두 23개다.

- 결과가 잘린 것이 아니다. 23개 질의 모두에서 일치하는 문단의 수(응답의 `hits.total`, 관계 `eq`)가 받은 건수와 같았다. 질의의 토큰과 일치하는 문단이 100개보다 적은 것이다.
- 예: 질의 「마리화나는 식물인가?」는 `standard` 분석기로 「마리화나는」「식물인가」가 되었고, 이 두 토큰을 가진 문단은 `contents`에서 각각 2개와 0개였다. 이 질의의 결과는 2건이다. 기준선의 분석기는 조사를 떼지 않으므로(이슈 #4의 기록) 어절이 글자까지 같아야 맞는다. 조사가 없는 「마리화나」는 7개, 「식물」은 116개 문단에 있다. 나머지 질의에서 일치하는 문단이 적은 이유를 하나하나 확인하지는 않았다.
- 질의 1202: `standard` 분석기가 「ATP란?」을 「atp란」 한 토큰으로 남겼고, 이 토큰을 가진 문단은 0개다(「atp」는 36개 문단에 있다). TREC 형식에는 결과가 없는 질의를 적을 줄이 없으므로 이 질의는 결과 파일에 없고, 목록 파일의 `no_results`에 적었다. 직접 만든 지표 코드와 ir_measures는 모두 이 질의를 0으로 센다(이슈 #2의 기록). 그래서 완료 조건 1번의 「dev 질의 213개가 모두 있고」는 충족하지 못했고, 사용자가 정한 대로 상자를 비워 둔다.

**실행한 명령과 출력**

```
$ make index
uv run python -m search.index queries/opensearch/index/baseline.json
색인 baseline: 문서 112,601개, 샤드 1개, 복제본 0개, 색인을 만들고 넣고 새로 고치는 데 5.9초
$ curl -s http://127.0.0.1:9200/baseline/_mapping | jq -c '.baseline.mappings'
{"dynamic":"strict","properties":{"contents":{"type":"text","analyzer":"standard"},"docid":{"type":"keyword"},"text":{"type":"text","copy_to":["contents"],"analyzer":"standard"},"title":{"type":"text","copy_to":["contents"],"analyzer":"standard"}}}
$ time make search
uv run python -m search.run queries/opensearch/search/baseline.json
검색 결과 baseline: 질의 213개, 결과가 100건보다 적은 질의 23개 (결과가 없는 질의 ['1202']), 검색 0.2초

real	0m1.067s
```

목록 파일의 내용은 다음과 같다.

```
{
  "output": "artifacts/runs/baseline.trec",
  "sha256": "de30cdd5252f9e2770a3d1defe0703b8a65e6b423fa2e6aa5eb5640fe368d4a5",
  "opensearch": {
    "version": "3.10.1",
    "lucene": "10.6.0"
  },
  "inputs": {
    "data/miracl-ko-dev/topics.miracl-v1.0-ko-dev.tsv": "a365552cfc997a8915e948a3b5994883f641e7c3f12b6af87bbfaf89729e32a8",
    "queries/opensearch/index/baseline.json": "c236d19c84d34a8fe55a35a205650a4f8062a447745e03cabbe8c2671f569661",
    "queries/opensearch/search/baseline.json": "b3928abb5b5b7b4bc3d848d251b2775872cd73a069ce78e35d1ab4039f38d6db",
    "artifacts/subset.json": "e849a3646c1bce46432f2318549a9169316dbb6b3583f1140598642c83c527f7"
  },
  "queries": {
    "searched": 213,
    "no_results": [
      "1202"
    ]
  }
}
```

색인 자체의 해시는 적을 수 없어서, 색인을 만든 부분집합은 부분집합의 목록 파일(`artifacts/subset.json`)의 해시로 가리킨다.

같은 색인에서 한 번 더 검색했을 때, 그리고 `make index`로 색인을 새로 만든 뒤에 검색했을 때 모두 결과 파일의 해시와 목록 파일이 첫 실행과 같았다. 색인을 새로 만들자 색인의 uuid가 바뀌었다.

```
$ cp artifacts/runs/baseline.trec <임시 폴더>/run1.trec
$ cp artifacts/runs/baseline.json <임시 폴더>/run1.json
$ make search > /dev/null
$ sha256sum <임시 폴더>/run1.trec artifacts/runs/baseline.trec
de30cdd5252f9e2770a3d1defe0703b8a65e6b423fa2e6aa5eb5640fe368d4a5  <임시 폴더>/run1.trec
de30cdd5252f9e2770a3d1defe0703b8a65e6b423fa2e6aa5eb5640fe368d4a5  artifacts/runs/baseline.trec
$ diff <임시 폴더>/run1.json artifacts/runs/baseline.json
$ curl -s http://127.0.0.1:9200/baseline/_settings | jq -r '.baseline.settings.index.uuid'
2NQXnjOhQQq7q2IC3l8QVw
$ make index
uv run python -m search.index queries/opensearch/index/baseline.json
색인 baseline: 문서 112,601개, 샤드 1개, 복제본 0개, 색인을 만들고 넣고 새로 고치는 데 8.7초
$ curl -s http://127.0.0.1:9200/baseline/_settings | jq -r '.baseline.settings.index.uuid'
o7mQ-CrVRLex1k06rTZ4wQ
$ make search
uv run python -m search.run queries/opensearch/search/baseline.json
검색 결과 baseline: 질의 213개, 결과가 100건보다 적은 질의 23개 (결과가 없는 질의 ['1202']), 검색 0.1초
$ diff <임시 폴더>/run1.json artifacts/runs/baseline.json
```

두 `diff`는 아무것도 내지 않았다. 코드 검토를 반영한 뒤에도 `make index`와 `make search`를 다시 실행했고, 목록 파일이 첫 실행과 같았다. ir_measures의 명령줄도 이 파일을 그대로 읽었다. 아래 값은 임시 N(100,000)의 부분집합에서 잰 것이고, 결과 표의 줄은 이슈 #6에서 만든다.

```
$ uv run ir_measures data/miracl-ko-dev/qrels.miracl-v1.0-ko-dev.tsv artifacts/runs/baseline.trec nDCG@10 R@100 RR@10
nDCG@10	0.3401
R@100	0.6099
RR@10	0.3871
```

**`make search`가 멈추는 경우**

서버가 필요한 확인이어서 `make test`에는 넣지 않았다. 실제로 만들어 본 경우는 다음과 같다. 모두 결과 파일을 쓰기 전에 멈추었고, 뒤에 잰 결과 파일의 해시는 그대로였다.

| 경우 | 만든 방법 | 결과 |
|---|---|---|
| 매핑이 설정 파일과 다르다 | 색인 설정 파일에서 `contents`의 분석기를 잠시 `whitespace`로 바꾸었다 | 「색인 baseline의 매핑이 baseline.json과 다르다. make index로 다시 만든다.」로 멈추었다(종료 코드 1). 설정 파일은 되돌렸다 |
| 색인이 없다 | 이름이 `nope.json`인 검색 질의 파일로 실행했다 | `GET /nope/_mapping: HTTP 404`와 `index_not_found_exception`으로 멈추었다(종료 코드 1) |
| 질의 하나의 검색이 실패한다 | 없는 필드로 정렬하는 검색 질의 파일로 실행했다 | 「질의 2의 검색이 실패했다」와 `No mapping found for [nope] in order to sort on`으로 멈추었다(종료 코드 1) |
| 검색 질의 파일에 `{{query}}`가 없다 | `{{query}}`가 없는 검색 질의 파일로 실행했다 | 「baseline.json에 "{{query}}"가 한 번 있어야 한다.」로 멈추었다(종료 코드 1) |
| 서버가 응답하지 않는다 | 서버를 내린 채 실행했다 | 「OpenSearch가 응답하지 않는다(http://127.0.0.1:9200). make opensearch-start로 띄운다.」로 멈추었다(`make`의 종료 코드 2) |
| 색인이 60초 안에 green이 되지 않는다 | `make search`가 보내는 것과 같은 요청을 없는 색인에 1초 제한으로 `request`를 거쳐 보냈다 | 서버가 HTTP 408로 답했고 `request`가 멈추었다(종료 코드 1). red인 색인에서 `make search`를 실행해 보지는 않았다 |
| 색인의 문서 수가 부분집합의 문단 수와 다르다 | 만들어 보지 않았다 | 확인하지 못했다 |
| 응답에 시간 초과나 실패한 샤드가 있다 | 만들어 보지 않았다 | 확인하지 못했다 |

**검사가 보는 것**

- `eval/test_run_file.py`(7개): `format_run`이 쓰는 줄의 모양 1개, `read_run`이 올바른 파일을 순위 순서로 읽는 것 1개, `read_run`이 거부하는 파일 5가지(한 질의 안의 중복 문단, 판정에 없는 질의 ID, 순위 칸이 줄 순서와 다름, 같은 점수, 늘어나는 점수)다. 검사마다 구현하기 전에 실패하는 것을 보았다(아래 출력). 칸이 여섯 개가 아닌 줄은 Python의 언패킹 오류로 멈추고, 둘째 칸(`Q0`)과 태그는 보지 않는다.
- `eval/test_public_tool.py`에 더한 검사 1개(검사 5): 저장소의 결과 파일을 `read_run`으로 읽어 `evaluate`에 넣은 값과, ir_measures가 판정 파일과 결과 파일을 직접 읽어 계산한 값을 질의별 값과 평균으로 대조한다. 허용 오차는 기존 검사와 같은 1e-12다. 결과 파일이 없을 때 `FileNotFoundError`로 실패했고 `make search` 뒤에 통과했다. 이 검사는 검색을 다시 실행하지 않는다.
- `search/test_run.py`(1개): 목록 파일의 해시가 결과 파일과 입력 파일 네 개의 실제 해시와 같은지, 입력 파일 목록이 그 네 개인지, 검색한 질의 수와 결과가 없는 질의가 dev 질의 파일과 결과 파일에서 따로 센 값과 같은지 본다. 목록 파일이 없을 때 실패했다. 검색 질의 파일의 `size`를 잠시 99로 바꾸었을 때 이 검사가 그 파일의 해시에서 실패했고, 되돌린 뒤 통과했다. 입력 파일을 고치고 `make search`를 다시 실행하지 않은 경우를 이 검사가 잡는다.
- `search/test_queries_readme.py`(검사 6): 새 검색 질의 파일을 `queries/README.md`에 적은 뒤 실행했고 통과했다.

구현하기 전에 본 실패의 출력이다. 각 줄 앞의 괄호는 그때 없던 것이다.

```
(eval/run_file.py)          $ uv run pytest eval/test_run_file.py -q
                            ERROR eval/test_run_file.py
(read_run)                  $ uv run pytest eval/test_run_file.py -q
                            E   ImportError: cannot import name 'read_run' from 'eval.run_file'
(중복 문단 거부)            E       Failed: DID NOT RAISE ValueError
                            1 failed, 2 passed
(판정에 없는 질의 거부)     E       Failed: DID NOT RAISE ValueError
                            1 failed, 3 passed
(순위 칸 확인)              E       Failed: DID NOT RAISE ValueError
                            1 failed, 4 passed
(점수 확인)                 E       Failed: DID NOT RAISE ValueError
                            E       Failed: DID NOT RAISE ValueError
                            2 failed, 5 passed
(검색 결과 파일)            $ uv run pytest eval/test_public_tool.py -q
                            E   FileNotFoundError: [Errno 2] No such file or directory: '<저장소>/artifacts/runs/baseline.trec'
                            1 failed, 1 passed
(목록 파일)                 $ uv run pytest search/test_run.py -q
                            E   FileNotFoundError: [Errno 2] No such file or directory: '<저장소>/artifacts/runs/baseline.json'
                            1 failed
```

검색 질의 파일의 `size`를 잠시 99로 바꾸었을 때 목록 파일 검사가 낸 출력이다.

```
E           AssertionError: queries/opensearch/search/baseline.json
E           assert '8c3e47866538...e3c53a6f0e50b' == 'b3928abb5b5b...ab4039f38d6db'
```

서버를 내린 상태에서 실행한 전체 검사와 타입 검사의 출력이다.

```
$ make opensearch-stop
내렸다
$ make test
uv run pytest
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0
rootdir: <저장소>
configfile: pyproject.toml
testpaths: eval, corpus, search
collected 35 items

eval/test_metrics.py .........                                           [ 25%]
eval/test_public_tool.py ..                                              [ 31%]
eval/test_run_file.py .......                                            [ 51%]
corpus/test_data_counts.py ...                                           [ 60%]
corpus/test_subset.py .........                                          [ 85%]
search/test_index.py .                                                   [ 88%]
search/test_queries_readme.py ...                                        [ 97%]
search/test_run.py .                                                     [100%]

============================== 35 passed in 2.07s ==============================
$ make typecheck
uv run mypy eval corpus search
Success: no issues found in 16 source files
```

**막힌 곳과 기록해 둘 것**

- `make opensearch-start` 직후의 `make opensearch-status`에서 `baseline` 색인의 상태가 red였고, 바로 뒤에 green을 기다리는 요청을 보냈을 때는 green이었다. `make opensearch-start`는 서버가 HTTP로 응답하면 끝나므로 색인이 아직 준비되지 않았을 수 있다. 그래서 `make search`는 색인이 green이 될 때까지 기다린다.

```
$ make opensearch-start
떴다: http://127.0.0.1:9200
$ make opensearch-status
{
  "status" : "red",
  "number_of_nodes" : 1,
  "unassigned_shards" : 0
}
health status index    pri rep docs.count store.size
red    open   baseline   1   0     112601     63.5mb
$ curl -s 'http://127.0.0.1:9200/_cluster/health?wait_for_status=green&timeout=30s&filter_path=status,timed_out,unassigned_shards,initializing_shards'
{"status":"green","timed_out":false,"initializing_shards":0,"unassigned_shards":0}
```

- `make search`가 확인하는 것은 색인의 매핑과 문서 수뿐이다. 부분집합의 문단이 바뀌었는데 문서 수가 같거나, 매핑 밖의 설정이 바뀐 뒤 `make index`를 하지 않고 `make search`를 실행하면 알아차리지 못한다. 그때 목록 파일에는 색인을 만들 때 쓰지 않은 입력의 해시가 적힌다.
- ir_measures 0.4.3의 `read_trec_qrels`와 `read_trec_run`에는 타입 표기가 없어서 `make typecheck`(mypy strict)가 `no-untyped-call`을 냈다. 검사 5의 두 줄에 무시 표시를 달았다.
- 동점을 세고 점수 칸의 방법을 비교한 스크립트와 두 임시 색인은 저장소 밖에서 손으로 실행한 것이고, 저장소의 명령으로 남기지 않았다.

**코드 검토에서 고친 것**

- 처음에는 green을 기다린 응답의 상태가 green이 아니면 멈추는 분기를 두었다. 기다리는 시간이 다 되면 서버가 HTTP 408로 답해 `request`가 먼저 멈추므로 그 분기에는 도달하지 않는다. 분기를 지우고 주석에 이유를 적었다.
- 다른 모듈에서 가져다 쓰는 `search/index.py`의 `_request`를 `request`로 이름을 바꾸었다.
- 검사 5의 두 검사가 같은 대조 코드를 쓰도록 도움 함수 하나로 묶었다.
- 이 절에 출력 없이 문장으로만 적었던 것(걸린 시간, 색인의 uuid, red에서 green, 구현 전의 실패)의 출력을 넣고, 100건보다 적은 질의 23개 모두에서 결과가 잘리지 않았음을 확인해 적었다. 계획 4.1절 21 · 22번의 문장을 잰 범위에 맞게 좁혔다.

### 회고: 검사를 기억에 기대지 않게 바꾼 것

이슈 #5 세션의 회고(`/retro`)에서 사용자가 네 가지를 적용하도록 정했다(2026-12-05). 이 세션의 실수는 모두 기억에 기댄 확인에서 나왔다. 닫는 댓글 파일이 없는 채로 이슈 #5를 닫았고(댓글은 닫은 뒤에 따로 달았다), 공개 글의 규칙을 손으로 `grep`했으며, 작업 기록의 문장이 잰 범위를 넘는다는 지적이 코드 검토에서 다시 나왔다.

| 바꾼 것 | 하는 일 |
|---|---|
| `docs/agents/issue-tracker.md` | 이슈의 댓글과 닫는 댓글을 파일로 쓰고, `checks.public_text`로 검사한 뒤 `--body-file`로 단다. 파일이 없거나 규칙에 걸리면 닫기까지 가지 않는다 |
| `checks/public_text.py`와 그 검사 | `AGENTS.md`의 공개 글 규칙(주장의 경계를 넘는 낱말, 일자리에 관한 낱말, 개인 경로, 저장소의 절대 경로, 호스트 이름)을 규칙마다 `AGENTS.md`가 정한 범위에서 검사한다. `make test`가 README와 `docs/`를 검사한다. 이 PC의 저장소 경로와 호스트 이름은 파일에 적지 않고 실행할 때 알아낸다 |
| `.githooks/pre-commit`, `.githooks/commit-msg` | 커밋 전에 `make test`와 `make typecheck`를 실행하고, 커밋 메시지를 검사한다. `git config core.hooksPath .githooks`로 이 저장소에 연결했다 |
| `.github/workflows/check.yml` | 첫 push 뒤에 OpenSearch 없이 `make test typecheck`를 실행한다. `actions/checkout@v7`과 `astral-sh/setup-uv@v10.4.2`를 쓴다. 두 태그가 있는 것은 GitHub API로 확인했다(`setup-uv`에는 `v10` 태그가 없어서 전체 판 번호를 적었다). push하기 전이어서 GitHub에서 실행해 보지는 못했고, 홈 폴더 아래에 복제한 곳에서 같은 명령을 실행했다(아래) |
| `CODING_STANDARDS.md` | 작업 기록과 계획의 근거 칸을 쓰는 규칙을, 코드 검토의 표준 축이 읽는 한 곳에 둔다 |

각 장치가 막는지 실제로 만들어 확인했다. 확인하는 동안 커밋은 만들어지지 않았다(마지막 커밋이 그대로였다). 이 기록 자체가 검사에 걸리지 않도록, 확인에 쓴 홈 폴더 아래의 경로는 `<홈 폴더 경로>`로, 일자리에 관한 낱말은 `<일자리 낱말>`로 바꾸어 적었다. 규칙의 이름도 처음에는 그 낱말이었는데, 검사의 출력을 옮기면 걸려서 「일자리」로 바꾸었다.

```
$ uv run python -m checks.public_text issue <임시 폴더>/no-such-comment.md
FileNotFoundError: [Errno 2] No such file or directory: '<임시 폴더>/no-such-comment.md'
$ printf '출력은 <홈 폴더 경로>/x에 있다\n' > <임시 폴더>/bad-comment.md
$ uv run python -m checks.public_text issue <임시 폴더>/bad-comment.md
bad-comment.md:1: 개인 경로 '<홈 폴더 경로>'
$ printf '<일자리 낱말>\n' > docs/tmp-check.md; uv run pytest checks -q
E         Left contains one more item: "docs/tmp-check.md:1: 일자리 '<일자리 낱말>'"
1 failed, 9 passed in 2.14s
$ (실패하는 검사 checks/test_tmp_fail.py를 두고) git commit --allow-empty -m "확인"
========================= 1 failed, 45 passed in 3.92s =========================
make: *** [Makefile:9: test] Error 1
$ git commit --allow-empty -m "출력 경로 <홈 폴더 경로>/x"
COMMIT_EDITMSG:1: 개인 경로 '<홈 폴더 경로>'
```

종료 코드를 출력한 네 경우는 모두 1이었고, `docs/` 검사는 `1 failed`로 끝났다. 임시로 만든 `docs/tmp-check.md`와 `checks/test_tmp_fail.py`는 지웠다. 금지 낱말은 글자 그대로 찾으므로 「운영체제」처럼 다른 뜻의 낱말에도 걸린다. `CODING_STANDARDS.md`가 검토에서 실제로 인용되는지는 다음 코드 검토에서 확인한다.

**저장소의 위치에 기대는 검사를 고친 것**

CI의 작업 폴더처럼 홈 폴더 아래에 있는 저장소에서도 검사가 통과하는지, 커밋된 상태를 `~/.cache/search-ranking-lab/` 아래에 복제해 실행했다. 처음 커밋한 검사는 저장소 경로의 예제에서 실패했다. 저장소가 홈 폴더 아래에 있으면 같은 글자에 개인 경로 규칙도 맞기 때문이다.

```
$ git clone <저장소> ~/.cache/search-ranking-lab/tmp-clone-check
$ cd ~/.cache/search-ranking-lab/tmp-clone-check && make test typecheck
E       AssertionError: assert ['개인 경로', '저장소 경로'] == ['저장소 경로']
========================= 1 failed, 44 passed in 0.57s =========================
```

저장소 경로의 예제는 그 규칙이 들어 있는지만 보게 바꾸었다. 호스트 이름의 예제는 규칙과 같은 조건(이름이 6글자 이상이고 `localhost`가 아니다)일 때만 실행한다. 고친 파일을 복제본에 덮어쓰고 다시 실행했을 때는 통과했다. 확인한 뒤 복제본은 지웠다.

```
$ cd ~/.cache/search-ranking-lab/tmp-clone-check && make test typecheck
============================== 45 passed in 0.27s ==============================
Success: no issues found in 19 source files
```

### 이슈 #6: `make eval`과 결과 표의 기준선 한 줄 (검사 2 · 3)

**정한 것 (사용자, 2026-12-05)**

| 정할 것 | 고른 것 |
|---|---|
| 실험 설정 파일의 형식과 위치 | `eval/experiments/`의 TOML 파일. 줄 이름(`name`), 검색 결과 파일(`run`), 비고(`note`)를 적는다 |
| 결과 표를 README에 넣는 방법 | `make eval`이 README의 두 HTML 주석 사이를 새 표로 바꾼다. 표시 밖의 문장은 손으로 쓴다 |
| 완료 조건 1을 보이는 방법 | `make test`에 넣는 검사 하나와 이 기록. 이 PC에는 strace가 없어서(아래) Python의 감사 훅으로 연 파일과 연결을 센다 |

```
$ command -v strace; echo "종료 코드 $?"
종료 코드 1
```

**만든 것**

- `eval/table.py`와 `make eval`: `eval/experiments/`의 설정 파일마다 검색 결과 파일과 dev 정답에서 세 지표의 평균을 계산하고(`eval/metrics.py`의 `evaluate`), README의 두 표시 사이에 표를 다시 쓴다. 줄은 설정 파일 이름의 순서로 놓는다. README에 두 표시가 차례로 있지 않으면 멈춘다.
- `eval/experiments/baseline.toml`: 기준선 한 줄의 설정 파일. 비고에 「임시 N = 100,000으로 잰 값」을 적었다. 확정된 N으로 다시 잴 때(이슈 #10) 이 비고를 손으로 지운다. 비고와 부분집합의 N이 맞는지는 검사하지 않는다.
- `README.md`: 결과 표, 부분집합에서 잰 값이어서 공개 순위표의 수치와 비교할 수 없다는 문장, 다시 돌리는 방법, 라이선스. 계획 6절의 나머지 절(구조 그림, 실패 사례)은 아직 쓰지 않았다.
- `eval/test_table.py`: 검사 세 개(아래 「검사가 보는 것」).
- `Makefile`: `eval`을 `.PHONY`에 넣었다. 저장소에 `eval/` 폴더가 있어서, 넣지 않으면 make가 명령을 건너뛴다. 빈 임시 폴더에 `eval/` 폴더와, `eval` 대상 하나만 있는 Makefile을 두고 확인했다.

```
$ make -C <임시 폴더>/phony eval
make: 'eval' is up to date.
```

**기준선 한 줄의 값**

`make eval`이 낸 기준선의 값은 이슈 #5에서 ir_measures의 명령줄이 같은 검색 결과 파일로 낸 값(nDCG@10 0.3401, R@100 0.6099, RR@10 0.3871)과 소수 넷째 자리까지 같다. 반올림하기 전의 값은 아래 「확인하지 못한 것」의 출력에 있고, 그 값을 ir_measures의 값과 1e-12까지 대조하는 것은 검사 5(`eval/test_public_tool.py`)다. 이 값은 임시 N(100,000)의 부분집합에서 잰 것이다.

**실행한 명령과 출력**

OpenSearch를 내린 상태에서 `make eval`을 두 번 실행했다. 두 번 모두 README의 해시가 같았다.

```
$ make opensearch-status
응답하지 않는다: http://127.0.0.1:9200
make: *** [Makefile:38: opensearch-status] Error 1
$ make eval
uv run python -m eval.table
| 줄 | 설정 파일 | nDCG@10 | Recall@100 | MRR@10 | 비고 |
|---|---|---|---|---|---|
| BM25 기준선 (형태소 분석 없음) | [`eval/experiments/baseline.toml`](eval/experiments/baseline.toml) | 0.3401 | 0.6099 | 0.3871 | 임시 N = 100,000으로 잰 값 |
$ sha256sum README.md
73a807dca4d9a79b9aa5f047f414579c74c0efca0f0ae51279c1c3ad13d23e73  README.md
$ make eval > /dev/null
$ sha256sum README.md
73a807dca4d9a79b9aa5f047f414579c74c0efca0f0ae51279c1c3ad13d23e73  README.md
```

**검사가 보는 것**

- `test_readme_has_the_table_that_make_eval_makes`(검사 2): 저장소 안의 파일에서 다시 만든 표를 README의 두 표시 사이에 넣으면 README가 그대로다. 검색 결과 파일이나 설정 파일을 바꾸고 `make eval`을 실행하지 않으면 실패한다.
- `test_readme_rows_experiment_configs_and_run_files_correspond_one_to_one`(완료 조건 5): README의 표의 줄 수가 설정 파일의 수와 같고, 줄마다 그 설정 파일의 경로가 있다. 더해서 설정 파일이 가리키는 검색 결과 파일의 목록이 `artifacts/runs/`의 `.trec` 파일 목록과 같아야 한다. 이 부분은 완료 조건에 없고, 지표가 그대로인 실험도 표에 남긴다는 원칙 3에 맞추려고 넣었다. 표에 줄이 없는 검색 결과 파일을 저장소에 두면 실패한다.
- `test_table_values_are_the_same_in_two_new_processes_and_read_only_repository_files`(검사 3과 완료 조건 1): 새 Python 프로세스 두 개에서 표의 값(`eval.table.rows`)을 계산하고 두 값이 같은지 본다. 두 프로세스에는 문자열의 해시 시드(`PYTHONHASHSEED`)를 1과 2로 다르게 준다. 첫 프로세스에서는 모듈을 불러온 뒤에 감사 훅(`sys.addaudithook`)을 걸어, 계산하는 동안 연 파일(`open` 이벤트)과 연결(`socket.connect` 이벤트)을 모은다. 연결이 없고 연 파일이 모두 저장소 안에 있어야 통과한다. 지금 훅이 세는 파일은 아래 세 개다.

```
$ uv run python -c "from eval.test_table import _rows_in_new_process; print(*_rows_in_new_process(\"1\")[\"events\"], sep=\"\\n\")"
['open', '<저장소>/data/miracl-ko-dev/qrels.miracl-v1.0-ko-dev.tsv']
['open', '<저장소>/eval/experiments/baseline.toml']
['open', '<저장소>/artifacts/runs/baseline.trec']
```

구현하기 전에 본 실패의 출력이다.

```
$ uv run pytest eval/test_table.py -q
E   ModuleNotFoundError: No module named 'eval.table'
1 error in 1.98s
```

나머지 두 검사는 구현한 뒤에 써서 처음부터 통과했다. 그래서 검사가 잡아야 하는 경우를 만들어, 세 검사가 모두 있는 상태에서 실행했다. 경우마다 만든 것을 되돌린 뒤 다음 경우로 넘어갔다.

| 만든 경우 | 결과 |
|---|---|
| `artifacts/runs/`에 설정 파일이 가리키지 않는 검색 결과 파일(`extra.trec`)을 둔다 | 1:1 검사가 실패했다 |
| 기준선 설정 파일을 복사한 설정 파일(`extra.toml`)을 둔다 | README 검사(README에 없는 줄)와 1:1 검사가 실패했다 |
| 설정 파일의 `run`을, 저장소 밖에 복사한 검색 결과 파일의 경로로 바꾼다 | 1:1 검사와 세 번째 검사(저장소 밖의 파일)가 실패했다 |
| `rows`가 계산을 시작할 때 OpenSearch에 요청을 보내고 오류를 무시하게 바꾼다(서버는 내린 상태) | 세 번째 검사(연결)가 실패했다 |
| `evaluate`의 평균을 질의 ID의 집합을 도는 순서로 더하게 바꾼다 | 잡지 못했다(아래 「확인하지 못한 것」) |
| `rows`가 평균에 프로세스 번호(`os.getpid()`)를 담은 키를 더하게 바꾼다 | 세 번째 검사(두 프로세스의 값)가 실패했다 |

```
$ cp artifacts/runs/baseline.trec artifacts/runs/extra.trec
$ uv run pytest eval/test_table.py -q 2>&1 | grep -E "^E  +(assert|Assertion|Right)|^FAILED|passed|failed"
E       AssertionError: assert ['artifacts/r...aseline.trec'] == ['artifacts/r...s/extra.trec']
E         Right contains one more item: 'artifacts/runs/extra.trec'
FAILED eval/test_table.py::test_readme_rows_experiment_configs_and_run_files_correspond_one_to_one
1 failed, 2 passed in 2.41s
$ cp eval/experiments/baseline.toml eval/experiments/extra.toml
$ uv run pytest eval/test_table.py -q 2>&1 | grep -E "^E  +(assert|Assertion|Right)|^FAILED|passed|failed"
E       AssertionError: assert '# 한국어 검색 순위화...ME.md`에 있다.\n' == '# 한국어 검색 순위화...ME.md`에 있다.\n'
E       AssertionError: assert 1 == 2
FAILED eval/test_table.py::test_readme_has_the_table_that_make_eval_makes - A...
FAILED eval/test_table.py::test_readme_rows_experiment_configs_and_run_files_correspond_one_to_one
2 failed, 1 passed in 2.68s
$ cp artifacts/runs/baseline.trec <임시 폴더>/outside.trec
(eval/experiments/baseline.toml의 run을 "<임시 폴더>/outside.trec"으로 바꾸었다)
$ uv run pytest eval/test_table.py -q 2>&1 | grep -E "^E  +(assert|Assertion|Right)|^FAILED|passed|failed"
E       AssertionError: assert ['<임시 폴더>...outside.trec'] == ['artifacts/r...aseline.trec']
E       AssertionError: assert [PosixPath('/...utside.trec')] == []
FAILED eval/test_table.py::test_readme_rows_experiment_configs_and_run_files_correspond_one_to_one
FAILED eval/test_table.py::test_table_values_are_the_same_in_two_new_processes_and_read_only_repository_files
2 failed, 1 passed in 2.42s
(eval/table.py의 rows 첫머리에 search.index의 request("GET", "/")를 넣고 모든 예외를 무시하게 했다)
$ uv run pytest eval/test_table.py -q 2>&1 | grep -E "^E  +(assert|Assertion|Right)|^FAILED|passed|failed"
E       assert ["('127.0.0.1', 9200)"] == []
FAILED eval/test_table.py::test_table_values_are_the_same_in_two_new_processes_and_read_only_repository_files
1 failed, 2 passed in 2.61s
(eval/metrics.py의 평균을 질의 ID의 집합을 도는 순서로 더하게 했다)
$ uv run pytest eval/test_table.py -q 2>&1 | grep -E "^E  +(assert|Assertion|Right)|^FAILED|passed|failed"
3 passed in 0.66s
(되돌린 뒤)
$ uv run pytest eval/test_table.py -q
3 passed in 0.68s
$ git status --short eval artifacts
 A eval/experiments/baseline.toml
 A eval/table.py
 A eval/test_table.py
```

마지막의 `git status`에는 `extra.trec`와 `extra.toml`이 없고 `eval/metrics.py`가 바뀐 파일로 나오지 않는다. `eval/table.py`와 설정 파일은 그때 커밋하기 전의 새 파일이어서(`git add -N`) 내용과 상관없이 `A`로 나온다. 그래서 두 파일이 되돌아간 것은 되돌린 뒤의 `3 passed`로만 보인다. pytest가 줄여 쓴 임시 폴더의 경로 한 곳도 `<임시 폴더>`로 바꾸어 적었다.

두 프로세스의 값을 비교하는 단정은 위의 경우에서 실패한 적이 없어서, 커밋(046695f) 뒤에 프로세스마다 값이 달라지는 경우를 하나 더 만들어 실행했다. 되돌린 뒤의 `git status`가 비어 있으므로 `eval/table.py`는 커밋한 내용으로 돌아갔다.

```
(eval/table.py의 rows에서 평균에 프로세스 번호(os.getpid())를 더한 키를 넣었다)
$ uv run pytest eval/test_table.py -q 2>&1 | grep -E "^E  +(assert|Assertion)|^FAILED|passed|failed"
E       AssertionError: assert [['eval/exper...pid': 45852}]] == [['eval/exper...pid': 45853}]]
FAILED eval/test_table.py::test_table_values_are_the_same_in_two_new_processes_and_read_only_repository_files
1 failed, 2 passed in 2.42s
(되돌린 뒤)
$ uv run pytest eval/test_table.py -q
3 passed in 0.67s
$ git status --short
```

**확인하지 못한 것과 기록해 둘 것**

- 세 번째 검사가 순서에 기대는 계산을 잡는지는 확인하지 못했다. 평균을 질의 ID의 집합을 도는 순서로 더하게 바꾸었을 때 검사가 통과했다. 해시 시드 1 · 2 · 3 · 4에서 질의 ID를 도는 순서는 서로 달랐지만, 기준선의 질의별 값을 그 순서로 더한 세 평균은 네 시드에서 모두 같았다. 확인한 것은 이 검색 결과 파일과 이 네 순서뿐이다.

```
$ for seed in 1 2 3 4; do PYTHONHASHSEED=$seed uv run python -c "
from corpus.subset import read_qrels
from eval.metrics import evaluate
from eval.run_file import read_run
from eval.table import QRELS, REPO
q = read_qrels(QRELS); per, _ = evaluate(q, read_run(REPO/'artifacts/runs/baseline.trec', q.keys()))
order = list(set(per))
print($seed, order[:3], *(repr(sum(per[x][m] for x in order)/len(per)) for m in ('ndcg@10','recall@100','mrr@10')))
"; done
1 ['1523', '679', '364'] 0.34009054994525295 0.609851025343983 0.3870854758178702
2 ['252', '440', '1183'] 0.34009054994525295 0.609851025343983 0.3870854758178702
3 ['946', '523', '1406'] 0.34009054994525295 0.609851025343983 0.3870854758178702
4 ['1582', '608', '700'] 0.34009054994525295 0.609851025343983 0.3870854758178702
```

- 세 번째 검사의 범위: 감사 훅은 Python의 `open` 이벤트로 연 파일을 센다. 모듈을 불러오는 동안 읽는 Python과 패키지의 파일은 세지 않는다. `make eval`이 하는 일 가운데 README를 읽고 쓰는 부분(`main`)은 이 검사가 실행하지 않는다. 검사가 README를 고치지 않게 하려고 `rows`만 실행한다. `make eval`은 `uv run`으로 실행하므로, uv가 가상 환경을 맞추면서 읽는 파일도 이 검사의 대상이 아니다. 그래서 README에는 「입력으로 저장소 안의 파일만 읽는다」고 적었다.
- README에 두 표시가 없을 때와 순서가 거꾸로일 때 `with_table`이 멈추는 것은 손으로 한 번 실행해 확인했고, 검사로 남기지 않았다. `make eval`로 실행해 보지는 않았다.

```
$ uv run python -c "from eval.table import with_table; with_table('# 표시가 없는 README\n', '| 표 |\n')"; echo "종료 코드 $?"
README.md에 <!-- make eval이 이 줄부터 「결과 표 끝」까지 다시 쓴다 -->와 <!-- 결과 표 끝 -->가 차례로 있어야 한다.
종료 코드 1
$ uv run python -c "from eval.table import with_table, END, START; with_table(END + '\n' + START + '\n', '| 표 |\n')"; echo "종료 코드 $?"
README.md에 <!-- make eval이 이 줄부터 「결과 표 끝」까지 다시 쓴다 -->와 <!-- 결과 표 끝 -->가 차례로 있어야 한다.
종료 코드 1
```

**코드 검토에서 고친 것**

검토의 표준 축은 `CODING_STANDARDS.md`의 「출력」과 「잰 범위」를 인용했다(회고에서 남긴 확인 항목).

- 이 절에서 출력 없이 쓴 문장(되돌린 뒤의 통과, strace가 없다는 것, 훅이 세는 파일)에 출력을 넣었다. 변이 확인은 세 검사가 모두 있는 상태에서 명령과 함께 다시 실행했다. 처음 기록한 출력은 세 번째 검사를 쓰기 전의 것이어서 검사가 두 개만 돌았다.
- 손으로 확인한 표시 검사의 주어를 `make eval`에서 `with_table`로 좁혔다. README의 「저장소 밖의 파일을 읽지 않는다」를 「입력으로 저장소 안의 파일만 읽는다」로 좁혔다.
- 세 번째 검사의 이름을 실제로 실행하는 범위에 맞게 바꾸었다. 자식 프로세스가 연 상대 경로를 부모의 작업 폴더가 아니라 자식의 작업 폴더(저장소)를 기준으로 풀게 고쳤다.
- 줄의 타입에 이름(`Row`)을 붙였고, `zip`에 `strict=True`를 넣었다.
- 검토의 명세 축은 검색 결과 파일까지 1:1로 묶는 부분이 완료 조건에 없다고 지적했다. 원칙 3에 맞추려고 남기고, 검사의 주석과 이 기록에 그 이유를 적었다.

**전체 검사와 타입 검사**

OpenSearch를 내린 상태에서 실행했다.

```
$ make test
uv run pytest
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0
rootdir: <저장소>
configfile: pyproject.toml
testpaths: eval, corpus, search, checks
collected 48 items

eval/test_metrics.py .........                                           [ 18%]
eval/test_public_tool.py ..                                              [ 22%]
eval/test_run_file.py .......                                            [ 37%]
eval/test_table.py ...                                                   [ 43%]
corpus/test_data_counts.py ...                                           [ 50%]
corpus/test_subset.py .........                                          [ 68%]
search/test_index.py .                                                   [ 70%]
search/test_queries_readme.py ...                                        [ 77%]
search/test_run.py .                                                     [ 79%]
checks/test_public_text.py ..........                                    [100%]

============================== 48 passed in 2.74s ==============================
$ make typecheck
uv run mypy eval corpus search checks
Success: no issues found in 21 source files
```

### 이슈 #7: `make rebuild`와 0단계 실행 기록

**정한 것 (사용자, 2026-12-05)**

| 정할 것 | 고른 것 |
|---|---|
| `make rebuild`가 OpenSearch를 다루는 방법 | 첫 단계로 `make opensearch-start`를 실행한다. 이미 떠 있으면 그대로 쓰고, 끝난 뒤에도 내리지 않는다 |
| 완료 조건 2번(단계별 산출물 해시)의 상자 | 채운다. 색인 단계에는 해시를 잴 파일이 없으므로, 문서 수와 uuid와 색인의 입력 해시를 적었다고 닫는 댓글에 밝힌다 |

**만든 것**

- `Makefile`의 `make rebuild`: OpenSearch를 띄운 뒤 `make subset`, `make index`, `make search`를 차례로 실행하고, 단계마다 걸린 시간(bash의 `time`)과 끝에 부분집합 파일과 검색 결과 파일의 해시를 낸다. `make eval`은 넣지 않았다(계획 4.1절 12번은 두 명령을 나눈다). 새 Python 코드가 없어서 새 검사도 없고, 아래의 실행 기록이 증거다.
- 레시피의 셸을 bash로 정했다. 임시 폴더에 둔 Makefile로 손으로 확인했다. 기본 셸인 dash(`/bin/sh`)로 실행한 `default` 대상에서는 `time`이 `/usr/bin/time`(GNU time)으로 실행되어 이전 기록의 `real` 형식과 다른 출력을 냈다. 셸을 bash로 정한 `bashy` 대상에서는 `real` 형식이 나왔고, 실패하는 단계(`b`)를 `time`으로 감싸도 make가 그 단계에서 멈추고 다음 줄(`echo never`)을 실행하지 않았다.

```
$ cat <임시 폴더>/timeprobe/Makefile
a:
	@echo step-a
b:
	@exit 3
default: a
	time $(MAKE) --no-print-directory a
bashy: SHELL := /bin/bash
bashy:
	time $(MAKE) --no-print-directory a
	time $(MAKE) --no-print-directory b
	echo never
$ readlink /bin/sh
dash
$ cd <임시 폴더>/timeprobe && make default
step-a
time make --no-print-directory a
step-a
0.00user 0.00system 0:00.00elapsed 50%CPU (0avgtext+0avgdata 2320maxresident)k
0inputs+0outputs (0major+241minor)pagefaults 0swaps
$ cd <임시 폴더>/timeprobe && make bashy
time make --no-print-directory a
step-a

real	0m0.002s
user	0m0.000s
sys	0m0.001s
time make --no-print-directory b
make[1]: *** [Makefile:4: b] Error 3

real	0m0.002s
user	0m0.002s
sys	0m0.000s
make: *** [Makefile:10: bashy] Error 2
```

- 부분집합 파일의 해시는 `~/.cache/search-ranking-lab` 안으로 들어가 재게 했다. make가 실행하는 명령을 출력할 때 홈 폴더의 절대 경로가 나오지 않게 하려는 것이다.

**실행하기 전의 상태**

OpenSearch가 내려가 있었고, 바뀐 파일은 `Makefile`뿐이었다. 실행 전후의 상태를 잰 명령(`git`, `sha256sum`, `stat`, `curl`, `jq`, `python -c`)은 저장소의 명령이 아니라 손으로 실행한 것이다.

```
$ git status --short
 M Makefile
$ make opensearch-status
응답하지 않는다: http://127.0.0.1:9200
make: *** [Makefile:50: opensearch-status] Error 1
$ sha256sum artifacts/subset.json artifacts/runs/baseline.trec artifacts/runs/baseline.json README.md
e849a3646c1bce46432f2318549a9169316dbb6b3583f1140598642c83c527f7  artifacts/subset.json
de30cdd5252f9e2770a3d1defe0703b8a65e6b423fa2e6aa5eb5640fe368d4a5  artifacts/runs/baseline.trec
47bd06edbeec61be3803dc1b11906ab95d63f2f4fae3d8b42faf9c5dadc8c26f  artifacts/runs/baseline.json
73a807dca4d9a79b9aa5f047f414579c74c0efca0f0ae51279c1c3ad13d23e73  README.md
$ cd ~/.cache/search-ranking-lab && sha256sum subset/passages.jsonl
15b511b1efaa531952e64e5468952bb5ea46576ec96cbdf7c36f8dbac3ee3f5e  subset/passages.jsonl
$ stat -c "%y %n" ~/.cache/search-ranking-lab/subset/passages.jsonl artifacts/subset.json artifacts/runs/baseline.trec artifacts/runs/baseline.json
2026-12-04 10:05:54.520332652 +0900 ~/.cache/search-ranking-lab/subset/passages.jsonl
2026-12-04 11:09:43.396346300 +0900 artifacts/subset.json
2026-12-05 14:37:14.452181900 +0900 artifacts/runs/baseline.trec
2026-12-05 14:37:14.485293600 +0900 artifacts/runs/baseline.json
$ uv run python -c "from eval.table import rows; print(*(mean for _, _, mean in rows()))"
{'ndcg@10': 0.34009054994525295, 'recall@100': 0.609851025343983, 'mrr@10': 0.3870854758178702}
```

**`make rebuild`를 한 번 실행한 기록**

내려가 있던 OpenSearch를 띄우는 것부터 시작해 끝까지 한 번에 성공했다(종료 코드 0). 걸린 시간은 모두 29.0초이고, 단계별로는 부분집합 11.6초, 색인 8.8초, 검색 1.0초다. 모두 `time`의 real 값이고, 임시 N의 부분집합(112,601문단)과 OpenSearch 3.10.1(아래 목록 파일의 `opensearch`)로 이 PC에서 한 번 잰 값이다. 서버를 띄우는 데 걸린 시간은 따로 재지 않았다.

| 단계 | 명령 | 걸린 시간 (real) | 산출물과 해시 |
|---|---|---|---|
| 부분집합 | `make subset` | 11.6초 | `~/.cache/search-ranking-lab/subset/passages.jsonl` `15b511b1…`, 목록 파일 `artifacts/subset.json` `e849a364…` |
| 색인 | `make index` | 8.8초 | 색인 `baseline`(문서 112,601개, uuid `rHYTszr-SbOpZp-p_Zq44A`). 색인에는 해시를 잴 파일이 없어서 문서 수와 uuid, 입력인 색인 설정 파일 `c236d19c…`와 부분집합의 목록 파일 `e849a364…`의 해시를 적는다. uuid는 색인을 만들 때마다 새로 정해지므로 대조할 값이 아니다 |
| 검색 | `make search` | 1.0초 | `artifacts/runs/baseline.trec` `de30cdd5…`, 목록 파일 `artifacts/runs/baseline.json` `47bd06ed…` |

```
$ time make rebuild; echo "종료 코드 $?"
떴다: http://127.0.0.1:9200
time make --no-print-directory subset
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

real	0m11.556s
user	0m10.040s
sys	0m0.630s
time make --no-print-directory index
uv run python -m search.index queries/opensearch/index/baseline.json
색인 baseline: 문서 112,601개, 샤드 1개, 복제본 0개, 색인을 만들고 넣고 새로 고치는 데 8.3초

real	0m8.825s
user	0m0.769s
sys	0m0.124s
time make --no-print-directory search
uv run python -m search.run queries/opensearch/search/baseline.json
검색 결과 baseline: 질의 213개, 결과가 100건보다 적은 질의 23개 (결과가 없는 질의 ['1202']), 검색 0.5초

real	0m1.010s
user	0m0.074s
sys	0m0.085s
cd ~/.cache/search-ranking-lab && sha256sum subset/passages.jsonl
15b511b1efaa531952e64e5468952bb5ea46576ec96cbdf7c36f8dbac3ee3f5e  subset/passages.jsonl
sha256sum artifacts/runs/baseline.trec
de30cdd5252f9e2770a3d1defe0703b8a65e6b423fa2e6aa5eb5640fe368d4a5  artifacts/runs/baseline.trec

real	0m29.016s
user	0m14.081s
sys	0m2.086s
종료 코드 0
```

**다시 만든 산출물과 `make eval`의 비교**

- 목록 파일 두 개가 커밋된 것과 같다(`git diff --exit-code artifacts/`의 종료 코드 0). 부분집합 파일과 검색 결과 파일의 해시는 목록 파일에 적힌 값(`sha256`, 아래 두 번째 출력)과 같고, 목록 파일에 적힌 입력 파일(말뭉치 세 파일, 정답 두 파일, 질의 파일, 색인 설정, 검색 질의, 부분집합의 목록 파일)의 해시도 그대로다.
- 네 파일의 수정 시각이 이번 실행의 시각으로 바뀌었다. 같은 해시는 파일을 건너뛰어서가 아니라 다시 써서 나온 것이다.
- 색인은 `make index`가 지우고 새로 만들었고(`search/index.py`가 만들기 전에 `DELETE`를 보낸다), 상태는 green, 문서는 112,601개다.
- `make rebuild` 뒤에 실행한 `make eval`의 표가 커밋된 README와 같고(`git diff --exit-code README.md`의 종료 코드 0), 반올림하지 않은 세 지표의 값도 실행하기 전과 같다.

```
$ git status --short
 M Makefile
$ git diff --exit-code artifacts/; echo "종료 코드 $?"
종료 코드 0
$ sha256sum artifacts/subset.json artifacts/runs/baseline.trec artifacts/runs/baseline.json
e849a3646c1bce46432f2318549a9169316dbb6b3583f1140598642c83c527f7  artifacts/subset.json
de30cdd5252f9e2770a3d1defe0703b8a65e6b423fa2e6aa5eb5640fe368d4a5  artifacts/runs/baseline.trec
47bd06edbeec61be3803dc1b11906ab95d63f2f4fae3d8b42faf9c5dadc8c26f  artifacts/runs/baseline.json
$ stat -c "%y %n" ~/.cache/search-ranking-lab/subset/passages.jsonl artifacts/subset.json artifacts/runs/baseline.trec artifacts/runs/baseline.json
2026-12-05 16:07:33.114962599 +0900 ~/.cache/search-ranking-lab/subset/passages.jsonl
2026-12-05 16:07:33.628902300 +0900 artifacts/subset.json
2026-12-05 16:07:42.950247500 +0900 artifacts/runs/baseline.trec
2026-12-05 16:07:42.987806900 +0900 artifacts/runs/baseline.json
$ curl -s 'http://127.0.0.1:9200/_cat/indices/baseline?v&h=health,index,uuid,pri,rep,docs.count'
health index    uuid                   pri rep docs.count
green  baseline rHYTszr-SbOpZp-p_Zq44A   1   0     112601
$ make eval
uv run python -m eval.table
| 줄 | 설정 파일 | nDCG@10 | Recall@100 | MRR@10 | 비고 |
|---|---|---|---|---|---|
| BM25 기준선 (형태소 분석 없음) | [`eval/experiments/baseline.toml`](eval/experiments/baseline.toml) | 0.3401 | 0.6099 | 0.3871 | 임시 N = 100,000으로 잰 값 |
$ git diff --exit-code README.md; echo "종료 코드 $?"
종료 코드 0
$ sha256sum README.md
73a807dca4d9a79b9aa5f047f414579c74c0efca0f0ae51279c1c3ad13d23e73  README.md
$ uv run python -c "from eval.table import rows; print(*(mean for _, _, mean in rows()))"
{'ndcg@10': 0.34009054994525295, 'recall@100': 0.609851025343983, 'mrr@10': 0.3870854758178702}
```

목록 파일에 적힌 산출물의 해시, OpenSearch의 판, 검색 결과 파일의 입력 해시다. 색인은 이 입력 가운데 색인 설정 파일과 부분집합의 목록 파일로 가리킨다(이슈 #5의 기록과 같은 방법).

```
$ jq -c "{output, sha256}" artifacts/subset.json artifacts/runs/baseline.json
{"output":"subset/passages.jsonl","sha256":"15b511b1efaa531952e64e5468952bb5ea46576ec96cbdf7c36f8dbac3ee3f5e"}
{"output":"artifacts/runs/baseline.trec","sha256":"de30cdd5252f9e2770a3d1defe0703b8a65e6b423fa2e6aa5eb5640fe368d4a5"}
$ jq .opensearch,.inputs artifacts/runs/baseline.json
{
  "version": "3.10.1",
  "lucene": "10.6.0"
}
{
  "data/miracl-ko-dev/topics.miracl-v1.0-ko-dev.tsv": "a365552cfc997a8915e948a3b5994883f641e7c3f12b6af87bbfaf89729e32a8",
  "queries/opensearch/index/baseline.json": "c236d19c84d34a8fe55a35a205650a4f8062a447745e03cabbe8c2671f569661",
  "queries/opensearch/search/baseline.json": "b3928abb5b5b7b4bc3d848d251b2775872cd73a069ce78e35d1ab4039f38d6db",
  "artifacts/subset.json": "e849a3646c1bce46432f2318549a9169316dbb6b3583f1140598642c83c527f7"
}
```

**0단계의 완료 검사 (검사 1 · 2 · 3 · 5 · 6)**

`make rebuild`와 `make eval`을 실행한 뒤, OpenSearch가 떠 있는 상태에서 검사 파일별로 실행했다. 파일과 검사의 대응은 다음과 같다. 검사 2는 위의 `make eval`과 `git diff`도 보인다. 검사 4는 비교할 줄이 생기는 1단계부터 적용한다(계획 3절).

| 검사 | 파일 |
|---|---|
| 1. 지표 코드와 손으로 계산한 예제 | `eval/test_metrics.py` |
| 2. `make eval`로 결과 표가 다시 나온다 | `eval/test_table.py`의 첫 번째 검사 |
| 3. `make eval`을 두 번 실행했을 때 지표 값이 같다 | `eval/test_table.py`의 세 번째 검사. 새 프로세스 두 개에서 표의 값을 계산해 비교하고, README를 쓰는 부분은 실행하지 않는다(범위는 이슈 #6의 기록). 실제로 `make eval`을 실행한 것은 위의 비교다 |
| 5. 공개 평가 도구와 값이 일치한다 | `eval/test_public_tool.py` |
| 6. `queries/README.md`의 파일 목록과 실제 파일 목록이 일치한다 | `search/test_queries_readme.py` |

```
$ uv run pytest -v eval/test_metrics.py eval/test_table.py eval/test_public_tool.py search/test_queries_readme.py
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- <저장소>/.venv/bin/python
cachedir: .pytest_cache
rootdir: <저장소>
configfile: pyproject.toml
collecting ... collected 17 items

eval/test_metrics.py::test_single_relevant_passage_at_rank_3 PASSED      [  5%]
eval/test_metrics.py::test_relevant_passage_outside_top_10 PASSED        [ 11%]
eval/test_metrics.py::test_fewer_than_10_results PASSED                  [ 17%]
eval/test_metrics.py::test_several_relevant_passages PASSED              [ 23%]
eval/test_metrics.py::test_non_relevant_and_unjudged_passages_in_results PASSED [ 29%]
eval/test_metrics.py::test_more_relevant_passages_than_k PASSED          [ 35%]
eval/test_metrics.py::test_query_without_relevant_passages PASSED        [ 41%]
eval/test_metrics.py::test_evaluate_returns_per_query_values_and_means PASSED [ 47%]
eval/test_metrics.py::test_evaluate_counts_query_without_results_as_zero PASSED [ 52%]
eval/test_table.py::test_readme_has_the_table_that_make_eval_makes PASSED [ 58%]
eval/test_table.py::test_readme_rows_experiment_configs_and_run_files_correspond_one_to_one PASSED [ 64%]
eval/test_table.py::test_table_values_are_the_same_in_two_new_processes_and_read_only_repository_files PASSED [ 70%]
eval/test_public_tool.py::test_evaluate_matches_public_tool PASSED       [ 76%]
eval/test_public_tool.py::test_baseline_run_file_matches_public_tool PASSED [ 82%]
search/test_queries_readme.py::test_file_not_listed_in_readme_is_reported PASSED [ 88%]
search/test_queries_readme.py::test_listed_file_that_does_not_exist_is_reported PASSED [ 94%]
search/test_queries_readme.py::test_queries_readme_matches_actual_files PASSED [100%]

============================== 17 passed in 2.41s ==============================
```

**전체 검사와 타입 검사**

0단계 검사 다음에 `make opensearch-stop`으로 서버를 내렸고(출력 「내렸다」), 이 절을 마지막으로 고친 뒤 서버가 내려간 상태에서 다시 실행했다.

```
$ make test typecheck
uv run pytest
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0
rootdir: <저장소>
configfile: pyproject.toml
testpaths: eval, corpus, search, checks
collected 48 items

eval/test_metrics.py .........                                           [ 18%]
eval/test_public_tool.py ..                                              [ 22%]
eval/test_run_file.py .......                                            [ 37%]
eval/test_table.py ...                                                   [ 43%]
corpus/test_data_counts.py ...                                           [ 50%]
corpus/test_subset.py .........                                          [ 68%]
search/test_index.py .                                                   [ 70%]
search/test_queries_readme.py ...                                        [ 77%]
search/test_run.py .                                                     [ 79%]
checks/test_public_text.py ..........                                    [100%]

============================== 48 passed in 3.29s ==============================
uv run mypy eval corpus search checks
Success: no issues found in 21 source files
```

**확인하지 못한 것과 기록해 둘 것**

- `make rebuild`는 원본 파일이 `~/.cache/search-ranking-lab/`에 옮겨져 있고 OpenSearch 배포본이 설치되어 있다고 가정한다. 원본을 내려받거나 배포본을 설치하는 일은 하지 않는다. 원본이 없는 곳에서 어떻게 끝나는지는 확인하지 못했다.
- 실제 `make rebuild`에서 중간 단계가 실패하는 경우는 확인하지 못했다. 실패하면 멈춘다는 것은 위의 임시 Makefile에서만 보았다.
- 서버가 이미 떠 있을 때 `make rebuild`가 그 서버를 그대로 쓰는 경로는 확인하지 못했다. 이번 실행은 서버가 내려간 상태에서 시작했다. `make opensearch-start`만 따로 실행했을 때 「이미 떠 있다」로 끝난 것은 이슈 #4의 기록에 있다.
- 다시 만들기 전 색인의 uuid는 서버가 내려가 있어서 확인하지 못했다.

**코드 검토에서 고친 것**

검토의 표준 축은 `CODING_STANDARDS.md`의 「출력」, 「잰 범위」, 「확인하지 못한 것」을 인용했다.

- 출력 없이 쓴 문장에 출력을 넣었다: dash에서 `time`의 형식이 다르다는 것(`make default`), 검색 결과 파일의 해시가 목록 파일의 값과 같다는 것(`jq`), `make rebuild`의 종료 코드를 낸 명령.
- 걸린 시간에 잰 범위(임시 N의 부분집합, OpenSearch 3.10.1, 이 PC에서 한 번)를 적었다. 실행 전후의 상태를 잰 명령이 손으로 실행한 것임을 밝혔다.
- 색인 줄에 uuid와 입력 해시를 적었다. 검사 3의 줄에 검사가 실제로 실행하는 범위를 적었다.
- 「확인하지 못한 것」에 이미 떠 있는 서버를 쓰는 경로와 다시 만들기 전 색인의 uuid를 더하고, 그 목록의 문장을 「확인하지 못했다」로 맞추었다.
- 검토는 `make rebuild`가 검색 결과 파일의 이름(`baseline.trec`)을 직접 적는다고 지적했다. `make search`도 기준선 하나만 만들고, 지금 고치면 위에 기록한 실행과 `Makefile`이 달라지므로 그대로 두었다. 검색 결과 파일이 늘어나는 단계에서 함께 고친다.
- 검토의 명세 축은 README의 「다시 돌리는 방법」에 `make rebuild`가 없다고 적었다. 이 이슈의 완료 조건에 없어서 고치지 않았다.

### 가상 환경 옮기기 (계획 4.1절 18번)

이슈 #9 전에 하기로 한 일이다. 프로젝트 폴더가 Windows 드라이브(`/mnt/d`, 9p)에 있어서 `uv`가 하드링크를 만들지 못하고 파일을 복사했다(이슈 #1의 기록: 패키지 11개에 36.62초).

**옮긴 방법**

가상 환경을 `~/.cache/search-ranking-lab/venv`에 새로 만들고, 저장소의 `.venv`를 그곳을 가리키는 심볼릭 링크로 바꾸었다. `uv run`은 Makefile 밖에서도 쓰이므로(커밋 훅 `.githooks/commit-msg`, 이슈 댓글을 검사하는 명령) 환경 변수(`UV_PROJECT_ENVIRONMENT`)를 곳곳에 넣는 대신 링크 하나로 모든 `uv run`이 같은 가상 환경을 쓰게 했다. 링크는 커밋되지 않으므로 커밋되는 파일에 개인 경로가 들어가지 않는다. 링크는 이 PC에서 한 번 만든 것이고, 저장소를 새로 받은 곳(CI 포함)에서는 `uv`가 저장소 안에 `.venv`를 만든다.

- 새 위치에 만드는 데 0.27초가 걸렸다(`time`의 real 값, 한 번 잰 값). 이번 설치는 패키지 15개이고, 이슈 #2에서 ir_measures와 그 의존성을 더해 이슈 #1의 11개보다 많다.

```
$ time UV_PROJECT_ENVIRONMENT=~/.cache/search-ranking-lab/venv uv sync
Using CPython 3.12.3 interpreter at: /usr/bin/python3
Creating virtual environment at: ~/.cache/search-ranking-lab/venv
Resolved 17 packages in 8ms
Installed 15 packages in 144ms
 + ast-serialize==0.13.1
 + iniconfig==2.3.1
 + ir-measures==0.4.3
 + librt==0.17.0
 + mypy==2.4.1
 + mypy-extensions==1.2.0
 + numpy==2.5.5
 + packaging==26.4
 + pathspec==1.1.1
 + pluggy==1.7.0
 + pygments==2.21.0
 + pytest==9.2.0
 + pytrec-eval-terrier==0.5.11
 + scipy==1.18.1
 + typing-extensions==4.16.0

real	0m0.273s
user	0m0.070s
sys	0m0.641s
```

- `.gitignore`의 `.venv/`를 `.venv`로 고쳤다. 끝에 `/`가 있는 패턴은 폴더에만 맞아서, 링크로 바꾼 `.venv`가 추적되지 않은 파일(`??`)로 나왔다. 고친 뒤에는 무시되는 파일(`!!`)로 나온다. `uv run`이 쓰는 가상 환경의 실제 경로가 새 위치인 것도 확인했다.

```
$ mv .venv .venv-old && ln -s ~/.cache/search-ranking-lab/venv .venv
$ ls -l .venv
lrwxrwxrwx .venv -> ~/.cache/search-ranking-lab/venv
$ git status --short --ignored .venv .venv-old
?? .venv
!! .venv-old/
$ uv run python -c "import sys; print(sys.prefix)"
<저장소>/.venv
$ git status --short --ignored .venv
!! .venv
$ uv run python -c "import os, sys, pytest; print(os.path.realpath(sys.prefix)); print(os.path.realpath(pytest.__file__))"
~/.cache/search-ranking-lab/venv
~/.cache/search-ranking-lab/venv/lib/python3.12/site-packages/pytest/__init__.py
```

**옮긴 뒤의 검사**

OpenSearch가 내려간 상태에서 실행했다. 옮기기 전의 가상 환경(231MB)은 이 검사가 통과한 뒤 지웠다.

```
$ time make test typecheck
uv run pytest
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0
rootdir: <저장소>
configfile: pyproject.toml
testpaths: eval, corpus, search, checks
collected 48 items

eval/test_metrics.py .........                                           [ 18%]
eval/test_public_tool.py ..                                              [ 22%]
eval/test_run_file.py .......                                            [ 37%]
eval/test_table.py ...                                                   [ 43%]
corpus/test_data_counts.py ...                                           [ 50%]
corpus/test_subset.py .........                                          [ 68%]
search/test_index.py .                                                   [ 70%]
search/test_queries_readme.py ...                                        [ 77%]
search/test_run.py .                                                     [ 79%]
checks/test_public_text.py ..........                                    [100%]

============================== 48 passed in 2.65s ==============================
uv run mypy eval corpus search checks
Success: no issues found in 21 source files

real	0m5.650s
user	0m3.155s
sys	0m0.704s
```

### 이슈 #9: CPU 임베딩 시간 측정, 임베딩 모델 선정, N 확정

**정한 것 (사용자, 2026-12-05)**

| 정할 것 | 고른 것 |
|---|---|
| 이슈 #9의 완료 조건 | 이슈 본문의 일곱 줄(후보 표, 고정 표본의 CPU 속도, N별 추정 표, dev 지표로 고르지 않음, k-NN 확인, 별도 의존성 묶음, 기록) |
| 속도를 잴 후보 | multilingual-e5-small, multilingual-e5-base, bge-m3, KURE-v1 |
| 임베딩 입력 | 제목 + 줄바꿈 + 본문. 기준선의 `contents` 필드와 같은 텍스트다(계획 4.1절 21번) |
| ONNX Runtime | 이번에 속도만 잰다. 결과 표의 전후 줄과 지표가 같은지의 비교는 이슈 #14에서 한다 |
| 임베딩 모델 | `intfloat/multilingual-e5-small`(아래 「추정과 결정」). 계획 4.1절 23번에 옮겼다 |
| N | 100,000. 0단계의 임시 값 그대로다. 계획 4.1절 3번에 옮겼다 |

**후보 모델**

이 절의 확인은 모두 저장소의 명령이 아니라 손으로 실행한 것이다(2026-12-05). 리비전과 라이선스는 Hugging Face API(`https://huggingface.co/api/models/<모델>`)의 `sha`와 `license:` 태그이고, 차원과 최대 토큰 수는 그 리비전의 `config.json`(`hidden_size`)과 `sentence_bert_config.json`(`max_seq_length`)에서 읽었다.

| 모델 | 리비전 | 라이선스 태그 | 파라미터 수 | 차원 | 최대 토큰 수 | 모델 카드에 적힌 학습 데이터와 MIRACL |
|---|---|---|---|---|---|---|
| `intfloat/multilingual-e5-small` | `614241f6` | MIT | 117,654,272 | 384 | 512 | 「Second stage: supervised fine-tuning」 표에 MIRACL(16개 언어, 40k)과 Mr. TyDi(11개 언어, 50k)가 있다 |
| `intfloat/multilingual-e5-base` | `d1287505` | MIT | 278,044,162 | 768 | 512 | 위와 같은 표에 같은 두 줄이 있다 |
| `BAAI/bge-m3` | `5617a9f6` | MIT | 567,754,752 | 1024 | 8192 | 카드는 MIRACL을 평가 결과("We update the MIRACL evaluation results of BGE-M3")와 감사의 말("Thanks to the authors of open-sourced datasets, including Miracl, MKQA, NarritiveQA, etc.")에 든다. 학습에 썼다는 문장은 카드에서 찾지 못했다. 논문은 확인하지 못했다 |
| `nlpai-lab/KURE-v1` | `713cb98d` | MIT | 567,754,752 | 1024 | 8192 | "Finetuned from model: BAAI/bge-m3". 학습 데이터는 "Korean query-document-hard_negative(5) data", "2,000,000 examples"라고만 적혀 있고 출처는 없다. MIRACL(`MIRACLRetrieval`)은 평가 데이터 목록에 있다 |

```
$ for m in intfloat/multilingual-e5-small intfloat/multilingual-e5-base BAAI/bge-m3 nlpai-lab/KURE-v1; do curl -s "https://huggingface.co/api/models/$m" | jq -c "{id, sha, license: ([.tags[] | select(startswith(\"license:\"))] | join(\",\")), params: .safetensors.total}"; done
{"id":"intfloat/multilingual-e5-small","sha":"614241f622f53c4eeff9890bdc4f31cfecc418b3","license":"license:mit","params":117654272}
{"id":"intfloat/multilingual-e5-base","sha":"d128750597153bb5987e10b1c3493a34e5a4502a","license":"license:mit","params":278044162}
{"id":"BAAI/bge-m3","sha":"5617a9f61b028005a4858fdac845db406aefb181","license":"license:mit","params":null}
{"id":"nlpai-lab/KURE-v1","sha":"713cb98d202144a8b153da9fe023a4304a7fd097","license":"license:mit","params":567754752}
$ for m in intfloat/multilingual-e5-small intfloat/multilingual-e5-base BAAI/bge-m3 nlpai-lab/KURE-v1; do r=$(curl -s "https://huggingface.co/api/models/$m" | jq -r .sha); printf '%s ' "$m"; curl -s "https://huggingface.co/$m/raw/$r/config.json" | jq -c '{arch: .architectures, hidden: .hidden_size, max_pos: .max_position_embeddings}' | tr -d '\n'; printf ' '; curl -s "https://huggingface.co/$m/raw/$r/sentence_bert_config.json" | jq -c '{max_seq_length}'; done
intfloat/multilingual-e5-small {"arch":["BertModel"],"hidden":384,"max_pos":512} {"max_seq_length":512}
intfloat/multilingual-e5-base {"arch":["XLMRobertaModel"],"hidden":768,"max_pos":514} {"max_seq_length":512}
BAAI/bge-m3 {"arch":["XLMRobertaModel"],"hidden":1024,"max_pos":8194} {"max_seq_length":8192}
nlpai-lab/KURE-v1 {"arch":["XLMRobertaModel"],"hidden":1024,"max_pos":8194} {"max_seq_length":8192}
$ curl -s https://huggingface.co/Alibaba-NLP/gte-multilingual-base/raw/main/config.json | jq -c "{arch: .architectures}"
{"arch":["GteModel","GteForTokenClassification"]}
$ f=$(ls ~/.cache/search-ranking-lab/huggingface/hub/models--BAAI--bge-m3/snapshots/9a0624b8*/model.safetensors); python3 -I -c '
import json, struct, sys, math
fh = open(sys.argv[1], "rb"); n = struct.unpack("<Q", fh.read(8))[0]; h = json.loads(fh.read(n))
print("파라미터 수", sum(math.prod(v["shape"]) for k, v in h.items() if k != "__metadata__"))' "$f"
파라미터 수 567754752
$ ls ~/.cache/search-ranking-lab/huggingface/hub/models--BAAI--bge-m3/snapshots/
5617a9f61b028005a4858fdac845db406aefb181
9a0624b896d81da7492a910ffa53731274b6cf3d
$ curl -s "https://huggingface.co/api/models/BAAI/bge-m3/refs?include_prs=1" | jq -c ".pullRequests[] | select(.targetCommit | startswith(\"9a0624b8\"))"
{"name":"130","ref":"refs/pr/130","targetCommit":"9a0624b896d81da7492a910ffa53731274b6cf3d"}
$ curl -s https://huggingface.co/api/models/BAAI/bge-m3/discussions/130 | jq -c "{num, title, status, isPullRequest, author: .author.name}"
{"num":130,"title":"Adding `safetensors` variant of this model","status":"open","isPullRequest":true,"author":"SFconvertbot"}
```

- bge-m3의 파라미터 수는 API가 주지 않아서(`params: null`), 받은 `model.safetensors`의 머리말에서 텐서 크기를 곱해 더했다. 고정한 리비전(`5617a9f6`)에는 `pytorch_model.bin`만 있고, transformers는 그 대신 열린 PR #130(작성자 `SFconvertbot`, 커밋 `9a0624b8`)의 `model.safetensors`를 받아 썼다. 그래서 bge-m3의 PyTorch 측정에 쓴 가중치는 고정한 리비전의 파일이 아니다. 고르지 않은 모델이어서 더 확인하지 않았다. 고른 e5-small은 고정한 리비전의 스냅숏 하나만 받았고, PyTorch는 그 안의 `model.safetensors`를, ONNX Runtime은 `onnx/model.onnx`를 썼다.

```
$ ls ~/.cache/search-ranking-lab/huggingface/hub/models--intfloat--multilingual-e5-small/snapshots/
614241f622f53c4eeff9890bdc4f31cfecc418b3
$ ls ~/.cache/search-ranking-lab/huggingface/hub/models--intfloat--multilingual-e5-small/snapshots/*/ ~/.cache/search-ranking-lab/huggingface/hub/models--intfloat--multilingual-e5-small/snapshots/*/onnx/
~/.cache/search-ranking-lab/huggingface/hub/models--intfloat--multilingual-e5-small/snapshots/614241f622f53c4eeff9890bdc4f31cfecc418b3/:
1_Pooling
README.md
config.json
model.safetensors
modules.json
onnx
sentence_bert_config.json
sentencepiece.bpe.model
special_tokens_map.json
tokenizer.json
tokenizer_config.json

~/.cache/search-ranking-lab/huggingface/hub/models--intfloat--multilingual-e5-small/snapshots/614241f622f53c4eeff9890bdc4f31cfecc418b3/onnx/:
config.json
model.onnx
```

- 원격 코드가 필요한 모델은 뺐다. `Alibaba-NLP/gte-multilingual-base`는 `config.json`의 구조가 `GteModel`이어서 transformers에 없는 코드를 받아 실행해야 한다(위 출력의 마지막 줄).
- 모델 카드에서 인용한 문장과 Mr. TyDi 표는 아래 명령으로 뽑았다. e5 카드는 문단 앞에 `passage: `, 질의 앞에 `query: `를 붙이라고 적는다. bge-m3와 KURE-v1에는 붙이지 않는다.

```
$ D=<임시 폴더>/dl-cards; for m in intfloat/multilingual-e5-small intfloat/multilingual-e5-base BAAI/bge-m3 nlpai-lab/KURE-v1 Alibaba-NLP/gte-multilingual-base; do curl -sL "https://huggingface.co/$m/raw/main/README.md" -o $D/$(echo $m | tr / _).md; done
$ grep -E "^\| (Model|multilingual-e5-(small|base)) " <임시 폴더>/dl-cards/intfloat_multilingual-e5-small.md | head -3
| Model                 | Avg MRR@10 |       | ar   | bn | en | fi | id | ja | ko | ru | sw   | te | th |
| multilingual-e5-small | 64.4       | | 71.5 | 66.3 | 54.5 | 57.7 | 63.2 | 55.4 | 54.3 | 60.8 | 65.4 | 89.1 | 70.1 |
| multilingual-e5-base  | 65.9       | | 72.3 | 65.0 | 58.5 | 60.8 | 64.9 | 56.6 | 55.8 | 62.7 | 69.0 | 86.6 | 72.7 |
$ grep -E "^\*\*Second stage\*\*|^\| \[(MIRACL|Mr. TyDi)\]" <임시 폴더>/dl-cards/intfloat_multilingual-e5-small.md | tr -s " "
**Second stage**: supervised fine-tuning
| [Mr. TyDi](https://huggingface.co/datasets/castorini/mr-tydi) | 11 languages | 50k |
| [MIRACL](https://huggingface.co/datasets/miracl/miracl) | 16 languages | 40k |
$ grep -o "Each input text should start with[^,]*, even for non-English texts\." <임시 폴더>/dl-cards/intfloat_multilingual-e5-small.md | head -1
Each input text should start with "query: " or "passage: ", even for non-English texts.
$ grep -o -i "Thanks to the authors of open-sourced datasets, including Miracl[^.]*\." <임시 폴더>/dl-cards/BAAI_bge-m3.md
Thanks to the authors of open-sourced datasets, including Miracl, MKQA, NarritiveQA, etc.
$ grep -E -o "Finetuned from model:\*\* \[[^]]*\]|Korean query-document-hard_negative\(5\) data|- [0-9,]+ examples|\[MIRACLRetrieval\]" <임시 폴더>/dl-cards/nlpai-lab_KURE-v1.md
Finetuned from model:** [BAAI/bge-m3]
Korean query-document-hard_negative(5) data
- 2,000,000 examples
[MIRACLRetrieval]
$ grep -E "^\| \[(MIRACL|Mr. TyDi)\]" <임시 폴더>/dl-cards/intfloat_multilingual-e5-base.md | tr -s " "
| [Mr. TyDi](https://huggingface.co/datasets/castorini/mr-tydi) | 11 languages | 50k |
| [MIRACL](https://huggingface.co/datasets/miracl/miracl) | 16 languages | 40k |
$ grep -o "We update the MIRACL evaluation results of BGE-M3" <임시 폴더>/dl-cards/BAAI_bge-m3.md
We update the MIRACL evaluation results of BGE-M3
$ grep -c -i "miracl" <임시 폴더>/dl-cards/BAAI_bge-m3.md
5
```

- e5 두 모델이 MIRACL로 학습했다는 것은 결과 표의 벡터 줄을 읽을 때 한계로 적어야 한다. README의 한계 문장은 벡터 검색의 줄을 만드는 이슈(#13)에서 쓴다.

**임베딩 의존성 묶음**

torch, sentence-transformers(ONNX Runtime을 쓰는 `onnx` 추가 기능 포함)를 새 묶음 `embed`에 넣었다(`uv add --group embed "sentence-transformers[onnx]" torch`). 기본 묶음(`dev`)이 아니므로 CI의 `make test`와 `make eval`은 이 묶음을 설치하지 않는다. torch는 `pyproject.toml`에 적은 CPU 전용 인덱스(`https://download.pytorch.org/whl/cpu`)에서 받아 `2.15.0+cpu`가 들어왔고, 잠금 파일에 `nvidia-*` 패키지가 없다. 아래 시험 실행(`--dry-run`)은 기본 묶음만 맞추면 `embed` 묶음의 35개 패키지가 빠진다는 것을 보인다. 이 PC의 가상 환경에는 `uv add`가 설치한 채로 남아 있다(`uv run`은 남는 패키지를 지우지 않는다).

```
$ uv sync --dry-run
Would use project environment at: .venv
Resolved 53 packages in 6ms
Found up-to-date lockfile at: uv.lock
Would uninstall 35 packages
 - certifi==2026.11.20
 - charset-normalizer==3.5.3
 - cloudpickle==3.1.3
 - filelock==4.3.3
...
$ uv sync --dry-run 2>&1 | grep -c "^ - "
35
$ uv sync --dry-run 2>&1 | grep -E "^ - (torch|sentence-transformers|onnxruntime)=="
 - onnxruntime==1.32.0
 - sentence-transformers==5.7.0
 - torch==2.15.0+cpu
$ grep -c '^name = "nvidia' uv.lock
0
```

`make typecheck`(mypy strict)는 `embed` 묶음의 라이브러리를 들여다보지 않게 했다(`pyproject.toml`의 `[[tool.mypy.overrides]]`). 그 라이브러리가 없는 CI와 있는 이 PC에서 같은 결과가 나오게 하려는 것이다. 그래서 `embed/speed.py`가 그 라이브러리를 부르는 부분은 타입 검사를 받지 않는다. CI와 같은 조건(기본 묶음만 설치한 새 가상 환경)에서도 검사와 타입 검사가 통과하는 것을 확인했다. 아래는 코드 검토의 지적을 고친 커밋(`e8a0c91`)에서 실행한 것이고, 확인에 쓴 가상 환경은 지웠다.

```
$ git log -1 --format=%h
e8a0c91
$ export UV_PROJECT_ENVIRONMENT=~/.cache/search-ranking-lab/tmp-ci-venv   # 기본 묶음만 설치되는 새 가상 환경
$ uv run python -c "import importlib.util as u; print([m for m in (\"torch\", \"sentence_transformers\", \"onnxruntime\") if u.find_spec(m)])"
[]
$ uv run pytest -q
..................................................                       [100%]
50 passed in 1.60s
$ uv run mypy eval corpus search checks embed
Success: no issues found in 24 source files
```

**측정 방법**

- `make embed-speed`(`embed/speed.py`)가 `embed/candidates.toml`의 후보를 차례로 잰다.
- 표본: 부분집합 파일에서 「시드:문단 ID」의 SHA-256이 작은 1,000문단을 고른다(시드 9, `corpus/subset.py`의 `select_passages`와 같은 규칙). 입력은 제목 + 줄바꿈 + 본문이고, e5 두 모델에는 앞에 `passage: `를 붙인다.
- 조건: 배치 32, 최대 512토큰(모든 모델에 같게 두었다), 스레드 12(PyTorch의 `torch.set_num_threads`, ONNX Runtime의 `intra_op_num_threads`). 이 PC의 물리 코어 수가 12다(계획 5절).
- 재는 시간: 모델을 불러오는 시간과 첫 배치(예열)는 빼고, 1,000문단 전체를 `encode`하는 시간만 잰다. 잘린 문단은 토큰 수가 512를 넘는 문단의 수다.
- ONNX Runtime: e5 두 모델은 저장소의 `onnx/model.onnx`(양자화하지 않은 파일)를 썼다. bge-m3와 KURE-v1은 설정 파일에 `onnx = "export"`로 적어, 불러올 때 optimum으로 ONNX를 내보내 썼다(아래 「막힌 곳」). 내보내는 시간은 재지 않았고, 내보낸 파일은 저장하지 않았다.
- 받은 모델 파일은 `~/.cache/search-ranking-lab/huggingface/`에 모두 12GB다. 고르지 않은 모델의 파일은 아직 지우지 않았다.

```
$ du -sh ~/.cache/search-ranking-lab/huggingface/hub/models--*
6.4G	~/.cache/search-ranking-lab/huggingface/hub/models--BAAI--bge-m3
2.1G	~/.cache/search-ranking-lab/huggingface/hub/models--intfloat--multilingual-e5-base
920M	~/.cache/search-ranking-lab/huggingface/hub/models--intfloat--multilingual-e5-small
2.2G	~/.cache/search-ranking-lab/huggingface/hub/models--nlpai-lab--KURE-v1
```

**측정 결과**

이 PC에서 실행한 출력이다. 추정 줄은 판정된 문단 12,601개 + N을 그 줄의 속도로 임베딩한다고 보고 나눈 값이고, `N=1,474,151`은 말뭉치 전체(1,486,752문단)다.

```
$ time make embed-speed; echo "종료 코드 $?"
uv run --group embed python -m embed.speed
표본 1000문단(시드 9), 배치 32, 최대 512토큰, 스레드 12
intfloat/multilingual-e5-small torch: 71.1문단/초 (14.1초), 384차원, 잘린 문단 9개
intfloat/multilingual-e5-small onnx: 105.6문단/초 (9.5초), 384차원, 잘린 문단 9개
intfloat/multilingual-e5-base torch: 22.9문단/초 (43.7초), 768차원, 잘린 문단 9개
intfloat/multilingual-e5-base onnx: 40.1문단/초 (25.0초), 768차원, 잘린 문단 9개
BAAI/bge-m3 torch: 6.7문단/초 (148.2초), 1024차원, 잘린 문단 8개
BAAI/bge-m3 onnx: 11.5문단/초 (86.8초), 1024차원, 잘린 문단 8개
nlpai-lab/KURE-v1 torch: 6.7문단/초 (149.8초), 1024차원, 잘린 문단 8개
nlpai-lab/KURE-v1 onnx: 11.4문단/초 (87.4초), 1024차원, 잘린 문단 8개

추정: (판정된 문단 12,601개 + N)을 위의 속도로 임베딩하는 시간과 벡터 크기
intfloat/multilingual-e5-small torch N=100,000: 112,601문단, 0.44시간, 벡터 0.17GB
intfloat/multilingual-e5-small torch N=200,000: 212,601문단, 0.83시간, 벡터 0.33GB
intfloat/multilingual-e5-small torch N=500,000: 512,601문단, 2.00시간, 벡터 0.79GB
intfloat/multilingual-e5-small torch N=1,000,000: 1,012,601문단, 3.95시간, 벡터 1.56GB
intfloat/multilingual-e5-small torch N=1,474,151: 1,486,752문단, 5.81시간, 벡터 2.28GB
intfloat/multilingual-e5-small onnx N=100,000: 112,601문단, 0.30시간, 벡터 0.17GB
intfloat/multilingual-e5-small onnx N=200,000: 212,601문단, 0.56시간, 벡터 0.33GB
intfloat/multilingual-e5-small onnx N=500,000: 512,601문단, 1.35시간, 벡터 0.79GB
intfloat/multilingual-e5-small onnx N=1,000,000: 1,012,601문단, 2.66시간, 벡터 1.56GB
intfloat/multilingual-e5-small onnx N=1,474,151: 1,486,752문단, 3.91시간, 벡터 2.28GB
intfloat/multilingual-e5-base torch N=100,000: 112,601문단, 1.37시간, 벡터 0.35GB
intfloat/multilingual-e5-base torch N=200,000: 212,601문단, 2.58시간, 벡터 0.65GB
intfloat/multilingual-e5-base torch N=500,000: 512,601문단, 6.22시간, 벡터 1.57GB
intfloat/multilingual-e5-base torch N=1,000,000: 1,012,601문단, 12.29시간, 벡터 3.11GB
intfloat/multilingual-e5-base torch N=1,474,151: 1,486,752문단, 18.05시간, 벡터 4.57GB
intfloat/multilingual-e5-base onnx N=100,000: 112,601문단, 0.78시간, 벡터 0.35GB
intfloat/multilingual-e5-base onnx N=200,000: 212,601문단, 1.47시간, 벡터 0.65GB
intfloat/multilingual-e5-base onnx N=500,000: 512,601문단, 3.55시간, 벡터 1.57GB
intfloat/multilingual-e5-base onnx N=1,000,000: 1,012,601문단, 7.02시간, 벡터 3.11GB
intfloat/multilingual-e5-base onnx N=1,474,151: 1,486,752문단, 10.31시간, 벡터 4.57GB
BAAI/bge-m3 torch N=100,000: 112,601문단, 4.63시간, 벡터 0.46GB
BAAI/bge-m3 torch N=200,000: 212,601문단, 8.75시간, 벡터 0.87GB
BAAI/bge-m3 torch N=500,000: 512,601문단, 21.10시간, 벡터 2.10GB
BAAI/bge-m3 torch N=1,000,000: 1,012,601문단, 41.68시간, 벡터 4.15GB
BAAI/bge-m3 torch N=1,474,151: 1,486,752문단, 61.19시간, 벡터 6.09GB
BAAI/bge-m3 onnx N=100,000: 112,601문단, 2.71시간, 벡터 0.46GB
BAAI/bge-m3 onnx N=200,000: 212,601문단, 5.13시간, 벡터 0.87GB
BAAI/bge-m3 onnx N=500,000: 512,601문단, 12.36시간, 벡터 2.10GB
BAAI/bge-m3 onnx N=1,000,000: 1,012,601문단, 24.41시간, 벡터 4.15GB
BAAI/bge-m3 onnx N=1,474,151: 1,486,752문단, 35.85시간, 벡터 6.09GB
nlpai-lab/KURE-v1 torch N=100,000: 112,601문단, 4.69시간, 벡터 0.46GB
nlpai-lab/KURE-v1 torch N=200,000: 212,601문단, 8.85시간, 벡터 0.87GB
nlpai-lab/KURE-v1 torch N=500,000: 512,601문단, 21.34시간, 벡터 2.10GB
nlpai-lab/KURE-v1 torch N=1,000,000: 1,012,601문단, 42.15시간, 벡터 4.15GB
nlpai-lab/KURE-v1 torch N=1,474,151: 1,486,752문단, 61.89시간, 벡터 6.09GB
nlpai-lab/KURE-v1 onnx N=100,000: 112,601문단, 2.73시간, 벡터 0.46GB
nlpai-lab/KURE-v1 onnx N=200,000: 212,601문단, 5.16시간, 벡터 0.87GB
nlpai-lab/KURE-v1 onnx N=500,000: 512,601문단, 12.44시간, 벡터 2.10GB
nlpai-lab/KURE-v1 onnx N=1,000,000: 1,012,601문단, 24.58시간, 벡터 4.15GB
nlpai-lab/KURE-v1 onnx N=1,474,151: 1,486,752문단, 36.09시간, 벡터 6.09GB
real	15m54.057s
user	112m9.874s
sys	5m17.049s
종료 코드 0
```

속도를 잰 횟수는 조합마다 다르다. e5 두 모델의 네 조합과 bge-m3의 PyTorch는 고치기 전의 첫 실행(아래 「막힌 곳」)에서도 쟀다. 그때 값은 69.1, 110.8, 22.2, 40.9, 6.5문단/초였고, 위 실행과의 차이는 조합마다 2 ~ 5%였다. bge-m3의 ONNX Runtime과 KURE-v1의 두 조합은 위 실행에서 한 번만 쟀다. 표와 계획에 적은 속도는 모두 위 실행(두 번째)의 값이다.

**추정과 결정**

N마다 한 번 임베딩하는 시간(ONNX Runtime, 위 출력의 추정 줄)과, 계획대로 앞으로 몇 번 임베딩하는지를 곱한 합을 보고 사용자가 모델과 N을 정했다. 임베딩 횟수는 추정이다.

- 벡터 줄(이슈 #13)에서 PyTorch로 한 번, ONNX 전후(이슈 #14)에서 ONNX Runtime으로 한 번 임베딩한다.
- 남은 여덟 단계(1, 2, 4, 8, 6, 5, 7, 3)는 끝날 때마다 `make rebuild`를 한 번 실행하고(계획 3절), 임베딩은 `make rebuild`로 다시 만든다(계획 4.1절 15번).
- `make rebuild`에서 PyTorch로도 임베딩하는지는 계획을 두 가지로 읽을 수 있다. 읽기 A: 1단계의 PyTorch 줄도 산출물이므로 매번 두 방식으로 만든다(PyTorch 9번, ONNX Runtime 9번). 읽기 B: 「그 뒤의 단계에서는 ONNX Runtime으로 고정한다」(계획 3절)를 따라 PyTorch는 1 · 2단계의 `make rebuild`까지만 쓴다(PyTorch 3번, ONNX Runtime 9번).

```
$ python3 -I <임시 폴더>/runs.py
[A: 모든 rebuild에서 두 방식] PyTorch 9번, ONNX Runtime 9번
  e5-small N=100,000: 약 6.6시간
  e5-small N=200,000: 약 12.5시간
  e5-small N=500,000: 약 30.2시간
  e5-base N=100,000: 약 19.3시간
  bge-m3 N=100,000: 약 66.5시간
[B: PyTorch는 1 · 2단계까지] PyTorch 3번, ONNX Runtime 9번
  e5-small N=100,000: 약 4.0시간
  e5-small N=200,000: 약 7.5시간
  e5-small N=500,000: 약 18.1시간
  e5-base N=100,000: 약 11.1시간
  bge-m3 N=100,000: 약 38.5시간
```

`runs.py`의 내용이다.

```python
# 임베딩 횟수에 따른 CPU 시간의 합(추정). 속도는 두 번째 make embed-speed의 출력이다.
rates = {"e5-small": (71.1, 105.6), "e5-base": (22.9, 40.1), "bge-m3": (6.7, 11.5)}
readings = {"A: 모든 rebuild에서 두 방식": (9, 9), "B: PyTorch는 1 · 2단계까지": (3, 9)}
for name, (torch_runs, onnx_runs) in readings.items():
    print(f"[{name}] PyTorch {torch_runs}번, ONNX Runtime {onnx_runs}번")
    for model, n in [("e5-small", 100_000), ("e5-small", 200_000), ("e5-small", 500_000), ("e5-base", 100_000), ("bge-m3", 100_000)]:
        torch_rate, onnx_rate = rates[model]
        passages = 12_601 + n
        hours = (torch_runs * passages / torch_rate + onnx_runs * passages / onnx_rate) / 3600
        print(f"  {model} N={n:,}: 약 {hours:.1f}시간")
```

| 모델 | N | 한 번(ONNX Runtime) | 벡터 크기 | 합(읽기 B ~ 읽기 A, 추정) |
|---|---|---|---|---|
| e5-small | 100,000 | 0.30시간 | 0.17GB | 약 4.0 ~ 6.6시간 |
| e5-small | 200,000 | 0.56시간 | 0.33GB | 약 7.5 ~ 12.5시간 |
| e5-small | 500,000 | 1.35시간 | 0.79GB | 약 18.1 ~ 30.2시간 |
| e5-small | 1,474,151 (말뭉치 전체) | 3.91시간 | 2.28GB | 계산하지 않았다 |
| e5-base | 100,000 | 0.78시간 | 0.35GB | 약 11.1 ~ 19.3시간 |
| bge-m3 | 100,000 | 2.71시간 | 0.46GB | 약 38.5 ~ 66.5시간 |

- 결정할 때 사용자에게 보인 합은 3단계를 빼고 PyTorch와 ONNX Runtime을 8번씩 센 값(e5-small N 100,000 약 6시간, N 500,000 약 27시간, e5-base 약 17시간, bge-m3 약 59시간)이었다. 코드 검토에서 3단계를 빠뜨린 것과 읽기 B를 지적받아 위처럼 고쳤고, 모델과 N 사이의 순서는 바뀌지 않았다.
- 모델은 dev 지표로 고르지 않았다(원칙 6). 근거는 위의 속도와 벡터 크기, 그리고 모델 카드의 Mr. TyDi 한국어 MRR@10이다. 카드의 「Benchmark Results on Mr. TyDi」 표에서 multilingual-e5-small은 54.3, multilingual-e5-base는 55.8이다. e5 두 모델은 카드의 지도 학습 데이터에 Mr. TyDi와 MIRACL이 모두 있다.
- 사용자는 multilingual-e5-small과 N = 100,000을 골랐다. N이 0단계의 임시 값과 같으므로 부분집합과 기준선을 다시 만들지 않는다. 이슈 #10에서는 결과 표와 설정 파일의 「임시」 표시를 지운다.

**k-NN 플러그인을 min 배포본에 설치할 수 있는지**

설치는 해 보지 않았고, 문서와 배포처만 손으로 확인했다(2026-12-05). 실제 설치와 기동은 이슈 #13에서 한다.

- OpenSearch 문서의 플러그인 쪽(`https://docs.opensearch.org/latest/install-and-configure/plugins/`)은 min 배포본에 묶음 플러그인이 없고 설치 방법 중 하나로 더할 수 있다고 적는다. 그 묶음 플러그인 표에 k-NN(`opensearch-knn`)이 있다. 설치 방법은 이름, zip 파일, Maven 좌표의 세 가지이고, Maven 좌표 방식은 `bin/opensearch-plugin install <groupId>:<artifactId>:<version>`이다.

```
$ curl -sL https://docs.opensearch.org/latest/install-and-configure/plugins/ -o <임시 폴더>/dl-docs/plugins.html
$ python3 -I quote.py <임시 폴더>/dl-docs/plugins.html   # 태그를 지운 본문에서 아래 세 문장으로 시작하는 곳을 잘라 출력한다
The following plugins are bundled with all OpenSearch distributions except for the minimal distribution. If you are using the minimal distribution, you can add these plugins by using one of the installation methods. Plugin name Re
There are three ways to install plugins using the opensearch-plugin tool: Install a plugin by name . Install a plugin from a zip file . Install a plugin using Maven coordinates . Installing 
Installing a plugin using Maven coordinates The opensearch-plugin install tool also allows you to specify Maven coordinates for available artifacts and versions hosted on Maven Central . The tool parses the Maven coordinates you provide and constructs a URL. As a result, the host must be able to connect directly to the Maven Central site. The plugin installation fails if you pass coordinates to a proxy or local repository. Usage bin/opensearch-plugin install <groupId>:<artifactId>:<version> copy Example response Se
k-NN 줄: k-NN opensearch-knn 1.0.0
```

`quote.py`는 받은 HTML에서 태그를 지우고 공백을 합친 뒤, 세 문장으로 시작하는 곳과 k-NN 줄을 잘라 출력한다(`<임시 폴더>/quote.py`, 저장소에 넣지 않았다).

- Maven Central에 `org.opensearch.plugin:opensearch-knn`의 `3.10.1.0` 판과 그 zip이 있다. 문서가 핵심 플러그인에 쓰라고 적은 주소 형식(`artifacts.opensearch.org/releases/plugins/<이름>/<판>/<이름>-<판>.zip`)으로는 k-NN의 zip이 없었다(HTTP 403). 같은 형식의 nori zip은 200이었다.

```
$ for u in https://artifacts.opensearch.org/releases/plugins/opensearch-knn/3.10.1.0/opensearch-knn-3.10.1.0.zip https://artifacts.opensearch.org/releases/plugins/analysis-nori/3.10.1/analysis-nori-3.10.1.zip; do curl -s -o /dev/null -w "%{http_code} $u\n" -I "$u"; done
403 https://artifacts.opensearch.org/releases/plugins/opensearch-knn/3.10.1.0/opensearch-knn-3.10.1.0.zip
200 https://artifacts.opensearch.org/releases/plugins/analysis-nori/3.10.1/analysis-nori-3.10.1.zip
$ curl -s https://repo1.maven.org/maven2/org/opensearch/plugin/opensearch-knn/maven-metadata.xml | grep -o "<version>3\.10[^<]*</version>"
<version>3.10.0.0</version>
<version>3.10.1.0</version>
$ curl -s https://repo1.maven.org/maven2/org/opensearch/plugin/opensearch-knn/3.10.1.0/ | grep -o "href=\"opensearch-knn-3.10.1.0.zip\""
href="opensearch-knn-3.10.1.0.zip"
```

- 같은 묶음 플러그인 표에 Learning to Rank(`opensearch-ltr`)와 Neural Search(`neural-search`)도 있다. 4단계와 RRF 결합에서 쓸 수 있는지는 확인하지 못했다.

**검사**

- `embed/test_speed.py`(2개): `estimate`의 계산을 손으로 계산한 값(1초에 10문단, 판정된 문단 12,601개, N 100,000 → 112,601문단, 3.12781시간, 172,955,136바이트)과 대조하고, `sample_texts`가 제목과 본문을 줄바꿈으로 잇고 같은 시드에서 같은 표본을, 다른 시드에서 다른 표본을 고르는지 본다. 모델을 실행하는 `measure`는 검사하지 않았고, 위의 실행 기록이 증거다.
- 구현하기 전에 본 실패의 출력이다.

```
$ uv run pytest embed/test_speed.py -q
E   ModuleNotFoundError: No module named 'embed.speed'
1 error in 0.20s
```

**막힌 곳**

처음 실행은 bge-m3의 ONNX Runtime 측정에서 멈추었고, KURE-v1은 재지 못했다. 아래는 그 출력의 처음과 끝이다.

```
$ time make embed-speed; echo "종료 코드 $?"
uv run --group embed python -m embed.speed
표본 1000문단(시드 9), 배치 32, 최대 512토큰, 스레드 12
intfloat/multilingual-e5-small torch: 69.1문단/초 (14.5초), 384차원, 잘린 문단 9개
intfloat/multilingual-e5-small onnx: 110.8문단/초 (9.0초), 384차원, 잘린 문단 9개
intfloat/multilingual-e5-base torch: 22.2문단/초 (45.1초), 768차원, 잘린 문단 9개
intfloat/multilingual-e5-base onnx: 40.9문단/초 (24.5초), 768차원, 잘린 문단 9개
BAAI/bge-m3 torch: 6.5문단/초 (153.4초), 1024차원, 잘린 문단 8개
...
  File "<저장소>/.venv/lib/python3.12/site-packages/optimum/onnxruntime/modeling.py", line 729, in forward
    last_hidden_state = model_outputs["last_hidden_state"]
KeyError: 'last_hidden_state'
make: *** [Makefile:36: embed-speed] Error 1

real	11m51.986s
종료 코드 2
```

bge-m3 저장소의 `onnx/model.onnx`는 풀링까지 한 출력을 낸다. sentence-transformers가 ONNX Runtime으로 모델을 불러올 때는 풀링 전의 출력(`last_hidden_state`)을 기대한다.

```
$ f=$(ls -d ~/.cache/search-ranking-lab/huggingface/hub/models--BAAI--bge-m3/snapshots/*/onnx/model.onnx) && uv run --group embed python -c "
import onnxruntime as ort, sys
s = ort.InferenceSession(sys.argv[1], providers=['CPUExecutionProvider'])
print('입력', [(i.name, i.shape) for i in s.get_inputs()])
print('출력', [(o.name, o.shape) for o in s.get_outputs()])
" "$f"
입력 [('input_ids', ['batch_size', 'sequence_length']), ('attention_mask', ['batch_size', 'sequence_length'])]
출력 [('token_embeddings', ['batch_size', 'sequence_length', 1024]), ('sentence_embedding', ['batch_size', 1024])]
```

그래서 bge-m3와 KURE-v1은 불러올 때 optimum으로 내보내게 바꾸고(`embed/candidates.toml`의 `onnx = "export"`), 처음부터 다시 실행했다(위 「측정 결과」). 두 번째 실행의 오류 출력에는 내보내기에 관한 경고(`TracerWarning`, 내보낸 모델을 저장하라는 안내)와 `torch_dtype`이 낡았다는 경고가 있었고, 실패는 없었다. 두 실행 모두에서 「Token indices sequence length is longer than the specified maximum sequence length」 경고가 되풀이되었다. 잘린 문단을 세려고 자르지 않은 토큰 수를 잴 때 나오는 경고이고, 임베딩은 512토큰에서 자른다.

**코드 검토에서 고친 것**

검토의 표준 축은 `CODING_STANDARDS.md`의 「출력」, 「잰 범위」, 「인용」, 「계획의 근거 칸」을 인용했다.

- 기록: 후보 표와 k-NN 확인과 파일 크기에 명령과 출력을 넣고, 손으로 실행한 확인이라고 밝혔다. 「최대 위치 수」(`max_position_embeddings`, 514와 8194)를 「최대 토큰 수」(`max_seq_length`, 512와 8192)로 바꾸었다. 속도를 잰 횟수를 조합마다 적었다. 임베딩 횟수에서 빠진 3단계를 넣고 읽기 B를 더했다. 추정 표에 벡터 크기와 말뭉치 전체의 줄을 넣었다. CI와 같은 조건의 검사와, 아래의 전체 검사를 넣었다.
- 계획: 4.1절 3번과 23번의 근거를 위의 값으로 고쳤고(속도를 잰 횟수, 임베딩 횟수, 라이선스는 API의 태그), 3절의 1단계 완료 기준에 N이 그대로여서 다시 계산하지 않는다고 적었다.
- 코드: `embed/speed.py`에서 실행되지 않는 분기(ONNX 파일이 없는 모델)와 쓰지 않는 결과 키(`threads`)를 지웠다. 판정된 문단의 수와 말뭉치의 문단 수를 상수 대신 `artifacts/subset.json`에서 읽게 했다. `HF_HOME`을 기본값으로만 두지 않고 늘 `~/.cache/search-ranking-lab/huggingface`로 정하게 했다(밖에서 정한 값이 있으면 모델이 저장소 밖의 다른 폴더로 갈 수 있었다). `pyproject.toml`의 주석을 설명하는 묶음 위로 옮겼다.
- 이 코드 변경은 측정한 뒤의 것이고, 고친 코드로 다시 재지는 않았다. 대신 `measure`를 정해진 값을 돌려주는 함수로 바꾸어 고치기 전과 고친 뒤의 `main`을 실행했고, 출력 51줄이 같았다. 고치기 전의 코드는 임시 폴더에 되살려 실행했다.

```
$ diff <임시 폴더>/stub_old.txt <임시 폴더>/stub_new.txt && echo "출력이 같다"
출력이 같다
$ head -3 <임시 폴더>/stub_new.txt
표본 1000문단(시드 9), 배치 32, 최대 512토큰, 스레드 12
intfloat/multilingual-e5-small torch: 7.3문단/초 (137.0초), 384차원, 잘린 문단 1개
intfloat/multilingual-e5-small onnx: 14.6문단/초 (68.5초), 384차원, 잘린 문단 2개
```

**확인하지 못한 것과 기록해 둘 것**

- ONNX Runtime과 PyTorch의 벡터가 같은지는 확인하지 못했다. 이슈 #14에서 결과 표의 지표로 비교한다.
- 속도는 표본 1,000문단으로 한두 번 잰 값이다. 스레드 수와 배치 크기를 바꾸어 보지 않았다.
- 모델의 검색 품질은 비교하지 않았다. 비교하려면 dev가 아닌 train 질의로 해야 한다(원칙 6).
- 모델 카드에 적히지 않은 학습 데이터(bge-m3의 논문, KURE-v1의 데이터 출처)는 확인하지 못했다.

**전체 검사와 타입 검사**

OpenSearch가 내려간 상태에서, 이 절을 마지막으로 고친 뒤 실행했다. `embed` 묶음이 설치된 이 PC의 가상 환경에서 실행한 것이고, 그 묶음이 없는 조건은 위 「임베딩 의존성 묶음」에 있다.

```
$ make test typecheck
uv run pytest
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0
rootdir: <저장소>
configfile: pyproject.toml
testpaths: eval, corpus, search, checks, embed
collected 50 items

eval/test_metrics.py .........                                           [ 18%]
eval/test_public_tool.py ..                                              [ 22%]
eval/test_run_file.py .......                                            [ 36%]
eval/test_table.py ...                                                   [ 42%]
corpus/test_data_counts.py ...                                           [ 48%]
corpus/test_subset.py .........                                          [ 66%]
search/test_index.py .                                                   [ 68%]
search/test_queries_readme.py ...                                        [ 74%]
search/test_run.py .                                                     [ 76%]
checks/test_public_text.py ..........                                    [ 96%]
embed/test_speed.py ..                                                   [100%]

============================== 50 passed in 1.45s ==============================
uv run mypy eval corpus search checks embed
Success: no issues found in 24 source files
```

### 이슈 #10: 확정된 N으로 부분집합과 기준선 다시 산출

이슈 #9에서 사용자가 N을 0단계의 임시 값과 같은 100,000으로 확정했다. 그래서 부분집합과 기준선을 다시 만들지 않았고(계획 4.1절 3번), 「임시」 표시만 지웠다. `make subset`, `make index`, `make search`, `make rebuild`는 실행하지 않았다.

**고친 것**

- `eval/experiments/baseline.toml`: 비고(`note = "임시 N = 100,000으로 잰 값"`)와 그 위의 주석을 지웠다. `make eval`로 README 결과 표의 기준선 줄을 다시 만들어 비고 칸이 비었다.
- `corpus/subset.toml`: 「지금 값은 임시 값이고 1단계에서 확정한다」라는 주석을 확정한 날짜와 이슈로 바꾸었다. 값(`n = 100000`, `seed = 2026`)은 그대로다.
- `README.md`: 결과 표 아래의 「N = 100,000은 임시 값이고, N을 확정하면 부분집합과 기준선을 다시 잰다」를 N과 부분집합의 크기(112,601문단), 설정 파일의 위치로 바꾸었다. 이 문장은 `make eval`이 다시 쓰는 범위 밖이어서 손으로 고쳤다.
- `docs/00-PLAN.md`: 4.1절 3번의 「이슈 #10에서 지운다」를 지웠다고 고쳤다. 3절 0단계 줄의 「임시 N으로 잰 값이라고 표시한다」 뒤에 이슈 #10에서 표시를 지웠다고 덧붙였다(코드 검토의 지적).
- `corpus/test_subset.py`: 검사의 주석에서 「N은 1단계에서 바뀐다」를 지웠다(코드 검토의 지적). 검사 자체는 N을 키울 때의 규칙(계획 4.1절 3번)을 보므로 그대로 두었다.
- 이 기록보다 앞선 절의 「임시 N」은 그때의 상태를 적은 것이어서 고치지 않았다.

**기준선이 N = 100,000의 부분집합에서 잰 것인지**

부분집합의 목록 파일에 적힌 N이 100,000이고, 기준선의 목록 파일이 입력으로 적은 부분집합 목록 파일의 해시와 검색 결과 파일의 해시가 지금 저장소의 파일과 같다. 두 목록 파일은 `corpus/subset.toml`과 `eval/experiments/baseline.toml`의 해시를 적지 않으므로, 이번에 고친 두 파일은 목록 파일과 산출물에 영향을 주지 않는다. `git diff --stat -- artifacts/`는 아무것도 내지 않았다.

```
$ sha256sum artifacts/subset.json artifacts/runs/baseline.trec
e849a3646c1bce46432f2318549a9169316dbb6b3583f1140598642c83c527f7  artifacts/subset.json
de30cdd5252f9e2770a3d1defe0703b8a65e6b423fa2e6aa5eb5640fe368d4a5  artifacts/runs/baseline.trec
$ grep -E '"sha256"|"artifacts/subset.json"' artifacts/runs/baseline.json
  "sha256": "de30cdd5252f9e2770a3d1defe0703b8a65e6b423fa2e6aa5eb5640fe368d4a5",
    "artifacts/subset.json": "e849a3646c1bce46432f2318549a9169316dbb6b3583f1140598642c83c527f7"
$ python3 -c "import json;print(json.load(open('artifacts/subset.json'))['n'])"
100000
$ grep -c toml artifacts/subset.json artifacts/runs/baseline.json
artifacts/subset.json:0
artifacts/runs/baseline.json:0
$ git diff --stat -- artifacts/ && echo "artifacts 변경 없음"
artifacts 변경 없음
```

**`make eval`**

두 번 실행했고, 두 번 모두 README의 해시가 같았다. 세 지표는 이슈 #6의 기록과 같고 비고 칸만 비었다.

```
$ make eval && sha256sum README.md && make eval && sha256sum README.md
uv run python -m eval.table
| 줄 | 설정 파일 | nDCG@10 | Recall@100 | MRR@10 | 비고 |
|---|---|---|---|---|---|
| BM25 기준선 (형태소 분석 없음) | [`eval/experiments/baseline.toml`](eval/experiments/baseline.toml) | 0.3401 | 0.6099 | 0.3871 |  |
cfcce12af861375a9abc2eb3a9c7c12c01fe8aeb8932f6d5c48b4ee20814bc5c  README.md
uv run python -m eval.table
| 줄 | 설정 파일 | nDCG@10 | Recall@100 | MRR@10 | 비고 |
|---|---|---|---|---|---|
| BM25 기준선 (형태소 분석 없음) | [`eval/experiments/baseline.toml`](eval/experiments/baseline.toml) | 0.3401 | 0.6099 | 0.3871 |  |
cfcce12af861375a9abc2eb3a9c7c12c01fe8aeb8932f6d5c48b4ee20814bc5c  README.md
```

**확인하지 못한 것**

- 원본에서 부분집합과 기준선을 다시 만들어 해시를 대조하지는 않았다. 위의 확인은 저장소 안의 목록 파일끼리 맞는지를 본 것이다. 원본에서 다시 만드는 기록은 이슈 #7에 있고, 1단계의 `make rebuild`는 이슈 #17에서 실행한다.
- 새 검사는 넣지 않았다. 비고가 없는 설정 파일로 표를 만드는 경로는 기존 검사(`eval/test_table.py`의 README 대조)가 지금의 설정 파일로 지난다(아래 「전체 검사와 타입 검사」의 `eval/test_table.py ...`).

**전체 검사와 타입 검사**

OpenSearch를 띄우지 않은 상태에서, 이 절의 다른 부분을 마지막으로 고친 뒤 실행했다.

```
$ make test typecheck
uv run pytest
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0
rootdir: <저장소>
configfile: pyproject.toml
testpaths: eval, corpus, search, checks, embed
collected 50 items

eval/test_metrics.py .........                                           [ 18%]
eval/test_public_tool.py ..                                              [ 22%]
eval/test_run_file.py .......                                            [ 36%]
eval/test_table.py ...                                                   [ 42%]
corpus/test_data_counts.py ...                                           [ 48%]
corpus/test_subset.py .........                                          [ 66%]
search/test_index.py .                                                   [ 68%]
search/test_queries_readme.py ...                                        [ 74%]
search/test_run.py .                                                     [ 76%]
checks/test_public_text.py ..........                                    [ 96%]
embed/test_speed.py ..                                                   [100%]

============================== 50 passed in 1.63s ==============================
uv run mypy eval corpus search checks embed
Success: no issues found in 24 source files
```

### 회고: 이슈 #10 세션

이슈 #10 세션의 회고(`/retro`)에서 사용자가 네 가지를 적용하도록 정했다(2026-12-05). 이 표의 세 줄과, 아래 「남은 1단계 티켓의 완료 조건」이다.

| 바꾼 것 | 하는 일 |
|---|---|
| `checks/test_log.py` | `docs/log.md`의 `### 이슈 #` 절마다 `$ make test`로 시작하는 줄이 있는지 검사한다. 이슈 #10 절에 마지막 `make test typecheck` 출력이 빠진 것을 코드 검토가 잡았는데, 이슈 #1부터 지켜 온 이 관례가 어디에도 적혀 있지 않았다. 그 출력이 절을 마지막으로 고친 뒤의 것인지는 검사하지 못한다. `CODING_STANDARDS.md`의 머리말과 계획 6절의 `checks/`에 이 검사를 적었다 |
| `AGENTS.md`, `docs/agents/issue-tracker.md` | 이슈를 읽는 첫 명령(`gh issue view 10`)이 아래 오류로 실패했다. `issue-tracker.md`의 `--json` 형식은 동작한다. 그 문서에 이 실패를 적고, `AGENTS.md`의 안내 줄을 「이슈를 읽고 쓸 때는 그 문서의 명령을 그대로 쓴다」로 바꾸었다 |
| `docs/00-PLAN.md` | 머리말의 `status: 계획 확정 (기획 인터뷰 완료, 구현 미착수)`을 지웠다. 0단계가 끝난 뒤에도 남아 있었다. 진행 상황은 이슈 목록에 있다 |

```
$ gh issue view 10
GraphQL: Projects (classic) is being deprecated in favor of the new Projects experience, see: https://github.blog/changelog/2024-05-23-sunset-notice-projects-classic/. (repository.issue.projectCards)
```

검사가 빠진 출력을 잡는지 확인했다. 지금의 기록에서 이슈 #10 절의 `$ make test typecheck`를 메모리에서만 지운 글을 검사 함수에 넣었고, 그 절이 나왔다. 절을 `#` 하나짜리 머리글에서도 끊으면 이슈 #9 절의 코드 블록에 있는 Python 주석(`# 임베딩 횟수에 따른 …`)에서 절이 끊겨, 출력이 있는 이슈 #9 절이 잘못 나왔다. 그래서 `##`와 `###`에서만 끊는다. 아래는 손으로 한 번 실행한 확인이고, 저장소에 넣은 것은 `checks/test_log.py`의 두 검사(작은 예제, 실제 기록)다.

```
$ PYTHONPATH=. uv run python <임시 폴더>/probe.py   # 위의 두 경우를 출력한다. 저장소에 넣지 않았다
#10 절에서 make test 줄을 지운 기록: ['### 이슈 #10: 확정된 N으로 부분집합과 기준선 다시 산출']
# 하나짜리 머리글에서도 끊으면: ['### 이슈 #9: CPU 임베딩 시간 측정, 임베딩 모델 선정, N 확정']
```

**남은 1단계 티켓의 완료 조건**

이슈 #10의 본문에 완료 조건이 없어서, 구현을 마친 뒤에 같은 세션이 조건을 쓰고 상자를 채웠다. GitHub의 수정 기록으로는 이슈 #9의 본문도 닫히기 1초 전에 고쳐졌다. 남은 1단계 티켓(#11 ~ #17)의 본문도 같은 자리표시였으므로, 구현하기 전에 조건을 정해 두었다. 이 세션이 초안을 쓰고 사용자가 승인했다(2026-12-05). 본문에 What to build와 완료 조건을 넣고, 라벨을 `needs-triage`에서 `ready-for-agent`로 바꾸었다.

- 사용자가 승인하며 정한 것: #15에서 결합하는 벡터 쪽 입력을 #13(PyTorch)에서 #14(ONNX Runtime)로 바꾸고, GitHub의 의존 관계도 #12 · #13에서 #12 · #14로 바꾸었다. 1 · 2단계 뒤에는 임베딩을 ONNX Runtime으로 고정하므로(계획 3절), 뒤의 단계가 이 결합 결과를 쓸 때 PyTorch 임베딩이 필요 없게 하려는 것이다. 이 근거는 초안을 쓰며 한 추론이다.
- 사용자가 더한 것: #13의 완료 조건에 「벡터 줄의 직전 줄은 기준선으로 두고 실험 설정 파일에 적는다」를 넣었다.
- 계획이 정하지 않아 초안이 고른 것: #11은 줄마다 비교할 직전 줄을 실험 설정 파일에 적는다. #14와 #16은 지연 시간을 `make eval`이 다시 쓰는 결과 표 밖의 별도 표에 둔다. RRF 상수의 값은 출처를 확인하지 못해서 #15에 숫자를 적지 않고 「기본값과 그 출처를 기록한다」로 썼다.
- 2단계 티켓(#18 ~ #24)의 본문은 아직 자리표시다.

본문 파일마다 `checks.public_text issue`를 통과한 뒤에 올렸다. 의존 관계는 데이터베이스 id로 바꾸었다(#14는 6770434510, #13은 6770433885).

```
$ for n in 11 12 13 14 15 16 17; do uv run python -m checks.public_text issue <임시 폴더>/tickets/$n.md && gh issue edit $n --body-file <임시 폴더>/tickets/$n.md --remove-label needs-triage --add-label ready-for-agent; done
https://github.com/procloudkim/2026-search-ranking-lab/issues/11
(… #12 ~ #16 …)
https://github.com/procloudkim/2026-search-ranking-lab/issues/17
$ gh api --method POST repos/procloudkim/2026-search-ranking-lab/issues/15/dependencies/blocked_by -F issue_id=6770434510 --jq '.number'
15
$ gh api --method DELETE repos/procloudkim/2026-search-ranking-lab/issues/15/dependencies/blocked_by/6770433885 --jq '.number'
15
```

GitHub에서 다시 받아 확인했다. 라벨과 의존 관계(원격 차단)는 아래와 같다. 받은 본문을 올린 파일과 앞뒤 공백을 빼고 비교했을 때 일곱 개 모두 같았다(받은 본문의 끝에 빈 줄이 하나 더 있다). 자리표시 본문이 남은 열린 이슈는 2단계의 일곱 개다.

```
#11 라벨 ready-for-agent, 원격 차단 6
#12 라벨 ready-for-agent, 원격 차단 10,11
#13 라벨 ready-for-agent, 원격 차단 10,11
#14 라벨 ready-for-agent, 원격 차단 13
#15 라벨 ready-for-agent, 원격 차단 12,14
#16 라벨 ready-for-agent, 원격 차단 15
#17 라벨 ready-for-agent, 원격 차단 14,16
#11 같음 / #12 같음 / #13 같음 / #14 같음 / #15 같음 / #16 같음 / #17 같음
$ gh issue list --state open --limit 40 --json number,body --jq '[.[] | select(.body|test("완료 조건은 앞 단계가 끝난 뒤")) | .number]'
[24,23,22,21,20,19,18]
```

**전체 검사와 타입 검사**

이 절을 쓴 뒤에 실행했다.

```
$ make test typecheck
uv run pytest
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0
rootdir: <저장소>
configfile: pyproject.toml
testpaths: eval, corpus, search, checks, embed
collected 52 items

eval/test_metrics.py .........                                           [ 17%]
eval/test_public_tool.py ..                                              [ 21%]
eval/test_run_file.py .......                                            [ 34%]
eval/test_table.py ...                                                   [ 40%]
corpus/test_data_counts.py ...                                           [ 46%]
corpus/test_subset.py .........                                          [ 63%]
search/test_index.py .                                                   [ 65%]
search/test_queries_readme.py ...                                        [ 71%]
search/test_run.py .                                                     [ 73%]
checks/test_log.py ..                                                    [ 76%]
checks/test_public_text.py ..........                                    [ 96%]
embed/test_speed.py ..                                                   [100%]

============================== 52 passed in 1.50s ==============================
uv run mypy eval corpus search checks embed
Success: no issues found in 25 source files
```

### 이슈 #11: 신뢰구간(paired bootstrap) 코드와 표의 두 칸 (검사 4)

**정한 것 (이 세션, 2026-12-05)**

티켓과 계획이 정하지 않은 값이어서 이 세션이 골랐다. 결과 표에 비교할 줄이 생기기 전에 정했으므로 dev의 차이를 보고 고른 값이 아니다(원칙 6).

| 정할 것 | 고른 것 |
|---|---|
| 재표본 수와 시드 | 10,000번, 시드 2026(부분집합의 시드와 같은 값). 두 값은 `eval/bootstrap.py`의 상수 `RESAMPLES`와 `SEED`에만 있다 |
| 구간을 내는 방법 | 백분위 방법. 재표본 평균 10,000개의 2.5% 분위수와 97.5% 분위수를 `statistics.quantiles`의 `inclusive` 방법(오름차순으로 놓은 값의 (10,000 - 1) × p 위치를 선형 보간)으로 낸다 |
| 평균 차이 | 질의별 차이 213개의 평균. 재표본 평균의 평균이 아니다. 차이는 그 줄의 값에서 비교하는 줄의 값을 뺀 것이다 |
| 난수 생성기 | 비교마다 같은 시드로 새로 만든다. 표에 줄이 늘어도 다른 줄의 구간이 바뀌지 않는다 |
| 하나를 뽑는 방법 | `int(random() × n)`번째. 처음에는 `random.choices`를 썼고, 코드 검토의 지적으로 바꾸었다(아래 「코드 검토에서 고친 것」) |
| 직전 줄을 적는 곳 | 실험 설정 파일의 `previous`에 비교할 설정 파일의 저장소 안 경로를 적는다. `previous`가 없는 설정 파일이 기준선이고 꼭 하나여야 한다. 이슈 #13의 벡터 줄처럼 직전 줄이 표에서 바로 위의 줄이 아닐 수 있어서, 표의 순서로 정하지 않았다 |
| 두 칸의 위치 | nDCG@10 칸 바로 뒤. 두 칸은 nDCG@10의 차이다 |

비교 한 번(질의 213개, 재표본 10,000번)에 이 PC에서 0.187초가 걸렸다. 기준선과, 기준선의 질의마다 순위를 뒤집은 결과를 비교해 한 번 잰 값이다. 한 줄마다 비교를 두 번 하므로, 줄이 늘면 `make eval`과 `make test`가 그만큼 길어진다.

```
$ uv run python -c "
import time
from eval.bootstrap import paired_bootstrap
from eval.test_bootstrap import baseline_and_reversed
after, before = baseline_and_reversed()
t = time.perf_counter(); r = paired_bootstrap(after, before); print(r, round(time.perf_counter() - t, 3), '초')
"
(0.32337981996502757, 0.2720955073680667, 0.3775124992880476) 0.187 초
```

**만든 것**

- `eval/bootstrap.py`: `paired_bootstrap(after, before)`가 같은 질의 순서로 놓은 두 줄의 질의별 값에서 (평균 차이, 95% 구간의 하한, 상한)을 낸다.
- `eval/table.py`: 설정 파일마다 질의별 nDCG@10을 질의 ID 순서로 모으고, 기준선이 아닌 줄마다 직전 줄(`previous`)과 기준선에 대해 `paired_bootstrap`을 부른다. 두 칸의 값은 `rows()`가 계산하므로, 두 프로세스에서 `rows()`의 값을 비교하는 기존 검사(검사 3)가 두 칸의 값도 비교한다. `previous`가 없는 설정 파일이 하나가 아니거나, `previous`가 다른 설정 파일의 경로가 아니면 멈춘다. 칸은 `+0.0123 [+0.0050, +0.0201]`처럼 부호와 소수 넷째 자리로 적고, 0으로 반올림되는 음수는 `+0.0000`으로 적는다. 기준선 줄의 두 칸은 비어 있다.
- `eval/experiments/baseline.toml`: `previous`가 없는 설정 파일이 기준선이라는 주석을 더했다.
- `README.md`: 결과 표 아래에 두 칸이 무엇인지 적은 줄을 더했다. 재표본 수는 적지 않고 `eval/bootstrap.py`를 가리킨다.
- `docs/00-PLAN.md` 6절의 `eval/`: `previous`와 `eval/bootstrap.py`를 더했다.

**실행한 명령과 출력**

OpenSearch를 내린 상태에서 `make eval`을 두 번 실행했다. 두 번 모두 README의 해시가 같았다. 지금 결과 표에는 기준선 한 줄뿐이어서 두 칸이 비어 있다. 값이 든 칸은 이슈 #12의 줄부터 생긴다.

```
$ make opensearch-status
응답하지 않는다: http://127.0.0.1:9200
make: *** [Makefile:54: opensearch-status] Error 1
$ make eval && sha256sum README.md && make eval > /dev/null && sha256sum README.md
uv run python -m eval.table
| 줄 | 설정 파일 | nDCG@10 | 직전 줄과의 차이 [95% 구간] | 기준선과의 차이 [95% 구간] | Recall@100 | MRR@10 | 비고 |
|---|---|---|---|---|---|---|---|
| BM25 기준선 (형태소 분석 없음) | [`eval/experiments/baseline.toml`](eval/experiments/baseline.toml) | 0.3401 |  |  | 0.6099 | 0.3871 |  |
4616689216db06e0e664857d1d145801e7e553e1c128f48ef1aff280af67d84c  README.md
4616689216db06e0e664857d1d145801e7e553e1c128f48ef1aff280af67d84c  README.md
```

표의 값을 계산하는 동안 연 파일은 이슈 #6의 기록과 같은 세 개다. 두 칸을 계산하는 코드는 파일을 더 읽지 않는다. 다만 지금은 기준선 줄뿐이어서 `paired_bootstrap`이 불리지 않은 상태에서 센 것이다.

```
$ uv run python -c "from eval.test_table import _rows_in_new_process; print(*_rows_in_new_process(\"1\")[\"events\"], sep=\"\\n\")"
['open', '<저장소>/data/miracl-ko-dev/qrels.miracl-v1.0-ko-dev.tsv']
['open', '<저장소>/eval/experiments/baseline.toml']
['open', '<저장소>/artifacts/runs/baseline.trec']
```

**검사가 보는 것**

`eval/test_bootstrap.py`(완료 조건 2):

- `test_identical_results_give_zero_difference_and_zero_interval`: 두 줄의 값이 같으면 (0.0, 0.0, 0.0)이다.
- `test_equal_differences_give_that_value_as_difference_and_both_ends`: 모든 질의의 차이가 0.25이면 (0.25, 0.25, 0.25)다. 0.25는 이진수로 정확히 나타나서 합과 나눗셈과 분위수의 보간에서 오차가 생기지 않으므로 `==`로 비교한다.
- `test_same_seed_gives_same_values_twice`: 두 번 계산한 값이 같다. 사이에 전역 난수 상태를 바꾼다.
- `test_two_queries_with_differences_one_and_zero`: 완료 조건에 없는 예제다. 위의 세 검사는 구간의 양 끝을 평균 차이로 내는 잘못된 구현도 통과하므로 넣었다. 질의 두 개의 차이가 1과 0이면 재표본 평균은 0, 0.5, 1이고 확률은 1/4, 1/2, 1/4다. 그래서 2.5% 분위수는 0, 97.5% 분위수는 1이다(손으로 따진 값).
- `test_real_baseline_against_reversed_rankings`: 기준선의 검색 결과와, 질의마다 그 순위를 뒤집은 결과를 비교한다. 질의가 213개이고, 하한 < 평균 차이 < 상한이다.
- `test_same_values_in_two_processes_with_different_hash_seeds`(검사 3): 위의 비교를 문자열의 해시 시드가 1과 2인 두 프로세스에서 하고 출력이 같은지 본다.

`eval/test_table.py`(완료 조건 3):

- `test_difference_columns_compare_with_the_previous_row_in_the_config_and_with_the_baseline`: 임시 폴더를 저장소로 삼아 설정 파일 세 개를 둔다. 기준선(`1-baseline.toml`), 기준선과 같은 검색 결과이고 직전 줄이 셋째 줄인 줄(`2-same.toml`), 순위를 뒤집은 결과이고 직전 줄이 기준선인 줄(`3-reversed.toml`)이다. 머리글과, 줄마다 두 칸의 글자를 본다. 둘째 줄의 직전 줄을 바로 위의 줄이 아닌 셋째 줄로 두어, 표의 순서로 직전 줄을 정하는 구현을 잡는다. 기댓값의 구간 숫자는 구현이 낸 값을 옮긴 것이다. 그 숫자가 맞는지는 `eval/test_bootstrap.py`가 보고, 이 검사는 어느 줄과 비교해 어느 칸에 적는지를 본다.
- `test_wrong_previous_stops_the_table`: `previous`가 없는 설정 파일이 둘일 때, `previous`가 없는 파일을 가리킬 때, 자기 자신을 가리킬 때 멈춘다.
- `test_differences_that_round_to_zero_are_written_without_a_minus_sign`: 손으로 만든 줄 하나로, 0으로 반올림되는 음수가 `+0.0000`으로 적히는지 본다.

구현하기 전에 본 실패의 출력이다. 표 검사의 설정 파일은 이때 `baseline.toml`, `reversed.toml`, `same.toml`이었고, 셋째 줄의 직전 줄이 바로 위의 줄이었다. 아래의 일부러 망가뜨린 경우를 생각하다가 그 구성으로는 표의 순서로 정하는 구현을 잡지 못한다는 것을 알고 지금의 구성으로 바꾸었다.

```
$ uv run pytest eval/test_bootstrap.py -q 2>&1 | grep -E "^E |error"
E   ModuleNotFoundError: No module named 'eval.bootstrap'
!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
1 error in 0.19s
$ uv run pytest eval/test_table.py -q 2>&1 | grep -E "^E  +|^FAILED|passed|failed" | head -20
E       AssertionError: assert '| 줄 | 설정 파일 ...MRR@10 | 비고 |' == '| 줄 | 설정 파일 ...MRR@10 | 비고 |'
E         
E         - | 줄 | 설정 파일 | nDCG@10 | 직전 줄과의 차이 [95% 구간] | 기준선과의 차이 [95% 구간] | Recall@100 | MRR@10 | 비고 |
E         + | 줄 | 설정 파일 | nDCG@10 | Recall@100 | MRR@10 | 비고 |
E       Failed: DID NOT RAISE SystemExit
E       Failed: DID NOT RAISE SystemExit
E       Failed: DID NOT RAISE SystemExit
FAILED eval/test_table.py::test_difference_columns_compare_with_the_previous_row_in_the_config_and_with_the_baseline
FAILED eval/test_table.py::test_wrong_previous_stops_the_table[two rows without previous]
FAILED eval/test_table.py::test_wrong_previous_stops_the_table[unknown previous]
FAILED eval/test_table.py::test_wrong_previous_stops_the_table[previous is itself]
4 failed, 3 passed in 1.07s
```

`eval/test_bootstrap.py`의 첫 검사 뒤에 `paired_bootstrap`을 다 썼으므로, 나머지 검사는 처음부터 통과했다. 그래서 구현을 한 군데씩 망가뜨려 `eval/` 검사를 돌리는 스크립트로, 검사가 잘못된 구현을 잡는지 확인했다. 스크립트는 경우마다 파일을 고치고 검사를 돌린 뒤 원래 내용으로 되돌리며, 저장소에 넣지 않았다. 아래는 코드 검토를 반영한 최종 코드에서 실행한 출력이다. 열두 경우를 모두 잡았고, 끝난 뒤 두 파일의 해시가 실행하기 전과 같았다.

```
$ sha256sum eval/bootstrap.py eval/table.py > <임시 폴더>/before.sha && uv run python <임시 폴더>/mutate.py && sha256sum -c <임시 폴더>/before.sha && uv run pytest eval -q 2>&1 | tail -1
(구간의 양 끝을 평균 차이로 낸다)
  test_two_queries_with_differences_one_and_zero
  test_real_baseline_against_reversed_rankings
  test_difference_columns_compare_with_the_previous_row_in_the_config_and_with_the_baseline
  3 failed, 29 passed in 3.46s
(시드 없이 난수 생성기를 만든다)
  test_same_seed_gives_same_values_twice
  test_same_values_in_two_processes_with_different_hash_seeds
  test_difference_columns_compare_with_the_previous_row_in_the_config_and_with_the_baseline
  3 failed, 29 passed in 3.15s
(난수 생성기를 모든 비교가 함께 쓴다)
  test_same_seed_gives_same_values_twice
  test_difference_columns_compare_with_the_previous_row_in_the_config_and_with_the_baseline
  2 failed, 30 passed in 3.40s
(차이의 부호를 뒤집는다)
  test_equal_differences_give_that_value_as_difference_and_both_ends
  test_two_queries_with_differences_one_and_zero
  test_difference_columns_compare_with_the_previous_row_in_the_config_and_with_the_baseline
  3 failed, 29 passed in 3.23s
(직전 줄 칸에 기준선과의 차이를 넣는다)
  test_difference_columns_compare_with_the_previous_row_in_the_config_and_with_the_baseline
  1 failed, 31 passed in 3.58s
(previous 대신 바로 위의 줄과 비교한다)
  test_difference_columns_compare_with_the_previous_row_in_the_config_and_with_the_baseline
  1 failed, 31 passed in 3.25s
(두 칸의 순서를 바꾼다)
  test_difference_columns_compare_with_the_previous_row_in_the_config_and_with_the_baseline
  test_differences_that_round_to_zero_are_written_without_a_minus_sign
  2 failed, 30 passed in 3.66s
(기준선이 하나인지 보지 않는다)
  test_wrong_previous_stops_the_table[two rows without previous]
  1 failed, 31 passed in 3.20s
(previous가 있는 설정 파일인지 보지 않는다)
  test_wrong_previous_stops_the_table[unknown previous]
  1 failed, 31 passed in 3.44s
(previous가 자기 자신인지 보지 않는다)
  test_wrong_previous_stops_the_table[previous is itself]
  1 failed, 31 passed in 3.52s
(-0.0을 0.0으로 바꾸지 않는다)
  test_differences_that_round_to_zero_are_written_without_a_minus_sign
  1 failed, 31 passed in 3.49s
(질의별 값을 질의 ID 순서 대신 집합을 도는 순서로 놓는다)
  test_difference_columns_compare_with_the_previous_row_in_the_config_and_with_the_baseline
  1 failed, 31 passed in 3.20s
eval/bootstrap.py: OK
eval/table.py: OK
32 passed in 3.43s
```

마지막 경우(집합을 도는 순서)는 한 프로세스 안에서는 두 줄이 같은 순서로 놓여 짝이 맞는다. 그래도 재표본추출은 위치로 뽑으므로 구간이 달라지고, 표 검사에 옮겨 둔 구간 숫자와 맞지 않아 실패했다.

**코드 검토에서 고친 것**

검토의 표준 축과 명세 축을 따로 실행했다. 표준 축은 문서화된 기준을 어긴 곳이 없다고 했고, 명세 축은 구현이 틀려 보이는 곳을 찾지 못했다고 했다. 명세 축은 분위수를 (10,000 - 1) × p 위치에서 직접 보간해 따로 계산한 값이 구현의 값과 끝자리까지 같았다고 적었다. 고친 것은 아래와 같다.

- 재표본추출을 `random.choices` 대신 `int(random() × n)`번째를 고르는 방식으로 바꾸었다(명세 축). Python 3.12 문서(https://docs.python.org/3.12/library/random.html 의 「Notes on Reproducibility」, 이 세션에서 받은 판은 3.12.16)는 판 사이에 바뀌지 않는다고 보장하는 것을 두 가지만 적는다: "If a new seeding method is added, then a backward compatible seeder will be offered." "The generator's `random()` method will continue to produce the same sequence when the compatible seeder is given the same seed." `choices`는 그 앞 문장 "Most of the random module's algorithms and seeding functions are subject to change across Python versions"에 해당한다. CI는 Python의 판을 고정하지 않으므로, 보장된 `random()`만 쓰게 했다. 저장소에 `.python-version` 파일이 없고, CI 설정에 Python의 판을 정하는 입력이 없으며, `pyproject.toml`은 `requires-python = ">=3.12"`만 적는다.

```
$ ls -a | grep -c python-version
0
$ grep -n "python" .github/workflows/check.yml pyproject.toml
pyproject.toml:5:requires-python = ">=3.12"
```

이 PC(Python 3.12.3)에서는 바꾸기 전과 뒤의 값이 끝자리까지 같았다. 아래는 바꾸기 전, `eval/test_bootstrap.py`를 쓴 직후에 같은 비교를 한 출력이다. 바꾼 뒤의 출력은 위 「정한 것」의 시간 측정에 있다. 표 검사에 옮겨 둔 구간 숫자도 바꾸기 전과 뒤에 모두 통과했다. 다른 Python 판에서는 실행해 보지 않았다.

```
$ uv run python -c "from eval.test_bootstrap import *; print(paired_bootstrap(*baseline_and_reversed()))"
(0.32337981996502757, 0.2720955073680667, 0.3775124992880476)
```
- README에 「10,000번」을 직접 적었던 것을 빼고 `eval/bootstrap.py`를 가리키게 했다. 상수를 바꾸면 README의 숫자가 낡아도 잡을 검사가 없다(두 축 모두 지적). 「백분위 방법」을 더했다(표준 축).
- `rows()`의 이름 없는 삼중 튜플과 중첩 컴프리헨션을, 설정 파일 경로를 키로 하는 질의별 nDCG@10 사전과 평범한 반복문으로 바꾸었다(표준 축). 형(type) 이름 `Interval`을 `Difference`로, 함수 이름 `_difference`를 `_difference_cell`로 바꾸었다. 평균 차이도 담는 형이고, 차이를 계산하지 않고 칸의 글자를 만드는 함수이기 때문이다.
- `eval/test_table.py`의 머리말에 이슈 #11과 검사 4를 더했다. 자식 프로세스 코드의 `import *`를 이름을 하나씩 부르는 import로 바꾸었다.
- 고치지 않은 것: 순위를 뒤집은 결과를 만드는 코드가 두 검사 파일에 따로 있고, 해시 시드를 바꿔 프로세스를 두 번 실행하는 코드가 이슈 #6의 검사와 모양이 같다(표준 축). 검사 파일마다 혼자 읽히게 두었다. `previous`가 서로를 가리키는 순환(가 → 나, 나 → 가)은 거부하지 않는다(표준 축). 존재하는 다른 줄을 잘못 가리키는 실수도 잡을 수 없으므로, 순환만 따로 막지 않았다.

**확인하지 못한 것**

- 실제 결과 표에서 값이 든 두 칸은 아직 없다. 값이 든 칸은 임시 폴더의 설정 파일로 만든 표 검사에서만 보았다. 완료 조건 4의 「두 번 실행해도 두 칸의 값이 같다」는 실제 표에서는 빈 칸끼리 비교한 것이다. 값이 든 칸을 두 프로세스에서 비교한 것은 `paired_bootstrap` 단위의 검사다. 표 단위에서는 표 검사가 이전 프로세스에서 옮겨 적은 구간 숫자를 대조하는 것이 그 역할을 한다. 이슈 #12에서 줄이 생기면 기존의 두 프로세스 검사가 `rows()`의 두 칸 값도 비교한다.
- 구간이 실제로 95%를 덮는지(포함 확률)는 확인하지 않았다. 다른 구현(예: SciPy의 bootstrap)과 값을 대조하지도 않았다. 확인한 것은 손으로 따질 수 있는 예제와, 명세 축이 직접 보간해 계산한 분위수다.
- 다른 Python 판에서 같은 값이 나오는지는 실행해 보지 않았다(위의 문서 인용이 근거다).
- 표의 차이 칸은 반올림하기 전의 값끼리 뺀 것이어서, 표에 적힌 두 nDCG@10을 빼서 얻은 값과 끝자리가 다를 수 있다.

**전체 검사와 타입 검사**

OpenSearch를 띄우지 않은 상태에서, 이 절의 다른 부분을 마지막으로 고친 뒤 실행했다.

```
$ make test typecheck
uv run pytest
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0
rootdir: <저장소>
configfile: pyproject.toml
testpaths: eval, corpus, search, checks, embed
collected 63 items

eval/test_bootstrap.py ......                                            [  9%]
eval/test_metrics.py .........                                           [ 23%]
eval/test_public_tool.py ..                                              [ 26%]
eval/test_run_file.py .......                                            [ 38%]
eval/test_table.py ........                                              [ 50%]
corpus/test_data_counts.py ...                                           [ 55%]
corpus/test_subset.py .........                                          [ 69%]
search/test_index.py .                                                   [ 71%]
search/test_queries_readme.py ...                                        [ 76%]
search/test_run.py .                                                     [ 77%]
checks/test_log.py ..                                                    [ 80%]
checks/test_public_text.py ..........                                    [ 96%]
embed/test_speed.py ..                                                   [100%]

============================== 63 passed in 4.19s ==============================
uv run mypy eval corpus search checks embed
Success: no issues found in 27 source files
```

### 회고: 이슈 #11 세션

이슈 #11 세션의 회고(`/retro`)에서 세 가지를 제안했고, 사용자가 모두 적용하도록 정했다(2026-12-05). 이슈를 닫는 방법은 두 안(Makefile 대상과 허용 규칙 하나, 사용자가 직접 실행) 가운데 사용자가 앞의 것을 골랐다.

| 바꾼 것 | 하는 일 |
|---|---|
| `docs/00-PLAN.md` 9절 4번, `CODING_STANDARDS.md` | 이 세션은 `docs/log.md`의 이슈 #11 절을 쓰기 전에 코드 검토를 실행했다. 표준 축 검토자는 검토 기준이 작업 기록과 계획 4절에 적용되는데 이번 변경은 둘 다 건드리지 않는다고 적고 넘어갔다. 커밋(e486cee) 뒤의 점검에서 이 절의 문장 세 개가 나왔다. 명세 축 검토자의 보고(CI가 Python의 판을 고정하지 않는다)를 확인하지 않고 옮긴 문장, 코드를 고치기 전에 받은 출력(표를 계산하며 연 파일), 명령 없이 옮긴 값(`random.choices`로 낸 구간)이다. 앞의 것과 뒤의 것에는 커밋 22db6ab에서 명령과 출력을 붙였다. 연 파일의 목록은 고친 코드에서 다시 받았는데 세 줄이 같아서 고치지 않았다. 세 문장은 모두 검토가 끝난 뒤에 쓰거나 받은 것이어서, 절을 먼저 쓰는 것만으로는 잡히지 않는다. 그래서 9절 4번에 「`docs/log.md`의 절까지 쓴 뒤 검토한다」와 「검토의 지적을 반영했으면 반영하기 전에 받은 출력을 다시 받고 표준 축 하나로 작업 기록의 변경을 다시 검토한다」를 넣었다. 검토 기준에는 「검토하는 변경에 그 이슈의 절이 없으면 첫 지적으로 적는다」를 넣었다 |
| `Makefile`의 `close-issue`, `docs/agents/issue-tracker.md`, 로컬 설정 | 완료 조건 5의 닫는 명령(`uv run python -m checks.public_text issue … && gh issue comment 11 … && gh issue close 11`)을 auto 모드의 권한 분류기가 거부했다. 이 PC에는 허용 규칙이 하나도 없었다(아래 「규칙과 설정」). 이제 이슈는 `make close-issue`로 닫는다. 이 대상은 인자를 받지 않고 `~/.cache/search-ranking-lab/close-issue/`의 세 파일(번호, 본문, 댓글)을 읽는다. 두 글을 공개 글 검사에 넣고, 본문이 지금의 본문과 상자의 채움 말고도 다르면 멈춘 뒤, 본문을 바꾸고 댓글을 달고 닫고 세 파일을 지운다. 허용 규칙은 커밋되지 않는 `.claude/settings.local.json`(전역 git ignore에 들어 있다)에 `Bash(make close-issue)` 하나만 있다 |
| `AGENTS.md` | 이 세션의 첫 이슈 읽기 명령(`gh issue view 11 --comments`)이 이슈 #10 세션과 같은 오류로 실패했다. 이슈 #10의 회고에서 안내 줄을 「그 문서의 명령을 그대로 쓴다」로 바꾸었는데, 이 세션은 그 문서를 읽는 명령과 같은 줄에서 이슈를 읽었다. 그래서 읽는 명령 자체를 `AGENTS.md`에 적었다 |

거부와 실패의 출력이다. 분류기의 거부는 도구가 낸 첫 줄만 옮겼다.

```
$ uv run python -m checks.public_text issue <임시 폴더>/close-11.md && gh issue comment 11 --body-file <임시 폴더>/close-11.md && gh issue close 11
Permission for this action was denied by the Claude Code auto mode classifier. Reason: [Destructive or Unwanted Actions].
$ gh issue view 11 --comments
GraphQL: Projects (classic) is being deprecated in favor of the new Projects experience, see: https://github.blog/changelog/2024-05-23-sunset-notice-projects-classic/. (repository.issue.projectCards)
```

**규칙과 설정**

전역 설정의 권한은 auto 모드 하나뿐이고 허용 규칙이 없다. 저장소에는 이 세션 전에 `.claude/` 폴더가 없었고, 로컬 설정 파일은 이 세션에서 만들었다. 그 파일은 전역 git ignore에 걸려 커밋되지 않는다.

```
$ python3 -c "import json, pathlib; print(json.loads((pathlib.Path.home() / '.claude/settings.json').read_text()).get('permissions'))"
{'defaultMode': 'auto'}
$ jq -c '.permissions' .claude/settings.local.json
{"allow":["Bash(make close-issue)"]}
$ git check-ignore -v .claude/settings.local.json
~/.config/git/ignore:1:**/.claude/settings.local.json	.claude/settings.local.json
```

**허용 규칙을 인자 없는 한 명령으로 좁힌 이유**

사용자가 처음 고른 안은 `Bash(make close-issue:*)`였다. 이 규칙은 뒤에 붙는 인자를 모두 허용하는데, make는 인자만으로 다른 명령을 실행할 수 있다. 아래는 GNU Make 4.3에서 빈 Makefile(`-f /dev/null`)에 인자로 대상을 넣어 실행한 출력이다. 그래서 인자를 받지 않는 정확한 규칙으로 좁히고, 이슈 번호와 두 글은 파일로 받게 했다. 번호 파일도 숫자만 받는다.

```
$ make --version | head -1
GNU Make 4.3
$ make -f /dev/null --eval='x: ; @echo make 인자로 넣은 명령이 실행됨' x
make 인자로 넣은 명령이 실행됨
```

Claude Code의 권한 문서(https://code.claude.com/docs/en/permissions, https://code.claude.com/docs/en/permission-modes)에서 근거로 삼은 내용이다. 이 세션의 서브에이전트가 문서를 읽고 옮긴 것이며, 직접 받지는 않았다.

- 이어 붙인 명령: "Every subcommand must be allowed for a compound command to run without a prompt"
- auto 모드와 허용 규칙: 허용 · 확인 · 거부 규칙에 맞는 호출은 문서가 든 예외(보호된 경로에 쓰기 등)를 빼고 분류기를 거치지 않고 바로 결정된다. 서브에이전트가 옮긴 문장에 괄호로 말을 끼워 넣어서, 원문 그대로가 아니므로 풀어 적었다.

**`make close-issue`가 원격을 바꾸기 전에 멈추는지**

세 파일을 잘못 둔 세 경우를 실행했다. 세 경우 모두 원격을 바꾸기 전에 멈추었고, 이슈 #11은 열린 채로 상자가 비어 있었다. 본문 파일은 `gh issue view 11 --json body --jq .body`로 받은 본문에서 상자 다섯 개를 채운 것이고, 댓글 파일은 공개 글 검사를 통과한 닫는 댓글이다.

```
(number에 "11; echo 끼워넣은 명령이 실행됨"을 적었다)
$ make close-issue; echo "종료 코드 $?"
number에는 이슈 번호만 적는다: 11; echo 끼워넣은 명령이 실행됨
make: *** [Makefile:86: close-issue] Error 1
종료 코드 2
(number에 11을 적고, body.md 끝에 줄 하나를 더했다)
$ make close-issue; echo "종료 코드 $?"
18a19,20
> 
> - 본문에 몰래 더한 줄
body.md가 #11의 본문과 상자의 채움 말고도 다르다
make: *** [Makefile:86: close-issue] Error 1
종료 코드 2
(body.md를 되돌리고 number를 지웠다)
$ make close-issue; echo "종료 코드 $?"
cat: ~/.cache/search-ranking-lab/close-issue/number: No such file or directory
make: *** [Makefile:86: close-issue] Error 1
종료 코드 2
$ gh issue view 11 --json state,body --jq '.state, ([.body | split("\n")[] | select(startswith("- ["))] | map(.[0:5]) | join(" "))'
OPEN
- [ ] - [ ] - [ ] - [ ] - [ ]
```

그 뒤 number에 11을 다시 적고 이슈 #11을 닫았다. 상자 다섯 개가 채워졌고, 댓글이 하나 달렸으며, 세 파일이 지워졌다.

```
$ make close-issue; echo "종료 코드 $?"
https://github.com/procloudkim/2026-search-ranking-lab/issues/11
https://github.com/procloudkim/2026-search-ranking-lab/issues/11#issuecomment-7436276163
✓ Closed issue #11 ([1단계] 신뢰구간(paired bootstrap) 코드와 표의 두 칸 (검사 4))
종료 코드 0
$ ls -A ~/.cache/search-ranking-lab/close-issue | wc -l
0
$ gh issue view 11 --json state,body,comments --jq '.state, ([.body | split("\n")[] | select(startswith("- ["))] | map(.[0:5]) | join(" ")), (.comments | length)'
CLOSED
- [x] - [x] - [x] - [x] - [x]
1
```

**확인하지 못한 것과 하지 않은 것**

- 허용 규칙이 실제로 적용되었는지는 구별하지 못했다. 위의 실행에서 `make close-issue`는 거부되지 않았지만, 규칙이 적용된 것인지 분류기가 통과시킨 것인지는 출력으로 알 수 없다. 세션을 시작할 때 `.claude/` 폴더가 없었으므로 설정 파일의 변경을 이 세션이 읽지 않았을 수 있다. 다음 이슈 세션에서 처음으로 확인된다.
- 본문 비교는 줄 머리의 `- [x]`를 `- [ ]`로 바꾼 뒤 빈 줄의 차이를 무시하고(`diff -B`) 비교한다. 위에서 확인한 것은 줄을 더한 경우 하나다. 상자 칸 안에서 글자를 바꾸는 경우는 실행해 보지 않았다.
- 댓글을 단 뒤 닫기가 실패하면 세 파일이 남는다. 그 상태에서 다시 실행하면 댓글이 한 번 더 달린다.
- 이 PC의 `gh`는 2.45.0이다. 더 새 판에서는 `--json` 없는 `gh issue view`가 실패하지 않을 수도 있지만 확인하지 못했다. `gh`를 올리는 것은 사용자가 정한다.
- 제안하지 않은 것: 구현 뒤에 쓴 검사가 잘못된 구현을 잡는지 보려고 구현을 일부러 망가뜨리는 스크립트를, 이슈 #6에 이어 이 세션도 저장소 밖에 임시로 만들었다. 저장소에 도구로 넣으면 설명해야 할 코드가 늘어서(원칙 7) 넣지 않았다. 작업 기록 검사(`checks/test_log.py`)는 절을 쓰는 도중에 실패한다(`$ make test` 줄을 먼저 적어야 한다). 실패 메시지가 절의 머리글을 알려 주어 바로 고칠 수 있었다.

```
$ gh --version | head -1
gh version 2.45.0 (2025-07-18 Ubuntu 2.45.0-1ubuntu0.3)
```

**전체 검사와 타입 검사**

이 절을 쓴 뒤에 실행했다.

```
$ make test typecheck
uv run pytest
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0
rootdir: <저장소>
configfile: pyproject.toml
testpaths: eval, corpus, search, checks, embed
collected 63 items

eval/test_bootstrap.py ......                                            [  9%]
eval/test_metrics.py .........                                           [ 23%]
eval/test_public_tool.py ..                                              [ 26%]
eval/test_run_file.py .......                                            [ 38%]
eval/test_table.py ........                                              [ 50%]
corpus/test_data_counts.py ...                                           [ 55%]
corpus/test_subset.py .........                                          [ 69%]
search/test_index.py .                                                   [ 71%]
search/test_queries_readme.py ...                                        [ 76%]
search/test_run.py .                                                     [ 77%]
checks/test_log.py ..                                                    [ 80%]
checks/test_public_text.py ..........                                    [ 96%]
embed/test_speed.py ..                                                   [100%]

============================== 63 passed in 3.80s ==============================
uv run mypy eval corpus search checks embed
Success: no issues found in 27 source files
```

### 이슈 #12: nori 키워드 검색 한 줄

**정한 것 (이 세션, 2026-12-05)**

티켓과 계획이 정하지 않은 것이어서 이 세션이 골랐다(원칙 6). nori 색인은 아래 설정 하나로만 만들었고, 다른 nori 설정(분해 방식, 품사 목록)으로 색인을 만들거나 검색하지 않았다. 이 표의 처음 판은 nori 색인을 만들기 전에 적었고, 코드 검토 뒤에 두 줄(`make rebuild`, 검사를 둘 곳)을 고쳤다. 이 순서는 이 세션의 작업 순서이고, 출력으로 보일 수는 없다.

| 정할 것 | 고른 것 |
|---|---|
| 분석기 | nori 플러그인이 등록한 `nori` 분석기를 이름으로 쓴다. 색인 설정 파일에 분석기의 설정(`analysis`)을 적지 않으므로, 분해 방식과 품사 필터 등은 플러그인의 기본값이다(아래 「nori 분석기의 기본값」). 기본값이 아닌 값은 쓰지 않았다 |
| 분석기를 바꾸는 필드 | `title`, `text`, `contents` 세 필드 모두. 검색하는 필드는 `contents` 하나이지만, 분석기를 한 변수로 보고 기준선 설정 파일의 `standard`를 모두 `nori`로 바꾸었다. 다른 값(샤드 1개, 복제본 0개, `copy_to`, BM25 기본값)은 기준선과 같다 |
| 검색 질의 파일 | `queries/opensearch/search/nori.json`. 내용은 기준선의 검색 질의 파일과 같다. `search.run`이 이 파일의 이름으로 색인과 결과 파일의 이름을 정하므로 따로 두었다. `match`는 검색하는 필드의 분석기로 질의문을 나누므로, 같은 질의가 nori 색인에서는 nori로 나뉜다 |
| 명령 | `make index search INDEX=nori`. Makefile의 `index`와 `search`가 색인 이름 `INDEX`(기본값 `baseline`)를 받는다. 처음에는 변수 이름을 `NAME`으로 하려 했으나, 이 PC의 셸에 같은 이름의 환경 변수가 있었다. 그래서 다른 이름을 쓰고 `:=`로 정해, 환경 변수가 값을 덮어쓰지 못하게 했다(아래 「명령의 이름」) |
| `make rebuild` | 이 이슈에서는 nori를 넣지 않는다. 1단계의 산출물을 모두 다시 만들게 하는 것은 이슈 #17이 할 일이다(그 이슈의 What to build). 명령줄에서 `INDEX`를 주어도 안쪽 make에는 기준선을 준다(아래 「코드 검토에서 고친 것」) |
| 결과 표의 줄 | `eval/experiments/nori.toml`. 줄 이름은 「BM25 + nori 형태소 분석」이고, 직전 줄(`previous`)은 기준선이다 |
| 검사를 둘 곳 | 이 티켓은 `ready-for-agent`여서 사용자에게 묻지 않았다. 기존 검사 가운데 두 개(목록 파일 대조, 공개 평가 도구와의 대조)는 nori 파일에도 적용되게 고쳤고, 두 개(`queries/README.md` 대조, 결과 표의 1:1 대응)는 고치지 않아도 nori 파일에 적용된다. 「기준선과 분석기만 다르다」를 보는 검사 하나를 더했다(아래 「검사가 보는 것」) |

**nori 분석기의 기본값**

색인 설정 파일은 세 필드에 `"analyzer": "nori"`만 적고 `analysis`를 적지 않는다. 이 이름의 분석기가 무엇을 하는지 원문에서 확인했다. 받은 파일은 OpenSearch 저장소의 `3.10.1` 태그(커밋 `8f41a7a09efd`, 이슈 #5 기록의 커밋과 같다)와 Lucene 저장소의 `releases/lucene/10.6.0` 태그(커밋 `4ae946e5a9b9`)의 것이다. 이 PC에 설치된 플러그인은 `analysis-nori` 3.10.1이고, 그 폴더에 `lucene-analysis-nori-10.6.0.jar`가 있다.

```
$ grep -E '^(name|version|opensearch.version)=' ~/.cache/search-ranking-lab/opensearch/opensearch-3.10.1/plugins/analysis-nori/plugin-descriptor.properties
version=3.10.1
name=analysis-nori
opensearch.version=3.10.1
$ ls ~/.cache/search-ranking-lab/opensearch/opensearch-3.10.1/plugins/analysis-nori/*.jar | xargs -n1 basename
analysis-nori-3.10.1.jar
lucene-analysis-nori-10.6.0.jar
```

- OpenSearch의 `plugins/analysis-nori/src/main/java/org/opensearch/index/analysis/NoriAnalyzerProvider.java`가 설정에서 분해 방식과 품사 목록을 읽고, 없으면 Lucene의 기본값을 쓴다: `final Set<POS.Tag> stopTags = tagList != null ? resolvePOSList(tagList) : KoreanPartOfSpeechStopFilter.DEFAULT_STOP_TAGS;`, `analyzer = new KoreanAnalyzer(userDictionary, mode, stopTags, false);`. 마지막 인자의 이름은 Lucene의 `lucene/analysis/nori/src/java/org/apache/lucene/analysis/ko/KoreanAnalyzer.java`에서 `outputUnknownUnigrams`이고, 그 파일의 설명은 "If true outputs unigrams for unknown words."다.
- 분해 방식: 같은 폴더의 `NoriTokenizerFactory.java`(OpenSearch)가 `KoreanTokenizer.DecompoundMode mode = KoreanTokenizer.DEFAULT_DECOMPOUND;`로 시작하고 `decompound_mode` 설정이 있을 때만 바꾼다. Lucene의 `lucene/analysis/nori/src/java/org/apache/lucene/analysis/ko/KoreanTokenizer.java`에 `public static final DecompoundMode DEFAULT_DECOMPOUND = DecompoundMode.DISCARD;`가 있고, 같은 파일은 `DISCARD`를 "Decompose compounds and discards the original form (default)."라고 설명한다.
- 품사 필터: Lucene의 `lucene/analysis/nori/src/java/org/apache/lucene/analysis/ko/KoreanPartOfSpeechStopFilter.java`의 `DEFAULT_STOP_TAGS`는 `EnumSet.of(`로 30개 품사를 든다: EP, EF, EC, ETN, ETM, IC, JKS, JKC, JKG, JKO, JKB, JKV, JKQ, JX, JC, MAG, MAJ, MM, SP, SSC, SSO, SC, SE, XPN, XSA, XSN, XSV, UNA, NA, VSV. J로 시작하는 태그는 조사이고 E로 시작하는 태그는 어미로 보인다(태그 이름으로 본 추론이다. 태그의 설명은 옮기지 않았다).
- 분석 과정: Lucene의 `lucene/analysis/nori/src/java/org/apache/lucene/analysis/ko/KoreanAnalyzer.java`의 `createComponents`는 토크나이저 뒤에 필터 셋을 차례로 놓는다: `new KoreanTokenizer(DEFAULT_TOKEN_ATTRIBUTE_FACTORY, userDict, mode, outputUnknownUnigrams);`, `TokenStream stream = new KoreanPartOfSpeechStopFilter(tokenizer, stopTags);`, `stream = new KoreanReadingFormFilter(stream);`, `stream = new LowerCaseFilter(stream);`.

이름만 적은 분석기를 OpenSearch가 빈 설정으로 만드는지는 원문에서 따라가지 않았다. 대신 nori 색인의 `contents` 필드와, 토크나이저와 필터 셋을 설정 없이 나열한 분석 과정(`nori_tokenizer`, `nori_part_of_speech`, `nori_readingform`, `lowercase`)에 dev 질의 213개를 넣어 토큰과 위치를 비교했다. 213개가 모두 같았다. 비교가 차이를 잡는지 보려고 품사 필터를 뺀 과정과도 비교했고, 213개가 모두 달랐다. 이 비교는 저장소 밖의 아래 스크립트로 손으로 실행한 것이다. 아래 출력은 코드 검토를 반영한 뒤에 다시 받은 것이다.

```
$ cat <임시 폴더>/analyze_check.py
"""nori 색인의 contents 필드와, 설정 없이 나열한 분석 과정이 dev 질의를 같은 토큰과 위치로 나누는지 본다.
인자로 필터 목록을 주면 그 목록으로 비교한다(차이를 잡는지 보는 용도)."""
import json
import sys

from search.index import request
from search.run import TOPICS, read_topics

filters = sys.argv[1].split(",") if len(sys.argv) > 1 else ["nori_part_of_speech", "nori_readingform", "lowercase"]


def tokens(body: dict) -> list[tuple[str, int]]:
    response = request("POST", "/nori/_analyze", json.dumps(body).encode())
    return [(token["token"], token["position"]) for token in response["tokens"]]


topics = read_topics(TOPICS)
differ = [
    query for query, text in topics.items()
    if tokens({"field": "contents", "text": text}) != tokens({"tokenizer": "nori_tokenizer", "filter": filters, "text": text})
]
print(f"필터 {filters}: 질의 {len(topics)}개 가운데 토큰이나 위치가 다른 질의 {len(differ)}개")
$ PYTHONPATH=. uv run python <임시 폴더>/analyze_check.py
필터 ['nori_part_of_speech', 'nori_readingform', 'lowercase']: 질의 213개 가운데 토큰이나 위치가 다른 질의 0개
$ PYTHONPATH=. uv run python <임시 폴더>/analyze_check.py nori_readingform,lowercase
필터 ['nori_readingform', 'lowercase']: 질의 213개 가운데 토큰이나 위치가 다른 질의 213개
```

계획 5절(150번째 줄)은 기획 때의 분석을 이렇게 적는다: 「「룩셈부르크의 수도는 어디인가?」를 `룩셈부르크 / 의 / 수도 / 는 / 어디 / 이 / ㄴ가`로 분석했다」. nori 색인의 `contents` 필드는 네 토큰을 낸다. 토크나이저만 쓰면 일곱 토큰이 나오고 낱말의 순서가 5절과 같으므로, 5절은 품사 필터 없이 토크나이저만으로 분석한 것으로 보인다(추론이다. 5절의 분석 설정은 기록에 없다). 마지막 토큰의 첫 글자는 받침 자모(U+11AB)로 나왔고, 5절은 「ㄴ」으로 적었다.

```
$ curl -s -H 'Content-Type: application/json' http://127.0.0.1:9200/nori/_analyze -d '{"field":"contents","text":"룩셈부르크의 수도는 어디인가?"}' | jq -c '[.tokens[].token]'
["룩셈부르크","수도","어디","이"]
$ curl -s -H 'Content-Type: application/json' http://127.0.0.1:9200/nori/_analyze -d '{"tokenizer":"nori_tokenizer","text":"룩셈부르크의 수도는 어디인가?"}' | jq -c '[.tokens[].token]'
["룩셈부르크","의","수도","는","어디","이","ᆫ가"]
```

남은 「이」는 긍정 지정사(VCP)로 분석되었고, VCP는 위의 기본 품사 목록에 없다. 아래는 같은 요청에 `explain`을 더해 품사를 본 출력이다.

```
$ curl -s -H 'Content-Type: application/json' http://127.0.0.1:9200/nori/_analyze -d '{"field":"contents","text":"룩셈부르크의 수도는 어디인가?","explain":true}' | jq -c '.detail.analyzer.tokens[] | {token, posType, leftPOS}'
{"token":"룩셈부르크","posType":"MORPHEME","leftPOS":"NNP(Proper Noun)"}
{"token":"수도","posType":"MORPHEME","leftPOS":"NNG(General Noun)"}
{"token":"어디","posType":"MORPHEME","leftPOS":"NP(Pronoun)"}
{"token":"이","posType":"MORPHEME","leftPOS":"VCP(Positive designator)"}
```

**만든 것**

- `queries/opensearch/index/nori.json`: 기준선의 색인 설정 파일에서 `title`, `text`, `contents`의 분석기만 `nori`로 바꾸었다.
- `queries/opensearch/search/nori.json`: 기준선의 검색 질의 파일과 내용이 같다.
- `Makefile`: `index`와 `search`가 `INDEX`(기본값 `baseline`)를 받는다. 두 명령의 동작은 이름 말고는 그대로다. `search/index.py`와 `search/run.py`는 이미 파일 이름으로 색인과 결과 파일의 이름을 정하므로, 머리말의 설명만 고쳤다.
- `artifacts/runs/nori.trec`과 `artifacts/runs/nori.json`: nori의 검색 결과 파일과 목록 파일. 목록 파일의 형식은 기준선과 같다(입력 해시, OpenSearch와 Lucene의 판).
- `eval/experiments/nori.toml`과 README 결과 표의 nori 줄, 결과 표 아래에 nori 줄을 설명한 문장 하나.
- `queries/README.md`의 두 줄, 계획 6절의 `search/`와 `artifacts/`.
- 검사(아래 「검사가 보는 것」).

**명령의 이름**

이 PC의 셸에는 `NAME`이라는 환경 변수가 있다. 값은 옮기지 않았다. make에서 `?=`로 정한 변수는 같은 이름의 환경 변수가 있으면 그 값을 쓰고, `:=`로 정한 변수는 명령줄에서 준 값만 받는다. 아래는 표준 입력으로 준 작은 Makefile로 이 PC의 GNU Make 4.3에서 본 출력이다. 그래서 변수 이름을 `INDEX`로 하고 `:=`로 정했다.

```
$ make --version | head -1
GNU Make 4.3
$ printenv NAME >/dev/null && echo "NAME이 환경 변수로 있다"
NAME이 환경 변수로 있다
$ printf 'X ?= baseline\nall: ; @echo "?= 로 정함: $(X)"\n' | X=nori make -s -f -
?= 로 정함: nori
$ printf 'X := baseline\nall: ; @echo ":= 로 정함: $(X)"\n' | X=nori make -s -f -
:= 로 정함: baseline
$ printf 'X := baseline\nall: ; @echo ":= 로 정하고 명령줄에서 줌: $(X)"\n' | make -s -f - X=nori
:= 로 정하고 명령줄에서 줌: nori
```

아래는 고친 Makefile에서, 같은 이름의 환경 변수를 주고 실행해도 기준선이 되는 것을 본 출력이다(`make -n`은 명령을 실행하지 않고 보여 준다).

```
$ make -n index search && make -n index search INDEX=nori && INDEX=nori make -n index
uv run python -m search.index queries/opensearch/index/baseline.json
uv run python -m search.run queries/opensearch/search/baseline.json
uv run python -m search.index queries/opensearch/index/nori.json
uv run python -m search.run queries/opensearch/search/nori.json
uv run python -m search.index queries/opensearch/index/baseline.json
```

**실행한 명령과 출력**

OpenSearch를 띄운 직후에는 기준선 색인이 `red`였고, 색인을 만들기 전에 다시 보았을 때 `green`이었다. 색인을 만든 뒤 매핑이 설정 파일과 같은지 보았고(`make search`도 검색 전에 이것을 확인한다), 검색했다.

```
$ make opensearch-start && make opensearch-status
떴다: http://127.0.0.1:9200
{
  "status" : "red",
  "number_of_nodes" : 1,
  "unassigned_shards" : 1
}
health status index    pri rep docs.count store.size
red    open   baseline   1   0                      
$ make opensearch-status
{
  "status" : "green",
  "number_of_nodes" : 1,
  "unassigned_shards" : 0
}
health status index    pri rep docs.count store.size
green  open   baseline   1   0     112601     93.7mb
$ make index INDEX=nori
uv run python -m search.index queries/opensearch/index/nori.json
색인 nori: 문서 112,601개, 샤드 1개, 복제본 0개, 색인을 만들고 넣고 새로 고치는 데 40.8초
$ curl -s http://127.0.0.1:9200/nori/_mapping | jq -c '.nori.mappings'
{"dynamic":"strict","properties":{"contents":{"type":"text","analyzer":"nori"},"docid":{"type":"keyword"},"text":{"type":"text","copy_to":["contents"],"analyzer":"nori"},"title":{"type":"text","copy_to":["contents"],"analyzer":"nori"}}}
$ time make search INDEX=nori
uv run python -m search.run queries/opensearch/search/nori.json
검색 결과 nori: 질의 213개, 결과가 100건보다 적은 질의 1개 (결과가 없는 질의 []), 검색 0.6초

real	0m1.125s
$ cat artifacts/runs/nori.json
{
  "output": "artifacts/runs/nori.trec",
  "sha256": "f93237ad620765bb509dcc986308f51a6f9024851fa885ea015d81006c12c64e",
  "opensearch": {
    "version": "3.10.1",
    "lucene": "10.6.0"
  },
  "inputs": {
    "data/miracl-ko-dev/topics.miracl-v1.0-ko-dev.tsv": "a365552cfc997a8915e948a3b5994883f641e7c3f12b6af87bbfaf89729e32a8",
    "queries/opensearch/index/nori.json": "54503ddfe0e10826830a6e9ec59b1a965afbedcb8b721aec393f6f5897138cef",
    "queries/opensearch/search/nori.json": "b3928abb5b5b7b4bc3d848d251b2775872cd73a069ce78e35d1ab4039f38d6db",
    "artifacts/subset.json": "e849a3646c1bce46432f2318549a9169316dbb6b3583f1140598642c83c527f7"
  },
  "queries": {
    "searched": 213,
    "no_results": []
  }
}
```

검색 질의 파일의 해시는 기준선의 목록 파일에 적힌 기준선 검색 질의 파일의 해시(`b3928abb…`)와 같다.

```
$ grep -n '"queries/opensearch/search/baseline.json"' artifacts/runs/baseline.json
11:    "queries/opensearch/search/baseline.json": "b3928abb5b5b7b4bc3d848d251b2775872cd73a069ce78e35d1ab4039f38d6db",
$ sha256sum queries/opensearch/search/baseline.json queries/opensearch/search/nori.json
b3928abb5b5b7b4bc3d848d251b2775872cd73a069ce78e35d1ab4039f38d6db  queries/opensearch/search/baseline.json
b3928abb5b5b7b4bc3d848d251b2775872cd73a069ce78e35d1ab4039f38d6db  queries/opensearch/search/nori.json
```

색인을 만드는 데 걸린 시간은 두 번 잰 값이 40.8초와 39.4초였고, 이슈 #5와 #7의 기록에서 기준선은 5.9 ~ 8.7초였다. 이 시간은 `search.index`가 잰 「색인을 만들고 넣고 새로 고치는 데」 걸린 시간이다. 색인 시간과 지연 시간을 정해진 조건으로 재는 것은 이슈 #16이다.

같은 색인에서 한 번 더 검색했을 때, 그리고 `make index INDEX=nori`로 색인을 새로 만든 뒤에 검색했을 때 모두 결과 파일의 해시와 목록 파일이 첫 실행과 같았다. 색인을 새로 만들자 색인의 uuid가 바뀌었다.

```
$ cp artifacts/runs/nori.trec <임시 폴더>/run1.trec && cp artifacts/runs/nori.json <임시 폴더>/run1.json
$ make search INDEX=nori > /dev/null
$ sha256sum <임시 폴더>/run1.trec artifacts/runs/nori.trec
f93237ad620765bb509dcc986308f51a6f9024851fa885ea015d81006c12c64e  <임시 폴더>/run1.trec
f93237ad620765bb509dcc986308f51a6f9024851fa885ea015d81006c12c64e  artifacts/runs/nori.trec
$ diff <임시 폴더>/run1.json artifacts/runs/nori.json && echo "목록 파일 같음"
목록 파일 같음
$ curl -s http://127.0.0.1:9200/nori/_settings | jq -r '.nori.settings.index.uuid'
-mXIk9YjTU2ErxOStIJI7A
$ make index INDEX=nori
uv run python -m search.index queries/opensearch/index/nori.json
색인 nori: 문서 112,601개, 샤드 1개, 복제본 0개, 색인을 만들고 넣고 새로 고치는 데 39.4초
$ curl -s http://127.0.0.1:9200/nori/_settings | jq -r '.nori.settings.index.uuid'
3S74rFKDTC-2opTiBIdmjA
$ make search INDEX=nori
uv run python -m search.run queries/opensearch/search/nori.json
검색 결과 nori: 질의 213개, 결과가 100건보다 적은 질의 1개 (결과가 없는 질의 []), 검색 0.2초
$ sha256sum artifacts/runs/nori.trec
f93237ad620765bb509dcc986308f51a6f9024851fa885ea015d81006c12c64e  artifacts/runs/nori.trec
$ diff <임시 폴더>/run1.json artifacts/runs/nori.json && echo "목록 파일 같음"
목록 파일 같음
```

기준선의 산출물은 바뀌지 않았다. `artifacts/`에서 바뀐 것은 새 파일 두 개뿐이다.

```
$ git status --short artifacts/ && git diff --stat -- artifacts/
?? artifacts/runs/nori.json
?? artifacts/runs/nori.trec
```

**결과가 100건보다 적은 질의**

검색 결과 파일에는 질의 213개가 모두 있고 21,259줄이다. 100건보다 적은 질의는 1202 「ATP란?」 하나이고 59건이다. 기준선에서는 100건보다 적은 질의가 23개였고, 1202는 결과가 없었다(이슈 #5 기록). nori는 이 질의를 「atp」 한 토큰으로 나누었고, 일치하는 문단의 수(`hits.total`, 관계 `eq`)가 받은 건수와 같은 59였다. 기준선의 `standard` 분석기로는 「atp」 토큰을 가진 문단이 36개였는데(이슈 #5 기록), nori는 문단 쪽에서도 조사를 떼므로 더 많은 문단이 맞는 것으로 보인다(추론이다. 59개 문단을 하나하나 보지는 않았다).

```
$ awk '{c[$1]++} END {for (q in c) if (c[q] < 100) print q, c[q]}' artifacts/runs/nori.trec
1202 59
$ wc -l < artifacts/runs/nori.trec && awk '{print $1}' artifacts/runs/nori.trec | sort -u | wc -l
21259
213
$ curl -s -H 'Content-Type: application/json' http://127.0.0.1:9200/nori/_analyze -d '{"field":"contents","text":"ATP란?"}' | jq -c '[.tokens[].token]'
["atp"]
$ curl -s -H 'Content-Type: application/json' 'http://127.0.0.1:9200/nori/_search?filter_path=hits.total' -d '{"query":{"match":{"contents":"ATP란?"}},"track_total_hits":true}'
{"hits":{"total":{"value":59,"relation":"eq"}}}
```

**결과 표**

OpenSearch를 내린 상태에서 `make eval`을 두 번 실행했다. 두 번 모두 README의 해시가 같았다. nori 줄의 직전 줄이 기준선이어서 두 차이 칸의 값이 같다. 이 부분집합과 dev 질의 213개에서 nDCG@10이 0.3401에서 0.5801로 0.2400 올랐고, 95% 구간은 [+0.1950, +0.2863]이다. Recall@100은 0.6099에서 0.9546, MRR@10은 0.3871에서 0.5759가 되었다. 질의마다 무엇이 바뀌었는지는 이슈를 닫은 뒤 아래 「질의별 변화」에 더했다.

```
$ make opensearch-stop
내렸다
$ make opensearch-status
응답하지 않는다: http://127.0.0.1:9200
make: *** [Makefile:54: opensearch-status] Error 1
$ make eval && sha256sum README.md && make eval > /dev/null && sha256sum README.md
uv run python -m eval.table
| 줄 | 설정 파일 | nDCG@10 | 직전 줄과의 차이 [95% 구간] | 기준선과의 차이 [95% 구간] | Recall@100 | MRR@10 | 비고 |
|---|---|---|---|---|---|---|---|
| BM25 기준선 (형태소 분석 없음) | [`eval/experiments/baseline.toml`](eval/experiments/baseline.toml) | 0.3401 |  |  | 0.6099 | 0.3871 |  |
| BM25 + nori 형태소 분석 | [`eval/experiments/nori.toml`](eval/experiments/nori.toml) | 0.5801 | +0.2400 [+0.1950, +0.2863] | +0.2400 [+0.1950, +0.2863] | 0.9546 | 0.5759 |  |
b91a81652fef17be689f0d487faf92a86eea3867370fb44d66573dcba549b7a7  README.md
b91a81652fef17be689f0d487faf92a86eea3867370fb44d66573dcba549b7a7  README.md
```

ir_measures 0.4.3의 명령줄도 이 파일을 그대로 읽어 같은 값을 냈다.

```
$ uv run python -c "import ir_measures; print('ir_measures', ir_measures.__version__)"
ir_measures 0.4.3
$ uv run ir_measures data/miracl-ko-dev/qrels.miracl-v1.0-ko-dev.tsv artifacts/runs/nori.trec nDCG@10 R@100 RR@10
nDCG@10	0.5801
R@100	0.9546
RR@10	0.5759
```

표의 값을 계산하는 동안 연 파일은 저장소 안의 다섯 개다. 이번에는 `paired_bootstrap`이 불린 상태에서 센 것이고, 두 칸을 계산하는 코드는 파일을 더 읽지 않았다.

```
$ uv run python -c "from eval.test_table import _rows_in_new_process; print(*_rows_in_new_process(\"1\")[\"events\"], sep=\"\\n\")"
['open', '<저장소>/data/miracl-ko-dev/qrels.miracl-v1.0-ko-dev.tsv']
['open', '<저장소>/eval/experiments/baseline.toml']
['open', '<저장소>/artifacts/runs/baseline.trec']
['open', '<저장소>/eval/experiments/nori.toml']
['open', '<저장소>/artifacts/runs/nori.trec']
```

**검사가 보는 것**

- `search/test_index.py`의 `test_nori_files_differ_from_baseline_only_in_the_analyzer`(새 검사, 완료 조건 1 · 2): nori 색인 설정 파일의 세 필드가 `nori` 분석기이고, 그 이름을 `standard`로 바꾸면 기준선의 색인 설정 파일과 같으며, 두 검색 질의 파일이 같다. 기준선 파일에 `analysis`가 없으므로, nori 파일에 분석기의 설정을 더하면 이 검사가 실패한다.
- `search/test_run.py`의 `test_manifest_matches_run_file_and_inputs`(완료 조건 3): 기준선만 보던 검사를 `baseline`과 `nori` 두 이름으로 실행한다. 목록 파일의 `output`이 그 이름의 결과 파일인지도 본다. 이름은 검사 파일에 적었다. 이 검사는 입력 파일의 목록이 `search.run`의 것과 같은지 보므로, 다른 코드가 만들 목록 파일(예: 이슈 #13의 벡터 검색)까지 폴더에서 모두 돌지 않았다. `search.run`으로 새 색인을 검색하면 이 목록에 이름을 더한다.
- `eval/test_public_tool.py`의 `test_run_file_matches_public_tool`(완료 조건 5, 검사 5): 기준선만 보던 검사를 `artifacts/runs/*.trec`의 파일마다 실행한다. 뒤의 이슈에서 생기는 검색 결과 파일에도 그대로 적용된다.
- `search/test_queries_readme.py`(검사 6)와 `eval/test_table.py`의 1:1 대응 검사는 고치지 않았고, nori 파일이 생기자 실패했다가 `queries/README.md`의 두 줄과 실험 설정 파일을 더한 뒤 통과했다.

구현하기 전에 본 출력이다. 검사마다 그 검사가 보는 파일을 만들기 직전에 받았으므로, 명령마다 저장소의 상태가 다르다. 위에서 차례로 다음과 같다.

1. `eval/test_public_tool.py`: 검사를 고친 직후, nori 색인을 검색하기 전(nori 결과 파일이 없을 때). 폴더의 결과 파일을 돌므로 작은 예제와 기준선 결과 파일의 두 경우만 실행되어 통과했다.
2. `search/test_index.py`: 새 검사를 쓴 직후, nori 파일이 하나도 없을 때.
3. `search/test_queries_readme.py`: nori의 두 질의 파일을 만든 뒤, `queries/README.md`에 적기 전.
4. `search/test_run.py`: 검사를 고친 직후, nori 색인을 검색하기 전(결과 파일과 목록 파일이 없을 때).
5. `eval/test_table.py`: nori 색인을 검색한 뒤, 실험 설정 파일을 만들기 전.

```
$ uv run pytest eval/test_public_tool.py -q 2>&1 | tail -1
2 passed in 0.49s
$ uv run pytest search/test_index.py -q 2>&1 | grep -E "^E |passed|failed"
E       FileNotFoundError: [Errno 2] No such file or directory: '<저장소>/queries/opensearch/index/nori.json'
1 failed, 1 passed in 0.27s
$ uv run pytest search/test_queries_readme.py -q 2>&1 | grep -E "^E |passed|failed" | head -5
E       AssertionError: assert ({'opensearch...json'}, set()) == (set(), set())
E         
E         At index 0 diff: {'opensearch/index/nori.json', 'opensearch/search/nori.json'} != set()
E         Use -v to get more diff
1 failed, 2 passed in 0.25s
$ uv run pytest search/test_run.py -q 2>&1 | grep -E "^E |passed|failed"
E       FileNotFoundError: [Errno 2] No such file or directory: '<저장소>/artifacts/runs/nori.json'
1 failed, 1 passed in 0.27s
$ uv run pytest eval/test_table.py -q 2>&1 | grep -E "^E  |^FAILED|passed|failed" | head -8
E       AssertionError: assert ['artifacts/r...aseline.trec'] == ['artifacts/r...ns/nori.trec']
E         
E         Right contains one more item: 'artifacts/runs/nori.trec'
E         Use -v to get more diff
FAILED eval/test_table.py::test_readme_rows_experiment_configs_and_run_files_correspond_one_to_one
1 failed, 7 passed in 2.16s
```

새 검사가 잘못된 설정 파일을 잡는지 보려고, 두 nori 파일을 한 군데씩 바꾸고 이 검사를 돌린 뒤 되돌리는 스크립트를 실행했다. 스크립트는 저장소에 넣지 않았다. 다섯 경우를 모두 잡았고, 끝난 뒤 두 파일의 해시가 실행하기 전과 같았다. 아래는 코드 검토를 반영한 뒤에 다시 실행한 출력이다.

```
$ sha256sum queries/opensearch/index/nori.json queries/opensearch/search/nori.json > <임시 폴더>/before12.sha && uv run python <임시 폴더>/mutate12.py && sha256sum -c <임시 폴더>/before12.sha && uv run pytest search/test_index.py -q | tail -1
(샤드를 2개로 바꾼다) 1 failed, 1 passed in 0.22s
(분석기의 설정(분해 방식)을 더한다) 1 failed, 1 passed in 0.21s
(title의 분석기를 standard로 둔다) 1 failed, 1 passed in 0.20s
(contents에 BM25가 아닌 유사도를 준다) 1 failed, 1 passed in 0.21s
(검색 질의의 건수를 바꾼다) 1 failed, 1 passed in 0.21s
queries/opensearch/index/nori.json: OK
queries/opensearch/search/nori.json: OK
2 passed in 0.18s
```

**코드 검토에서 고친 것**

검토의 표준 축과 명세 축을 따로 실행했다. 명세 축은 막는 지적이 없다고 했고, 저장소의 파일 해시와 표의 값이 이 절과 맞는다고 적었다. 명세 축은 설치된 jar의 바이트코드로도 분해 방식과 품사 목록을 대조했다고 적었는데, 이 세션은 그 출력을 직접 보지 않았다. 고친 것은 아래와 같다.

- `make rebuild INDEX=nori`처럼 명령줄에서 `INDEX`를 주면 안쪽 make에 전달되어, nori를 다시 만든 뒤 끝에 `baseline.trec`의 해시를 낸다(명세 축). `rebuild`의 안쪽 make에 `INDEX=baseline`을 주어, 이 이슈 전처럼 기준선만 다시 만들게 했다. 아래는 고치기 전과 뒤에 명령을 실행하지 않고 본 출력이다. 출력의 첫 줄(OpenSearch를 띄우는 명령의 일부)에 있던 홈 폴더의 절대 경로는 `~`로 바꾸어 옮겼다.

```
(고치기 전)
$ make -n rebuild INDEX=nori 2>&1 | grep -E 'search\.|sha256sum'
	cat ~/.cache/search-ranking-lab/opensearch-run/start.out; tail -n 20 ~/.cache/search-ranking-lab/opensearch-run/logs/opensearch.log 2>/dev/null; exit 1; \
uv run python -m search.index queries/opensearch/index/nori.json
uv run python -m search.run queries/opensearch/search/nori.json
cd ~/.cache/search-ranking-lab && sha256sum subset/passages.jsonl
sha256sum artifacts/runs/baseline.trec
(고친 뒤)
$ make -n rebuild INDEX=nori 2>&1 | grep -E 'search\.|sha256sum'
	cat ~/.cache/search-ranking-lab/opensearch-run/start.out; tail -n 20 ~/.cache/search-ranking-lab/opensearch-run/logs/opensearch.log 2>/dev/null; exit 1; \
uv run python -m search.index queries/opensearch/index/baseline.json
uv run python -m search.run queries/opensearch/search/baseline.json
cd ~/.cache/search-ranking-lab && sha256sum subset/passages.jsonl
sha256sum artifacts/runs/baseline.trec
```

- 이 절에서 출력 없이 적었던 문장에 명령과 출력을 붙였다(표준 축): 검색 질의 파일의 해시가 기준선과 같다는 것, nori 결과 파일이 없을 때 공개 평가 도구 대조가 통과한 것, 남은 「이」가 VCP라는 것(`explain` 출력), make와 ir_measures의 판. `DISCARD`의 뜻은 풀어 쓰지 않고 Lucene 원문의 설명을 옮겼다. 계획 5절의 분석 결과를 옮겨 적었다. 토큰과 위치를 비교한 스크립트를 보였다.
- 「정한 것」의 머리말에서 「지표를 보기 전에 적었다」를 받칠 출력이 없다는 지적(표준 축)을 받고, 다른 nori 설정으로 색인을 만들지 않았다는 것과 순서를 출력으로 보일 수 없다는 것을 적었다. 「기존 검사 세 개」는 네 개를 나누어 적었다.
- `search/index.py`와 `search/run.py`의 머리말에 색인 이름을 모두 나열하던 것을 「예: baseline」으로 바꾸었다. 색인이 늘 때마다 코드 파일을 고치지 않게 하려는 것이다(표준 축).
- `search/test_run.py`의 주석이 아직 없는 목록 파일의 모양을 사실처럼 적었던 것을 고쳤고, `search/test_index.py`의 도우미 이름을 `_query_file`에서 `_read_query_json`으로 바꾸었으며, `eval/test_public_tool.py`의 `RUN_FILES`를 다른 상수 옆으로 옮겼다(표준 축).
- 위의 반영 뒤에 이 절의 변경을 표준 축 하나로 다시 검토했다(계획 9절 4번). 그 검토가 지적한 것을 고쳤다: 「정한 것」 표가 검토 뒤에 고쳐진 것을 머리말에 적었고, 구현하기 전에 본 출력마다 그때의 저장소 상태를 적었으며, 출력이 없던 「반영하기 전에도 잡았다」를 지웠고, Lucene 원문을 풀어 쓴 두 문장을 경로와 함께 인용하거나 추론으로 표시했다. `make -n rebuild`의 출력에서 빼 두었던 줄은 홈 폴더의 경로를 `~`로 바꾸어 옮겼다. 이 두 번째 반영은 다시 검토하지 않았다.
- 위의 「실행한 명령과 출력」과 「결과 표」의 출력은 검토를 반영하기 전에 받은 것이다. 반영한 것은 검색 코드의 머리말과 `rebuild`, 검사 코드여서 검색 결과는 바뀌지 않아야 한다. 반영한 뒤(첫 커밋 2d4ae1a 뒤) OpenSearch를 띄워 한 번 더 검색했고, 결과 파일과 목록 파일이 바뀌지 않았다. 「결과 표」의 `make opensearch-status` 출력에 있는 `Makefile:54`는 `rebuild`에 주석 한 줄을 더하기 전의 줄 번호이고, 지금은 55다. 고친 뒤의 README 해시는 「결과 표」의 출력과 같은 `b91a8165…`였다.

```
$ make opensearch-start
떴다: http://127.0.0.1:9200
$ make search INDEX=nori
uv run python -m search.run queries/opensearch/search/nori.json
검색 결과 nori: 질의 213개, 결과가 100건보다 적은 질의 1개 (결과가 없는 질의 []), 검색 0.8초
$ git status --short artifacts/ && echo "artifacts 변경 없음"
artifacts 변경 없음
$ sha256sum artifacts/runs/nori.trec
f93237ad620765bb509dcc986308f51a6f9024851fa885ea015d81006c12c64e  artifacts/runs/nori.trec
$ make opensearch-stop
내렸다
$ sha256sum README.md && make eval > /dev/null && sha256sum README.md
b91a81652fef17be689f0d487faf92a86eea3867370fb44d66573dcba549b7a7  README.md
b91a81652fef17be689f0d487faf92a86eea3867370fb44d66573dcba549b7a7  README.md
```

- 고치지 않은 것: nori 검색 질의 파일은 기준선 파일과 내용이 같다(표준 축의 중복 지적). 완료 조건 1이 nori의 검색 질의 파일을 요구하고, `search.run`이 파일 이름으로 색인을 정하므로 두었다. 두 파일이 같은지는 새 검사가 본다. 검색 결과 파일이 하나도 없으면 공개 평가 도구 대조가 실패하지 않고 건너뛴다(명세 축). 목록 파일 검사가 두 이름을 적어 두고 결과 표 검사가 설정 파일과 결과 파일의 1:1 대응을 보므로 그대로 두었다.

**확인하지 못한 것과 하지 않은 것**

- `make rebuild`는 실행하지 않았고 nori를 넣지도 않았다(이슈 #17). 위의 `rebuild` 수정은 `make -n`으로 명령만 보았다. 원본에서 nori 결과 파일을 다시 만든 기록은 위의 「색인을 새로 만든 뒤 검색」 한 번이고, 부분집합은 다시 만들지 않았다.
- 색인 자체의 해시는 적을 수 없어서, 기준선과 같이 부분집합 목록 파일의 해시로 색인의 입력을 가리킨다.
- 질의별 변화는 이슈를 닫은 뒤 아래 「질의별 변화」에 더했다. 내린 질의 24개 가운데 원인을 본 것은 네 개다. README의 「실패 사례」 절(계획 6절)은 쓰지 않았고, 회고 뒤에 발행한 이슈 #25가 맡는다(아래 「회고: 이슈 #12 세션」).
- `make search`가 멈추는 경우(이슈 #5 기록의 표)는 nori 색인으로 다시 만들어 보지 않았다. 코드는 바뀌지 않았다.
- 이름만 적은 분석기를 OpenSearch가 빈 설정으로 만드는지는 원문에서 따라가지 않았다. 위의 비교는 dev 질의 213개에서 토큰과 위치가 같다는 것까지다. 문단 쪽 분석은 비교하지 않았다.

**질의별 변화 (이슈를 닫은 뒤 더함)**

이슈를 닫은 뒤 사용자가 질의별 분석을 하지 않은 이유를 물었다. 완료 조건에 없어서 범위 밖으로 판단했던 것이다. 진행할지 물었고, 사용자의 답(「ok」)을 진행하라는 뜻으로 읽고 진행했다(2026-12-05). 수치를 보고하는 것이므로 이 분석을 보고 nori의 설정 파일이나 검색 질의를 바꾸지 않았다(원칙 6).

질의별 nDCG@10은 결과 표와 같은 경로(`read_run`, `evaluate`)로 냈다. 「같음」은 두 값이 실수로 같은 것이고 반올림하지 않았다. 213개 가운데 오른 질의가 126개, 내린 질의가 24개, 같은 질의가 63개다. 같은 질의 63개 가운데 25개는 두 줄 모두 0이고, 37개는 두 줄 모두 1이며, 나머지 하나는 0과 1이 아닌 같은 값이다. 차이 213개의 평균(0.239961)은 결과 표의 nori 줄의 차이(+0.2400)와 맞는다. 아래 스크립트는 저장소 밖에 두었고, 손으로 한 번 실행했다.

```
$ cat <임시 폴더>/per_query.py
"""기준선과 nori의 질의별 nDCG@10을 결과 표와 같은 경로(read_run, evaluate)로 내어 비교한다. 저장소에 넣지 않는다."""
from math import fsum

from corpus.subset import REPO, read_qrels
from eval.metrics import evaluate
from eval.run_file import read_run
from eval.table import QRELS

qrels = read_qrels(QRELS)
scores = {}
for name in ("baseline", "nori"):
    per_query, _ = evaluate(qrels, read_run(REPO / "artifacts" / "runs" / f"{name}.trec", qrels.keys()))
    scores[name] = {query: values["ndcg@10"] for query, values in per_query.items()}
diffs = {query: scores["nori"][query] - scores["baseline"][query] for query in sorted(qrels)}
# 「같음」은 두 값이 실수로 같은 것이다. 반올림하지 않는다.
up = [q for q, d in diffs.items() if d > 0]
down = [q for q, d in diffs.items() if d < 0]
same = [q for q, d in diffs.items() if d == 0]
print(f"질의 {len(diffs)}개: 오름 {len(up)}, 내림 {len(down)}, 같음 {len(same)}, 합 {len(up) + len(down) + len(same)}")
print(f"차이의 평균 {fsum(diffs.values()) / len(diffs):.6f}")
print(f"같은 질의 가운데 두 줄 모두 0인 질의 {sum(scores['baseline'][q] == 0 for q in same)}개, 두 줄 모두 1인 질의 {sum(scores['baseline'][q] == 1 for q in same)}개")
print("내린 질의 (질의 ID, 기준선, nori, 차이):")
for q in sorted(down, key=lambda q: diffs[q]):
    print(f"  {q} {scores['baseline'][q]:.4f} {scores['nori'][q]:.4f} {diffs[q]:+.4f}")
$ PYTHONPATH=. uv run python <임시 폴더>/per_query.py
질의 213개: 오름 126, 내림 24, 같음 63, 합 213
차이의 평균 0.239961
같은 질의 가운데 두 줄 모두 0인 질의 25개, 두 줄 모두 1인 질의 37개
내린 질의 (질의 ID, 기준선, nori, 차이):
  906 1.0000 0.3562 -0.6438
  606 0.5000 0.0000 -0.5000
  1523 0.9197 0.4228 -0.4969
  155 1.0000 0.6309 -0.3691
  412 1.0000 0.6309 -0.3691
  635 1.0000 0.6309 -0.3691
  586 0.3601 0.0000 -0.3601
  450 0.4776 0.1480 -0.3296
  1009 0.6976 0.3904 -0.3072
  1249 0.6309 0.3562 -0.2747
  811 0.6364 0.3836 -0.2528
  369 0.6367 0.3973 -0.2394
  344 0.3869 0.1934 -0.1934
  249 0.4372 0.2520 -0.1852
  1402 0.1772 0.0000 -0.1772
  1272 0.3869 0.2372 -0.1497
  941 0.4307 0.2891 -0.1416
  37 0.3693 0.2346 -0.1346
  373 0.6309 0.5000 -0.1309
  523 0.5585 0.5079 -0.0506
  364 0.4307 0.3869 -0.0438
  311 0.4123 0.3864 -0.0260
  897 0.3562 0.3333 -0.0229
  1436 0.6131 0.5912 -0.0219
```

내린 질의 24개 가운데 네 개를 보았다. 가장 많이 내린 세 개(906, 606, 1523)와, 다음으로 nDCG@10이 0이 된 586이다. 질의마다 두 색인의 `contents` 필드가 질의문을 나눈 토큰과, 검색 결과 파일에서 관련 문단의 순위를 냈다. OpenSearch를 띄워 손으로 한 번 실행했다.

```
$ cat <임시 폴더>/worse.py
"""내린 질의마다 질의문, 두 색인의 질의 토큰, 관련 문단의 순위를 낸다. 저장소에 넣지 않는다."""
import json
import sys

from corpus.subset import REPO, read_qrels
from eval.run_file import read_run
from eval.table import QRELS
from search.index import request
from search.run import TOPICS, read_topics

topics = read_topics(TOPICS)
qrels = read_qrels(QRELS)
runs = {name: read_run(REPO / "artifacts" / "runs" / f"{name}.trec", qrels.keys()) for name in ("baseline", "nori")}
request("GET", "/_cluster/health/baseline,nori?wait_for_status=green&timeout=60s")
for query in sys.argv[1:]:
    print(f"질의 {query} 「{topics[query]}」")
    relevant = sorted(passage for passage, grade in qrels[query].items() if grade > 0)
    for name, run in runs.items():
        body = json.dumps({"field": "contents", "text": topics[query]}).encode()
        tokens = [token["token"] for token in request("POST", f"/{name}/_analyze", body)["tokens"]]
        ranking = run.get(query, [])
        ranks = {passage: ranking.index(passage) + 1 for passage in relevant if passage in ranking}
        print(f"  {name}: 토큰 {tokens}, 관련 문단의 순위 {ranks} (관련 {len(relevant)}개 가운데 100위 안 {len(ranks)}개)")
$ PYTHONPATH=. uv run python <임시 폴더>/worse.py 906 606 1523 586
질의 906 「인동(仁同)은 경상북도 구미시에 위치하는 지명인가요?」
  baseline: 토큰 ['인동', '仁', '同', '은', '경상북도', '구미시에', '위치하는', '지명인가요'], 관련 문단의 순위 {'172658#10': 1} (관련 1개 가운데 100위 안 1개)
  nori: 토큰 ['인동', '인', '同', '경상', '북도', '구미', '시', '위치', '지명', '이'], 관련 문단의 순위 {'172658#10': 6} (관련 1개 가운데 100위 안 1개)
질의 606 「조선에서 가장 어린 왕은 누구인가?」
  baseline: 토큰 ['조선에서', '가장', '어린', '왕은', '누구인가'], 관련 문단의 순위 {'867281#3': 3} (관련 1개 가운데 100위 안 1개)
  nori: 토큰 ['조선', '어리', '왕', '누구', '이'], 관련 문단의 순위 {'867281#3': 23} (관련 1개 가운데 100위 안 1개)
질의 1523 「최고차항의 차수가 2인 다항 방정식은 어떤 방정식인가요?」
  baseline: 토큰 ['최고차항의', '차수가', '2인', '다항', '방정식은', '어떤', '방정식인가요'], 관련 문단의 순위 {'48345#0': 3, '83#12': 1} (관련 2개 가운데 100위 안 2개)
  nori: 토큰 ['최고차', '항', '차수', '2', '인', '다항', '방정', '식', '방정', '식', '이'], 관련 문단의 순위 {'48345#0': 7, '83#12': 6} (관련 2개 가운데 100위 안 2개)
질의 586 「영국의 첫번째 식민지는 어디인가요?」
  baseline: 토큰 ['영국의', '첫번째', '식민지는', '어디인가요'], 관련 문단의 순위 {'50672#24': 4, '595594#1': 2} (관련 5개 가운데 100위 안 2개)
  nori: 토큰 ['영국', '번', '식민', '지', '어디', '이'], 관련 문단의 순위 {'1748960#2': 37, '50672#22': 25, '50672#24': 55, '50672#32': 36, '595594#1': 16} (관련 5개 가운데 100위 안 5개)
```

출력에서 보이는 것:

- 네 질의 모두 관련 문단이 nori에서 더 낮은 순위로 내려갔다. 586은 100위 안의 관련 문단이 2개에서 5개로 늘었지만, 가장 높은 관련 문단이 2위에서 16위로 내려갔다.
- 기준선이 한 토큰으로 남긴 어절을 nori는 더 작은 토큰으로 나누었고, 원래의 낱말은 토큰에 없다: 「경상북도」 → 「경상」 「북도」, 「구미시에」 → 「구미」 「시」, 「방정식은」 → 「방정」 「식」, 「식민지는」 → 「식민」 「지」. 이 낱말들이 복합어로 분석되어 분해 방식 `DISCARD`(위 「nori 분석기의 기본값」)에 따라 원래의 낱말이 버려진 것으로 보인다(추론이다. `explain`으로 각 토큰의 분석 유형을 보지 않았다).
- nori의 토큰에서 빠진 낱말이 있다: 606의 「가장」, 586의 「첫」과 「째」. 품사 필터가 지운 것으로 보이지만(추론이다), 토크나이저만 쓴 출력이나 `explain`으로 품사를 보지 않아서 확인하지 못했다.
- 906의 「仁」은 「인」으로 바뀌었고 「同」은 그대로 남았다.

원인은 추론이다. 어절이 흔한 낱말(「시」 「식」 「지」 「항」)로 나뉘면서, 그 낱말을 가진 다른 문단도 점수를 받아 관련 문단의 순위가 내려간 것으로 보인다. 606은 「가장」이 지워져 「가장 어린」이라는 조건이 질의에서 빠진 것으로 보인다. 문단별 점수(`_explain`)는 보지 않았으므로 확인하지 못했다. 나머지 내린 질의 20개는 보지 않았다.

**전체 검사와 타입 검사**

OpenSearch를 띄우지 않은 상태에서, 이 절의 다른 부분을 마지막으로 고친 뒤 실행했다.

```
$ make test typecheck
uv run pytest
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0
rootdir: <저장소>
configfile: pyproject.toml
testpaths: eval, corpus, search, checks, embed
collected 66 items

eval/test_bootstrap.py ......                                            [  9%]
eval/test_metrics.py .........                                           [ 22%]
eval/test_public_tool.py ...                                             [ 27%]
eval/test_run_file.py .......                                            [ 37%]
eval/test_table.py ........                                              [ 50%]
corpus/test_data_counts.py ...                                           [ 54%]
corpus/test_subset.py .........                                          [ 68%]
search/test_index.py ..                                                  [ 71%]
search/test_queries_readme.py ...                                        [ 75%]
search/test_run.py ..                                                    [ 78%]
checks/test_log.py ..                                                    [ 81%]
checks/test_public_text.py ..........                                    [ 96%]
embed/test_speed.py ..                                                   [100%]

============================== 66 passed in 5.58s ==============================
uv run mypy eval corpus search checks embed
Success: no issues found in 27 source files
```

### 회고: 이슈 #12 세션

사용자가 이 세션의 회고(`/retro`)를 요청했다. 회고는 여섯 항목을 제안했다: ① 미룬 일의 주인(검토 기준, 「실패 사례」 이슈, `make eval`의 질의별 수), ② 검토 뒤의 출력, ③ 기록용 명령 출력 도구, ④ 검토의 비용, ⑤ `ready-for-agent` 티켓의 검사 지점, ⑥ 임시 스크립트. 사용자는 advisor(이 세션에서 쓴 검토 도구)가 제안한 우선순위로 진행하도록 했고(2026-12-05), 항목마다 고르지는 않았다. 그 우선순위대로 ①의 검토 기준과 ②를 적용했고, 회고 전에 물었던 질의별 분석을 했다. ④는 따로 조치를 제안하지 않았고, 나머지는 「정하지 않은 것」에 두었다.

| 바꾼 것 | 하는 일 |
|---|---|
| `CODING_STANDARDS.md`의 「미룬 일의 주인」 | 이 세션은 질의별 분석을 완료 조건 밖이라고 보고 「하지 않은 것」에 적은 뒤 이슈를 닫았다. 그런데 계획 6절이 README에 두기로 한 「실패 사례(지표가 낮은 질의와 그 원인)」를 맡은 이슈가 없었고, 이를 사용자가 질문으로 잡았다. 검토의 명세 축은 이슈 본문만 대조했고 표준 축에는 이 규칙이 없었다. 이제 검토자가, 계획이나 완료 조건이 요구하는 일을 미룬 줄마다 맡은 이슈 번호가 있는지 본다. 도구의 한계처럼 미룬 일이 아닌 줄은 해당하지 않는다 |
| `CODING_STANDARDS.md`의 「검토 뒤의 출력」 | 계획 9절 4번의 「반영하기 전에 받은 출력을 다시 받는다」는 구현하는 쪽의 절차로만 적혀 있어서, 재검토를 맡은 표준 축이 확인하지 않았다. 이 세션은 색인 · 검색 · 해시 대조의 출력을 다시 받지 않고 커밋했다(2d4ae1a). advisor가 잡은 뒤 1f5cf50에서는 검색을 한 번 다시 실행해 결과 파일과 README의 해시가 바뀌지 않은 것을 보였고, 색인은 다시 만들지 않았다. 이제 검토자도 이것을 본다. 9절 4번은 구현하는 쪽이 읽는 곳이어서 그대로 두었다 |
| `docs/log.md` 이슈 #12 절의 「질의별 변화」 | 회고 전에 진행할지 물었던 질의별 분석이다. 사용자의 답(「ok」)을 진행하라는 뜻으로 읽었다. 내린 질의 24개 가운데 네 개의 원인을 보았다 |

**정하지 않은 것 (사용자가 정한다)**

- 「실패 사례」를 맡을 이슈: 본문 초안을 저장소 밖에 쓰고 공개 글 검사를 실행했다(아래 출력). 이 회고를 커밋할 때는 발행하지 않았고, 그 뒤 사용자의 지시로 이슈 #25로 발행했다(아래 「회고 뒤에 정한 것」). 계획 6절의 README 구성 가운데 맡은 이슈가 없는 것은 「구조 그림」과 「실패 사례」다. 「한계」는 이슈 #13이 한 줄을 맡고, 「풀려는 문제」는 README의 첫머리에 한 문장이 있다. 아래는 본문에서 README를 언급하는 이슈를 찾은 명령과 출력이다. 열린 세 이슈의 본문에서 README를 언급하는 줄은 #14 · #16의 지연 시간 표와 #13의 한계 한 줄이었다. 그 줄을 낸 명령의 출력은 길어서 옮기지 않았다. 2단계 이슈(#18 ~ #24)의 본문은 아직 자리표시다(이슈 #10 회고). 이슈 24개 모두의 본문에서 「구조 그림」과 「실패 사례」를 찾았고, 나오는 이슈가 없었다(아래 출력의 마지막 두 명령).
- 질의별로 오른 · 내린 · 같은 질의의 수를 `make eval`이 결과 표와 함께 내게 하는 것: 이슈 #11에서 정한 표의 형식과 그 검사를 바꾸므로 하지 않았다.
- 작업 기록에 붙일 명령 출력을 경로를 바꾼 모양으로 내는 작은 도구: 만들지 않았다. 이 세션에서 첫 표준 검토가 지적한 다섯 곳은 명령 없이 쓴 문장이어서, 이 도구로는 막히지 않는다. 경로가 새는 것은 `checks.public_text`가 이미 막는다.
- `ready-for-agent` 티켓에서 검사 지점을 사용자에게 묻지 않고 정하는 것: `/implement`가 부르는 TDD 스킬(`mattpocock-skills` 1.3.1 플러그인의 `skills/engineering/tdd/SKILL.md`)은 "Before writing any test, write down the seams under test and confirm them with the user. No test is written at an unconfirmed seam."라고 적는다. 이 세션은 라벨을 근거로 묻지 않았고 그 사실을 이슈 #12 절에 적었다.
- 구현을 일부러 망가뜨리는 임시 스크립트: 이슈 #6 · #11에 이어 세 번째로 저장소 밖에 만들었다. 이슈 #11의 회고는 이것을 「제안하지 않은 것」에 두었고, 이 세션도 저장소에 넣지 않았다.

```
$ gh issue list --state all --limit 60 --json number,title,state,body --jq '.[] | select(.body | test("README")) | "#\(.number) [\(.state)] \(.title)"'
#16 [OPEN] [1단계] 색인 시간과 질의 지연 시간(p50 · p95)
#14 [OPEN] [1단계] 임베딩 모델의 ONNX 전후
#13 [OPEN] [1단계] 임베딩 벡터 검색 한 줄
#12 [CLOSED] [1단계] nori 키워드 검색 한 줄
#11 [CLOSED] [1단계] 신뢰구간(paired bootstrap) 코드와 표의 두 칸 (검사 4)
#10 [CLOSED] [1단계] 확정된 N으로 부분집합과 기준선 다시 산출
#6 [CLOSED] [0단계] `make eval`과 결과 표의 기준선 한 줄 (검사 2 · 3)
#4 [CLOSED] [0단계] OpenSearch 기동과 기준선 색인 (검사 6)
$ gh issue list --state all --limit 60 --json number,body --jq '[.[] | select(.body | test("구조 그림|실패 사례")) | .number]'
[]
$ gh issue list --state all --limit 60 --json number --jq length
24
$ uv run python -m checks.public_text issue <임시 폴더>/ticket-failure-cases.md && echo "초안 공개 글 검사 통과"
초안 공개 글 검사 통과
```

**검토**

이 회고의 변경(이슈 #12 절의 「질의별 변화」를 포함한다)을 표준 축 하나로 한 번 검토했고, 지적한 것을 고쳤다. 주요 지적은 출력 없이 쓴 문장(초안의 공개 글 검사), 1f5cf50이 다시 받은 범위를 넘겨 적은 문장(색인은 다시 만들지 않았다), 원인을 사실처럼 적은 문장(`DISCARD`), 이 절과 이슈 #11 회고를 잘못 옮긴 문장, 새 규칙 두 줄의 모호한 문구였다. 「실패 사례」의 주인이 없다는 지적은 문장으로 고칠 수 없어서 사용자에게 올렸다. 고친 것은 작업 기록과 검토 기준의 문장뿐이어서 다시 받을 출력은 두 절의 마지막 검사 출력이다. 고친 뒤 계획 9절 4번이 정한 재검토는 하지 않았다. advisor가 제안한 순서가 검토를 한 번으로 두었기 때문이다.

**회고 뒤에 정한 것 (사용자, 2026-12-05)**

위의 「정하지 않은 것」을 보고 사용자가 정했다.

- 「실패 사례」 티켓을 발행한다: 이슈 #25로 발행했다. 본문에 아래 「검사 지점」 절을 넣었고, 사용자가 그 절을 승인하기 전이어서 라벨은 `needs-triage`다. GitHub의 의존 관계로 #15에 막혀 있다. 받은 본문은 올린 파일과 끝의 빈 줄 하나만 다르다.
- `ready-for-agent` 티켓의 검사 지점은 반드시 고친다: `docs/agents/triage-labels.md`에 규칙을 더했다. 티켓 본문에 「검사 지점」 절을 두고, 사용자가 그 절까지 승인한 티켓에만 `ready-for-agent`를 붙이며, `/implement`는 그 절의 검사 지점을 합의된 것으로 쓴다. 열린 티켓 #13 ~ #17에는 아직 이 절이 없다.
- `make eval`의 질의별 수는 고친다: 사용자는 재귀적 자가 개선으로 고치고, 매우 중요한 것이어서 지표와 수치로 냉철하게 검수해야 한다고 했다. 수치로 검수할 조건(세 수의 합, nori 줄의 값, 기존 표의 해시, 공개 평가 도구로 따로 센 수, 두 프로세스)을 넣은 티켓 초안을 썼고, 발행하지 않았다. 「재귀적 자가 개선」의 뜻은 사용자에게 물었고, 사용자가 정의를 주었다: 자기 평가 → 수정 → 검증을 반복하고, 개선하는 능력 자체가 나아지는지 검증할 수 있어야 한다. 초안은 다음 세션에 이슈 #26으로 발행했다(아래 「남은 결정: 이슈 #12 세션 뒤」).

```
$ uv run python -m checks.public_text issue <임시 폴더>/ticket-failure-cases.md && gh issue create --title "[1단계] README의 실패 사례: 지표가 낮은 질의와 그 원인" --body-file <임시 폴더>/ticket-failure-cases.md --label needs-triage
https://github.com/procloudkim/2026-search-ranking-lab/issues/25
$ diff <(gh issue view 25 --json body --jq .body) <임시 폴더>/ticket-failure-cases.md && echo "본문 같음"
22d21
< 
$ gh api --method POST repos/procloudkim/2026-search-ranking-lab/issues/25/dependencies/blocked_by -F issue_id=6770435140 --jq '.number'
25
$ gh api repos/procloudkim/2026-search-ranking-lab/issues/25/dependencies/blocked_by --jq '[.[].number]'
[15]
$ uv run python -m checks.public_text issue <임시 폴더>/ticket-make-eval-counts.md && echo "초안 공개 글 검사 통과"
초안 공개 글 검사 통과
```

사용자는 기록용 도구를 만들지 않은 이유와 hook이 없는지도 물었다. 저장소에는 git hook이 두 개 있다(`pre-commit`은 `make test typecheck`, `commit-msg`는 `checks.public_text`). 전역 설정과 저장소 설정에는 Claude Code의 hook이 없다. 이 세션의 세 번의 표준 검토가 지적한 위반 16건(5건, 4건, 7건)을 무엇이 잡을 수 있었는지로 나누었다. 이 분류는 이 세션의 판단이고, 검사를 만들어 돌려 본 것이 아니다.

| 종류 | 건수 | 기존 git hook | 기록용 도구 | 주장 낱말 ↔ 출력 검사 |
|---|---|---|---|---|
| 출력 없이 쓴 주장 | 6 | 0 | 0 | 많아야 3 (「통과」 「같다」를 쓴 문장) |
| 사실과 다르거나 서로 어긋난 문장 | 5 | 0 | 0 | 0 |
| 인용과 추론의 표시 | 4 | 0 | 0 | 0 |
| 미룬 일의 주인 | 1 | 0 | 0 | 0 |

```
$ ls .githooks
commit-msg
pre-commit
$ jq -c '.hooks // {} | keys' ~/.claude/settings.json
[]
$ jq -c '.hooks // {} | keys' .claude/settings.local.json
[]
```

**이슈 #11 회고에서 남긴 확인**

이슈 #11의 회고는 허용 규칙이 실제로 적용되었는지 구별하지 못했다고 적고, 「다음 이슈 세션에서 처음으로 확인된다」고 끝맺었다. 이 세션은 `make close-issue`를 앞뒤에 다른 명령 없이 실행했고 거부되지 않았다. 규칙이 적용된 것인지 분류기가 통과시킨 것인지는 이번에도 출력으로 구별하지 못했다.

```
$ make close-issue
https://github.com/procloudkim/2026-search-ranking-lab/issues/12
https://github.com/procloudkim/2026-search-ranking-lab/issues/12#issuecomment-7436760599
✓ Closed issue #12 ([1단계] nori 키워드 검색 한 줄)
$ gh issue view 12 --json state,body,comments --jq '.state, ([.body | split("\n")[] | select(startswith("- ["))] | map(.[0:5]) | join(" ")), (.comments | length)'
CLOSED
- [x] - [x] - [x] - [x] - [x] - [x]
1
```

**전체 검사와 타입 검사**

이 절을 쓴 뒤에 실행했다.

```
$ make test typecheck
uv run pytest
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0
rootdir: <저장소>
configfile: pyproject.toml
testpaths: eval, corpus, search, checks, embed
collected 66 items

eval/test_bootstrap.py ......                                            [  9%]
eval/test_metrics.py .........                                           [ 22%]
eval/test_public_tool.py ...                                             [ 27%]
eval/test_run_file.py .......                                            [ 37%]
eval/test_table.py ........                                              [ 50%]
corpus/test_data_counts.py ...                                           [ 54%]
corpus/test_subset.py .........                                          [ 68%]
search/test_index.py ..                                                  [ 71%]
search/test_queries_readme.py ...                                        [ 75%]
search/test_run.py ..                                                    [ 78%]
checks/test_log.py ..                                                    [ 81%]
checks/test_public_text.py ..........                                    [ 96%]
embed/test_speed.py ..                                                   [100%]

============================== 66 passed in 5.58s ==============================
uv run mypy eval corpus search checks embed
Success: no issues found in 27 source files
```

### 남은 결정: 이슈 #12 세션 뒤

이슈 #12 세션이 끝날 때 답을 받지 못한 네 가지를 사용자가 정했다(2026-12-05).

| 물은 것 | 정한 것 | 한 일 |
|---|---|---|
| `make eval`의 재귀적 자가 개선 티켓 | 발행한다. 줄마다 오른 · 내린 · 같은 질의의 수는 이 티켓이 맡고 #25에서 뺀다. 1단계의 #13보다 먼저 해서 벡터 줄과 RRF 줄도 처음부터 수가 나오게 한다 | 이슈 #26으로 발행했다. 「검사 지점」 절은 구현 직전에 승인을 받으므로 라벨은 `needs-triage`다 |
| #25의 「검사 지점」 절 | 「세 수의 합」 줄을 뺀 절(README 대조 한 줄)로 승인했다 | #25의 본문에서 세 수를 #26으로 넘기고, #26에 막히게 했으며, 라벨을 `ready-for-agent`로 바꿨다 |
| #13 ~ #17의 「검사 지점」 절 | 티켓마다 구현 직전에 그 티켓의 코드를 읽고 써서 승인을 받는다. 그 사이 라벨은 그대로 둔다 | 아직 없다. `docs/agents/triage-labels.md`의 규칙(승인 전에는 `needs-triage`)과 라벨이 그때까지 어긋난다 |
| 작업 기록의 「주장 낱말 ↔ 출력」 검사 | 만들지 않는다. 위 회고의 분류(이 세션의 판단)로 16건 가운데 많아야 3건을 잡는다 | 없음 |

```
$ uv run python -m checks.public_text issue <캐시 폴더>/ticket-drafts/make-eval-rsi-round1.md && echo "초안 공개 글 검사 통과"
초안 공개 글 검사 통과
$ gh issue create --title "[1단계] `make eval`의 재귀적 자가 개선 1회차: 줄마다 오른·내린·같은 질의의 수" --body-file <캐시 폴더>/ticket-drafts/make-eval-rsi-round1.md --label needs-triage
https://github.com/procloudkim/2026-search-ranking-lab/issues/26
$ uv run python -m checks.public_text issue <임시 폴더>/25-new.md && echo "공개 글 검사 통과"
공개 글 검사 통과
$ gh issue edit 25 --body-file <임시 폴더>/25-new.md && id=$(gh api $R/issues/26 --jq .id) && gh api --method POST $R/issues/25/dependencies/blocked_by -F issue_id=$id --jq .number && gh issue edit 25 --remove-label needs-triage --add-label ready-for-agent && diff <(gh issue view 25 --json body --jq .body) <임시 폴더>/25-new.md && echo "본문 같음"
https://github.com/procloudkim/2026-search-ranking-lab/issues/25
25
https://github.com/procloudkim/2026-search-ranking-lab/issues/25
23d22
< 
$ gh api $R/issues/25/dependencies/blocked_by --jq '[.[].number]'
[15,26]
$ gh issue view 25 --json labels --jq '[.labels[].name]'
["ready-for-agent"]
$ gh issue view 26 --json labels --jq '[.labels[].name]'
["needs-triage"]
```

`$R`는 `repos/procloudkim/2026-search-ranking-lab`이다. 받은 #25 본문은 올린 파일과 끝의 빈 줄 하나만 다르다. `diff`가 0이 아닌 값으로 끝나서 「본문 같음」은 나오지 않았다.

### 이슈 #26: `make eval`의 재귀적 자가 개선 1회차: 줄마다 오른 · 내린 · 같은 질의의 수

이 티켓은 `make eval`(평가 도구)을 재귀적 자가 개선의 1회차로 고친다. 사용자가 준 정의는 「자기 평가 → 수정 → 검증을 반복하고, 개선하는 능력 자체가 나아지는지 검증할 수 있어야 한다」이다(위 「회고: 이슈 #12 세션」). 고친 것은 평가 도구이고 검색 설정은 바꾸지 않았다. 이 절의 수치를 보고 검색 설정을 고르지 않는다(원칙 6).

**검사 지점과 탐침 (사용자, 2026-12-05)**

구현하기 직전에 이 세션이 `eval/`의 코드를 읽고, 티켓의 「검사 지점」 절을 고친 글과 탐침 다섯 개, 판정 규칙을 써서 사용자에게 물었다. 사용자는 둘 다 권장안대로 승인했다. 티켓 본문의 절을 승인한 글로 바꾸고 라벨을 `ready-for-agent`로 바꾸었다. 받은 본문은 올린 파일과 끝의 빈 줄 하나만 다르다.

```
$ uv run python -m checks.public_text issue <임시 폴더>/26-new.md && gh issue edit 26 --body-file <임시 폴더>/26-new.md && gh issue edit 26 --remove-label needs-triage --add-label ready-for-agent && diff <(gh issue view 26 --json body --jq .body) <임시 폴더>/26-new.md; gh issue view 26 --json labels --jq '[.labels[].name]'
https://github.com/procloudkim/2026-search-ranking-lab/issues/26
https://github.com/procloudkim/2026-search-ranking-lab/issues/26
47d46
< 
["ready-for-agent"]
```

탐침은 `eval/test_probes.py`가 임시 폴더에 만든다. 직전 줄은 모두 기준선이다. 저장소의 `artifacts/runs/`와 `eval/experiments/`에 파일을 더하면 결과 표의 1:1 대응 검사가 깨지므로 그곳에 두지 않았다. P5의 「10위에서 자르기」는 티켓의 「섞거나 순위를 뒤집어」에 없던 조작이고, 승인을 받을 때 그렇다고 밝혔다.

| 탐침 | 만든 방법 | 판정하는 사실 | 참값 (아래 출력) |
|---|---|---|---|
| P1 평균은 오르고 내린 질의가 있음 | nori의 검색 결과 그대로 | 내린 질의의 수 | 내린 24 (오른 126, 같은 63), 차이 +0.2400 [+0.1950, +0.2863] |
| P2 오름과 내림이 상쇄됨 | 질의 ID의 문자열 순서로, 그때까지의 차이 합이 0 이하면 nori를, 아니면 기준선을 뒤집은 결과를 고른다. 구성 조건: 평균 차이의 절댓값 < 0.005, 95% 구간이 0을 포함 | 오른 질의의 수와 내린 질의의 수 | 오른 81, 내린 68 (같은 64), 차이 +0.0022 [-0.0627, +0.0659] |
| P3 질의 하나만 내림 | 뒤집으면 nDCG@10이 내리는 첫 질의(ID의 문자열 순서)만 기준선의 순위를 뒤집는다. 그 질의는 1003이다 | 내린 질의의 수와 같은 질의의 수 | 내린 1, 같은 212, 차이 -0.0005 [-0.0016, +0.0000] |
| P4 대조: 모든 질의를 뒤집음 | 기준선의 순위를 질의마다 뒤집는다 | 평균 차이와 95% 구간의 상한이 0보다 작다 | 차이 -0.3234 [-0.3775, -0.2721] |
| P5 Recall@100만 내림 | 관련 문단이 11 ~ 100위에 있는 질의의 결과를 10위에서 자른다 | Recall@100이 내린 질의의 수 | 84 (nDCG@10은 213개 모두 같음) |

판정 규칙: 탐침 줄의 사실이 `make eval`이 쓴 README의 표에 숫자로 적혀 있고 참값과 같으면 「드러냄」이다. 평균이나 구간에서 개수를 짐작하는 것은 세지 않는다. 참값은 `eval/test_probes.py`가 `evaluate`로 따로 낸다. 판정은 `make eval`과 같은 함수(`eval.table.main`)가 임시 폴더의 README 사본에 쓴 글을 읽으므로, 바꾸기 전의 코드에도 그대로 돌릴 수 있다. P1 ~ P3의 사실이 개수여서 개수 표를 더하면 드러나게 되어 있다는 한계가 있다. 그래서 지금도 드러나는 P4(퇴행 감시)와, 바꾼 뒤에도 놓칠 P5를 함께 두었다. P5는 `xfail(strict=True, raises=AssertionError)`여서 다음 회차가 드러내면 검사가 실패해 표시를 지우게 된다. 처음에는 `raises`가 없었고 P5의 판정이 예외로 멈추고 있었다(아래 「P5 판정의 고침」). P4의 사실은 개수가 아니라 부호여서, 칸에서 읽은 평균과 상한이 참값(아래 출력의 -0.3234와 -0.2721)처럼 0보다 작은지 본다.

참값은 아래 스크립트로 냈다. 스크립트는 저장소 밖에 두었고 손으로 한 번 실행했다.

```
$ cat <임시 폴더>/probe_facts.py
"""탐침마다 참값을 낸다. 저장소에 넣지 않는다."""
from eval.bootstrap import paired_bootstrap
from eval.test_probes import BASELINE, NORI, _counts, _per_query, _reversed, cancelling, cut_at_10, one_query_down

for name, probe in [("P1", NORI), ("P2", cancelling()), ("P3", one_query_down()), ("P4", _reversed(BASELINE)), ("P5", cut_at_10())]:
    mean, low, high = paired_bootstrap(_per_query(probe), _per_query(BASELINE))
    print(name, _counts(probe), f"nDCG@10 차이 {mean:+.4f} [{low:+.4f}, {high:+.4f}]")
print("P3 질의:", [q for q in BASELINE if one_query_down()[q] != BASELINE[q]])
print("P5 Recall@100:", _counts(cut_at_10(), "recall@100"))
$ PYTHONPATH=. uv run python <임시 폴더>/probe_facts.py
P1 {'오른 질의': 126, '내린 질의': 24, '같은 질의': 63} nDCG@10 차이 +0.2400 [+0.1950, +0.2863]
P2 {'오른 질의': 81, '내린 질의': 68, '같은 질의': 64} nDCG@10 차이 +0.0022 [-0.0627, +0.0659]
P3 {'오른 질의': 0, '내린 질의': 1, '같은 질의': 212} nDCG@10 차이 -0.0005 [-0.0016, +0.0000]
P4 {'오른 질의': 6, '내린 질의': 115, '같은 질의': 92} nDCG@10 차이 -0.3234 [-0.3775, -0.2721]
P5 {'오른 질의': 0, '내린 질의': 0, '같은 질의': 213} nDCG@10 차이 +0.0000 [+0.0000, +0.0000]
P3 질의: ['1003']
P5 Recall@100: {'오른 질의': 0, '내린 질의': 84, '같은 질의': 129}
```

P1의 세 수는 이슈 #12 절의 「질의별 변화」에서 실수가 정확히 같은 것을 「같음」으로 센 출력(`질의 213개: 오름 126, 내림 24, 같음 63, 합 213`)과 같다. 「같음」의 기준을 실수가 정확히 같은 것으로 바꾼 아래 M2에서도, 실제 검색 결과 파일의 수를 보는 검사는 실패하지 않았다.

**자기 평가: 바꾸기 전 값**

`eval/table.py`를 고치기 전에 아래 셋을 받았다. 탐침 검사 파일은 이때 처음 썼다. 이 순서는 이 세션의 작업 순서이고 출력으로 보일 수는 없다. 그 뒤에 이 파일을 두 번 고쳤고, 고친 파일로도 바꾸기 전의 코드에서 같은 값이 나오는 것을 보였다(아래 「재검토」와 「P5 판정의 고침」).

```
$ sed -n '/<!-- make eval이 이 줄부터/,/<!-- 결과 표 끝 -->/p' README.md | sha256sum | tee <임시 폴더>/before-block.sha
1c1fb7111e9420c6e1bd7628c6c53a6409832fccee70119e9bc3d58997595eeb  -
$ bash -c 'time make eval' 2>&1
uv run python -m eval.table
| 줄 | 설정 파일 | nDCG@10 | 직전 줄과의 차이 [95% 구간] | 기준선과의 차이 [95% 구간] | Recall@100 | MRR@10 | 비고 |
|---|---|---|---|---|---|---|---|
| BM25 기준선 (형태소 분석 없음) | [`eval/experiments/baseline.toml`](eval/experiments/baseline.toml) | 0.3401 |  |  | 0.6099 | 0.3871 |  |
| BM25 + nori 형태소 분석 | [`eval/experiments/nori.toml`](eval/experiments/nori.toml) | 0.5801 | +0.2400 [+0.1950, +0.2863] | +0.2400 [+0.1950, +0.2863] | 0.9546 | 0.5759 |  |

real	0m0.831s
user	0m0.455s
sys	0m0.061s
$ git status --short; uv run pytest eval/test_probes.py -v -p no:cacheprovider 2>&1 | grep -E "PASS|FAIL|XFAIL|XPASS|ERROR|passed|failed"; git status --short
?? eval/test_probes.py
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P1 평균은 오르고 내린 질의가 있음] FAILED [ 14%]
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P2 오름과 내림이 상쇄됨] FAILED [ 28%]
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P3 질의 하나만 내림] FAILED [ 42%]
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P4 대조: 모든 질의를 뒤집음] PASSED [ 57%]
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P5 Recall@100만 내림] XFAIL [ 71%]
eval/test_probes.py::test_probes_are_built_as_specified PASSED           [ 85%]
eval/test_probes.py::test_cell_reads_a_column_of_the_named_row_from_the_table_that_has_the_column PASSED [100%]
=================================== FAILURES ===================================
FAILED eval/test_probes.py::test_make_eval_output_reveals_the_probe[P1 평균은 오르고 내린 질의가 있음]
FAILED eval/test_probes.py::test_make_eval_output_reveals_the_probe[P2 오름과 내림이 상쇄됨]
FAILED eval/test_probes.py::test_make_eval_output_reveals_the_probe[P3 질의 하나만 내림]
==================== 3 failed, 3 passed, 1 xfailed in 3.14s ====================
?? eval/test_probes.py
```

바꾸기 전에 드러낸 탐침은 다섯 개 가운데 하나(P4)다. 검사 파일을 돌린 앞뒤로 `git status`가 같아서, 판정이 진짜 README를 고치지 않은 것도 보였다.

**수정**

- `eval/table.py`: `count_changes`(질의별 값 두 목록에서 오른 · 내린 · 같은 질의의 수를 센다)와 「같음」의 기준 `SAME = 1e-12`를 더했다. `rows()`가 기준선이 아닌 줄마다 「직전 줄과의 차이」 칸에 넘기는 것과 같은 두 목록(`ndcg[path]`, `ndcg[previous]`)으로 세 수를 세어 줄의 마지막 칸에 둔다. 기준선 줄의 그 칸은 `None`이다. `build_counts_table`이 질의별 변화 표를 만들고, `with_table`은 표시 한 쌍을 인자로 받으며, `with_tables`가 두 표를 함께 다시 쓴다. `main`은 두 표를 모두 쓰고 출력한다.
- `README.md`: 결과 표 절 아래에 「질의별 변화」를 두고, 새 표시 한 쌍 사이에 `make eval`이 표를 쓴다. 기존 두 표시 사이의 글은 바꾸지 않았다.
- 검사: `eval/test_table.py`에 세는 함수의 검사를 더하고, README 대조를 두 표로 넓혔다. `eval/test_public_tool.py`에 공개 평가 도구로 센 세 수와의 대조를 더했다. 두 프로세스 검사(검사 3)는 세 수가 `rows()`의 결과에 들어 있으므로 고치지 않았다.
- `docs/00-PLAN.md` 6절의 `eval/` 줄에 질의별 변화 표와 탐침 검사를 적었다.

**검증 (수치)**

바꾼 뒤에 `make eval`을 실행하고 기존 결과 표 부분의 해시를 바꾸기 전 값과 나란히 냈다.

```
$ bash -c 'time make eval' 2>&1; sed -n '/<!-- make eval이 이 줄부터 「결과 표 끝」/,/<!-- 결과 표 끝 -->/p' README.md | sha256sum; cat <임시 폴더>/before-block.sha
uv run python -m eval.table
| 줄 | 설정 파일 | nDCG@10 | 직전 줄과의 차이 [95% 구간] | 기준선과의 차이 [95% 구간] | Recall@100 | MRR@10 | 비고 |
|---|---|---|---|---|---|---|---|
| BM25 기준선 (형태소 분석 없음) | [`eval/experiments/baseline.toml`](eval/experiments/baseline.toml) | 0.3401 |  |  | 0.6099 | 0.3871 |  |
| BM25 + nori 형태소 분석 | [`eval/experiments/nori.toml`](eval/experiments/nori.toml) | 0.5801 | +0.2400 [+0.1950, +0.2863] | +0.2400 [+0.1950, +0.2863] | 0.9546 | 0.5759 |  |

| 줄 | 직전 줄 | 오른 질의 | 내린 질의 | 같은 질의 |
|---|---|---|---|---|
| BM25 + nori 형태소 분석 | BM25 기준선 (형태소 분석 없음) | 126 | 24 | 63 |

real	0m0.812s
user	0m0.434s
sys	0m0.055s
1c1fb7111e9420c6e1bd7628c6c53a6409832fccee70119e9bc3d58997595eeb  -
1c1fb7111e9420c6e1bd7628c6c53a6409832fccee70119e9bc3d58997595eeb  -
```

nori 줄의 세 수는 126 / 24 / 63이고 합은 213이다. 기존 결과 표 부분의 해시는 바꾸기 전과 같다. 바꾼 뒤에는 `sed`의 시작 패턴을 「결과 표 끝」까지 넣어 좁혔다. 바꾸기 전의 패턴(`<!-- make eval이 이 줄부터`)은 새 표의 시작 표시에도 맞아서, 바꾼 README에서는 새 표까지 함께 잡기 때문이다. 바꾸기 전 README(HEAD)에는 그 표시가 한 줄뿐이고, 좁힌 패턴으로 잡아도 해시가 같다.

```
$ git show HEAD:README.md | grep -c '<!-- make eval이 이 줄부터'; grep -c '<!-- make eval이 이 줄부터' README.md; git show HEAD:README.md | sed -n '/<!-- make eval이 이 줄부터 「결과 표 끝」/,/<!-- 결과 표 끝 -->/p' | sha256sum
1
2
1c1fb7111e9420c6e1bd7628c6c53a6409832fccee70119e9bc3d58997595eeb  -
```
 세 수가 「직전 줄과의 차이」 칸과 같은 질의별 값 목록에서 나오는지는 아래 스크립트로 보였다. 목록의 평균이 표의 값과 소수 여섯째 자리까지 같다. 스크립트는 저장소 밖에 두었고 손으로 한 번 실행했다.

```
$ cat <임시 폴더>/same_list.py
"""질의별 변화 표의 세 수와 「직전 줄과의 차이」 칸이 같은 질의별 값 목록에서 나오는지 본다. 저장소에 넣지 않는다."""
from math import fsum

from corpus.subset import REPO, read_qrels
from eval.metrics import evaluate
from eval.run_file import read_run
from eval.table import QRELS, count_changes, rows

qrels = read_qrels(QRELS)
for path, config, _, differences, counts in rows():
    if counts is None:
        continue
    lists = []
    for p in (path, config["previous"]):
        run = next(c for q, c, *_ in rows() if q == p)["run"]
        per_query, _ = evaluate(qrels, read_run(REPO / run, qrels.keys()))
        lists.append([per_query[q]["ndcg@10"] for q in sorted(per_query)])
    diffs = [a - b for a, b in zip(*lists, strict=True)]
    print(path, "세 수", counts, "합", sum(counts), "| 같은 목록으로 다시 센 수", count_changes(*lists))
    print("  차이 목록의 평균", f"{fsum(diffs) / len(diffs):.6f}", "| 표의 직전 줄과의 차이", f"{differences['previous'][0]:.6f}")
$ PYTHONPATH=. uv run python <임시 폴더>/same_list.py
eval/experiments/nori.toml 세 수 (126, 24, 63) 합 213 | 같은 목록으로 다시 센 수 (126, 24, 63)
  차이 목록의 평균 0.239961 | 표의 직전 줄과의 차이 0.239961
```

바꾼 뒤의 탐침 검사다. 드러낸 탐침은 다섯 개 가운데 넷(P1 ~ P4)이고, P5는 예정대로 놓쳤다.

```
$ uv run pytest eval/test_probes.py -v -p no:cacheprovider 2>&1 | grep -E "PASS|FAIL|XFAIL|XPASS|passed|failed"
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P1 평균은 오르고 내린 질의가 있음] PASSED [ 14%]
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P2 오름과 내림이 상쇄됨] PASSED [ 28%]
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P3 질의 하나만 내림] PASSED [ 42%]
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P4 대조: 모든 질의를 뒤집음] PASSED [ 57%]
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P5 Recall@100만 내림] XFAIL [ 71%]
eval/test_probes.py::test_probes_are_built_as_specified PASSED           [ 85%]
eval/test_probes.py::test_cell_reads_a_column_of_the_named_row_from_the_table_that_has_the_column PASSED [100%]
========================= 6 passed, 1 xfailed in 3.00s =========================
```

**검사가 실패할 수 있는지**

공개 평가 도구와의 대조는 구현을 마친 뒤에 써서 처음부터 통과했다. 그래서 `eval/table.py`와 README를 저장소 밖에 복사해 두고 한 곳씩 일부러 망가뜨린 뒤 관련 검사 세 파일을 돌리고, 복사본으로 되돌렸다. 이 확인은 손으로 한 번 했다.

```
$ cp eval/table.py <임시 폴더>/table.py.bak; cp README.md <임시 폴더>/README.md.bak
$ run() { uv run pytest eval/test_table.py eval/test_public_tool.py eval/test_probes.py -q -p no:cacheprovider 2>&1 | grep -E "^FAILED|passed|failed" | sed 's/ - .*//'; }
$ echo "== M1: 오른 질의와 내린 질의를 바꿔 돌려줌"; sed -i 's/return sum(d > SAME for d in diffs), sum(d < -SAME for d in diffs)/return sum(d < -SAME for d in diffs), sum(d > SAME for d in diffs)/' eval/table.py; grep -c "return sum(d < -SAME" eval/table.py; run; cp <임시 폴더>/table.py.bak eval/table.py
== M1: 오른 질의와 내린 질의를 바꿔 돌려줌
1
FAILED eval/test_table.py::test_readme_has_the_table_that_make_eval_makes
FAILED eval/test_public_tool.py::test_counts_of_each_row_match_counts_from_public_tool_values
FAILED eval/test_probes.py::test_make_eval_output_reveals_the_probe[P1 평균은 오르고 내린 질의가 있음]
FAILED eval/test_probes.py::test_make_eval_output_reveals_the_probe[P2 오름과 내림이 상쇄됨]
FAILED eval/test_probes.py::test_make_eval_output_reveals_the_probe[P3 질의 하나만 내림]
5 failed, 14 passed, 1 xfailed in 6.59s
$ echo "== M2: 같음을 실수가 정확히 같은 것으로 셈"; sed -i 's/^SAME = 1e-12$/SAME = 0.0/' eval/table.py; grep -c "^SAME = 0.0" eval/table.py; run; cp <임시 폴더>/table.py.bak eval/table.py
== M2: 같음을 실수가 정확히 같은 것으로 셈
1
FAILED eval/test_table.py::test_count_changes_counts_queries_that_went_up_down_or_stayed_within_1e_12
1 failed, 18 passed, 1 xfailed in 6.52s
$ echo "== M3: README의 질의별 변화 표에서 수 하나를 바꿈"; sed -i 's/| 126 | 24 | 63 |/| 126 | 25 | 63 |/' README.md; grep -c "| 25 | 63 |" README.md; run; cp <임시 폴더>/README.md.bak README.md
== M3: README의 질의별 변화 표에서 수 하나를 바꿈
1
FAILED eval/test_table.py::test_readme_has_the_table_that_make_eval_makes
1 failed, 18 passed, 1 xfailed in 6.51s
$ echo "== 되돌린 뒤"; cmp eval/table.py <임시 폴더>/table.py.bak && cmp README.md <임시 폴더>/README.md.bak && echo "두 파일 되돌림"; run
== 되돌린 뒤
두 파일 되돌림
19 passed, 1 xfailed in 6.46s
```

M1에서 세는 함수의 검사는 실패하지 않았다. 손으로 만든 값에서 오른 질의와 내린 질의가 둘 다 2개여서, 둘을 바꿔 세도 결과가 같았기 때문이다. 오른 질의를 3개로 늘려 두 수를 다르게 하고 M1을 다시 넣었다. 아래의 `$t`는 `eval/test_table.py::test_count_changes_counts_queries_that_went_up_down_or_stayed_within_1e_12`다.

```
$ uv run pytest $t -q -p no:cacheprovider 2>&1 | tail -1
1 passed in 0.20s
$ sed -i 's/return sum(d > SAME for d in diffs), sum(d < -SAME for d in diffs)/return sum(d < -SAME for d in diffs), sum(d > SAME for d in diffs)/' eval/table.py; grep -c "return sum(d < -SAME" eval/table.py; uv run pytest $t -q -p no:cacheprovider 2>&1 | tail -1; cp <임시 폴더>/table.py.bak eval/table.py; cmp eval/table.py <임시 폴더>/table.py.bak && echo "되돌림"; uv run pytest $t -q -p no:cacheprovider 2>&1 | tail -1
1
1 failed in 0.23s
되돌림
1 passed in 0.17s
```

M2(「같음」의 기준)는 세는 함수의 검사만 잡았다. nori 줄에는 차이가 0이 아니면서 1e-12 이하인 질의가 없어서, 실제 검색 결과 파일로는 두 기준이 같은 수를 낸다(위 P1).

**확인하지 못한 것**

- 공개 평가 도구와의 대조는 지금 「직전 줄을 잘못 고른 경우」를 가르지 못한다. 지금 표의 직전 줄은 모두 기준선이어서, 직전 줄 대신 기준선과 비교해도 같은 수가 나온다. 이 실수는 검토 뒤에 더한 단언이 잡는다(아래 「검토」의 M4).
- 사람이 표를 읽고 변화를 알아보는지는 판정하지 않았다. 판정 규칙은 숫자가 표에 적혀 있는지만 본다.

**반복: 다음 회차의 목표**

바꾼 뒤의 출력으로도 알아볼 수 없는 변화는 P5다. nDCG@10이 같고 Recall@100만 내린 질의가 84개인데, 결과 표의 Recall@100 칸은 평균만 보여 주고 질의별 변화 표는 nDCG@10만 센다. 다음 회차의 목표는 Recall@100(과 MRR@10)의 질의별 변화를 드러내는 것이다. 탐침 목록 밖에서 이미 아는 것으로, 세 수가 같은 두 줄이 서로 다른 질의를 올리고 내렸는지도 지금 출력으로는 알 수 없다. 다음 회차는 이 티켓에서 하지 않았고, 맡은 이슈는 없다. 사용자가 지금은 발행하지 않기로 정했다(2026-12-05, 아래 「검토」).

| 회차 | 탐침 수 | 드러낸 탐침 수 (전 → 후) | 놓친 탐침 | 바꾼 코드의 줄 수 | `make eval`의 실행 시간 (전 → 후) |
|---|---|---|---|---|---|
| 1 | 5 | 1 → 4 | P5 (Recall@100만 내림) | `eval/table.py` 45줄 더함, 14줄 지움 | 0.831초 → 0.812초 (각각 한 번 잰 값) |

개선하는 능력 자체가 나아졌는지는 확인하지 못했다. 회차가 하나뿐이어서 비교할 회차가 없다(원칙 8). 바꾼 코드의 줄 수는 아래 「검토」 끝의 `git diff --numstat` 출력의 `eval/table.py` 줄이다. 실행 시간은 각각 한 번 잰 값이다. 검토 뒤에 `eval/table.py`를 바꾸지 않은 채 다시 재니 2.422초였다(아래 「검토」). 같은 코드에서 잰 값의 차이가 전후의 차이보다 커서, 이 칸으로는 실행 시간이 달라졌는지 말할 수 없다.

**검토**

이 절을 쓴 뒤 코드 검토(`/code-review`)를 표준 축과 명세 축으로 한 번씩 돌렸다. 두 축이 같은 구멍을 짚었다. `rows()`가 세 수를 직전 줄이 아니라 기준선과 비교해 세어도, 직전 줄이 모두 기준선인 지금의 표와 탐침에서는 어떤 검사도 실패하지 않는다. 승인한 검사 지점 밖의 검사여서 사용자에게 물었고, 사용자는 기존 검사에 단언 하나를 더하는 것을 골랐다(2026-12-05). `eval/test_table.py`의 「차이 두 칸」 검사(이슈 #11)는 이미 임시 폴더에 직전 줄이 기준선이 아닌 줄을 만든다. 그 검사에 `rows()`의 세 수를 대조하는 단언을 더했다. 기대값은 위 P4의 참값(기준선을 뒤집으면 오른 6, 내린 115, 같은 92)과 그 반대 방향이다. 단언을 더한 뒤 M4를 넣어 실패하는 것을 보였다. 아래의 `$t2`는 `eval/test_table.py::test_difference_columns_compare_with_the_previous_row_in_the_config_and_with_the_baseline`다.

```
$ uv run pytest $t2 -q -p no:cacheprovider 2>&1 | tail -1
1 passed in 4.53s
$ echo "== M4: 세 수를 기준선과 비교해 셈"; sed -i 's/count_changes(ndcg\[path\], ndcg\[previous\])/count_changes(ndcg[path], ndcg[baseline])/' eval/table.py; grep -c "count_changes(ndcg\[path\], ndcg\[baseline\])" eval/table.py
== M4: 세 수를 기준선과 비교해 셈
1
$ uv run pytest eval/test_table.py eval/test_public_tool.py eval/test_probes.py -q -p no:cacheprovider 2>&1 | grep -E "^FAILED|passed|failed" | sed 's/ - .*//'
FAILED eval/test_table.py::test_difference_columns_compare_with_the_previous_row_in_the_config_and_with_the_baseline
1 failed, 18 passed, 1 xfailed in 20.04s
$ cp <임시 폴더>/table.py.bak eval/table.py; cmp eval/table.py <임시 폴더>/table.py.bak && echo "되돌림"; uv run pytest eval/test_table.py eval/test_public_tool.py eval/test_probes.py -q -p no:cacheprovider 2>&1 | tail -1; uv run mypy eval | tail -1
되돌림
19 passed, 1 xfailed in 19.10s
Success: no issues found in 11 source files
```

같은 세 파일이 앞의 M1 ~ M3에서는 6.5초 안팎에 끝났는데 여기서는 19 ~ 20초가 걸렸다. 그 사이에 바뀐 코드는 검사 하나에 더한 `rows()` 호출과, `eval/test_probes.py`의 1e-12를 같은 값의 `table.SAME`으로 바꾼 것(아래 「재검토」에서 되돌렸다)이다. 그래서 이 차이는 이 PC의 그때 부하로 추정한다. 확인하지는 않았다.

나머지 지적과 한 일이다.

| 지적 | 축 | 한 일 |
|---|---|---|
| `probe_facts.py`가 저장소 밖에서 손으로 실행한 것이라고 밝히지 않음 | 표준 | 밝혔다 |
| P1의 세 수가 이슈 #12의 값과 같다는 문장이 다른 절의 출력에 기댐 | 표준 | 이슈 #12 절의 출력 줄을 옮기고 M2를 가리켰다 |
| 다음 회차의 주인이 없음(「미룬 일의 주인」) | 표준 | 사용자에게 물었고, 지금은 발행하지 않기로 정했다 |
| 바꾸기 전과 뒤의 `sed` 패턴이 다른 이유가 없음 | 표준 · 명세 | 이유와, 바꾸기 전 README에 좁힌 패턴을 쓴 출력을 더했다 |
| `$t`를 정의하기 전에 씀 | 표준 | 정의를 출력 앞으로 옮겼다 |
| `eval/test_public_tool.py`의 머리 설명이 새 대조를 말하지 않음 | 표준 | 한 줄 더했다 |
| P4의 판정이 「참값과 같으면」이 아니라 부호만 봄 | 명세 | P4의 사실이 부호라는 것을 판정 규칙 옆에 적었다 |
| 1e-12가 세 곳에 따로 있음 | 표준 · 명세 | `eval/test_probes.py`가 `table.SAME`을 쓰게 했다가, 재검토의 지적으로 되돌렸다(아래 「재검토」). `eval/test_public_tool.py`의 `TOLERANCE`는 이슈 #2부터 있던 지표 대조의 허용 오차여서 그대로 두었다 |
| `Row`가 다섯 칸의 위치 튜플임 | 표준(판단) | 고치지 않았다. 네 칸의 위치 튜플은 이슈 #11부터 있었고, 바꾸면 이 티켓 밖의 줄까지 바뀐다 |
| 오른 · 내린 · 같은 질의를 세는 코드가 검사 두 곳에 또 있음 | 표준(판단) | 고치지 않았다. 검사 지점이 「따로 센」 수와의 대조여서 일부러 따로 센다 |
| `main()`이 두 표를 두 번 만듦 | 표준(판단) | 고치지 않았다. `rows()`는 한 번만 부르고, 표를 글로 만드는 일만 두 번 한다 |
| 세 수가 「직전 줄과의 차이」 칸과 같은 목록에서 나오는 것을 지키는 검사가 없음 | 명세 | 고치지 않았다. 위의 `same_list.py` 출력과, `rows()`가 두 곳에 같은 두 목록을 넘기는 코드로 보였다 |
| 질의별 변화 표의 「직전 줄」 칸, `main()`이 두 표를 출력하는 것 | 명세(범위) | 그대로 두었다. 직전 줄이 표에서 바로 위의 줄이 아닐 수 있어서 칸을 두었다 |

검토 뒤에 다시 받은 출력이다. `eval/table.py`는 검토 뒤에 바꾸지 않았고, 탐침 판정과 `make eval`의 표는 검토 전과 같다. `make eval`의 시간만 달랐다. 이 탐침 출력은 `eval/test_probes.py`가 `table.SAME`을 쓰던 때의 것이고, 되돌린 뒤의 출력은 아래 「재검토」에 있다.

```
$ uv run pytest eval/test_probes.py -v -p no:cacheprovider 2>&1 | grep -E "PASS|FAIL|XFAIL|XPASS|passed|failed"
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P1 평균은 오르고 내린 질의가 있음] PASSED [ 14%]
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P2 오름과 내림이 상쇄됨] PASSED [ 28%]
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P3 질의 하나만 내림] PASSED [ 42%]
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P4 대조: 모든 질의를 뒤집음] PASSED [ 57%]
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P5 Recall@100만 내림] XFAIL [ 71%]
eval/test_probes.py::test_probes_are_built_as_specified PASSED           [ 85%]
eval/test_probes.py::test_cell_reads_a_column_of_the_named_row_from_the_table_that_has_the_column PASSED [100%]
========================= 6 passed, 1 xfailed in 7.03s =========================
$ bash -c 'time make eval' 2>&1 | tail -7; git diff --stat README.md; git diff --numstat
| 줄 | 직전 줄 | 오른 질의 | 내린 질의 | 같은 질의 |
|---|---|---|---|---|
| BM25 + nori 형태소 분석 | BM25 기준선 (형태소 분석 없음) | 126 | 24 | 63 |

real	0m2.422s
user	0m1.225s
sys	0m0.131s
 README.md | 10 ++++++++++
 1 file changed, 10 insertions(+)
10	0	README.md
1	1	docs/00-PLAN.md
234	0	docs/log.md
45	14	eval/table.py
29	0	eval/test_public_tool.py
16	4	eval/test_table.py
```

`git diff --numstat`의 `docs/log.md` 줄은 이 「검토」를 쓰기 전의 값이다. 새 파일 `eval/test_probes.py`는 git이 아직 추적하지 않아서 이 출력에 없다.

**재검토**

계획 9절 4번에 따라 검토를 반영한 뒤 표준 축 하나로 이 절을 다시 검토했다. 지적은 하나였다. `eval/test_probes.py`가 `table.SAME`을 쓰게 바꾸었는데, 바꾸기 전의 `eval/table.py`(HEAD)에는 `SAME`이 없다. 그러면 탐침 검사가 바꾸기 전의 코드에서 모으는 단계에서 실패하므로, 위의 「바꾸기 전의 코드에도 그대로 돌릴 수 있다」와 「그 뒤로 고치지 않았다」가 틀린 문장이 되고, 「바꾸기 전 값」을 다시 낼 수 없다. 그 줄을 처음의 `SAME = 1e-12`로 되돌렸다. 1e-12가 두 곳에 따로 있는 것은, 탐침 검사가 바꾸기 전의 코드에서도 돌아야 하기 때문이다.

되돌린 파일이 바꾸기 전 값을 다시 내는지는 HEAD를 임시 작업 폴더(`git worktree`)로 꺼내 지금의 `eval/test_probes.py`만 넣고 돌려 보였다. 처음의 「바꾸기 전 값」과 같이 P4만 통과했다. 가상 환경은 저장소의 것을 썼고, 임시 작업 폴더는 지웠다.

```
$ grep -n "^SAME" eval/test_probes.py
27:SAME = 1e-12  # 질의별 차이의 절댓값이 이 값 이하이면 「같음」이다(eval/test_public_tool.py의 허용 오차와 같다)
$ git worktree add -q --detach <임시 폴더>/wt-head HEAD && cp eval/test_probes.py <임시 폴더>/wt-head/eval/ && (cd <임시 폴더>/wt-head && git status --short && grep -c SAME eval/table.py; <저장소>/.venv/bin/python -m pytest eval/test_probes.py -v -p no:cacheprovider 2>&1 | grep -E "PASS|FAIL|XFAIL|XPASS|ERROR|passed|failed" | grep -v "^FAILED"); git worktree remove --force <임시 폴더>/wt-head; git worktree list
?? eval/test_probes.py
0
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P1 \ud3c9\uade0\uc740 \uc624\ub974\uace0 \ub0b4\ub9b0 \uc9c8\uc758\uac00 \uc788\uc74c] FAILED [ 14%]
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P2 \uc624\ub984\uacfc \ub0b4\ub9bc\uc774 \uc0c1\uc1c4\ub428] FAILED [ 28%]
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P3 \uc9c8\uc758 \ud558\ub098\ub9cc \ub0b4\ub9bc] FAILED [ 42%]
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P4 \ub300\uc870: \ubaa8\ub4e0 \uc9c8\uc758\ub97c \ub4a4\uc9d1\uc74c] PASSED [ 57%]
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P5 Recall@100\ub9cc \ub0b4\ub9bc] XFAIL [ 71%]
eval/test_probes.py::test_probes_are_built_as_specified PASSED           [ 85%]
eval/test_probes.py::test_cell_reads_a_column_of_the_named_row_from_the_table_that_has_the_column PASSED [100%]
=================================== FAILURES ===================================
==================== 3 failed, 3 passed, 1 xfailed in 7.51s ====================
<저장소>  9e4bfa1 [main]
```

되돌린 뒤 지금의 코드에서 탐침 검사를 다시 돌렸다. 드러낸 탐침은 다섯 개 가운데 넷으로 같다.

```
$ uv run pytest eval/test_probes.py -v -p no:cacheprovider 2>&1 | grep -E "PASS|FAIL|XFAIL|XPASS|passed|failed"
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P1 \ud3c9\uade0\uc740 \uc624\ub974\uace0 \ub0b4\ub9b0 \uc9c8\uc758\uac00 \uc788\uc74c] PASSED [ 14%]
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P2 \uc624\ub984\uacfc \ub0b4\ub9bc\uc774 \uc0c1\uc1c4\ub428] PASSED [ 28%]
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P3 \uc9c8\uc758 \ud558\ub098\ub9cc \ub0b4\ub9bc] PASSED [ 42%]
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P4 \ub300\uc870: \ubaa8\ub4e0 \uc9c8\uc758\ub97c \ub4a4\uc9d1\uc74c] PASSED [ 57%]
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P5 Recall@100\ub9cc \ub0b4\ub9bc] XFAIL [ 71%]
eval/test_probes.py::test_probes_are_built_as_specified PASSED           [ 85%]
eval/test_probes.py::test_cell_reads_a_column_of_the_named_row_from_the_table_that_has_the_column PASSED [100%]
========================= 6 passed, 1 xfailed in 7.38s =========================
```

위의 참값 출력(`probe_facts.py`)과 M2는 `eval/test_probes.py`가 처음의 상수를 쓰던 때에 받았다. 되돌린 파일은 그때와 같은 상수를 쓰므로 다시 받지 않았다. 재검토가 함께 지적한 `$t2`의 위치(정의보다 먼저 씀)도 고쳤다.

**전체 검사와 타입 검사**

이 절을 쓴 뒤에 실행했다.

```
$ make test typecheck
uv run pytest
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0
rootdir: <저장소>
configfile: pyproject.toml
testpaths: eval, corpus, search, checks, embed
collected 75 items

eval/test_bootstrap.py ......                                            [  8%]
eval/test_metrics.py .........                                           [ 20%]
eval/test_probes.py ....x..                                              [ 29%]
eval/test_public_tool.py ....                                            [ 34%]
eval/test_run_file.py .......                                            [ 44%]
eval/test_table.py .........                                             [ 56%]
corpus/test_data_counts.py ...                                           [ 60%]
corpus/test_subset.py .........                                          [ 72%]
search/test_index.py ..                                                  [ 74%]
search/test_queries_readme.py ...                                        [ 78%]
search/test_run.py ..                                                    [ 81%]
checks/test_log.py ..                                                    [ 84%]
checks/test_public_text.py ..........                                    [ 97%]
embed/test_speed.py ..                                                   [100%]

======================== 74 passed, 1 xfailed in 22.48s ========================
uv run mypy eval corpus search checks embed
Success: no issues found in 28 source files
```

**P5 판정의 고침 (커밋 53d34d7 뒤)**

커밋한 뒤 advisor(이 세션에서 쓴 검토 도구)가 P5의 판정을 짚었다. 두 번의 검토와 M1 ~ M4가 놓친 것이다. P5의 판정은 참값 사전에서 「Recall@100이 내린 질의」를 찾는데, `_counts`가 돌려주는 사전의 열쇠는 「오른 질의」 「내린 질의」 「같은 질의」뿐이다. 그래서 판정은 출력을 비교하기 전에 `KeyError`로 멈췄고, `raises`가 없는 strict xfail은 어떤 예외든 「예상한 실패」로 받는다. 이대로면 다음 회차가 그 수를 출력에 더해도 P5는 xfail로 남는다. 위의 「다음 회차가 드러내면 검사가 실패한다」는 그때는 틀린 문장이었다.

```
$ uv run pytest eval/test_probes.py --runxfail -k P5 -q -p no:cacheprovider 2>&1 | grep -E "Error|assert|passed|failed" | head -5
>       assert judge(_readme_after_make_eval(tmp_path, monkeypatch, make()))
E   KeyError: 'Recall@100이 내린 질의'
eval/test_probes.py:120: KeyError
1 failed, 6 deselected in 1.82s
```

고친 것은 세 가지다. P5의 판정이 그 칸을 참값의 「내린 질의」(Recall@100 기준)와 비교하게 했고, xfail에 `raises=AssertionError`를 두어 판정이 예외로 멈춘 것을 「놓침」으로 세지 않게 했다. 그리고 판정이 참을 낼 수 있는지 보는 검사를 더했다. 손으로 만든 표에 참값 84가 있으면 참, 83이면 거짓이다. 고친 뒤에는 P5가 단언으로 실패한다(아래 첫 출력은 길어서 앞의 두 줄만 옮겼다).

```
$ uv run pytest eval/test_probes.py --runxfail -k "P5 and reveals" -q -p no:cacheprovider 2>&1 | grep -E "^E |passed|failed" | head -4
E       AssertionError: assert False
E        +  where False = <function <lambda> at 0x752317dc0f40>('# 한국어 검색 순위화 실험실\n\n한국어 문서 검색에 기법을 하나씩 더하면서, …
```

고친 파일을 바꾸기 전의 커밋(9e4bfa1)에 넣어 다시 돌렸다. 탐침 다섯 개 가운데 P4만 통과해서 바꾸기 전 값(1)은 같다. P1 ~ P3도 예외가 아니라 단언으로 실패했다.

```
$ git worktree add -q --detach <임시 폴더>/wt-head HEAD~1 && cp eval/test_probes.py <임시 폴더>/wt-head/eval/ && (cd <임시 폴더>/wt-head && git log --oneline -1 && git status --short && grep -c SAME eval/table.py; <저장소>/.venv/bin/python -m pytest eval/test_probes.py -v -p no:cacheprovider 2>&1 | grep -E "PASS|FAIL|XFAIL|XPASS|ERROR|passed|failed|^E +[A-Za-z]+Error" | grep -v "^FAILED" | sed 's/^\(E *[A-Za-z]*Error\).*/\1/'); git worktree remove --force <임시 폴더>/wt-head; git worktree list
9e4bfa1 이슈 #12 세션 뒤에 남은 네 결정과 #26 발행, #25 본문 변경을 기록
?? eval/test_probes.py
0
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P1 \ud3c9\uade0\uc740 \uc624\ub974\uace0 \ub0b4\ub9b0 \uc9c8\uc758\uac00 \uc788\uc74c] FAILED [ 12%]
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P2 \uc624\ub984\uacfc \ub0b4\ub9bc\uc774 \uc0c1\uc1c4\ub428] FAILED [ 25%]
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P3 \uc9c8\uc758 \ud558\ub098\ub9cc \ub0b4\ub9bc] FAILED [ 37%]
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P4 \ub300\uc870: \ubaa8\ub4e0 \uc9c8\uc758\ub97c \ub4a4\uc9d1\uc74c] PASSED [ 50%]
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P5 Recall@100\ub9cc \ub0b4\ub9bc] XFAIL [ 62%]
eval/test_probes.py::test_probes_are_built_as_specified PASSED           [ 75%]
eval/test_probes.py::test_cell_reads_a_column_of_the_named_row_from_the_table_that_has_the_column PASSED [ 87%]
eval/test_probes.py::test_p5_judge_is_true_only_when_the_output_has_the_true_recall_count PASSED [100%]
=================================== FAILURES ===================================
E       AssertionError
E       AssertionError
E       AssertionError
==================== 3 failed, 4 passed, 1 xfailed in 7.61s ====================
<저장소>  53d34d7 [main]
```

지금의 코드에서 다시 돌린 탐침 검사다. 드러낸 탐침은 넷으로 같아서, 회차 표의 「1 → 4」는 바뀌지 않는다.

```
$ uv run pytest eval/test_probes.py -v -p no:cacheprovider 2>&1 | grep -E "PASS|FAIL|XFAIL|XPASS|passed|failed"
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P1 \ud3c9\uade0\uc740 \uc624\ub974\uace0 \ub0b4\ub9b0 \uc9c8\uc758\uac00 \uc788\uc74c] PASSED [ 12%]
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P2 \uc624\ub984\uacfc \ub0b4\ub9bc\uc774 \uc0c1\uc1c4\ub428] PASSED [ 25%]
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P3 \uc9c8\uc758 \ud558\ub098\ub9cc \ub0b4\ub9bc] PASSED [ 37%]
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P4 \ub300\uc870: \ubaa8\ub4e0 \uc9c8\uc758\ub97c \ub4a4\uc9d1\uc74c] PASSED [ 50%]
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P5 Recall@100\ub9cc \ub0b4\ub9bc] XFAIL [ 62%]
eval/test_probes.py::test_probes_are_built_as_specified PASSED           [ 75%]
eval/test_probes.py::test_cell_reads_a_column_of_the_named_row_from_the_table_that_has_the_column PASSED [ 87%]
eval/test_probes.py::test_p5_judge_is_true_only_when_the_output_has_the_true_recall_count PASSED [100%]
========================= 7 passed, 1 xfailed in 7.42s =========================
```

이 고침은 검사 파일만 바꾸었다. `eval/table.py`와 README는 바꾸지 않았으므로 `make eval`의 출력은 다시 받지 않았다. 이 고침은 검토 도구 하나가 짚은 것을 반영했을 뿐이고, 고친 뒤에 표준 축의 재검토는 하지 않았다.

이 절을 고친 뒤에 실행했다.

```
$ make test typecheck
uv run pytest
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0
rootdir: <저장소>
configfile: pyproject.toml
testpaths: eval, corpus, search, checks, embed
collected 76 items

eval/test_bootstrap.py ......                                            [  7%]
eval/test_metrics.py .........                                           [ 19%]
eval/test_probes.py ....x...                                             [ 30%]
eval/test_public_tool.py ....                                            [ 35%]
eval/test_run_file.py .......                                            [ 44%]
eval/test_table.py .........                                             [ 56%]
corpus/test_data_counts.py ...                                           [ 60%]
corpus/test_subset.py .........                                          [ 72%]
search/test_index.py ..                                                  [ 75%]
search/test_queries_readme.py ...                                        [ 78%]
search/test_run.py ..                                                    [ 81%]
checks/test_log.py ..                                                    [ 84%]
checks/test_public_text.py ..........                                    [ 97%]
embed/test_speed.py ..                                                   [100%]

======================== 75 passed, 1 xfailed in 9.87s =========================
uv run mypy eval corpus search checks embed
Success: no issues found in 28 source files
```

### 이슈 #13: 임베딩 벡터 검색 한 줄

**정한 것 (첫 검색 전, 2026-12-06)**

아래 값은 벡터 검색 결과를 보기 전에 정했다. 검색한 뒤에는 바꾸지 않는다(원칙 6). 바꾸면 결과 표에 다른 줄로 둔다.

| 정할 것 | 고른 것 |
|---|---|
| 벡터 검색을 실행할 곳 | OpenSearch k-NN 플러그인 3.10.1.0의 `lucene` 엔진. 사용자가 정했다(2026-12-06). 플러그인은 설치되고 서버도 떴지만, 받은 플러그인 폴더에 네이티브 라이브러리가 없었고, 엔진을 적지 않은 색인에 문서를 넣자 서버가 `faiss` 라이브러리를 찾지 못해 멈췄다(아래 「k-NN 플러그인」). 물을 때 이 안을 권하며 든 이유는, 키워드 검색과 같은 서버에 있어서 이슈 #15(RRF)의 두 입력이 한 서버에서 나온다는 것이었다. 함께 물은 대안은 전체 배포본(1.10GB)에서 `faiss`의 네이티브 라이브러리를 옮기는 것과, OpenSearch 밖에서 FAISS를 쓰는 것(계획 4.3절의 대안)이었다 |
| 거리와 HNSW 매개변수 | 적지 않는다. 플러그인의 기본값(거리 `l2`, `m` 16, `ef_construction` 100)이다(아래 「기본값의 출처」). 임베딩 모델의 출력은 길이가 1로 정규화되어서, `l2` 거리의 순서와 코사인 유사도의 순서가 같다(아래 「임베딩」의 벡터 길이) |
| 근사 검색 | 근사 검색(HNSW)이다. 정확한 검색(모든 문단과의 거리)과 결과를 비교하지는 않았다 |
| 검색 질의 | `knn` 질의의 `k`와 `size`를 모두 100으로 두고, 정렬은 기준선의 검색 질의 파일과 같다(점수의 내림차순, 같으면 문단 ID의 오름차순) |
| 임베딩 | 계획 4.1절 23번의 모델과 조건(`embed/model.toml`). PyTorch로 실행하고, 배치 32와 스레드 12는 이슈 #9에서 속도를 잰 조건과 같다 |
| 색인 요청의 크기 | 임베딩을 넣는 문서는 요청 하나에 500개씩 보낸다. 문서 하나의 JSON에 실수가 384개 들어가서, 기준선처럼 5,000개씩 보내면 요청이 수십 MB가 된다. 서버의 힙은 1GB이고 요청 크기의 기본 한도는 100MB다(아래 출력). 수십 MB는 추정이다: 실수 하나를 JSON 글자로 약 20자로 보면 문서 하나가 약 8KB이고, 5,000개면 약 40MB다 |
| 결과 표의 줄 | `eval/experiments/vector.toml`. 직전 줄은 기준선이다(티켓) |

**k-NN 플러그인**

`~/.cache/search-ranking-lab/opensearch/`의 배포본에 Maven 좌표로 설치했다. 설치 출력은 마지막 15줄만 남겼다. 권한 목록의 앞부분과, 내려받기와 검증의 줄은 받지 않았다.

```
$ cd ~/.cache/search-ranking-lab/opensearch/opensearch-3.10.1 && bash -c 'time bin/opensearch-plugin install --batch org.opensearch.plugin:opensearch-knn:3.10.1.0' 2>&1 | tail -15; bin/opensearch-plugin list
* java.lang.RuntimePermission loadLibrary.opensearchknn_faiss_avx512
* java.lang.RuntimePermission loadLibrary.opensearchknn_faiss_avx512_spr
* java.lang.RuntimePermission loadLibrary.opensearchknn_nmslib
* java.lang.RuntimePermission loadLibrary.opensearchknn_simd
* java.lang.RuntimePermission loadLibrary.opensearchknn_simd_avx2
* java.lang.RuntimePermission loadLibrary.opensearchknn_simd_avx512
* java.lang.RuntimePermission loadLibrary.opensearchknn_simd_avx512_spr
* java.net.SocketPermission * connect,resolve
See http://docs.oracle.com/javase/8/docs/technotes/guides/security/permissions.html
for descriptions of what these permissions allow and the associated risks.
-> Installed opensearch-knn with folder name opensearch-knn

real	0m7.040s
user	0m9.357s
sys	0m1.213s
analysis-nori
opensearch-knn
$ make opensearch-start 2>&1 | tail -3; curl -fs 'http://127.0.0.1:9200/_cat/plugins?v'; grep -E '^(name|version|opensearch.version)=' ~/.cache/search-ranking-lab/opensearch/opensearch-3.10.1/plugins/opensearch-knn/plugin-descriptor.properties
떴다: http://127.0.0.1:9200
name            component      version
<호스트> analysis-nori  3.10.1
<호스트> opensearch-knn 3.10.1.0
version=3.10.1.0
name=opensearch-knn
opensearch.version=3.10.1
```

서버의 로그에는 `loaded plugin [opensearch-knn]`이 있었다.

```
$ grep -iE "knn|error" ~/.cache/search-ranking-lab/opensearch-run/logs/opensearch.log | tail -5
[2026-12-06T00:04:12,234][INFO ][o.o.t.g.GrpcPlugin       ] [<호스트>] Discovered QueryBuilderProtoConverter extension: org.opensearch.knn.grpc.proto.request.search.query.KNNQueryBuilderProtoConverter (handles: KNN)
[2026-12-06T00:04:12,353][INFO ][o.o.p.PluginsService     ] [<호스트>] loaded plugin [opensearch-knn]
[2026-12-06T00:04:17,259][INFO ][o.o.t.g.GrpcPlugin       ] [<호스트>] Processing external converter: org.opensearch.knn.grpc.proto.request.search.query.KNNQueryBuilderProtoConverter (handles: KNN)
[2026-12-06T00:04:17,259][INFO ][o.o.t.g.GrpcPlugin       ] [<호스트>] Injected registry into converter: org.opensearch.knn.grpc.proto.request.search.query.KNNQueryBuilderProtoConverter
[2026-12-06T00:04:17,260][INFO ][o.o.t.g.p.r.s.q.QueryBuilderProtoConverterSpiRegistry] [<호스트>] Registered query converter for KNN: org.opensearch.knn.grpc.proto.request.search.query.KNNQueryBuilderProtoConverter
```

이 서버에서 엔진과 거리를 적지 않은 2차원 `knn_vector` 필드의 임시 색인(`knn-probe`)을 만들고 벡터 세 개를 넣었다. 색인을 만든 뒤의 명령은 모두 빈 응답을 받았고(파이썬이 JSON으로 읽지 못한 오류 출력은 옮기지 않았다), 서버가 멈춰 있었다. 마지막 명령은 색인의 uuid를 서버에서 받지 못해 데이터 폴더 전체에서 `.faiss` 파일을 찾았고, 하나가 나왔다.

```
$ U=http://127.0.0.1:9200; H='Content-Type: application/json'
$ curl -fs -XPUT $U/knn-probe -H "$H" -d '{"settings":{"index":{"knn":true,"number_of_shards":1,"number_of_replicas":0}},"mappings":{"properties":{"v":{"type":"knn_vector","dimension":2}}}}'; echo
{"acknowledged":true,"shards_acknowledged":true,"index":"knn-probe"}
$ curl -fs -XPOST "$U/knn-probe/_bulk?refresh=true" -H 'Content-Type: application/x-ndjson' --data-binary $'{"index":{"_id":"a"}}\n{"v":[1,0]}\n{"index":{"_id":"b"}}\n{"v":[0,1]}\n{"index":{"_id":"c"}}\n{"v":[0.6,0.8]}\n' | python3 -c 'import json,sys;print("bulk errors:",json.load(sys.stdin)["errors"])'
(json.decoder.JSONDecodeError: Expecting value: line 1 column 1 (char 0). 이 명령과 다음 두 명령의 Traceback은 옮기지 않았다)
$ uuid=$(curl -fs "$U/knn-probe/_settings" | python3 -c 'import json,sys;print(json.load(sys.stdin)["knn-probe"]["settings"]["index"]["uuid"])'); ls ~/.cache/search-ranking-lab/opensearch-run/data/nodes/0/indices/$uuid/0/index/ 2>/dev/null || find ~/.cache/search-ranking-lab/opensearch-run/data -path "*$uuid*" -name "*.faiss" -o -path "*$uuid*" -name "*hnsw*" | head
~/.cache/search-ranking-lab/opensearch-run/data/nodes/0/indices/lU3qxxoZQJ-abI6Nv9GLhA/0/index/_0_165_v.faiss
```

서버의 로그에는 아래 오류가 있었다. 출력의 `<호스트>`는 이 PC의 이름을 바꾼 것이다.

```
$ grep -n "UnsatisfiedLinkError\|fatal error in thread" ~/.cache/search-ranking-lab/opensearch-run/logs/opensearch.log | sed 's/DESKTOP-[A-Z0-9]*/<호스트>/g' | cut -c1-250
145:[2026-12-06T00:04:44,118][ERROR][o.o.b.OpenSearchUncaughtExceptionHandler] [<호스트>] fatal error in thread [opensearch[<호스트>][write][T#1]], exiting
146:java.lang.UnsatisfiedLinkError: no opensearchknn_faiss in java.library.path: /usr/java/packages/lib:/usr/lib64:/lib64:/lib:/usr/lib
```

설치된 플러그인 폴더에는 jar 파일만 있고 네이티브 라이브러리(`.so`)가 없다(아래 출력). 위의 `.faiss` 파일과 오류를 근거로, 엔진을 적지 않으면 `faiss` 엔진이 쓰인다고 보았다(추론). 플러그인의 원문으로 확인하지는 않았다. `faiss`의 네이티브 라이브러리가 전체 배포본에 들어 있을 것으로 본 것도 추론이고, 전체 배포본은 크기만 확인했다(아래).

```
$ P=~/.cache/search-ranking-lab/opensearch/opensearch-3.10.1; find $P/plugins/opensearch-knn -type f | sed "s|$P/||" | sort; find $P -name "*.so*" | grep -i knn | head
plugins/opensearch-knn/LICENSE.txt
plugins/opensearch-knn/NOTICE.txt
plugins/opensearch-knn/commons-lang3-3.18.0.jar
plugins/opensearch-knn/httpclient5-5.6.5.jar
plugins/opensearch-knn/httpcore5-5.4.4.jar
plugins/opensearch-knn/httpcore5-h2-5.4.4.jar
plugins/opensearch-knn/jna-platform-5.16.0.jar
plugins/opensearch-knn/opensearch-knn-3.10.1.0.jar
plugins/opensearch-knn/oshi-core-6.4.13.jar
plugins/opensearch-knn/plugin-descriptor.properties
plugins/opensearch-knn/plugin-security.policy
plugins/opensearch-knn/remote-index-build-client-3.10.1.0.jar
plugins/opensearch-knn/slf4j-api-2.0.17.jar
```

서버를 다시 띄우고 임시 색인을 지웠다. 기준선과 nori 색인은 처음에 red였다가 green이 되었고 문서 수는 그대로였다.

```
$ make opensearch-start 2>&1 | tail -2; curl -s -XDELETE http://127.0.0.1:9200/knn-probe; echo; curl -s "http://127.0.0.1:9200/_cat/indices?v&h=health,index,docs.count"
떴다: http://127.0.0.1:9200
{"acknowledged":true}
health index    docs.count
red    baseline           
red    nori               
$ curl -s "http://127.0.0.1:9200/_cluster/health?wait_for_status=green&timeout=60s&filter_path=status,unassigned_shards"; echo; curl -s "http://127.0.0.1:9200/_cat/indices?v&h=health,index,docs.count"
{"status":"green","unassigned_shards":0}
health index    docs.count
green  baseline     112601
green  nori         112601
```

같은 임시 색인을 `lucene` 엔진으로 만들자 색인과 검색이 되었다. 세 점수(1.0, 0.5556, 0.3333)는 `l2` 거리의 점수 1 / (1 + 거리²)와 맞는다(추론: 거리²가 0, 0.8, 2이다). 서버는 매핑에 `space_type: l2`와 빈 `parameters`를 채워 돌려주었다. 전체 배포본의 크기는 배포처에 HEAD 요청을 보내 확인했다.

```
$ curl -s -XPUT $U/knn-probe -H "$H" -d '{"settings":{"index":{"knn":true,"number_of_shards":1,"number_of_replicas":0}},"mappings":{"properties":{"v":{"type":"knn_vector","dimension":2,"method":{"name":"hnsw","engine":"lucene"}}}}}'; echo
{"acknowledged":true,"shards_acknowledged":true,"index":"knn-probe"}
$ curl -s -XPOST "$U/knn-probe/_bulk?refresh=true" -H 'Content-Type: application/x-ndjson' --data-binary $'{"index":{"_id":"a"}}\n{"v":[1,0]}\n{"index":{"_id":"b"}}\n{"v":[0,1]}\n{"index":{"_id":"c"}}\n{"v":[0.6,0.8]}\n' | python3 -c 'import json,sys;print("bulk errors:",json.load(sys.stdin)["errors"])'
bulk errors: False
$ curl -s "$U/knn-probe/_search" -H "$H" -d '{"size":3,"query":{"knn":{"v":{"vector":[1,0],"k":3}}},"_source":false}' | python3 -c 'import json,sys;print([(h["_id"],h["_score"]) for h in json.load(sys.stdin)["hits"]["hits"]])'
[('a', 1.0), ('c', 0.5555556), ('b', 0.33333334)]
$ curl -s "$U/knn-probe/_mapping" ; echo
{"knn-probe":{"mappings":{"properties":{"v":{"type":"knn_vector","dimension":2,"method":{"engine":"lucene","space_type":"l2","name":"hnsw","parameters":{}}}}}}}
$ curl -s -XDELETE $U/knn-probe; echo; curl -s -o /dev/null -w 'server %{http_code}\n' $U
{"acknowledged":true}
server 200
$ curl -sI https://artifacts.opensearch.org/releases/bundle/opensearch/3.10.1/opensearch-3.10.1-linux-x64.tar.gz | grep -iE "^HTTP|content-length"
HTTP/2 200 
content-length: 1096521534
```

`$U`는 `http://127.0.0.1:9200`, `$H`는 `Content-Type: application/json`이다.

**서버의 동작 세 가지**

코드를 쓰기 전에 `lucene` 엔진의 임시 색인으로 세 가지를 확인했다. 서버가 매핑에 기본값을 채워 넣으므로, `search.run`이 색인의 매핑을 설정 파일과 대조할 때 `knn_vector` 필드의 `method`에서는 설정 파일에 없고 값이 이 기본값(`l2`, 빈 `parameters`)과 같은 열쇠만 빼고 비교한다(검토 뒤의 규칙, 아래 「검토」). 다른 필드는 전처럼 그대로 비교한다. `knn` 질의에 기준선의 정렬을 붙인 `_msearch`가 오류 없이 100건을 점수의 내림차순으로 돌려주었다. 스크립트는 저장소 밖에 두었고 손으로 한 번 실행했다.

```
$ cat <임시 폴더>/knn_probe.py
"""Lucene 엔진의 k-NN 색인에서 서버의 동작 세 가지를 확인한다. 저장소에 넣지 않는다. 임시 색인은 끝에 지운다."""
import json
import random

from search.index import request

INDEX = "knn-probe"
rng = random.Random(13)
mapping = {"settings": {"index": {"knn": True, "number_of_shards": 1, "number_of_replicas": 0}},
           "mappings": {"dynamic": "strict", "properties": {
               "docid": {"type": "keyword"},
               "vector": {"type": "knn_vector", "dimension": 4, "method": {"name": "hnsw", "engine": "lucene"}}}}}
request("DELETE", f"/{INDEX}?ignore_unavailable=true")
request("PUT", f"/{INDEX}", json.dumps(mapping).encode())
print("1. 서버가 돌려준 매핑:", json.dumps(request("GET", f"/{INDEX}/_mapping")[INDEX]["mappings"]["properties"]["vector"]))
lines = []
for i in range(150):
    lines.append(json.dumps({"index": {"_id": f"d{i:03}"}}))
    lines.append(json.dumps({"docid": f"d{i:03}", "vector": [rng.random() for _ in range(4)]}))
response = request("POST", f"/{INDEX}/_bulk?refresh=true", ("\n".join(lines) + "\n").encode())
print("   bulk 오류:", response["errors"])
search = {"size": 100, "query": {"knn": {"vector": {"vector": [0.5, 0.5, 0.5, 0.5], "k": 100}}},
          "sort": [{"_score": "desc"}, {"docid": "asc"}], "_source": False}
body = "".join("{}\n" + json.dumps(search) + "\n" for _ in range(2))
responses = request("POST", f"/{INDEX}/_msearch", body.encode())["responses"]
for r in responses:
    hits = r["hits"]["hits"]
    scores = [h["sort"][0] for h in hits]
    print("2. _msearch + sort: 오류", "error" in r, "결과", len(hits), "건, 점수가 내림차순", scores == sorted(scores, reverse=True),
          "_score 칸", hits[0].get("_score"))
request("DELETE", f"/{INDEX}")
settings = request("GET", "/_cluster/settings?include_defaults=true&filter_path=defaults.http.max_content_length")
print("3. http.max_content_length 기본값:", settings)
nodes = request("GET", "/_nodes/stats/jvm?filter_path=nodes.*.jvm.mem.heap_max_in_bytes")
print("   힙 최대:", [n["jvm"]["mem"]["heap_max_in_bytes"] / 2**30 for n in nodes["nodes"].values()], "GiB")
$ PYTHONPATH=. uv run python <임시 폴더>/knn_probe.py; curl -s "http://127.0.0.1:9200/_cat/indices?h=index"
1. 서버가 돌려준 매핑: {"type": "knn_vector", "dimension": 4, "method": {"engine": "lucene", "space_type": "l2", "name": "hnsw", "parameters": {}}}
   bulk 오류: False
2. _msearch + sort: 오류 False 결과 100 건, 점수가 내림차순 True _score 칸 0.9336516
2. _msearch + sort: 오류 False 결과 100 건, 점수가 내림차순 True _score 칸 0.9336516
3. http.max_content_length 기본값: {'defaults': {'http': {'max_content_length': '100mb'}}}
   힙 최대: [1.0] GiB
baseline
nori
```

**기본값의 출처**

`lucene` 엔진의 HNSW 기본값은 k-NN 저장소의 `3.10.1.0` 태그(커밋 `1d314c0173b3`)에서 받은 두 파일로 확인했다. `LuceneHNSWMethod.java`는 `m`과 `ef_construction`의 기본값으로 `KNNSettings`의 두 상수를 쓴다. 검색할 때 후보를 몇 개 보는지(`ef_search`가 `lucene` 엔진에 어떻게 쓰이는지)는 원문으로 확인하지 못했다.

```
$ curl -fsS https://api.github.com/repos/opensearch-project/k-NN/git/ref/tags/3.10.1.0 | python3 -c 'import json,sys;d=json.load(sys.stdin);print("태그",d["ref"],d["object"]["type"],d["object"]["sha"][:12])'
태그 refs/tags/3.10.1.0 commit 1d314c0173b3
$ grep -n "INDEX_KNN_DEFAULT_ALGO_PARAM_M =\|INDEX_KNN_DEFAULT_ALGO_PARAM_EF_CONSTRUCTION =\|INDEX_KNN_DEFAULT_ALGO_PARAM_EF_SEARCH =\|INDEX_KNN_DEFAULT_SPACE_TYPE =" KNNSettings.java
143:    public static final String INDEX_KNN_DEFAULT_SPACE_TYPE = "l2";
147:    public static final Integer INDEX_KNN_DEFAULT_ALGO_PARAM_M = 16;
148:    public static final Integer INDEX_KNN_DEFAULT_ALGO_PARAM_EF_SEARCH = 100;
149:    public static final Integer INDEX_KNN_DEFAULT_ALGO_PARAM_EF_CONSTRUCTION = 100;
$ grep -n "METHOD_PARAMETER_M\|EF_CONSTRUCTION" LuceneHNSWMethod.java
24:import static org.opensearch.knn.common.KNNConstants.METHOD_PARAMETER_EF_CONSTRUCTION;
25:import static org.opensearch.knn.common.KNNConstants.METHOD_PARAMETER_M;
65:                METHOD_PARAMETER_M,
66:                new Parameter.IntegerParameter(METHOD_PARAMETER_M, KNNSettings.INDEX_KNN_DEFAULT_ALGO_PARAM_M, (v, context) -> v > 0)
69:                METHOD_PARAMETER_EF_CONSTRUCTION,
71:                    METHOD_PARAMETER_EF_CONSTRUCTION,
72:                    KNNSettings.INDEX_KNN_DEFAULT_ALGO_PARAM_EF_CONSTRUCTION,
```

두 파일은 `https://raw.githubusercontent.com/opensearch-project/k-NN/3.10.1.0/src/main/java/org/opensearch/knn/` 아래의 `index/KNNSettings.java`와 `index/engine/lucene/LuceneHNSWMethod.java`이다. 위의 grep은 받은 폴더에서 실행했고, 앞의 grep에서 출력에 영향이 없는 패턴 셋은 이 기록에서 뺐다.

**임베딩**

`embed/vectors.py`(`make embed`)가 부분집합 파일의 줄 순서대로 문단을, 질의 파일의 줄 순서대로 질의를 임베딩한다. 벡터는 32비트 실수로 이어 써서 저장소 밖(`~/.cache/search-ranking-lab/embeddings/e5-small-torch/`)에 두고, 목록 파일(`artifacts/embeddings/e5-small-torch.json`)에 모델, 리비전, 실행 방식, 벡터 파일의 해시와 입력 해시를 적는다(계획 4.1절 15번). 색인과 검색은 벡터 파일의 해시를 목록 파일과 대조한 뒤 읽는다.

먼저 앞의 1,000문단만 임베딩해 보았다(인자 `1000`). 벡터의 길이는 모두 1이었다. 1,000문단 가운데 16개가 512토큰에서 잘렸다.

```
$ bash -c 'time uv run --group embed python -m embed.vectors 1000' 2>&1 | grep -v Warning | tail -12
intfloat/multilingual-e5-small (torch): 문단 1,000개, 질의 213개
Token indices sequence length is longer than the specified maximum sequence length for this model (605 > 512). Running this sequence through the model will result in indexing errors
  passages.f32: 1,000 / 1,000
  queries.f32: 213 / 213
passages: 1,000개, 50.8초, 벡터 길이 1.000000 ~ 1.000000, 512토큰에서 잘린 입력 16개
queries: 213개, 8.4초, 벡터 길이 1.000000 ~ 1.000000, 512토큰에서 잘린 입력 0개

real	2m1.066s
user	8m38.096s
sys	0m19.462s
```

`Token indices sequence length …` 줄은 토크나이저가 잘리기 전의 길이를 세면서 낸 경고다. 잘린 입력의 수를 세려고 자르지 않고 토큰화했기 때문이다(추론). 임베딩할 때는 `max_seq_length` 512에서 잘린다.

속도(19.7문단/초)가 이슈 #9에서 잰 PyTorch 71.1문단/초보다 훨씬 낮았다. 시험 실행 직후의 부하 평균은 23.99(1분), 21.08(5분), 18.09(15분)였고 논리 코어는 24개다. 이 부하가 어디서 왔는지는 출력으로 보이지 않았다. 부하가 이슈 #9 때와 달라서, 이 세션에서 잰 임베딩 속도는 이슈 #9의 값과 비교하지 않는다.

```
$ uptime; nproc
 00:17:42 up 58 min,  0 user,  load average: 23.99, 21.08, 18.09
24
```

벡터 파일의 줄 순서가 입력 순서와 같은지는, 시험 실행의 파일에서 첫 문단, 마지막 문단, 마지막 질의의 줄을 그 글을 따로 임베딩한 벡터와 비교해 보였다. 세 코사인 유사도가 모두 1.0이었다. 스크립트는 저장소 밖에 두었고 손으로 한 번 실행했다.

```
$ cat <임시 폴더>/check_order.py
"""시험 실행(앞 1,000문단)의 벡터 파일에서 첫 줄과 마지막 줄이 그 문단을 따로 임베딩한 벡터와 같은지 본다. 저장소에 넣지 않는다."""
import json
import os
import tomllib

from corpus.subset import CACHE
from embed.vectors import CONFIG, passage_input, query_input, read_vectors
from search.run import TOPICS, read_topics

os.environ["HF_HOME"] = str(CACHE / "huggingface")
from sentence_transformers import SentenceTransformer

config = tomllib.loads(CONFIG.read_text(encoding="utf-8"))
out = CACHE / "embeddings" / config["output"]
passages = read_vectors(out / "passages.f32", config["dims"])
queries = read_vectors(out / "queries.f32", config["dims"])
print("문단 벡터", len(passages), "개, 질의 벡터", len(queries), "개, 차원", len(passages[0]))
with (CACHE / "subset" / "passages.jsonl").open(encoding="utf-8") as lines:
    rows = [json.loads(line) for _, line in zip(range(1000), lines)]
encoder = SentenceTransformer(config["name"], revision=config["revision"], backend=config["backend"])
encoder.max_seq_length = config["max_tokens"]
topics = list(read_topics(TOPICS).values())
for name, text, stored in [
    ("첫 문단", passage_input(rows[0], config["passage_prefix"]), passages[0]),
    ("마지막 문단", passage_input(rows[-1], config["passage_prefix"]), passages[-1]),
    ("마지막 질의", query_input(topics[-1], config["query_prefix"]), queries[-1]),
]:
    alone = encoder.encode([text])[0].tolist()
    print(name, "코사인", round(sum(a * b for a, b in zip(alone, stored)), 6))
$ PYTHONPATH=. uv run --group embed python <임시 폴더>/check_order.py 2>&1 | grep -v -i warn
문단 벡터 1000 개, 질의 벡터 213 개, 차원 384
첫 문단 코사인 1.0
마지막 문단 코사인 1.0
마지막 질의 코사인 1.0
```

그 뒤 부분집합 전체를 임베딩했다. 문단 112,601개에 2,995.7초(37.6문단/초)가 걸렸다. 앞뒤의 `uptime`에서 1분 · 5분 · 15분 부하 평균은 18.38 ~ 25.40이었다. 진행 줄은 마지막 줄만 옮겼다. 벡터의 길이는 0.9999998 ~ 1.0000001이고, 문단 731개가 512토큰에서 잘렸다. 벡터 파일의 크기는 112,601 × 384 × 4바이트와 같다.

```
$ (uptime; bash -c 'time uv run --group embed python -m embed.vectors'; uptime) > <임시 폴더>/embed-full.log 2>&1
$ grep -v -i warn <임시 폴더>/embed-full.log   # 진행 줄은 마지막 줄만 남겼다
 00:19:06 up  1:00,  0 user,  load average: 23.18, 21.22, 18.38
intfloat/multilingual-e5-small (torch): 문단 112,601개, 질의 213개
Token indices sequence length is longer than the specified maximum sequence length for this model (605 > 512). Running this sequence through the model will result in indexing errors
  passages.f32: 112,601 / 112,601
  queries.f32: 213 / 213
passages: 112,601개, 2995.7초, 벡터 길이 1.000000 ~ 1.000000, 512토큰에서 잘린 입력 731개
queries: 213개, 0.6초, 벡터 길이 1.000000 ~ 1.000000, 512토큰에서 잘린 입력 0개

real	51m6.086s
user	473m10.201s
sys	15m56.321s
 01:10:12 up  1:51,  0 user,  load average: 20.38, 25.40, 24.88
$ ls -l ~/.cache/search-ranking-lab/embeddings/e5-small-torch/
total 169228
-rw-r--r-- 1 <사용자> <사용자> 172955136 Dec  6 01:10 passages.f32
-rw-r--r-- 1 <사용자> <사용자>   327168 Dec  6 01:10 queries.f32
$ cat artifacts/embeddings/e5-small-torch.json
{
  "model": "intfloat/multilingual-e5-small",
  "revision": "614241f622f53c4eeff9890bdc4f31cfecc418b3",
  "backend": "torch",
  "dims": 384,
  "versions": {
    "sentence-transformers": "5.7.0",
    "torch": "2.15.0+cpu"
  },
  "limit": null,
  "outputs": {
    "passages": {
      "path": "embeddings/e5-small-torch/passages.f32",
      "sha256": "59b30eda985cd39bb82e50decfb552c37c2f463e7e8189c62e03607e612b6a7b",
      "count": 112601,
      "seconds": 2995.7,
      "norm": {
        "min": 0.9999998211860657,
        "max": 1.0000001192092896
      },
      "truncated": 731
    },
    "queries": {
      "path": "embeddings/e5-small-torch/queries.f32",
      "sha256": "d4d6b7d5f574043eec3cdea5539d0203248a2cc8e9eddc094f1fe1999f9a015d",
      "count": 213,
      "seconds": 0.6,
      "norm": {
        "min": 0.9999998807907104,
        "max": 1.0000001192092896
      },
      "truncated": 0
    }
  },
  "inputs": {
    "embed/model.toml": "75385990ecae45d99199d6b2721798505b633dba40a0eec1b4a718ce594a8cda",
    "artifacts/subset.json": "e849a3646c1bce46432f2318549a9169316dbb6b3583f1140598642c83c527f7",
    "data/miracl-ko-dev/topics.miracl-v1.0-ko-dev.tsv": "a365552cfc997a8915e948a3b5994883f641e7c3f12b6af87bbfaf89729e32a8"
  }
}
```

**색인과 검색**

벡터 색인에 문단 112,601개를 넣는 데 35.7초가 걸렸다(색인을 만들고 넣고 새로 고친 시간, 한 번 잰 값). 이 PC의 부하가 아직 높았다.

```
$ (uptime; bash -c 'time make index INDEX=vector'; uptime; curl -s "http://127.0.0.1:9200/_cat/indices?v&h=health,index,docs.count,store.size") > <임시 폴더>/index-vector.log 2>&1; cat <임시 폴더>/index-vector.log
 01:10:23 up  1:51,  0 user,  load average: 17.48, 24.61, 24.63
uv run python -m search.index queries/opensearch/index/vector.json
색인 vector: 문서 112,601개, 샤드 1개, 복제본 0개, 색인을 만들고 넣고 새로 고치는 데 35.7초

real	0m53.584s
user	0m26.098s
sys	0m2.994s
 01:11:17 up  1:52,  0 user,  load average: 7.99, 20.76, 23.31
health index    docs.count store.size
green  vector       112601    201.1mb
green  baseline     112601     93.7mb
green  nori         112601     72.2mb
```

검색은 질의 213개 모두에 100건을 돌려주었다. 결과 파일의 목록 파일은 임베딩의 목록 파일을 입력으로 적는다.

```
$ bash -c 'time make search INDEX=vector' 2>&1; cat artifacts/runs/vector.json; head -3 artifacts/runs/vector.trec; wc -l artifacts/runs/vector.trec
uv run python -m search.run queries/opensearch/search/vector.json
검색 결과 vector: 질의 213개, 결과가 100건보다 적은 질의 0개 (결과가 없는 질의 []), 검색 0.5초

real	0m1.085s
user	0m0.131s
sys	0m0.079s
{
  "output": "artifacts/runs/vector.trec",
  "sha256": "1a4493b935d89bfb2c2c3460a1a7fb2d7ba4692ae12b0ee882d48eeab419c57d",
  "opensearch": {
    "version": "3.10.1",
    "lucene": "10.6.0"
  },
  "inputs": {
    "data/miracl-ko-dev/topics.miracl-v1.0-ko-dev.tsv": "a365552cfc997a8915e948a3b5994883f641e7c3f12b6af87bbfaf89729e32a8",
    "queries/opensearch/index/vector.json": "a3d4bde04aa5982365986028d50e2634dc24ba3f79c94ae1c0fc0633697fd84f",
    "queries/opensearch/search/vector.json": "f4aa927484bdbf666a7f939433e1d0d6989938c11b13425ba03d9f35bd28affd",
    "artifacts/subset.json": "e849a3646c1bce46432f2318549a9169316dbb6b3583f1140598642c83c527f7",
    "artifacts/embeddings/e5-small-torch.json": "5201b79186fb6146b51384543f742717ddcb121df73eaaab9920aa64956f2abb"
  },
  "queries": {
    "searched": 213,
    "no_results": []
  }
}
2 Q0 317339#6 1 100 vector
2 Q0 317339#5 2 99 vector
2 Q0 317339#8 3 98 vector
21300 artifacts/runs/vector.trec
```

k-NN 플러그인을 설치하고 `search.run`을 고친 뒤에, 기준선과 nori도 다시 검색했다. 이 명령은 임베딩이 도는 동안, 곧 위의 벡터 색인과 검색보다 먼저 실행했다. 두 검색 결과 파일과 목록 파일이 바뀌지 않았다(`git status`가 `artifacts/runs/`에 아무것도 내지 않는다). 이때는 색인을 다시 만들지 않았다. 고친 색인 코드로 세 색인을 모두 다시 만든 것은 아래 「검토」에 있다.

```
$ make search 2>&1 | tail -1; make search INDEX=nori 2>&1 | tail -1; git status --short artifacts/; git diff --stat artifacts/
검색 결과 baseline: 질의 213개, 결과가 100건보다 적은 질의 23개 (결과가 없는 질의 ['1202']), 검색 1.2초
검색 결과 nori: 질의 213개, 결과가 100건보다 적은 질의 1개 (결과가 없는 질의 []), 검색 1.1초
?? artifacts/embeddings/
```

같은 색인을 다시 만들었을 때 HNSW가 같은 검색 결과 파일을 내는지는 이때 확인하지 않았다. 검토 뒤에 다시 만들었더니 달라졌다(아래 「검토」).

**결과 표**

```
$ bash -c 'time make eval' 2>&1; uv run pytest eval search embed -q -p no:cacheprovider 2>&1 | grep -E "^FAILED|passed|failed"
uv run python -m eval.table
| 줄 | 설정 파일 | nDCG@10 | 직전 줄과의 차이 [95% 구간] | 기준선과의 차이 [95% 구간] | Recall@100 | MRR@10 | 비고 |
|---|---|---|---|---|---|---|---|
| BM25 기준선 (형태소 분석 없음) | [`eval/experiments/baseline.toml`](eval/experiments/baseline.toml) | 0.3401 |  |  | 0.6099 | 0.3871 |  |
| BM25 + nori 형태소 분석 | [`eval/experiments/nori.toml`](eval/experiments/nori.toml) | 0.5801 | +0.2400 [+0.1950, +0.2863] | +0.2400 [+0.1950, +0.2863] | 0.9546 | 0.5759 |  |
| multilingual-e5-small 벡터 검색 (근사, HNSW) | [`eval/experiments/vector.toml`](eval/experiments/vector.toml) | 0.6960 | +0.3559 [+0.3048, +0.4074] | +0.3559 [+0.3048, +0.4074] | 0.9746 | 0.7552 |  |

| 줄 | 직전 줄 | 오른 질의 | 내린 질의 | 같은 질의 |
|---|---|---|---|---|
| BM25 + nori 형태소 분석 | BM25 기준선 (형태소 분석 없음) | 126 | 24 | 63 |
| multilingual-e5-small 벡터 검색 (근사, HNSW) | BM25 기준선 (형태소 분석 없음) | 146 | 19 | 48 |

real	0m1.199s
user	0m0.807s
sys	0m0.060s
58 passed, 1 xfailed in 10.42s
```

이 표는 처음 만든 벡터 색인의 값이다. 처음 색인에서 벡터 줄의 nDCG@10은 이 부분집합과 dev 질의 213개에서 0.6960이고, 기준선과의 차이는 +0.3559 [+0.3048, +0.4074]다. 지금 결과 표에 있는 값은 검토 뒤에 다시 만든 색인의 것이다(아래 「검토」). 이 값을 보고 벡터 검색의 설정을 바꾸지 않았다(원칙 6). 검사 5(공개 평가 도구와의 대조)는 `artifacts/runs/`의 모든 검색 결과 파일에 적용되므로 고치지 않고 이 파일에도 적용되었고, 위의 `eval` 검사에 들어 있다.

**모델 카드의 MIRACL**

README의 한계에 적은 문장은 받아 둔 모델 저장소(리비전 `614241f622f53c4eeff9890bdc4f31cfecc418b3`)의 `README.md`(모델 카드)에서 옮겼다. 지도 학습 단계(「Second stage: supervised fine-tuning」)의 데이터 목록에 MIRACL이 있고, 정답이 있는 데이터셋은 학습 세트만 썼다고 적는다. 한국어가 그 16개 언어에 들어가는지는 모델 카드로 확인하지 못했다.

```
$ grep -n -i "miracl\|supervised\|fine-tun" ~/.cache/search-ranking-lab/huggingface/hub/models--intfloat--multilingual-e5-small/snapshots/614241f622f53c4eeff9890bdc4f31cfecc418b3/README.md | head -12
18382:| [Miscellaneous unsupervised SBERT data](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) | -                                     | 10M             |
18384:**Second stage**: supervised fine-tuning
18399:| [MIRACL](https://huggingface.co/datasets/miracl/miracl)                                                                             | 16 languages | 40k             |
18401:For all labeled datasets, we only use its training set for fine-tuning.
```

**embed 묶음 없이**

`make eval` · `make test` · CI는 embed 묶음 없이 돌아야 한다(티켓). embed 묶음을 넣지 않은 임시 가상 환경을 만들어 검사, 타입 검사, 결과 표 스크립트를 돌렸다. torch와 sentence-transformers는 그 환경에 없다. 검사 하나가 실패한 것은 이 절에 아직 `make test`의 출력이 없어서다(`checks/test_log.py`). numpy는 그 환경에도 있다(출력이 없는 줄). GitHub Actions(CI)는 첫 push 전이어서 아직 돈 적이 없다.

```
$ V=<임시 폴더>/venv-noembed; export UV_PROJECT_ENVIRONMENT=$V; uv sync -q 2>&1 | tail -2; $V/bin/python -c "import torch" 2>&1 | tail -1; $V/bin/python -c "import sentence_transformers" 2>&1 | tail -1; $V/bin/python -c "import numpy" 2>&1 | tail -1; uv run --no-sync pytest -q -p no:cacheprovider 2>&1 | grep -E "^FAILED|passed|failed"; uv run --no-sync mypy eval corpus search checks embed | tail -1; uv run --no-sync python -m eval.table >/dev/null && git diff --stat README.md
ModuleNotFoundError: No module named 'torch'
ModuleNotFoundError: No module named 'sentence_transformers'
FAILED checks/test_log.py::test_every_issue_section_of_the_log_has_a_test_run
1 failed, 81 passed, 1 xfailed in 10.77s
Success: no issues found in 30 source files
 README.md | 7 +++++++
 1 file changed, 7 insertions(+)
```

마지막 줄의 README 변경은 이 이슈에서 더한 벡터 줄과 설명, 한계 절이다.

**검토**

이 절을 쓴 뒤 코드 검토(`/code-review`)를 표준 축과 명세 축으로 한 번씩 돌렸다. 지적과 한 일이다.

| 지적 | 축 | 한 일 |
|---|---|---|
| `search/index.py`가 기준선 · nori의 부분집합 파일도 통째로 메모리에 읽고, 재는 시간에서 파일 읽기가 빠짐. 기준선 · nori 색인은 다시 만들지 않음 | 표준 | 전처럼 파일을 읽으면서 보내게 되돌리고, 세 색인을 모두 다시 만들었다(아래). 벡터 파일을 읽고 해시를 대조하는 시간은 재는 시간에 넣지 않았고 코드에 그렇게 적었다 |
| 매핑 대조가 knn 필드의 서버 기본값을 값과 상관없이 빼서, 서버의 거리나 매개변수가 달라져도 통과함 | 표준 · 명세 | 기본값(`l2`, 빈 `parameters`)과 같은 값만 빼게 했다. 거리가 코사인이거나 `m`이 64인 매핑은 다르다고 판정한다(아래 출력) |
| 임베딩 목록 파일의 입력 해시를 지금 파일과 대조하는 것이 없음(검사 지점 「입력을 바꾸고 다시 돌리지 않은 경우를 잡는다」) | 명세 | `embed/test_vectors.py`의 목록 파일 검사가 입력 해시를 대조하고, 시험 실행(`limit`)의 목록 파일이 아닌지도 본다 |
| 임베딩 목록 파일에 걸린 시간(`seconds`)이 있어서, 같은 벡터를 다시 만들어도 목록 파일의 해시가 바뀜 | 표준 | 목록 파일에서 빼고 출력만 하게 했다. 이미 만든 목록 파일에서는 두 값을 스크립트로 지웠다. 벡터 파일은 다시 만들지 않았고 해시가 그대로다(아래) |
| `pyproject.toml`의 mypy 예외에 numpy를 더한 이유가 없음. numpy는 embed 묶음이 없는 환경에도 있다 | 표준 | 예외에서 뺐다. 타입 검사는 그대로 통과한다(이 절 끝의 `make test typecheck`) |
| 줄 순서 확인이 1,000문단(`CHUNK` 4,096보다 작다)에서만 됨 | 표준 | 전체 벡터 파일에서 경계 앞뒤 줄로 다시 확인했다(아래) |
| `faiss`가 기본 엔진이라는 것과, 그 라이브러리가 전체 배포본에 있다는 것을 사실처럼 씀. `.faiss` 파일과 서버를 멈춘 명령의 출력이 없음 | 표준 | 이 절, 계획 4.1절 24번, `queries/README.md`, 검사의 주석에서 추론이라고 밝히고, 명령과 출력을 「k-NN 플러그인」에 더했다 |
| 「수십 MB」, 「무관한 프로세스」, 「부하 평균 20 ~ 25」가 출력을 넘어섬 | 표준 | 추정의 계산을 적고, 부하는 `uptime`의 값으로만 적었다 |
| 기준선 · nori를 다시 검색한 출력이 벡터 검색보다 먼저였는데 뒤에 놓임 | 표준 | 먼저 실행했다고 밝혔다 |
| 계획 4.1절 24번의 「RRF의 두 입력이 한 서버에서」가 기록에 없음 | 표준 | 사용자에게 물을 때 든 이유로 「정한 것」 표에 적었다 |
| 계획 4.1절 22번의 정렬이 BM25 점수만 말함 | 표준 | 24번에 「정렬과 검색 결과 파일의 형식은 22번과 같다」를 더했다 |
| README의 한계가 「한국어가 16개 언어에 들어갔는지 확인하지 못했다」를 빠뜨림 | 명세 | 더했다 |
| 시험 실행(인자)이 진짜 벡터 파일과 목록 파일을 덮어씀 | 명세 | 고치지 않았다. 목록 파일에 `limit`이 남고 위의 목록 파일 검사가 실패하며, 색인할 때 벡터 수와 부분집합 줄 수가 달라 멈춘다(`zip(strict=True)`) |
| 검색에서 질의 벡터와 질의를 짝짓는 것이 수의 대조로만 지켜짐 | 명세 | 고치지 않았다. 둘 다 질의 파일의 줄 순서다. 전체 실행의 질의 벡터 파일에서 첫 질의와 마지막 질의의 줄을 코사인으로 확인했다(아래, 재검토의 지적) |
| `runs/vector.json`에 k-NN 플러그인의 판이 없음 | 표준(판단) | 고치지 않았다. 플러그인의 판은 OpenSearch의 판(3.10.1)에 묶여 있어서 목록 파일의 `opensearch.version`으로 갈음했다(추론) |
| 부분집합 해시 대조의 중복, 벡터 색인을 세 방법으로 알아봄, `vector_file`의 문자열 인자, `PLACEHOLDER`의 이름, `TOPICS`를 둔 곳 | 표준(판단) | 고치지 않았다. 지금 쓰는 곳이 둘씩이어서 묶지 않았다 |

임베딩 목록 파일에서 걸린 시간을 지우고 벡터 파일의 해시를 다시 냈다. 목록 파일의 두 해시와 같다.

```
$ sha256sum artifacts/embeddings/e5-small-torch.json
5201b79186fb6146b51384543f742717ddcb121df73eaaab9920aa64956f2abb  artifacts/embeddings/e5-small-torch.json
$ python3 - <<'EOF'
import json, pathlib
p = pathlib.Path("artifacts/embeddings/e5-small-torch.json")
m = json.loads(p.read_text(encoding="utf-8"))
for output in m["outputs"].values():
    print("지우는 값", output.pop("seconds"))
p.write_text(json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
EOF
지우는 값 2995.7
지우는 값 0.6
$ cd ~/.cache/search-ranking-lab && sha256sum embeddings/e5-small-torch/passages.f32 embeddings/e5-small-torch/queries.f32; cd - >/dev/null; grep -n '"sha256"' artifacts/embeddings/e5-small-torch.json; grep -c seconds artifacts/embeddings/e5-small-torch.json
59b30eda985cd39bb82e50decfb552c37c2f463e7e8189c62e03607e612b6a7b  embeddings/e5-small-torch/passages.f32
d4d6b7d5f574043eec3cdea5539d0203248a2cc8e9eddc094f1fe1999f9a015d  embeddings/e5-small-torch/queries.f32
14:      "sha256": "59b30eda985cd39bb82e50decfb552c37c2f463e7e8189c62e03607e612b6a7b",
24:      "sha256": "d4d6b7d5f574043eec3cdea5539d0203248a2cc8e9eddc094f1fe1999f9a015d",
0
```

전체 벡터 파일에서 `CHUNK`의 경계 앞뒤 줄과 마지막 줄을 따로 임베딩한 벡터와 비교했다. 네 코사인 유사도가 모두 1.0이다. 스크립트는 저장소 밖에 두었고 손으로 한 번 실행했다.

```
$ cat <임시 폴더>/check_order_full.py
"""전체 벡터 파일에서 CHUNK(4,096)의 경계 앞뒤 줄과 마지막 줄이 그 문단을 따로 임베딩한 벡터와 같은지 본다. 저장소에 넣지 않는다."""
import json
import os
import tomllib

from corpus.subset import CACHE
from embed.vectors import CHUNK, CONFIG, passage_input, read_vectors

os.environ["HF_HOME"] = str(CACHE / "huggingface")
from sentence_transformers import SentenceTransformer

config = tomllib.loads(CONFIG.read_text(encoding="utf-8"))
passages = read_vectors(CACHE / "embeddings" / config["output"] / "passages.f32", config["dims"])
with (CACHE / "subset" / "passages.jsonl").open(encoding="utf-8") as lines:
    rows = [json.loads(line) for line in lines]
print("문단 벡터", len(passages), "개, 부분집합", len(rows), "줄")
encoder = SentenceTransformer(config["name"], revision=config["revision"], backend=config["backend"])
encoder.max_seq_length = config["max_tokens"]
for i in (CHUNK - 1, CHUNK, 2 * CHUNK, len(rows) - 1):
    alone = encoder.encode([passage_input(rows[i], config["passage_prefix"])])[0].tolist()
    print(f"{i}번째 줄 코사인", round(sum(a * b for a, b in zip(alone, passages[i])), 6))
$ PYTHONPATH=. uv run --group embed python <임시 폴더>/check_order_full.py 2>&1 | grep -v -i warn
문단 벡터 112601 개, 부분집합 112601 줄
4095번째 줄 코사인 1.0
4096번째 줄 코사인 1.0
8192번째 줄 코사인 1.0
112600번째 줄 코사인 1.0
```

고친 매핑 대조를 서버 없이 함수로 불러 보았다. 스크립트는 저장소 밖에 두었고 손으로 한 번 실행했다.

```
$ cat <임시 폴더>/check_defaults.py
"""search.run의 매핑 대조가 서버의 기본값이 바뀐 경우를 걸러 내는지 본다. 서버 없이 함수만 부른다. 저장소에 넣지 않는다."""
import json

from corpus.subset import REPO
from search.run import _without_server_defaults

expected = json.loads((REPO / "queries/opensearch/index/vector.json").read_text(encoding="utf-8"))["mappings"]
field = expected["properties"]["vector"]
for name, method in [
    ("지금 서버가 돌려주는 값", {"engine": "lucene", "space_type": "l2", "name": "hnsw", "parameters": {}}),
    ("거리가 코사인", {"engine": "lucene", "space_type": "cosinesimil", "name": "hnsw", "parameters": {}}),
    ("m이 64", {"engine": "lucene", "space_type": "l2", "name": "hnsw", "parameters": {"m": 64}}),
]:
    server = {**expected, "properties": {**expected["properties"], "vector": {**field, "method": method}}}
    print(name, "→ 설정 파일과 같음" if _without_server_defaults(server, expected) == expected else "→ 다름(make search가 멈춘다)")
for index in ("baseline", "nori"):
    mapping = json.loads((REPO / f"queries/opensearch/index/{index}.json").read_text(encoding="utf-8"))["mappings"]
    print(index, "매핑은 그대로 돌아옴", _without_server_defaults(mapping, mapping) == mapping)
$ PYTHONPATH=. uv run python <임시 폴더>/check_defaults.py
지금 서버가 돌려주는 값 → 설정 파일과 같음
거리가 코사인 → 다름(make search가 멈춘다)
m이 64 → 다름(make search가 멈춘다)
baseline 매핑은 그대로 돌아옴 True
nori 매핑은 그대로 돌아옴 True
```

고친 코드로 세 색인을 다시 만들고 다시 검색했다. 기준선과 nori의 검색 결과 파일과 목록 파일은 바뀌지 않았다(추적되는 두 파일에 `git diff`가 없다). 이때는 이 PC의 부하가 낮았다(시작할 때 1분 부하 평균 0.62). 이 출력의 색인 시간은 한 번 잰 값이고, 색인 시간과 지연 시간은 이슈 #16이 잰다.

```
$ (uptime; for i in baseline nori vector; do make index INDEX=$i 2>&1 | tail -1; done; for i in baseline nori vector; do make search INDEX=$i 2>&1 | tail -1; done; uptime; git status --short artifacts/; git diff --stat artifacts/; sha256sum artifacts/runs/*.trec) > <임시 폴더>/reindex-all.log 2>&1; cat <임시 폴더>/reindex-all.log
 01:21:37 up  2:02,  0 user,  load average: 0.62, 3.04, 12.24
색인 baseline: 문서 112,601개, 샤드 1개, 복제본 0개, 색인을 만들고 넣고 새로 고치는 데 7.2초
색인 nori: 문서 112,601개, 샤드 1개, 복제본 0개, 색인을 만들고 넣고 새로 고치는 데 30.0초
색인 vector: 문서 112,601개, 샤드 1개, 복제본 0개, 색인을 만들고 넣고 새로 고치는 데 50.5초
검색 결과 baseline: 질의 213개, 결과가 100건보다 적은 질의 23개 (결과가 없는 질의 ['1202']), 검색 0.1초
검색 결과 nori: 질의 213개, 결과가 100건보다 적은 질의 1개 (결과가 없는 질의 []), 검색 0.2초
검색 결과 vector: 질의 213개, 결과가 100건보다 적은 질의 0개 (결과가 없는 질의 []), 검색 0.3초
 01:23:11 up  2:04,  0 user,  load average: 1.10, 2.57, 11.17
?? artifacts/embeddings/
?? artifacts/runs/vector.json
?? artifacts/runs/vector.trec
de30cdd5252f9e2770a3d1defe0703b8a65e6b423fa2e6aa5eb5640fe368d4a5  artifacts/runs/baseline.trec
f93237ad620765bb509dcc986308f51a6f9024851fa885ea015d81006c12c64e  artifacts/runs/nori.trec
3285fc0d567beb22bb195f22e651c185e4b44d885fa0e8bd76b0c61eb19163db  artifacts/runs/vector.trec
```

벡터 검색 결과 파일은 달라졌다. 처음 색인의 파일은 해시가 `1a4493b935d8…`였고(위 「색인과 검색」의 `vector.json`), 다시 만든 색인의 파일은 `3285fc0d567b…`다. 처음 파일은 남겨 두지 않아서 두 파일을 질의 단위로 비교하지는 못했다. 결과 표의 벡터 줄은 아래처럼 바뀌었다.

| 벡터 색인 | nDCG@10 | 기준선과의 차이 [95% 구간] | Recall@100 | MRR@10 | 오른 · 내린 · 같은 질의 |
|---|---|---|---|---|---|
| 처음 만든 색인 | 0.6960 | +0.3559 [+0.3048, +0.4074] | 0.9746 | 0.7552 | 146 · 19 · 48 |
| 검토 뒤에 다시 만든 색인 | 0.6931 | +0.3530 [+0.3022, +0.4047] | 0.9699 | 0.7536 | 145 · 19 · 49 |

같은 임베딩과 같은 설정 파일로 만든 두 색인이다. 두 번 사이에 검토의 지적으로 `search/index.py`가 바뀌었지만, 코드를 읽으면 보내는 문서의 내용과 순서, 요청 하나의 문서 수(500)는 같다(추론). HNSW 그래프가 색인할 때마다 같게 만들어지지 않는 것으로 보았다(추론, 원인은 확인하지 못했다). 두 번 만든 것이 전부여서, 다시 만들 때마다 달라지는지도 확인하지 못했다. 결과 표에는 나중 색인의 값을 두었다. 값을 보고 고른 것이 아니라, 나중 검색만 고친 임베딩 목록 파일(걸린 시간을 지운 것)을 입력으로 적기 때문이다. 처음 검색의 목록 파일은 고치기 전의 해시(`5201b791…`, 위 「색인과 검색」)를 적고 있어서 `search/test_run.py`의 목록 파일 검사가 실패한다. 처음 검색 결과 파일은 나중 검색이 덮어써서 남아 있지도 않다. README의 벡터 줄 설명에 두 값을 적었다. `make rebuild`가 이 줄을 다시 만들 때 같은 결과를 내지 않는 문제는 이슈 #17(`make rebuild`와 1단계 실행 기록)이 맡는다. 이 값들을 보고 벡터 검색의 설정을 바꾸지 않았다(원칙 6).

```
$ make eval
uv run python -m eval.table
| 줄 | 설정 파일 | nDCG@10 | 직전 줄과의 차이 [95% 구간] | 기준선과의 차이 [95% 구간] | Recall@100 | MRR@10 | 비고 |
|---|---|---|---|---|---|---|---|
| BM25 기준선 (형태소 분석 없음) | [`eval/experiments/baseline.toml`](eval/experiments/baseline.toml) | 0.3401 |  |  | 0.6099 | 0.3871 |  |
| BM25 + nori 형태소 분석 | [`eval/experiments/nori.toml`](eval/experiments/nori.toml) | 0.5801 | +0.2400 [+0.1950, +0.2863] | +0.2400 [+0.1950, +0.2863] | 0.9546 | 0.5759 |  |
| multilingual-e5-small 벡터 검색 (근사, HNSW) | [`eval/experiments/vector.toml`](eval/experiments/vector.toml) | 0.6931 | +0.3530 [+0.3022, +0.4047] | +0.3530 [+0.3022, +0.4047] | 0.9699 | 0.7536 |  |

| 줄 | 직전 줄 | 오른 질의 | 내린 질의 | 같은 질의 |
|---|---|---|---|---|
| BM25 + nori 형태소 분석 | BM25 기준선 (형태소 분석 없음) | 126 | 24 | 63 |
| multilingual-e5-small 벡터 검색 (근사, HNSW) | BM25 기준선 (형태소 분석 없음) | 145 | 19 | 49 |
```

**재검토**

계획 9절 4번에 따라 검토를 반영한 뒤 표준 축 하나로 이 절을 다시 검토했다. 지적은 다섯이었다: 「서버의 동작 세 가지」가 고치기 전의 매핑 대조 규칙을 적은 것, README가 두 번 본 일을 일반 규칙과 원인처럼 적은 것, 나중 값을 둔 이유의 근거(지금 목록 파일의 해시)가 출력에 없는 것, 질의 벡터의 줄 순서를 시험 실행의 마지막 질의로만 확인한 것, 이 절 끝의 검사 출력을 가리키는 문장이 그 출력보다 먼저 있는 것. 앞의 네 가지는 위 문장과 README를 고쳤고, 아래 두 출력을 더했다. 마지막 것은 아래 「전체 검사와 타입 검사」가 채운다.

```
$ cat <임시 폴더>/check_query_order.py
"""전체 실행의 질의 벡터 파일에서 첫 질의와 마지막 질의의 줄이 그 질의를 따로 임베딩한 벡터와 같은지 본다. 저장소에 넣지 않는다."""
import os
import tomllib

from corpus.subset import CACHE
from embed.vectors import CONFIG, query_input, read_vectors
from search.run import TOPICS, read_topics

os.environ["HF_HOME"] = str(CACHE / "huggingface")
from sentence_transformers import SentenceTransformer

config = tomllib.loads(CONFIG.read_text(encoding="utf-8"))
queries = read_vectors(CACHE / "embeddings" / config["output"] / "queries.f32", config["dims"])
topics = list(read_topics(TOPICS).values())
print("질의 벡터", len(queries), "개, 질의", len(topics), "개")
encoder = SentenceTransformer(config["name"], revision=config["revision"], backend=config["backend"])
encoder.max_seq_length = config["max_tokens"]
for i in (0, len(topics) - 1):
    alone = encoder.encode([query_input(topics[i], config["query_prefix"])])[0].tolist()
    print(f"{i}번째 질의 코사인", round(sum(a * b for a, b in zip(alone, queries[i])), 6))
$ PYTHONPATH=. uv run --group embed python <임시 폴더>/check_query_order.py 2>&1 | grep -v -i warn; sha256sum artifacts/embeddings/e5-small-torch.json; grep -n "e5-small-torch.json\|\"sha256\"" artifacts/runs/vector.json
질의 벡터 213 개, 질의 213 개
0번째 질의 코사인 1.0
212번째 질의 코사인 1.0
699d9b6c97fd2f541430c8781fab43810ab9145131a856dbd8f52004ae5659fc  artifacts/embeddings/e5-small-torch.json
3:  "sha256": "3285fc0d567beb22bb195f22e651c185e4b44d885fa0e8bd76b0c61eb19163db",
13:    "artifacts/embeddings/e5-small-torch.json": "699d9b6c97fd2f541430c8781fab43810ab9145131a856dbd8f52004ae5659fc"
```

지금의 벡터 검색 목록 파일은 고친 임베딩 목록 파일의 해시(`699d9b6c…`)를 입력으로 적는다. 재검토 뒤에는 문장과 README만 고쳤고 코드는 바꾸지 않았다. 고친 뒤에 재검토는 다시 하지 않았다.

**전체 검사와 타입 검사**

이 절을 쓴 뒤에 실행했다. 검사 5(공개 평가 도구와의 대조)가 지금의 `artifacts/runs/vector.trec`에 적용된 것은 이 출력의 `eval/test_public_tool.py`다.


```
$ make test typecheck
uv run pytest
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0
rootdir: <저장소>
configfile: pyproject.toml
testpaths: eval, corpus, search, checks, embed
collected 83 items

eval/test_bootstrap.py ......                                            [  7%]
eval/test_metrics.py .........                                           [ 18%]
eval/test_probes.py ....x...                                             [ 27%]
eval/test_public_tool.py .....                                           [ 33%]
eval/test_run_file.py .......                                            [ 42%]
eval/test_table.py .........                                             [ 53%]
corpus/test_data_counts.py ...                                           [ 56%]
corpus/test_subset.py .........                                          [ 67%]
search/test_index.py ...                                                 [ 71%]
search/test_queries_readme.py ...                                        [ 74%]
search/test_run.py ....                                                  [ 79%]
checks/test_log.py ..                                                    [ 81%]
checks/test_public_text.py ..........                                    [ 93%]
embed/test_speed.py ..                                                   [ 96%]
embed/test_vectors.py ...                                                [100%]

======================== 82 passed, 1 xfailed in 10.67s ========================
uv run mypy eval corpus search checks embed
Success: no issues found in 30 source files
```

### 이슈 #13 (다시 연 뒤): 다시 만들 수 있는 벡터 줄

**정한 것 (사용자, 2026-12-06)**

#13을 닫은 뒤 사용자가 벡터 줄이 다시 만들 때마다 달라지는 기술적 원인을 결정론의 관점에서 물었다. 아래 「원인」과 「실험」을 보고한 뒤, 사용자가 다음을 승인했다.

- push하고 CI를 확인한다. CI가 통과하면 닫을 때 비워 둔 상자를 채운다.
- #13을 다시 열어, 벡터 색인을 시간에 따라 달라지지 않는 절차로 만들고, 임베딩의 목록 파일을 쓰는 시점에 입력을 대조한다(G1).
- 색인이 오래되었는지 검색할 때 확인하는 일(G2)은 새 티켓으로 발행해 #15 앞에 둔다: 이슈 #27이다.
- 이슈 #13에서 부하가 높을 때 잰 임베딩 속도는 쓰지 않는다. 같은 조건(이슈 #9)으로 다시 재는 일은 PyTorch와 ONNX Runtime의 속도를 비교하는 이슈 #14에서, 부하를 기록하고 높으면 버리는 방식으로 한다. 사용자는 측정 조건을 통제하지 않고 「비교하지 않는다」고 적은 것을 잘못으로 지적했다.

**push와 CI**

```
$ git push -u origin main 2>&1 | tail -4; git ls-remote --heads origin
To https://github.com/procloudkim/2026-search-ranking-lab.git
 * [new branch]      main -> main
branch 'main' set up to track 'origin/main'.
0879686404330f240ed561b49b526b2b66aa6e2c	refs/heads/main
$ gh run view 47544914531 --json conclusion,headSha,url,jobs --jq '"\(.conclusion) \(.headSha[0:7]) \(.url)", (.jobs[] | "\(.name) \(.conclusion)", (.steps[] | "  \(.name): \(.conclusion)"))'
success 0879686 https://github.com/procloudkim/2026-search-ranking-lab/actions/runs/47544914531
check success
  Set up job: success
  Run actions/checkout@v7: success
  Run astral-sh/setup-uv@v10.4.2: success
  Run make test typecheck: success
  Post Run astral-sh/setup-uv@v10.4.2: success
  Post Run actions/checkout@v7: success
  Complete job: success
$ gh run view 47544914531 --log 2>/dev/null | grep -E "passed|Success: no issues" | sed 's/^[^\t]*\t[^\t]*\t//' | head -3
2026-12-05T16:56:53.6332598Z ======================== 82 passed, 1 xfailed in 7.15s =========================
2026-12-05T16:56:56.3893806Z Success: no issues found in 30 source files
```

CI는 embed 묶음 없이 `make test typecheck`를 통과했다. push하기 전에는 커밋을 저장소 밖에 새로 클론해 embed 묶음 없는 환경에서 같은 명령을 돌렸다.

```
$ git clone -q <저장소> <임시 폴더>/ci-clone && cd <임시 폴더>/ci-clone && git log --oneline -1 && uv sync -q; .venv/bin/python -c "import torch" 2>&1 | tail -1; make test typecheck 2>&1 | tail -4
0879686 임베딩 벡터 검색(k-NN 플러그인의 lucene 엔진) 한 줄과 make embed (#13)
ModuleNotFoundError: No module named 'torch'

======================== 82 passed, 1 xfailed in 9.24s =========================
uv run mypy eval corpus search checks embed
Success: no issues found in 30 source files
```

**원인: 세그먼트를 나누는 방식이 시간에 따라 달라진다**

벡터 색인은 세그먼트마다 HNSW 그래프를 가진다. 원문과 서버로 확인한 것은 세 가지다.

1. 한 세그먼트 안의 그래프는 고정된 시드로 만들어진다. Lucene `releases/lucene/10.6.0` 태그(커밋 `4ae946e5a9b9`)의 `HnswGraphBuilder.java`가 시드 `randSeed`의 기본값을 42로 두고, 층을 정하는 난수(`SplittableRandom`)를 받은 시드로 만든다. 세그먼트를 쓸 때(`Lucene99HnswVectorsWriter.java`)와 병합할 때(`IncrementalHnswGraphMerger.java`) 모두 이 `randSeed`를 넘긴다(아래 출력). 그래서 같은 벡터를 같은 순서로 넣으면 같은 그래프가 나온다(추론: 원문의 시드에서).
2. 세그먼트를 병합할 때는 가장 큰 세그먼트의 그래프를 바탕으로 삼고 나머지를 넣는다(같은 태그의 `IncrementalHnswGraphMerger.java`). 그래서 병합한 그래프는 입력 세그먼트에 따라 정해진다(추론: 병합의 원문에서). k-NN 플러그인은 그래프 병합의 스레드 수를 `knn.algo_param.index_thread_qty`로 정하고, 1 이하이면 실행기 없이 한 스레드로 병합한다(k-NN `3.10.1.0` 태그(커밋 `1d314c0173b3`)의 `KNN1040PerFieldKnnVectorsFormat.java`). 이 서버의 값은 기본값 1이다.
3. 세그먼트의 경계는 시간에 따라 정해진다. 색인의 `refresh_interval`이 1초이고, 병합 스레드가 4개다. 이때 있던 벡터 색인(검토 뒤에 다시 만든 것, nDCG@10 0.6931)은 크기가 고르지 않은 세그먼트 12개였다. 0.6960을 낸 처음 색인의 세그먼트는 보지 못했다.

```
$ curl -s "$U/_cat/segments/vector?v&h=segment,generation,docs.count,docs.deleted,size,committed,searchable"
segment generation docs.count docs.deleted   size committed searchable
_1               1       2890            0  4.4mb true      true
_d              13      26500            0 40.7mb true      true
_g              16       1507            0  2.3mb true      true
_h              17       2804            0  4.2mb true      true
_o              24       2386            0  3.6mb true      true
_p              25      24524            0 37.7mb true      true
_q              26       2389            0  3.6mb true      true
_r              27       2500            0  3.8mb true      true
_s              28       2601            0  3.9mb true      true
_t              29       2899            0  4.4mb true      true
_u              30       2500            0  3.8mb true      true
_v              31      39101            0 60.5mb true      true
$ curl -s "$U/vector/_settings?include_defaults=true" | python3 -c '
import json,sys
d=json.load(sys.stdin)["vector"]
flat={}
def walk(p,o):
    for k,v in o.items():
        (walk(p+k+".",v) if isinstance(v,dict) else flat.__setitem__(p+k,v))
walk("",d["settings"]); walk("",d["defaults"])
for k in sorted(flat):
    if any(s in k for s in ("refresh_interval","merge.scheduler","merge.policy.segments_per_tier","merge.policy.max_merge_at_once","translog.flush","knn")): print(k,"=",flat[k])
'
index.knn = true
index.knn.advanced.approximate_threshold = 0
index.knn.advanced.filtered_exact_search_threshold = -1
index.knn.algo_param.ef_search = 100
index.knn.derived_source.enabled = true
index.knn.disk.vector.shard_level_rescoring_disabled = false
index.knn.faiss.efficient_filter.disable_exact_search = false
index.knn.memory_optimized_search = false
index.knn.remote_index_build.enabled = true
index.knn.remote_index_build.size.min = 52428800b
index.merge.policy.max_merge_at_once = 10
index.merge.policy.segments_per_tier = 10.0
index.merge.scheduler.auto_throttle = true
index.merge.scheduler.max_force_merge_mb_per_sec = Infinity
index.merge.scheduler.max_merge_count = 9
index.merge.scheduler.max_thread_count = 4
index.refresh_interval = 1s
index.store.stats_refresh_interval = 10s
index.translog.flush_threshold_size = 512mb
$ curl -s "$U/_cluster/settings?include_defaults=true&filter_path=defaults.knn.algo_param*"
{"defaults":{"knn":{"algo_param":{"index_thread_qty":"1"}}}}
```

`$U`는 `http://127.0.0.1:9200`이다. 위 두 출력은 다시 연 뒤의 색인을 만들기 전에 있던 벡터 색인(검토 뒤에 다시 만든 것)에서 받았다. 원문은 아래 주소에서 받아 임시 폴더에 두고, 그 폴더에서 아래 명령을 실행했다.

- `https://raw.githubusercontent.com/apache/lucene/4ae946e5a9b99d1e22c23865c99e561b8dcc9d71/lucene/core/src/java/org/apache/lucene/`의 `util/hnsw/HnswGraphBuilder.java`, `util/hnsw/IncrementalHnswGraphMerger.java`, `codecs/lucene99/Lucene99HnswVectorsWriter.java`(검토 뒤에 받음)
- `https://raw.githubusercontent.com/opensearch-project/k-NN/1d314c0173b3/`의 `src/main/java/org/opensearch/knn/index/codec/KNN1040Codec/KNN1040PerFieldKnnVectorsFormat.java`, `src/main/java/org/opensearch/knn/index/engine/KNNEngine.java`, `src/main/java/org/opensearch/knn/jni/FaissService.java`, `src/main/java/org/opensearch/knn/jni/KNNLibraryLoader.java`, `scripts/build.sh`

```
$ grep -n "randSeed\|DEFAULT_RAND_SEED\|SplittableRandom" lucene/HnswGraphBuilder.java
28:import java.util.SplittableRandom;
60:  private static final long DEFAULT_RAND_SEED = 42;
67:  public static long randSeed = DEFAULT_RAND_SEED;
76:  private final SplittableRandom random;
206:    this.random = new SplittableRandom(seed);
594:  private static int getRandomGraphLevel(double ml, SplittableRandom random) {
$ grep -n "largestGraphReader" lucene/IncrementalHnswGraphMerger.java
54:  protected GraphReader largestGraphReader;
141:        && (largestGraphReader == null
142:            || candidateVectorCount > largestGraphReader.liveVectorCount)) {
143:      largestGraphReader = graphReader;
164:    if (largestGraphReader == null) {
168:    if (!graphReaders.contains(largestGraphReader)) {
169:      graphReaders.addFirst(largestGraphReader);
$ grep -n "randSeed" lucene/Lucene99HnswVectorsWriter.java lucene/IncrementalHnswGraphMerger.java
lucene/Lucene99HnswVectorsWriter.java:807:          HnswGraphBuilder.create(scorerSupplier, M, beamWidth, HnswGraphBuilder.randSeed);
lucene/IncrementalHnswGraphMerger.java:166:          scorerSupplier, M, beamWidth, HnswGraphBuilder.randSeed, maxOrd);
lucene/IncrementalHnswGraphMerger.java:188:        HnswGraphBuilder.randSeed,
$ grep -n "getIndexThreadQty\|mergeThreadCount <= 1\|DEFAULT_MERGE_THREAD_COUNT_AND_EXECUTOR_SERVICE =" knn/KNN1040PerFieldKnnVectorsFormat.java
49:    private static final Tuple<Integer, ExecutorService> DEFAULT_MERGE_THREAD_COUNT_AND_EXECUTOR_SERVICE = Tuple.tuple(1, null);
170:        int mergeThreadCount = KNNSettings.getIndexThreadQty();
183:        if (mergeThreadCount <= 1) {
```

**faiss 엔진이 동작하지 않은 이유 (원문으로 확인)**

사용자가 faiss가 동작하지 않은 기술적 이유도 물었다. 위 「k-NN 플러그인」 절에서 추론으로 적은 것을 같은 k-NN 태그의 원문으로 확인했다.

- 엔진을 적지 않으면 faiss가 쓰인다: `KNNEngine.java`의 `DEFAULT = FAISS`.
- faiss 엔진은 C++ 라이브러리를 JNI로 부른다: `FaissService`의 정적 초기화가 `KNNLibraryLoader.loadFaissLibrary()`를 부르고, 그 안에서 `System.loadLibrary`가 `opensearchknn_faiss`를 찾는다. 이 라이브러리가 `java.library.path`에 없으면 `UnsatisfiedLinkError`가 난다.
- Maven에서 받은 플러그인에 라이브러리가 없는 이유: 배포 스크립트 `scripts/build.sh`의 161번째 줄이 플러그인 zip을 스테이징 저장소(`build/local-staging-repo`)에 내보낸다(162번째 줄은 로컬 Maven 저장소). 그 뒤에 164 ~ 187번째 줄이 `jni/build/release/${libPrefix}*`(168번째 줄의 `libPrefix`는 `libopensearchknn`)을 `lib/`에 담아 zip을 고친다. 스테이징 저장소는 고치기 전의 것이 그대로 `$OUTPUT/maven`으로 복사되고(194 · 195번째 줄), 고친 zip은 `$OUTPUT/plugins`로 복사된다(191 · 192번째 줄). Maven Central의 플러그인이 `$OUTPUT/maven`에서 올라가고 전체 배포본의 플러그인이 `$OUTPUT/plugins`에서 온다는 것은 추론이다(배포 과정과 전체 배포본은 확인하지 않았다). Maven 좌표로 받은 플러그인 폴더에 라이브러리가 없는 것은 위 「k-NN 플러그인」의 출력으로 확인했다.

```
$ grep -n "DEFAULT =" knn/KNNEngine.java
65:    public static final KNNEngine DEFAULT = FAISS;
$ sed -n 34,36p knn/FaissService.java
    static {
        KNNLibraryLoader.loadFaissLibrary();
        initLibrary();
$ grep -n "System.loadLibrary(name)\|loadLibraryByVariant(KNNConstants.FAISS_JNI_LIBRARY_NAME)" knn/KNNLibraryLoader.java
63:                    System.loadLibrary(name);
79:        loadLibraryByVariant(KNNConstants.FAISS_JNI_LIBRARY_NAME);
$ grep -n "publishPluginZipPublicationToMavenLocal\|# Add lib to zip\|cp -v ./jni/build/release\|zip -ur\|cp -v ${distributions}/\*.zip" knn/build.sh
162:./gradlew publishPluginZipPublicationToMavenLocal -Dbuild.snapshot=$SNAPSHOT -Dbuild.version_qualifier=$QUALIFIER -Dopensearch.version=$VERSION
164:# Add lib to zip
182:cp -v ./jni/build/release/${libPrefix}* $distributions/lib
187:zip -ur $zipPath lib
$ grep -n "OUTPUT/plugins" knn/build.sh
191:mkdir -p $OUTPUT/plugins
192:cp -v ${distributions}/*.zip $OUTPUT/plugins
$ grep -n "publishPluginZipPublicationToZipStagingRepository\|libPrefix=\"libopensearchknn\"\|local-staging-repo\|OUTPUT/maven" knn/build.sh   # 검토 뒤에 실행
161:./gradlew publishPluginZipPublicationToZipStagingRepository -Dopensearch.version=$VERSION -Dbuild.snapshot=$SNAPSHOT -Dbuild.version_qualifier=$QUALIFIER
168:libPrefix="libopensearchknn"
194:mkdir -p $OUTPUT/maven/org/opensearch
195:cp -r ./build/local-staging-repo/org/opensearch/. $OUTPUT/maven/org/opensearch
```

**실험: 시간 요인을 하나씩 없애기**

임시 색인(`vecexp`)을 조건마다 두 번 만들고, dev 질의 213개로 검색해 결과(질의마다 문단 ID 100개)의 해시를 비교했다. 스크립트는 저장소 밖에 두었고 손으로 실행했다.

| 조건 | 바꾼 것 |
|---|---|
| A | 없음(그때의 절차) |
| B | 자동 새로 고침을 끄고(`refresh_interval` -1) translog 플러시 문턱을 10gb로 올린 뒤, 끝에 한 세그먼트로 병합 |
| C | B에 더해, 문서 10,000개마다 클라이언트가 새로 고쳐 세그먼트의 경계를 정하고, 색인하는 동안 백그라운드 병합을 막음(`segments_per_tier` · `max_merge_at_once` 100) |

처음에는 A · B만 있는 스크립트를 인자 없이 돌렸다(A · A · B · B를 차례로 실행). 그 뒤 스크립트에 C와 조건을 고르는 인자를 더하고 C만 돌렸다. 아래 스크립트는 C를 더한 뒤의 것이다. A · B를 돌린 처음 스크립트는 남기지 않았고, A · B의 절차는 지금 스크립트의 `chunked=False`인 경우와 같다(추론: 고친 내용에서).

```
$ cat <임시 폴더>/hnsw_determinism.py
"""HNSW 벡터 색인이 다시 만들 때마다 같은 검색 결과를 내는지, 조건 A(지금의 절차)와 B(시간 요인을 없앤 절차)로 두 번씩 본다.
임시 색인 vecexp를 쓰고 끝에 지운다. 저장소에 넣지 않는다."""
import hashlib
import itertools
import json
import sys
import time

from corpus.subset import CACHE, REPO
from embed.vectors import vector_file
from search.index import VECTOR_BULK_SIZE, bulk_body, request
from search.run import TOPICS, read_topics

INDEX = "vecexp"
settings_file = json.loads((REPO / "queries/opensearch/index/vector.json").read_text(encoding="utf-8"))
search = json.loads((REPO / "queries/opensearch/search/vector.json").read_text(encoding="utf-8"))
_, passages = vector_file("passages")
_, queries = vector_file("queries")
subset = CACHE / "subset" / "passages.jsonl"


CHUNK_DOCS = 10_000  # 조건 C: 이 수마다 클라이언트가 새로 고침해 세그먼트의 경계를 정한다


def build(deterministic: bool, chunked: bool = False) -> tuple[list[int], list[int], str]:
    body = json.loads(json.dumps(settings_file))
    if deterministic:
        body["settings"]["index"] |= {"refresh_interval": "-1", "translog": {"flush_threshold_size": "10gb"}}
    if chunked:  # 색인하는 동안 백그라운드 병합이 일어나지 않게 한다
        body["settings"]["index"] |= {"merge": {"policy": {"segments_per_tier": 100, "max_merge_at_once": 100}}}
    request("DELETE", f"/{INDEX}?ignore_unavailable=true")
    request("PUT", f"/{INDEX}", json.dumps(body).encode())
    with subset.open("rb") as lines:
        docs = (json.dumps({"docid": json.loads(line)["docid"], "vector": v}).encode() + b"\n"
                for line, v in zip(lines, passages, strict=True))
        for number, batch in enumerate(itertools.batched(docs, VECTOR_BULK_SIZE), start=1):
            assert not request("POST", f"/{INDEX}/_bulk", bulk_body(batch))["errors"]
            if chunked and number * VECTOR_BULK_SIZE % CHUNK_DOCS == 0:
                request("POST", f"/{INDEX}/_refresh")
    request("POST", f"/{INDEX}/_refresh")
    before = [int(s["docs.count"]) for s in request("GET", f"/_cat/segments/{INDEX}?format=json&h=docs.count")]
    if deterministic:
        request("POST", f"/{INDEX}/_forcemerge?max_num_segments=1")
        request("POST", f"/{INDEX}/_refresh")
    after = [int(s["docs.count"]) for s in request("GET", f"/_cat/segments/{INDEX}?format=json&h=docs.count")]
    template = json.dumps(search, separators=(",", ":"))
    msearch = "".join("{}\n" + template.replace('"{{vector}}"', json.dumps(q)) + "\n" for q in queries)
    responses = request("POST", f"/{INDEX}/_msearch", msearch.encode())["responses"]
    ids = [[h["_id"] for h in r["hits"]["hits"]] for r in responses]
    return before, after, hashlib.sha256(json.dumps(ids).encode()).hexdigest()[:12]


runs = {"A": [("A", False, False)] * 2, "B": [("B", True, False)] * 2, "C": [("C", True, True)] * 2}
for label, deterministic, chunked in [run for name in sys.argv[1:] for run in runs[name]]:
    started = time.perf_counter()
    before, after, digest = build(deterministic, chunked)
    print(f"{label}: 병합 전 세그먼트 {len(before)}개 {sorted(before, reverse=True)} / 검색 때 {len(after)}개, "
          f"결과 해시 {digest}, {time.perf_counter() - started:.0f}초", flush=True)
request("DELETE", f"/{INDEX}")
$ uptime; PYTHONPATH=. uv run python <임시 폴더>/hnsw_determinism.py; uptime   # A · B만 있던 처음 스크립트
 01:43:46 up  2:25,  0 user,  load average: 0.37, 0.41, 3.23
A: 병합 전 세그먼트 12개 [38762, 26215, 24370, 2897, 2888, 2869, 2723, 2616, 2500, 2500, 2261, 2000] / 검색 때 12개, 결과 해시 d8397f7c9267, 51초
A: 병합 전 세그먼트 12개 [37101, 26495, 26227, 2973, 2527, 2500, 2500, 2500, 2500, 2500, 2413, 2365] / 검색 때 12개, 결과 해시 087653588a66, 50초
B: 병합 전 세그먼트 3개 [50079, 49971, 12551] / 검색 때 1개, 결과 해시 83c53b94ed65, 78초
B: 병합 전 세그먼트 3개 [50317, 49971, 12313] / 검색 때 1개, 결과 해시 0080baa0637e, 78초
 01:48:08 up  2:29,  0 user,  load average: 1.95, 1.30, 2.90
$ uptime; PYTHONPATH=. uv run python <임시 폴더>/hnsw_determinism.py C; uptime
 01:48:42 up  2:29,  0 user,  load average: 1.56, 1.27, 2.83
C: 병합 전 세그먼트 12개 [10000, 10000, 10000, 10000, 10000, 10000, 10000, 10000, 10000, 10000, 10000, 2601] / 검색 때 1개, 결과 해시 621944ebad53, 72초
C: 병합 전 세그먼트 12개 [10000, 10000, 10000, 10000, 10000, 10000, 10000, 10000, 10000, 10000, 10000, 2601] / 검색 때 1개, 결과 해시 621944ebad53, 70초
 01:51:09 up  2:32,  0 user,  load average: 1.94, 1.62, 2.74
```

- A: 세그먼트의 크기가 두 번 달랐고, 결과 해시도 달랐다.
- B: 자동 새로 고침을 꺼도 병합 전 세그먼트가 조금 달랐다(50,079와 50,317). 서버가 메모리 버퍼를 디스크에 쓰는 시점도 시간에 따라 정해진다고 보았다(추론, 서버의 원문은 확인하지 않았다). 그래서 한 세그먼트로 병합한 그래프도 달랐다.
- C: 두 번 모두 세그먼트가 같았고(10,000 × 11 + 2,601), 결과 해시도 같았다. 두 번은 모두 부하가 낮을 때(1분 부하 평균 2 미만) 돌렸다. 부하가 높을 때도 같은지는 확인하지 못했다.

**이슈 변경**

#13의 본문에서 CI 상자를 채우고, 「다시 연 이유」와 새 완료 조건 다섯 줄, 사용자가 승인한 검사 지점 세 줄을 더한 뒤 다시 열었다. 색인이 오래되었는지 확인하는 일은 이슈 #27로 발행했다. #27은 #13에, #15는 #27에 막힌다.

```
$ gh issue edit 13 --body-file <임시 폴더>/13-reopen.md && gh issue reopen 13 --comment "$(cat <임시 폴더>/13-reopen-comment.md)" && gh issue view 13 --json state,labels,body --jq '.state, [.labels[].name], ([.body | split("\n")[] | select(startswith("- ["))] | map(.[0:5]) | join(" "))'
https://github.com/procloudkim/2026-search-ranking-lab/issues/13
✓ Reopened issue #13 ([1단계] 임베딩 벡터 검색 한 줄)
OPEN
["ready-for-agent"]
- [x] - [x] - [x] - [x] - [x] - [x] - [x] - [ ] - [ ] - [ ] - [ ] - [ ]
$ uv run python -m checks.public_text issue <임시 폴더>/ticket-index-provenance.md && gh issue create --title "[1단계] 색인이 지금의 입력으로 만들어졌는지 검색할 때 확인" --body-file <임시 폴더>/ticket-index-provenance.md --label needs-triage
https://github.com/procloudkim/2026-search-ranking-lab/issues/27
$ for n in 27 15; do gh api $R/issues/$n/dependencies/blocked_by --jq "\"#$n blocked_by: \" + ([.[] | \"\(.number) \(.state)\"] | join(\", \"))"; done
#27 blocked_by: 13 open
#15 blocked_by: 12 closed, 14 open, 27 open
```

`$R`는 `repos/procloudkim/2026-search-ranking-lab`이다. #13의 본문과 댓글은 올리기 전에 공개 글 검사를 통과했다. 검사는 위반이 없으면 아무것도 출력하지 않으므로, 둘 다 통과했을 때만 문장을 내게 이어 붙였다.

```
$ uv run python -m checks.public_text issue <임시 폴더>/13-reopen.md && uv run python -m checks.public_text issue <임시 폴더>/13-reopen-comment.md && echo "두 글 공개 글 검사 통과"
두 글 공개 글 검사 통과
```

**수정**

- `queries/opensearch/index/vector.json`: 색인 설정에 `refresh_interval` -1, 병합 정책(`segments_per_tier` · `max_merge_at_once` 100), translog 플러시 문턱 10gb를 더했다. 실험의 조건 C와 같은 값이다.
- `search/index.py`: 벡터 색인이면 문서를 `SEGMENT_DOCS`(10,000)개씩 넣고 그때마다 새로 고친다. 다 넣은 뒤 세그먼트의 크기를 `segment_sizes`로 낸 기대값과 대조하고, 다르면 멈춘다. 같으면 한 세그먼트로 병합하고, 세그먼트가 하나가 아니면 멈춘다. 기준선과 nori는 전과 같다.
- `embed/vectors.py`: `vector_file`이 목록 파일의 `limit`과 입력 해시를 지금 파일과 대조하고, 다르면 멈춘다(G1).
- `queries/README.md`, README, 계획 4.1절 24번에 이 절차를 적었다.

검사는 승인한 세 지점에 두었고, 셋 다 고치기 전에 실패하는 것을 먼저 보였다.

```
$ uv run pytest search/test_index.py -q -p no:cacheprovider 2>&1 | tail -1   # segment_sizes를 만들기 전
1 error in 0.23s
$ uv run pytest search/test_index.py -q -p no:cacheprovider 2>&1 | tail -1   # 검사의 설정을 고치고 설정 파일은 고치기 전
1 failed, 3 passed in 0.24s
$ uv run pytest embed/test_vectors.py -q -p no:cacheprovider 2>&1 | grep -E "^FAILED|^E .*(DID NOT|Failed)|passed|failed" | head -4   # vector_file을 고치기 전
E       Failed: DID NOT RAISE SystemExit
FAILED embed/test_vectors.py::test_vector_file_refuses_embeddings_made_from_other_inputs_or_by_a_trial_run
1 failed, 3 passed in 0.21s
```

색인 코드가 병합 전 세그먼트의 크기가 다를 때 실제로 멈추는지는 그런 경우를 만들어 보지 않아서 확인하지 못했다. 아래 세 번의 색인에서는 멈추지 않았다.

**재현: 세 번 다시 만들기**

고친 절차로 벡터 색인을 세 번 다시 만들고 그때마다 검색했다. 세 검색 결과 파일의 해시가 같고(`609e6104…`), 세 번 모두 세그먼트가 하나(문서 112,601개)였다. 세 번을 돌리기 전과 뒤에 잰 1분 부하 평균은 2 미만이었다. 부하가 높을 때 같은지는 확인하지 못했다. 색인 시간(약 70초)은 한 번씩 잰 값이고, 색인 시간은 이슈 #16이 잰다.

```
$ (uptime; for i in 1 2 3; do make index INDEX=vector 2>&1 | tail -1; make search INDEX=vector 2>&1 | tail -1; sha256sum artifacts/runs/vector.trec; curl -s "http://127.0.0.1:9200/_cat/segments/vector?h=segment,docs.count"; done; uptime) > <임시 폴더>/rebuild3.log 2>&1; cat <임시 폴더>/rebuild3.log
 02:01:09 up  2:42,  0 user,  load average: 0.56, 0.62, 1.64
색인 vector: 문서 112,601개, 샤드 1개, 복제본 0개, 색인을 만들고 넣고 새로 고치는 데 70.1초
검색 결과 vector: 질의 213개, 결과가 100건보다 적은 질의 0개 (결과가 없는 질의 []), 검색 0.2초
609e6104a712a03bc8f024be90d492f0cb27efa1e69aa30c5ce752aa55311c03  artifacts/runs/vector.trec
_c 112601
색인 vector: 문서 112,601개, 샤드 1개, 복제본 0개, 색인을 만들고 넣고 새로 고치는 데 71.1초
검색 결과 vector: 질의 213개, 결과가 100건보다 적은 질의 0개 (결과가 없는 질의 []), 검색 0.1초
609e6104a712a03bc8f024be90d492f0cb27efa1e69aa30c5ce752aa55311c03  artifacts/runs/vector.trec
_c 112601
색인 vector: 문서 112,601개, 샤드 1개, 복제본 0개, 색인을 만들고 넣고 새로 고치는 데 69.5초
검색 결과 vector: 질의 213개, 결과가 100건보다 적은 질의 0개 (결과가 없는 질의 []), 검색 0.1초
609e6104a712a03bc8f024be90d492f0cb27efa1e69aa30c5ce752aa55311c03  artifacts/runs/vector.trec
_c 112601
 02:04:52 up  2:46,  0 user,  load average: 1.52, 1.08, 1.60
```

**결과 표**

벡터 줄은 이 절차로 만든 색인의 값이 되었다. nDCG@10은 0.6962, 기준선과의 차이는 +0.3561 [+0.3047, +0.4076]이다. 이 값을 보고 설정을 바꾸지 않았다(원칙 6). 이전의 두 값(0.6960, 0.6931)은 세그먼트가 시간에 따라 나뉘는 처음 절차의 색인에서 나왔다. 두 값이 다른 원인도 이것으로 본다(추론: 0.6960을 낸 처음 색인의 세그먼트는 보지 못했다. 처음 절차를 같은 코드와 입력으로 두 번 돌린 실험 A에서 세그먼트와 결과가 달랐다. 두 색인 사이에 `search/index.py`가 바뀌었지만, 코드를 읽으면 보내는 문서와 순서는 같다). 그래서 이 값과 이전 값 가운데 어느 쪽이 맞는지를 비교하지 않는다.

```
$ make eval
uv run python -m eval.table
| 줄 | 설정 파일 | nDCG@10 | 직전 줄과의 차이 [95% 구간] | 기준선과의 차이 [95% 구간] | Recall@100 | MRR@10 | 비고 |
|---|---|---|---|---|---|---|---|
| BM25 기준선 (형태소 분석 없음) | [`eval/experiments/baseline.toml`](eval/experiments/baseline.toml) | 0.3401 |  |  | 0.6099 | 0.3871 |  |
| BM25 + nori 형태소 분석 | [`eval/experiments/nori.toml`](eval/experiments/nori.toml) | 0.5801 | +0.2400 [+0.1950, +0.2863] | +0.2400 [+0.1950, +0.2863] | 0.9546 | 0.5759 |  |
| multilingual-e5-small 벡터 검색 (근사, HNSW) | [`eval/experiments/vector.toml`](eval/experiments/vector.toml) | 0.6962 | +0.3561 [+0.3047, +0.4076] | +0.3561 [+0.3047, +0.4076] | 0.9763 | 0.7563 |  |

| 줄 | 직전 줄 | 오른 질의 | 내린 질의 | 같은 질의 |
|---|---|---|---|---|
| BM25 + nori 형태소 분석 | BM25 기준선 (형태소 분석 없음) | 126 | 24 | 63 |
| multilingual-e5-small 벡터 검색 (근사, HNSW) | BM25 기준선 (형태소 분석 없음) | 145 | 20 | 48 |
```

**검토**

이 절을 쓴 뒤 코드 검토를 표준 축과 명세 축으로 한 번씩 돌렸다. 지적과 한 일이다.

| 지적 | 축 | 한 일 |
|---|---|---|
| 「두 글 공개 글 검사 통과」를 낸 명령이 없음. 검사는 통과하면 아무것도 출력하지 않는다 | 표준 | 그 문장을 낸 `echo`까지 포함한 명령과 출력을 더했다 |
| 세그먼트 12개와 설정을 「처음 만든 벡터 색인」에서 받았다고 씀. 그때 있던 것은 검토 뒤에 다시 만든 색인(0.6931)이다 | 표준 | 바로잡고, 0.6960을 낸 색인의 세그먼트는 보지 못했다고 적었다 |
| 0.6960과 0.6931이 다른 원인을 사실처럼 씀(이 절, README, 계획 4.1절 24번) | 표준 | 추론이라고 밝히고, 같은 코드와 입력으로 결과가 달랐던 실험 A를 근거로 적었다 |
| faiss 절의 「Maven에 올린 뒤(162번째 줄)」: 162번째 줄은 로컬 Maven 저장소다. `libopensearchknn*`이 원문에서는 `${libPrefix}*`다 | 표준 | 스테이징 저장소(161번째 줄)와 `$OUTPUT/maven`(194 · 195번째 줄), `libPrefix`(168번째 줄)를 원문으로 더하고, 배포 과정은 추론이라고 밝혔다 |
| 시드 42가 그래프를 만드는 곳까지 넘어가는 줄이 없음 | 표준 | 세그먼트를 쓸 때와 병합할 때 `randSeed`를 넘기는 줄을 원문에서 더했다 |
| 기대와 다른 세그먼트로 멈춰도 색인이 남아, `make search`가 그 색인을 쓸 수 있음 | 표준(판단) | 두 대조 모두 색인을 지운 뒤 멈추게 했다. 멈추는 경우를 만들어 보지 않아서, 실제로 지우고 멈추는지는 확인하지 못했다 |
| 결정성이 기대는 서버 설정(`index_thread_qty` 1)을 코드가 확인하지 않음 | 표준(판단) | 벡터 색인을 만들기 전에 그 값(바꾼 값과 기본값 모두)이 1인지 확인하고, 아니면 멈추게 했다. 값을 읽는 부분은 아래 출력으로 보였고, 값이 1이 아닐 때 멈추는지는 확인하지 못했다 |
| README와 계획이 부하 조건 없이 「같은 결과」라고 씀 | 표준(판단) | 부하가 낮을 때 확인했다고 적었다 |
| 대조할 때와 오류 문장에서 세그먼트 목록을 따로 받음. `SEGMENT_DOCS`의 주석 「`VECTOR_BULK_SIZE`의 배수」가 쓸모없어짐 | 표준(판단) | 한 번 받은 목록을 쓰게 하고, 주석에서 그 말을 뺐다 |
| `pytest.raises(SystemExit)`에 `match`가 없음. 바뀐 입력의 경우가 따로 실패하는 것을 보이지 않음 | 명세 | 두 경우에 `match`를 두고, 입력 해시 대조를 뺀 코드에서 검사가 실패하는 것을 보였다(아래) |
| 「백그라운드 병합을 막는다」가 실제로는 문턱(`segments_per_tier` 100)이다 | 명세 | 고치지 않았다. 세그먼트는 12개여서 문턱에 닿지 않고, 병합 전 세그먼트의 크기를 코드가 대조한다 |
| 색인 시간의 문구 「새로 고치는 데」가 벡터 색인에서는 병합까지 포함함 | 표준(판단) | 코드는 고치지 않았다. 벡터 색인의 이 시간에는 한 세그먼트로 병합하는 시간도 들어 있다 |
| `if vector_fields`의 분기가 세 번, 입력 해시를 대조하는 반복이 세 곳, 「10,000」이 문서 다섯 곳에 있음, `SEGMENT_DOCS`가 목록 파일에 없음 | 표준(판단) | 고치지 않았다. 코드의 값은 커밋으로 남는다 |

```
$ cp embed/vectors.py <임시 폴더>/vectors.py.bak; uv run pytest $t -q -p no:cacheprovider 2>&1 | tail -1
1 passed in 0.16s
$ echo "== 입력 해시 대조를 빼면"; python3 - <<'EOF'
import pathlib
p=pathlib.Path("embed/vectors.py"); s=p.read_text()
a="    if changed:\n        raise SystemExit("
assert s.count(a)==1; p.write_text(s.replace(a,"    if False:\n        raise SystemExit("))
EOF
$ uv run pytest $t -q -p no:cacheprovider 2>&1 | grep -E "^E .*DID NOT|passed|failed"; cp <임시 폴더>/vectors.py.bak embed/vectors.py; cmp embed/vectors.py <임시 폴더>/vectors.py.bak && echo "되돌림"; uv run pytest $t -q -p no:cacheprovider 2>&1 | tail -1
== 입력 해시 대조를 빼면
E       Failed: DID NOT RAISE SystemExit
1 failed in 0.18s
되돌림
1 passed in 0.15s
$ PYTHONPATH=. uv run python -c "
from search.index import request
knn = request('GET', '/_cluster/settings?include_defaults=true&filter_path=*.knn.algo_param.index_thread_qty')
print({group['knn']['algo_param']['index_thread_qty'] for group in knn.values()})"
{'1'}
```

`$t`는 `embed/test_vectors.py::test_vector_file_refuses_embeddings_made_from_other_inputs_or_by_a_trial_run`이다. 위 명령들은 한 줄로 이어 실행했고, 이 기록에서는 읽기 쉽게 나누었다. 처음에 쓴 스레드 수 확인은 `flat_settings`를 붙여 빈 응답(`{}`)을 받아서, 위 형태로 고쳤다.

고친 색인 코드로 벡터 색인을 한 번 더(네 번째) 만들었다. 검색 결과 파일의 해시가 앞의 세 번과 같다(`609e6104…`). 실험과 원문의 출력은 이 저장소의 코드에 달려 있지 않아서 다시 받지 않았다. 세 번 다시 만든 출력과 결과 표는 색인 코드에 달려 있다. 네 번째 검색 결과 파일의 해시가 같아서 결과 표도 같아야 하고, `make eval`을 다시 돌려 README가 바뀌지 않는 것을 보였다(아래 두 번째 출력).

```
$ (uptime; make index INDEX=vector 2>&1 | tail -1; make search INDEX=vector 2>&1 | tail -1; sha256sum artifacts/runs/vector.trec; git status --short artifacts/; uptime) 2>&1 | tee <임시 폴더>/rebuild4.log
 02:16:55 up  2:58,  0 user,  load average: 0.59, 0.73, 1.22
색인 vector: 문서 112,601개, 샤드 1개, 복제본 0개, 색인을 만들고 넣고 새로 고치는 데 70.6초
검색 결과 vector: 질의 213개, 결과가 100건보다 적은 질의 0개 (결과가 없는 질의 []), 검색 0.1초
609e6104a712a03bc8f024be90d492f0cb27efa1e69aa30c5ce752aa55311c03  artifacts/runs/vector.trec
 M artifacts/runs/vector.json
 M artifacts/runs/vector.trec
 02:18:10 up  2:59,  0 user,  load average: 1.05, 0.85, 1.23
```

`git status`의 두 줄은 커밋(0879686)의 벡터 결과와 견준 것이다.

```
$ sha256sum README.md > <임시 폴더>/readme-before.sha; make eval >/dev/null 2>&1; sha256sum README.md | diff - <임시 폴더>/readme-before.sha && echo "README 그대로"; cat <임시 폴더>/readme-before.sha
README 그대로
6467e502ee4b09bebf8af56d5d21194d181cf55d6d9fe37b99ef20b947a1b474  README.md
```

이 「검토」의 지적은 표준 축 하나로 다시 검토했다. 그 재검토가 짚은 다섯 가지(0.6931 색인의 세그먼트는 본 것, 결과 표를 다시 받지 않은 이유, 병합의 추론 표시, 멈추는 경로를 확인하지 못한 것, 줄여 적은 명령)와 부하를 잰 횟수, 계획의 「끄고」를 이 절과 계획에서 고쳤다. 재검토 뒤에는 다시 검토하지 않았다.

**전체 검사와 타입 검사**

이 절을 쓴 뒤에 실행했다.


```
$ make test typecheck
uv run pytest
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0
rootdir: <저장소>
configfile: pyproject.toml
testpaths: eval, corpus, search, checks, embed
collected 85 items

eval/test_bootstrap.py ......                                            [  7%]
eval/test_metrics.py .........                                           [ 17%]
eval/test_probes.py ....x...                                             [ 27%]
eval/test_public_tool.py .....                                           [ 32%]
eval/test_run_file.py .......                                            [ 41%]
eval/test_table.py .........                                             [ 51%]
corpus/test_data_counts.py ...                                           [ 55%]
corpus/test_subset.py .........                                          [ 65%]
search/test_index.py ....                                                [ 70%]
search/test_queries_readme.py ...                                        [ 74%]
search/test_run.py ....                                                  [ 78%]
checks/test_log.py ..                                                    [ 81%]
checks/test_public_text.py ..........                                    [ 92%]
embed/test_speed.py ..                                                   [ 95%]
embed/test_vectors.py ....                                               [100%]

======================== 84 passed, 1 xfailed in 11.31s ========================
uv run mypy eval corpus search checks embed
Success: no issues found in 30 source files
```

## 2026-12-06

### 이슈 #14: 임베딩 모델의 ONNX 전후

**정한 것 (사용자, 2026-12-06)**

구현하기 전에 검사 지점과 측정 방법의 초안을 보였고, 사용자가 권장안대로 승인했다. 승인한 검사 지점은 이슈 본문의 「검사 지점」 절에 넣었다.

| 정할 것 | 고른 것 |
|---|---|
| 무엇을 세 번 잴지 | 부분집합 전체를 방식마다 세 번 임베딩한다. PyTorch와 ONNX Runtime을 번갈아 실행하고, 실행마다 질의 지연 시간도 잰다. 세 번이 같은 벡터 해시를 내는지도 본다. 버린 대안은 「부분집합 전체는 한 번, 이슈 #9의 표본 1,000문단과 질의 지연 시간은 세 번」이었다 |
| 버리는 기준 (측정 전에 고정) | 실행마다 시작하기 전에 1분 부하 평균이 1 미만이 될 때까지 기다린다. 시간을 잰 구간마다 다른 프로세스가 쓴 CPU(`/proc/stat`의 일한 시간 - 이 프로세스의 CPU 시간)를 구간의 길이로 나눈 값이 1코어 이상이면 그 측정을 버리고 다시 잰다. 측정하는 동안 OpenSearch는 내리고 다른 작업을 하지 않는다. 승인을 받을 때 보인 근거는, OpenSearch가 떠 있고 쉬는 상태에서 10초 동안 잰 전체 CPU 사용이 0.457코어였다는 것이다(아래 출력) |
| 설정 파일 | ONNX Runtime의 설정은 새 파일 `embed/model_onnx.toml`에 두고 `embed/model.toml`은 고치지 않는다. `embed/model.toml`을 고치면 PyTorch 임베딩의 목록 파일이 적은 입력 해시가 맞지 않게 되고, 그 목록 파일을 입력으로 적은 벡터 줄의 목록 파일도 맞지 않게 된다 |
| 색인과 임베딩 | 색인 이름이 임베딩 설정을 고른다(`embed/vectors.py`의 `EMBEDDINGS`: `vector` → PyTorch, `vector_onnx` → ONNX Runtime). 색인 설정과 검색 질의는 `vector`의 파일과 같다 |
| 결과 표의 줄 | `eval/experiments/vector_onnx.toml`. 직전 줄은 벡터 줄(`vector.toml`)이다. 표는 설정 파일 이름의 순서로 놓이는데, 밑줄(`_`)은 `.`보다 뒤에 정렬되어 이 줄이 벡터 줄 아래에 온다(`-`는 앞에 정렬된다) |
| 두 방식의 비교 | 벡터의 코사인 유사도와 상위 10건이 달라진 질의의 수는 저장소 밖의 스크립트로 계산하고, 스크립트와 출력을 이 절에 둔다 |

```
$ curl -fs -o /dev/null http://127.0.0.1:9200 && echo "OpenSearch 떠 있음" || echo "OpenSearch 내려감"; python3 -I -c '
import os, time
def busy():
    f = open("/proc/stat").readline().split()
    u, n, s, i, w, q, sq, st = map(int, f[1:9])
    return (u + n + s + q + sq + st) / 100
b0, t0 = busy(), time.monotonic(); time.sleep(10); b1, t1 = busy(), time.monotonic()
print("쉬는 동안 CPU 사용(코어 평균): %.3f" % ((b1 - b0) / (t1 - t0)), "부하 평균", os.getloadavg())
'
OpenSearch 떠 있음
쉬는 동안 CPU 사용(코어 평균): 0.457 부하 평균 (0.6337890625, 0.75341796875, 0.84033203125)
```

**구현**

- `embed/model_onnx.toml`: `embed/model.toml`과 같고, `backend = "onnx"`, `onnx_file = "onnx/model.onnx"`, `output = "e5-small-onnx"`만 다르다. ONNX 파일은 이슈 #9에서 속도를 잰, 모델 저장소의 양자화하지 않은 파일이다.
- `embed/vectors.py`: 설정 파일을 인자로 받는다(`make embed EMBED=embed/model_onnx.toml`). ONNX Runtime이면 이슈 #9의 `embed/speed.py`와 같은 인자(`provider` CPU, `intra_op_num_threads` 12, `file_name`)로 모델을 불러오고, 목록 파일에 ONNX 파일 이름과 onnxruntime · optimum-onnx의 판을 더 적는다. PyTorch의 목록 파일은 전과 같은 열쇠만 적는다. 실행마다 시작할 때의 1분 부하 평균, 문단 전체와 질의 전체를 임베딩한 시간, 질의를 하나씩(배치 1) 임베딩한 지연 시간의 p50 · p95, 그리고 시간을 잰 구간마다 다른 프로세스가 쓴 CPU를 출력한다. 시간은 목록 파일에 넣지 않는다(이슈 #13에서 목록 파일의 해시가 실행마다 바뀌지 않게 뺐다). `vector_file`은 색인 이름을 받아 `EMBEDDINGS`에서 설정 파일을 고른다. 이 함수를 부르는 `search/index.py`와 `search/run.py`는 색인 이름을 넘긴다.
- `queries/opensearch/index/vector_onnx.json`, `queries/opensearch/search/vector_onnx.json`: `vector`의 두 파일을 복사했다. `queries/README.md`에 두 줄을 더했다.
- `Makefile`: `EMBED` 변수(기본 `embed/model.toml`). 계획 6절의 산출물 설명과 README를 고쳤다.

**검사**

승인한 검사 지점마다 실패를 먼저 보고 구현했다. 아래는 구현하기 전에 본 실패의 출력이다(명령은 `uv run pytest <파일> -q`이고 출력의 끝만 옮겼다).

```
# 측정 보조 함수(percentiles, busy_seconds, other_cores)를 불러오지 못해 수집에서 멈춘다
$ uv run pytest embed/test_vectors.py -q 2>&1 | tail -3
ERROR embed/test_vectors.py
!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
1 error in 0.26s
# 두 설정 파일: ONNX_CONFIG를 불러오지 못한다
$ uv run pytest embed/test_vectors.py -q 2>&1 | tail -3
ERROR embed/test_vectors.py
!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
1 error in 0.36s
# 색인 이름 → 임베딩
$ uv run pytest embed/test_vectors.py -q 2>&1 | grep -E "Error|passed|failed" | tail -4
E           AttributeError: <module 'embed.vectors' from '<저장소>/embed/vectors.py'> has no attribute 'EMBEDDINGS'
embed/test_vectors.py:76: AttributeError
1 failed, 6 passed in 0.26s
# 질의문 파일: 파일이 없다. 파일을 복사한 뒤에는 검사 6이 queries/README.md에 두 줄이 없다고 실패했다
$ uv run pytest search/test_index.py -q 2>&1 | grep -E "Error|passed|failed" | tail -2
/usr/lib/python3.12/pathlib.py:1015: FileNotFoundError
1 failed, 4 passed in 0.28s
$ uv run pytest search -q 2>&1 | grep -E "^FAILED|Error:|passed|failed" | tail -3
E       AssertionError: assert ({'opensearch...json'}, set()) == (set(), set())
FAILED search/test_queries_readme.py::test_queries_readme_matches_actual_files
1 failed, 11 passed in 0.50s
# 두 목록 파일: ONNX 임베딩과 vector_onnx 검색을 실행하기 전이다
$ uv run pytest embed search -q 2>&1 | grep -E "^FAILED|passed|failed" | tail -4
FAILED embed/test_vectors.py::test_embedding_manifest_names_the_model_of_the_plan[onnx]
FAILED search/test_run.py::test_manifest_matches_run_file_and_inputs[vector_onnx]
2 failed, 21 passed in 0.68s
```

- `embed/test_vectors.py`: p50 · p95를 손으로 계산한 두 예(1 ~ 21 → 11, 20. 10과 20 → 15, 19.5)와, `/proc/stat` 첫 줄을 손으로 만든 줄의 일한 시간(1.71초)과 다른 프로세스의 CPU(1코어)를 대조한다. 두 설정 파일이 `backend`, `output`, `onnx_file`만 다른지 본다. 임베딩 목록 파일의 검사를 두 설정 파일로 넓혔다. `vector_file` 검사는 임시 폴더에 두 색인의 목록 파일과 벡터를 두고 색인마다 자기 벡터를 읽는지 본다.
- `search/test_index.py`: `vector_onnx`의 색인 설정과 검색 질의가 `vector`의 것과 같다. `search/test_run.py`: `vector_onnx`를 더하고, 두 벡터 줄의 목록 파일이 각각 PyTorch와 ONNX Runtime의 임베딩 목록 파일을 입력으로 적는지 본다.
- 고치지 않은 검사(검사 5, README와 결과 표의 대조, 질의별 변화의 세 수, 검사 3)는 모든 검색 결과 파일이나 모든 실험 설정 파일을 읽으므로 새 줄에도 적용된다. 아래 「전체 검사와 타입 검사」에서 이 검사들이 새 줄과 함께 통과했다. `eval/test_public_tool.py`의 검사 수는 이슈 #13 절의 마지막 출력에서 5개(`.....`)였고, 아래 「전체 검사와 타입 검사」의 출력에서 6개다.
- ONNX Runtime이 스레드 12개를 실제로 쓰는지는 검사하지 못한다. 아래 「CPU 시간의 셈」에서 같은 질의 하나를 20초 동안 되풀이해 임베딩한 한 번의 실험에서, ONNX Runtime으로 임베딩하는 프로세스는 평균 11.99코어를 썼다. 같은 절의 두 번째 실험에서는 ONNX Runtime의 문단 구간이 12.62코어, 질의 213개 구간이 14.29코어로 12를 넘었다. 스레드 12는 모델을 실행하는 스레드의 설정이고, 토큰화(tokenizers)의 스레드는 두 방식 모두 라이브러리의 기본값이다. 12를 넘은 몫이 무엇인지는 확인하지 못했다.

**시험 실행과 다른 프로세스의 CPU**

앞의 1,000문단으로 두 방식을 시험 실행했다. 시험 실행 전에 #13의 PyTorch 벡터 파일을 `~/.cache/search-ranking-lab/embeddings/e5-small-torch-issue13/`에 복사했다(해시가 #13의 목록 파일과 같다). 다시 임베딩하면 벡터 파일을 덮어쓰기 때문이다.

```
$ cd ~/.cache/search-ranking-lab/embeddings && mkdir -p e5-small-torch-issue13 && cp -p e5-small-torch/*.f32 e5-small-torch-issue13/ && sha256sum e5-small-torch-issue13/*.f32
59b30eda985cd39bb82e50decfb552c37c2f463e7e8189c62e03607e612b6a7b  e5-small-torch-issue13/passages.f32
d4d6b7d5f574043eec3cdea5539d0203248a2cc8e9eddc094f1fe1999f9a015d  e5-small-torch-issue13/queries.f32
$ for c in embed/model_onnx.toml embed/model.toml; do uv run --group embed python -m embed.vectors $c 1000 2>&1 | grep -v -i warn | grep -v ' / '; done
intfloat/multilingual-e5-small (onnx): 문단 1,000개, 질의 213개, 배치 32, 스레드 12, 시작할 때 1분 부하 평균 1.38
Token indices sequence length is longer than the specified maximum sequence length for this model (605 > 512). Running this sequence through the model will result in indexing errors
  passages.f32: 1,000개에 9.6초, 다른 프로세스의 CPU 평균 0.64코어
  queries.f32: 213개에 0.4초, 다른 프로세스의 CPU 평균 0.38코어
  질의 지연 시간(질의 213개를 하나씩): p50 4.4ms, p95 6.5ms, 다른 프로세스의 CPU 평균 0.33코어
passages: 1,000개, 벡터 길이 1.000000 ~ 1.000000, 512토큰에서 잘린 입력 16개
queries: 213개, 벡터 길이 1.000000 ~ 1.000000, 512토큰에서 잘린 입력 0개
intfloat/multilingual-e5-small (torch): 문단 1,000개, 질의 213개, 배치 32, 스레드 12, 시작할 때 1분 부하 평균 3.51
Token indices sequence length is longer than the specified maximum sequence length for this model (605 > 512). Running this sequence through the model will result in indexing errors
  passages.f32: 1,000개에 15.8초, 다른 프로세스의 CPU 평균 1.10코어
  queries.f32: 213개에 0.5초, 다른 프로세스의 CPU 평균 1.45코어
  질의 지연 시간(질의 213개를 하나씩): p50 12.6ms, p95 16.4ms, 다른 프로세스의 CPU 평균 2.02코어
passages: 1,000개, 벡터 길이 1.000000 ~ 1.000000, 512토큰에서 잘린 입력 16개
queries: 213개, 벡터 길이 1.000000 ~ 1.000000, 512토큰에서 잘린 입력 0개
```

PyTorch에서만 다른 프로세스의 CPU가 1코어를 넘었다. 한 번 더 시험 실행해도 1.45 ~ 2.10코어였다(아래 출력). 이 실행을 백그라운드로 띄우고 14초 뒤에, 프로세스마다 CPU 시간을 재는 스크립트(`who_uses_cpu.py`)를 6초 동안 돌렸다. 그 6초 동안 시험 실행의 프로세스(`python3`)는 0.58코어만 썼으므로, 그 구간은 임베딩(12코어) 전이어서 임베딩 구간과 겹치지 않았다고 본다(추론). 그래서 이 출력으로는 임베딩 구간의 다른 프로세스를 가리지 못했다. 이때 전체 일한 시간(1.82코어)과 보이는 프로세스의 합(0.99코어)의 차이가 무엇인지도 확인하지 못했다.

```
$ cat <임시 폴더>/who_uses_cpu.py
"""두 시점 사이에 프로세스(스레드 포함)마다 쓴 CPU 시간을 /proc/<pid>/stat에서 재어 많이 쓴 순서로 출력한다."""
import os, sys, time
HZ = os.sysconf("SC_CLK_TCK")
def sample():
    out = {}
    for pid in os.listdir("/proc"):
        if not pid.isdigit(): continue
        try: s = open(f"/proc/{pid}/stat").read()
        except OSError: continue
        name = s[s.index("(") + 1:s.rindex(")")]; f = s[s.rindex(")") + 2:].split()
        out[pid] = (name, (int(f[11]) + int(f[12])) / HZ)  # utime, stime
    return out
def busy():
    u, n, s, i, w, q, sq, st = map(int, open("/proc/stat").readline().split()[1:9]); return (u + n + s + q + sq + st) / HZ
a, b0, t0 = sample(), busy(), time.monotonic(); time.sleep(float(sys.argv[1])); b, b1, t1 = sample(), busy(), time.monotonic()
wall = t1 - t0
used = sorted(((b[p][1] - a[p][1], b[p][0], p) for p in b if p in a), reverse=True)
print(f"전체 일한 시간 {(b1 - b0) / wall:.2f}코어, 프로세스 합 {sum(u for u, *_ in used) / wall:.2f}코어")
for u, name, pid in used[:6]: print(f"  {u / wall:6.2f}코어  {pid} {name}")
$ (uv run --group embed python -m embed.vectors embed/model.toml 1000 > <임시 폴더>/torch-trial2.log 2>&1 &) ; sleep 14; python3 -I <임시 폴더>/who_uses_cpu.py 6
전체 일한 시간 1.82코어, 프로세스 합 0.99코어
    0.58코어  174698 python3
    0.19코어  175185 node-MainThread
    0.11코어  1165 claude
    0.04코어  867 claude
    0.02코어  4740 chrome
    0.01코어  85799 chrome
$ grep -v -i warn <임시 폴더>/torch-trial2.log | grep -v ' / ' | grep -v "Token indices"
intfloat/multilingual-e5-small (torch): 문단 1,000개, 질의 213개, 배치 32, 스레드 12, 시작할 때 1분 부하 평균 4.09
  passages.f32: 1,000개에 15.8초, 다른 프로세스의 CPU 평균 1.48코어
  queries.f32: 213개에 0.5초, 다른 프로세스의 CPU 평균 1.45코어
  질의 지연 시간(질의 213개를 하나씩): p50 12.3ms, p95 15.9ms, 다른 프로세스의 CPU 평균 2.10코어
passages: 1,000개, 벡터 길이 1.000000 ~ 1.000000, 512토큰에서 잘린 입력 16개
queries: 213개, 벡터 길이 1.000000 ~ 1.000000, 512토큰에서 잘린 입력 0개
```

**CPU 시간의 셈**

PyTorch로 실행할 때 이 프로세스의 CPU 시간이 덜 세어져서 다른 프로세스의 몫이 커 보이는지 확인했다. 같은 구간에서 CPU 시간을 다섯 가지로 쟀다: `/proc/stat`의 전체 일한 시간, `os.times()`(코드가 쓰는 값), `/proc/self/stat`, 스레드마다 실제로 실행된 시간(`/proc/self/task/*/schedstat`), 이 프로세스 말고 보이는 프로세스의 합(`/proc/<pid>/stat`). 스크립트는 저장소 밖에 두었고 손으로 실행했다.

```
$ cat <임시 폴더>/accounting.py
"""한 구간에서 CPU 시간을 다섯 가지로 재어, '다른 프로세스의 CPU'가 실제 다른 프로세스인지 계산 방식의 차이인지 가린다.
인자: idle | torch | onnx. idle은 아무것도 하지 않고, 나머지는 같은 질의 하나를 SECONDS초 동안 되풀이해 임베딩한다."""
import os, sys, time, tomllib
from pathlib import Path
SECONDS = 20
HZ = os.sysconf("SC_CLK_TCK")
me = str(os.getpid())

def total():
    u, n, s, i, w, q, sq, st = map(int, open("/proc/stat").readline().split()[1:9]); return (u + n + s + q + sq + st) / HZ
def stat_cpu(pid):
    s = open(f"/proc/{pid}/stat").read(); f = s[s.rindex(")") + 2:].split(); return (int(f[11]) + int(f[12])) / HZ
def others():
    out = {}
    for pid in os.listdir("/proc"):
        if pid.isdigit() and pid != me:
            try: out[pid] = stat_cpu(pid)
            except (OSError, ValueError): pass
    return out
def schedstat():  # 스레드마다 실제로 실행된 시간(나노초)의 합
    return sum(int(open(f"/proc/self/task/{t}/schedstat").read().split()[0]) for t in os.listdir("/proc/self/task")) / 1e9
def snap():
    t = os.times(); return time.perf_counter(), total(), t.user + t.system, stat_cpu("self"), schedstat(), others()

kind = sys.argv[1]
work = lambda: time.sleep(0.05)
if kind != "idle":
    os.environ["HF_HOME"] = str(Path.home() / ".cache/search-ranking-lab/huggingface")
    import torch
    from sentence_transformers import SentenceTransformer
    config = tomllib.loads(Path("embed/model_onnx.toml" if kind == "onnx" else "embed/model.toml").read_text())
    torch.set_num_threads(12)
    kwargs = {}
    if kind == "onnx":
        import onnxruntime
        o = onnxruntime.SessionOptions(); o.intra_op_num_threads = 12
        kwargs = {"provider": "CPUExecutionProvider", "session_options": o, "file_name": config["onnx_file"]}
    enc = SentenceTransformer(config["name"], revision=config["revision"], backend=config["backend"], model_kwargs=kwargs)
    enc.encode(["query: 예열"])
    work = lambda: enc.encode(["query: 룩셈부르크의 수도는 어디인가?"])
a = snap()
while time.perf_counter() - a[0] < SECONDS:
    work()
b = snap()
wall = b[0] - a[0]
visible = sum(b[5][p] - a[5][p] for p in b[5] if p in a[5])
print(f"{kind}: 구간 {wall:.1f}초 / 코어 평균으로")
print(f"  /proc/stat 전체 일한 시간      {(b[1] - a[1]) / wall:6.2f}")
print(f"  이 프로세스 os.times()          {(b[2] - a[2]) / wall:6.2f}")
print(f"  이 프로세스 /proc/self/stat     {(b[3] - a[3]) / wall:6.2f}")
print(f"  이 프로세스 schedstat(정확)     {(b[4] - a[4]) / wall:6.2f}")
print(f"  보이는 다른 프로세스의 합       {visible / wall:6.2f}")
print(f"  전체 - os.times() (지금 코드)   {((b[1] - a[1]) - (b[2] - a[2])) / wall:6.2f}")
$ for k in idle torch onnx idle; do uv run --group embed python <임시 폴더>/accounting.py $k 2>&1 | grep -v -i warn; done
idle: 구간 20.0초 / 코어 평균으로
  /proc/stat 전체 일한 시간        0.14
  이 프로세스 os.times()            0.00
  이 프로세스 /proc/self/stat       0.00
  이 프로세스 schedstat(정확)       0.00
  보이는 다른 프로세스의 합         0.12
  전체 - os.times() (지금 코드)     0.14
torch: 구간 20.0초 / 코어 평균으로
  /proc/stat 전체 일한 시간       12.40
  이 프로세스 os.times()           12.00
  이 프로세스 /proc/self/stat      12.00
  이 프로세스 schedstat(정확)      12.00
  보이는 다른 프로세스의 합         0.17
  전체 - os.times() (지금 코드)     0.40
onnx: 구간 20.0초 / 코어 평균으로
  /proc/stat 전체 일한 시간       12.39
  이 프로세스 os.times()           11.99
  이 프로세스 /proc/self/stat      11.99
  이 프로세스 schedstat(정확)      11.99
  보이는 다른 프로세스의 합         0.19
  전체 - os.times() (지금 코드)     0.40
idle: 구간 20.0초 / 코어 평균으로
  /proc/stat 전체 일한 시간        0.15
  이 프로세스 os.times()            0.00
  이 프로세스 /proc/self/stat       0.00
  이 프로세스 schedstat(정확)       0.00
  보이는 다른 프로세스의 합         0.15
  전체 - os.times() (지금 코드)     0.15
```

같은 질의 하나를 20초 동안 되풀이해 임베딩했을 때, 이 프로세스의 CPU 시간은 세 가지 셈(`os.times()`, `/proc/self/stat`, `schedstat`)이 같았고, 다른 프로세스의 몫(전체 - `os.times()`)은 두 방식 모두 0.40코어였다. 시험 실행과 같은 순서(토큰 수 세기 → 문단 1,000개 → 질의 213개 → 질의 하나씩)로도 재었다. `accounting2.py`는 `accounting.py`의 측정 함수를 읽어 쓰고, 구간마다 위의 값을 한 줄로 출력한다.

```
$ cat <임시 폴더>/accounting2.py
"""시험 실행(make embed의 앞 1,000문단)과 같은 순서로 임베딩하면서, 구간마다 CPU 시간을 다섯 가지로 잰다. 인자: torch | onnx."""
import json, os, sys, time, tomllib
from pathlib import Path
sys.path.insert(0, ".")
exec(open(sys.argv[2]).read().split("kind = sys.argv[1]")[0])  # accounting.py의 측정 함수들
from embed.vectors import passage_input, query_input
from search.run import TOPICS, read_topics
kind = sys.argv[1]
os.environ["HF_HOME"] = str(Path.home() / ".cache/search-ranking-lab/huggingface")
import torch
from sentence_transformers import SentenceTransformer
config = tomllib.loads(Path("embed/model_onnx.toml" if kind == "onnx" else "embed/model.toml").read_text())
torch.set_num_threads(12)
kwargs = {}
if kind == "onnx":
    import onnxruntime
    o = onnxruntime.SessionOptions(); o.intra_op_num_threads = 12
    kwargs = {"provider": "CPUExecutionProvider", "session_options": o, "file_name": config["onnx_file"]}
enc = SentenceTransformer(config["name"], revision=config["revision"], backend=config["backend"], model_kwargs=kwargs)
enc.max_seq_length = 512
with open(Path.home() / ".cache/search-ranking-lab/subset/passages.jsonl", encoding="utf-8") as lines:
    passages = [passage_input(json.loads(l), "passage: ") for _, l in zip(range(1000), lines)]
queries = [query_input(t, "query: ") for t in read_topics(TOPICS).values()]
def report(name, a, b):
    wall = b[0] - a[0]; vis = sum(b[5][p] - a[5][p] for p in b[5] if p in a[5])
    print(f"{kind} {name} {wall:5.1f}초: 전체 {(b[1]-a[1])/wall:5.2f}, os.times {(b[2]-a[2])/wall:5.2f}, "
          f"schedstat {(b[4]-a[4])/wall:5.2f}, 보이는 다른 프로세스 {vis/wall:4.2f}, 전체-os.times {((b[1]-a[1])-(b[2]-a[2]))/wall:4.2f}", flush=True)
a = snap(); [len(i) for i in enc.tokenizer(passages)["input_ids"]]; b = snap(); report("토큰 수 세기", a, b)
a = snap(); enc.encode(passages, batch_size=32); b = snap(); report("문단 1,000개", a, b)
a = snap(); enc.encode(queries, batch_size=32); b = snap(); report("질의 213개", a, b)
enc.encode(queries[:1])
a = snap()
for q in queries: enc.encode([q])
b = snap(); report("질의 하나씩", a, b)
time.sleep(5)
a = snap(); time.sleep(10); b = snap(); report("끝난 뒤 쉬는 10초", a, b)
$ for k in torch onnx; do uv run --group embed python <임시 폴더>/accounting2.py $k <임시 폴더>/accounting.py 2>&1 | grep -v -i warn | grep -v "Token indices"; done
torch 토큰 수 세기   0.0초: 전체  8.55, os.times  9.77, schedstat  9.68, 보이는 다른 프로세스 0.00, 전체-os.times -1.22
torch 문단 1,000개  15.6초: 전체 12.35, os.times 11.91, schedstat 11.92, 보이는 다른 프로세스 0.21, 전체-os.times 0.43
torch 질의 213개   0.5초: 전체 12.77, os.times 12.01, schedstat 12.10, 보이는 다른 프로세스 0.17, 전체-os.times 0.76
torch 질의 하나씩   2.4초: 전체 12.50, os.times 12.00, schedstat 11.98, 보이는 다른 프로세스 0.19, 전체-os.times 0.50
torch 끝난 뒤 쉬는 10초  10.0초: 전체  0.15, os.times  0.00, schedstat  0.00, 보이는 다른 프로세스 0.13, 전체-os.times 0.15
onnx 토큰 수 세기   0.0초: 전체  8.48, os.times  9.19, schedstat  9.22, 보이는 다른 프로세스 0.24, 전체-os.times -0.71
onnx 문단 1,000개   9.7초: 전체 13.05, os.times 12.62, schedstat 12.63, 보이는 다른 프로세스 0.20, 전체-os.times 0.43
onnx 질의 213개   0.4초: 전체 14.69, os.times 14.29, schedstat 14.29, 보이는 다른 프로세스 0.17, 전체-os.times 0.40
onnx 질의 하나씩   0.9초: 전체 12.41, os.times 12.02, schedstat 11.97, 보이는 다른 프로세스 0.16, 전체-os.times 0.39
onnx 끝난 뒤 쉬는 10초  10.0초: 전체  0.18, os.times  0.00, schedstat  0.00, 보이는 다른 프로세스 0.15, 전체-os.times 0.18
$ uptime && uv run --group embed python -m embed.vectors embed/model.toml 1000 2>&1 | grep -E '초,|지연|부하'
 09:59:02 up 10:40,  0 user,  load average: 3.10, 2.62, 1.72
intfloat/multilingual-e5-small (torch): 문단 1,000개, 질의 213개, 배치 32, 스레드 12, 시작할 때 1분 부하 평균 2.22
  passages.f32: 1,000개에 15.7초, 다른 프로세스의 CPU 평균 0.41코어
  queries.f32: 213개에 0.5초, 다른 프로세스의 CPU 평균 0.53코어
  질의 지연 시간(질의 213개를 하나씩): p50 11.0ms, p95 13.8ms, 다른 프로세스의 CPU 평균 0.52코어
```

- 이 재현에서 PyTorch의 다른 프로세스 몫은 0.43 ~ 0.76코어로 ONNX Runtime(0.39 ~ 0.43코어)과 비슷했고, 마지막 줄의 실제 명령으로 다시 시험 실행해도 0.41 ~ 0.53코어였다. 그래서 앞의 두 시험 실행에서 본 1.10 ~ 2.10코어는 PyTorch 때문에 셈이 달라진 것이 아니라, 그때 다른 무언가가 CPU를 쓴 것으로 본다(추론). 무엇이었는지는 확인하지 못했다.
- 다른 프로세스가 2코어 넘게 썼던 두 시험 실행에서 PyTorch의 질의 지연 시간 p50은 12.3 ~ 12.6ms였고, 다른 프로세스가 0.52코어를 쓴 마지막 시험 실행에서는 11.0ms였다. 한 번씩 잰 값의 비교다. 마지막 시험 실행을 시작할 때의 1분 부하 평균은 2.22로, 측정에서 정한 기준(1 미만)보다 높았다.
- 쉬는 동안에도 다른 프로세스의 몫(0.14 ~ 0.18코어)이 있다. 임베딩하는 동안에는 「전체 - os.times()」가 보이는 다른 프로세스의 합보다 크다. 두 실험의 임베딩 구간 여덟 개 가운데 여섯은 0.21 ~ 0.23코어 크고, 두 번째 실험의 PyTorch 질의 213개 구간은 0.59코어, 질의 하나씩 구간은 0.31코어 크다(구간마다 한 번 잰 값). 그 차이가 무엇인지는 확인하지 못했다. 토큰 수를 세는 구간은 0.0초로 짧아서 음수가 나왔다. `/proc/stat`과 `os.times()`가 1/100초 단위(아래 `getconf` 출력)로 세므로, 짧은 구간에서는 그 단위의 오차가 구간 길이에 비해 커진 것으로 본다(추론).

```
$ getconf CLK_TCK
100
```

**측정**

OpenSearch를 내리고, 아래 스크립트로 PyTorch와 ONNX Runtime을 번갈아 세 번씩 부분집합 전체를 임베딩했다. 실행마다의 출력과 목록 파일은 `~/.cache/search-ranking-lab/issue14-speed/`에 있다. 다시 잴 회차를 인자로 받는 부분은 1 ~ 3회차를 실행한 뒤에 더했다.

```
$ make opensearch-stop
내렸다
$ cat ~/.cache/search-ranking-lab/issue14-speed/measure.sh
#!/bin/bash
# 이슈 #14: PyTorch와 ONNX Runtime을 번갈아 세 번씩 부분집합 전체를 임베딩한다. 실행마다 1분 부하 평균이 1 미만이 될 때까지 기다린다.
# 저장소 폴더에서 실행한다. 버린 구간을 다시 잴 때는 회차 번호를 인자로 준다(예: measure.sh 4). 실행마다의 출력과 목록 파일은 이 스크립트의 폴더에 둔다.
OUT=$(dirname "$0")
for i in ${*:-1 2 3}; do  # 회차 번호를 인자로 줄 수 있다. 없으면 1 2 3
  for b in torch onnx; do
    cfg=embed/model.toml; [ $b = onnx ] && cfg=embed/model_onnx.toml
    until awk '{exit !($1 < 1)}' /proc/loadavg; do sleep 10; done
    echo "== $i회차 $b: 시작 $(date +%T), 부하 평균 $(cut -d' ' -f1-3 /proc/loadavg)"
    make embed EMBED=$cfg > "$OUT/$i-$b.log" 2>&1
    echo "   종료 코드 $?, 끝 $(date +%T), 부하 평균 $(cut -d' ' -f1-3 /proc/loadavg)"
    grep -E '초,|지연' "$OUT/$i-$b.log" | sed 's/^/   /'
    (cd ~/.cache/search-ranking-lab && sha256sum embeddings/e5-small-$b/*.f32 | sed 's/^/   /')
    cp artifacts/embeddings/e5-small-$b.json "$OUT/$i-$b.json"
  done
done
echo "== 모두 끝: $(date +%T)"
$ ~/.cache/search-ranking-lab/issue14-speed/measure.sh > ~/.cache/search-ranking-lab/issue14-speed/summary.log 2>&1
$ cat ~/.cache/search-ranking-lab/issue14-speed/summary.log
== 1회차 torch: 시작 10:01:52, 부하 평균 0.90 2.23 1.76
   종료 코드 0, 끝 10:26:32, 부하 평균 12.44 12.63 10.53
     passages.f32: 112,601개에 1437.9초, 다른 프로세스의 CPU 평균 0.85코어
     queries.f32: 213개에 0.5초, 다른 프로세스의 CPU 평균 0.48코어
     질의 지연 시간(질의 213개를 하나씩): p50 11.3ms, p95 13.4ms, 다른 프로세스의 CPU 평균 0.39코어
   59b30eda985cd39bb82e50decfb552c37c2f463e7e8189c62e03607e612b6a7b  embeddings/e5-small-torch/passages.f32
   d4d6b7d5f574043eec3cdea5539d0203248a2cc8e9eddc094f1fe1999f9a015d  embeddings/e5-small-torch/queries.f32
== 1회차 onnx: 시작 10:29:22, 부하 평균 0.89 7.25 8.80
   종료 코드 0, 끝 10:44:51, 부하 평균 12.48 13.32 11.82
     passages.f32: 112,601개에 882.7초, 다른 프로세스의 CPU 평균 0.35코어
     queries.f32: 213개에 0.4초, 다른 프로세스의 CPU 평균 1.31코어
     질의 지연 시간(질의 213개를 하나씩): p50 4.8ms, p95 6.6ms, 다른 프로세스의 CPU 평균 1.33코어
   28cbe3a0b5946bb85aa961fb073598db4a8bf706e6f17a0b6ea184d95427883c  embeddings/e5-small-onnx/passages.f32
   ff685e027e2706ffe6f174e3343a60308fd5115949c917b10c1848c9d9c234b0  embeddings/e5-small-onnx/queries.f32
== 2회차 torch: 시작 10:49:32, 부하 평균 0.98 5.89 9.03
   종료 코드 0, 끝 11:14:09, 부하 평균 12.48 12.66 12.08
     passages.f32: 112,601개에 1433.8초, 다른 프로세스의 CPU 평균 1.09코어
     queries.f32: 213개에 0.5초, 다른 프로세스의 CPU 평균 0.64코어
     질의 지연 시간(질의 213개를 하나씩): p50 12.3ms, p95 15.2ms, 다른 프로세스의 CPU 평균 1.37코어
   59b30eda985cd39bb82e50decfb552c37c2f463e7e8189c62e03607e612b6a7b  embeddings/e5-small-torch/passages.f32
   d4d6b7d5f574043eec3cdea5539d0203248a2cc8e9eddc094f1fe1999f9a015d  embeddings/e5-small-torch/queries.f32
== 2회차 onnx: 시작 11:17:09, 부하 평균 0.91 7.07 10.00
   종료 코드 0, 끝 11:32:42, 부하 평균 13.22 12.97 11.99
     passages.f32: 112,601개에 887.9초, 다른 프로세스의 CPU 평균 0.63코어
     queries.f32: 213개에 0.4초, 다른 프로세스의 CPU 평균 0.19코어
     질의 지연 시간(질의 213개를 하나씩): p50 4.3ms, p95 6.0ms, 다른 프로세스의 CPU 평균 0.51코어
   28cbe3a0b5946bb85aa961fb073598db4a8bf706e6f17a0b6ea184d95427883c  embeddings/e5-small-onnx/passages.f32
   ff685e027e2706ffe6f174e3343a60308fd5115949c917b10c1848c9d9c234b0  embeddings/e5-small-onnx/queries.f32
== 3회차 torch: 시작 11:35:32, 부하 평균 0.90 7.39 10.00
   종료 코드 0, 끝 11:59:44, 부하 평균 12.11 12.07 11.60
     passages.f32: 112,601개에 1408.6초, 다른 프로세스의 CPU 평균 0.21코어
     queries.f32: 213개에 0.5초, 다른 프로세스의 CPU 평균 0.23코어
     질의 지연 시간(질의 213개를 하나씩): p50 11.4ms, p95 13.9ms, 다른 프로세스의 CPU 평균 0.24코어
   59b30eda985cd39bb82e50decfb552c37c2f463e7e8189c62e03607e612b6a7b  embeddings/e5-small-torch/passages.f32
   d4d6b7d5f574043eec3cdea5539d0203248a2cc8e9eddc094f1fe1999f9a015d  embeddings/e5-small-torch/queries.f32
== 3회차 onnx: 시작 12:02:24, 부하 평균 0.89 7.08 9.77
   종료 코드 0, 끝 12:17:40, 부하 평균 12.72 12.46 11.66
     passages.f32: 112,601개에 872.7초, 다른 프로세스의 CPU 평균 0.17코어
     queries.f32: 213개에 0.4초, 다른 프로세스의 CPU 평균 0.22코어
     질의 지연 시간(질의 213개를 하나씩): p50 4.3ms, p95 5.8ms, 다른 프로세스의 CPU 평균 0.49코어
   28cbe3a0b5946bb85aa961fb073598db4a8bf706e6f17a0b6ea184d95427883c  embeddings/e5-small-onnx/passages.f32
   ff685e027e2706ffe6f174e3343a60308fd5115949c917b10c1848c9d9c234b0  embeddings/e5-small-onnx/queries.f32
== 모두 끝: 12:17:40
```

기준에 걸린 구간은 두 실행에 있었다: 1회차 ONNX Runtime의 질의 구간 두 개(1.31, 1.33코어)와 2회차 PyTorch의 문단 구간(1.09코어)과 질의 지연 시간 구간(1.37코어)이다. 이 시간에 다른 작업은 하지 않았고, 무엇이 CPU를 썼는지는 확인하지 못했다. 승인한 기준은 「구간마다 … 1코어 이상이면 그 측정을 버리고 다시 잰다」이고, 버린 뒤 어느 값을 쓸지는 정하지 않았다. 그래서 1 ~ 3회차의 출력을 본 뒤, 4회차의 값을 보기 전에 「구간마다 회차의 순서대로 기준을 통과한 앞의 세 값을 쓴다」고 정했다. 사용자에게 묻지 않고 작업 중에 정한 규칙이다. 그래서 4회차를 두 방식 모두 다시 실행했고, ONNX Runtime 4회차의 문단 구간 값(872.9초)은 쓰지 않는다. 기준에 걸린 구간이 있는 회차를 통째로 버렸다면, ONNX Runtime의 문단 구간은 2 · 3 · 4회차가 되어 중앙값이 872.9초(129.0문단/초)이고, 나머지 세 값(PyTorch의 두 구간, ONNX Runtime의 질의 지연 시간)은 지금과 같다.

```
$ ~/.cache/search-ranking-lab/issue14-speed/measure.sh 4 > ~/.cache/search-ranking-lab/issue14-speed/summary-4.log 2>&1
$ cat ~/.cache/search-ranking-lab/issue14-speed/summary-4.log
== 4회차 torch: 시작 12:20:27, 부하 평균 0.89 7.12 9.73
   종료 코드 0, 끝 12:44:33, 부하 평균 12.74 12.36 11.72
     passages.f32: 112,601개에 1403.8초, 다른 프로세스의 CPU 평균 0.19코어
     queries.f32: 213개에 0.5초, 다른 프로세스의 CPU 평균 0.35코어
     질의 지연 시간(질의 213개를 하나씩): p50 11.2ms, p95 12.8ms, 다른 프로세스의 CPU 평균 0.27코어
   59b30eda985cd39bb82e50decfb552c37c2f463e7e8189c62e03607e612b6a7b  embeddings/e5-small-torch/passages.f32
   d4d6b7d5f574043eec3cdea5539d0203248a2cc8e9eddc094f1fe1999f9a015d  embeddings/e5-small-torch/queries.f32
== 4회차 onnx: 시작 12:47:13, 부하 평균 0.89 7.24 9.86
   종료 코드 0, 끝 13:02:31, 부하 평균 13.17 13.43 12.11
     passages.f32: 112,601개에 872.9초, 다른 프로세스의 CPU 평균 0.16코어
     queries.f32: 213개에 0.4초, 다른 프로세스의 CPU 평균 0.41코어
     질의 지연 시간(질의 213개를 하나씩): p50 4.7ms, p95 6.2ms, 다른 프로세스의 CPU 평균 0.12코어
   28cbe3a0b5946bb85aa961fb073598db4a8bf706e6f17a0b6ea184d95427883c  embeddings/e5-small-onnx/passages.f32
   ff685e027e2706ffe6f174e3343a60308fd5115949c917b10c1848c9d9c234b0  embeddings/e5-small-onnx/queries.f32
== 모두 끝: 13:02:31
```

측정하는 동안 이 세션이 한 작업은 다음과 같다. 정한 것 표의 「다른 작업을 하지 않는다」에 비추어 적는다.

- 1 ~ 3회차: 스크립트를 띄운 직후에 결과 표의 설정 파일과 비교 스크립트를 쓰고, 계획을 고치며 `git diff --stat`과 `grep`을 실행하고, 이 세션의 메모를 고쳤다. 파일의 수정 시각으로 보면 이 작업은 10:01:34에 끝났다. 1회차 PyTorch는 부하 평균을 기다렸다가 10:01:52에 시작했으므로, 이 작업은 측정 구간 밖이다. 그 뒤 12:17까지는 아무것도 실행하지 않았다.
- 4회차: 스크립트를 띄운 직후에 읽기만 하는 명령(`git status`, `cat`, `sha256sum`)을 두 번 실행했다. 그 시각을 남기지 않아서 4회차 PyTorch가 시작한 12:20:27보다 앞이었는지는 확인하지 못했다. 4회차에서 다른 프로세스가 쓴 CPU는 구간마다 0.12 ~ 0.41코어였다.
- 이 세션을 실행하는 프로그램(`claude`)은 측정 내내 떠 있었고, 다른 프로세스의 CPU에 들어간다. 시험 실행 중의 `who_uses_cpu.py` 출력에서 이 프로그램의 두 프로세스는 0.11코어와 0.04코어였다(한 번 잰 값).

```
$ stat -c '%y %n' eval/experiments/vector_onnx.toml <임시 폴더>/compare14.py ~/.claude/projects/<프로젝트>/memory/seams-before-implement.md ~/.cache/search-ranking-lab/issue14-speed/1-torch.log | cut -c1-19,36-
2026-12-06 10:00:28 eval/experiments/vector_onnx.toml
2026-12-06 10:00:56 <임시 폴더>/compare14.py
2026-12-06 10:01:34 ~/.claude/projects/<프로젝트>/memory/seams-before-implement.md
2026-12-06 10:26:31 ~/.cache/search-ranking-lab/issue14-speed/1-torch.log
```

`<프로젝트>`는 이 세션의 메모를 두는 폴더의 이름이다. 1회차 PyTorch의 시작 시각(10:01:52)은 위 `summary.log`에 있다.

구간마다 값을 고르고 중앙값과 범위를 낸 스크립트와 출력이다. 이 값을 README의 속도 표에 옮겼다.
`summary-1-3.log`는 4회차를 실행하기 전에 `summary.log`를 복사한 것이다.

```
$ cd ~/.cache/search-ranking-lab/issue14-speed && cmp summary.log summary-1-3.log && echo "같다"
같다
```

```
$ cat <임시 폴더>/speed14.py
"""이슈 #14: 측정 출력(summary-1-3.log, summary-4.log)에서 구간마다 기준(다른 프로세스의 CPU < 1코어)을 통과한 값을
회차 순서대로 앞에서 세 개 골라 중앙값과 범위를 낸다. 문단/초는 112,601을 걸린 시간으로 나눈다."""
import re, statistics, sys
runs = {}
for path in sys.argv[1:]:
    for block in open(path, encoding="utf-8").read().split("== ")[1:]:
        m = re.match(r"(\d)회차 (\w+)", block)
        if not m: continue
        p = re.search(r"passages\.f32: 112,601개에 ([\d.]+)초, 다른 프로세스의 CPU 평균 ([\d.]+)코어", block)
        q = re.search(r"p50 ([\d.]+)ms, p95 ([\d.]+)ms, 다른 프로세스의 CPU 평균 ([\d.]+)코어", block)
        runs[int(m[1]), m[2]] = {"passages": (float(p[2]), float(p[1])), "latency": (float(q[3]), (float(q[1]), float(q[2])))}
for backend in ("torch", "onnx"):
    for window in ("passages", "latency"):
        picked = [(i, runs[i, backend][window][1]) for i in sorted(n for n, b in runs if b == backend) if runs[i, backend][window][0] < 1][:3]
        dropped = [i for i in sorted(n for n, b in runs if b == backend) if runs[i, backend][window][0] >= 1]
        print(f"{backend} {window}: 쓴 회차 {[i for i, _ in picked]}, 버린 회차 {dropped}")
        if window == "passages":
            secs = [v for _, v in picked]
            rates = [112_601 / s for s in secs]
            print(f"  {statistics.median(secs):.1f}초 ({min(secs):.1f} ~ {max(secs):.1f}), {statistics.median(rates):.1f}문단/초 ({min(rates):.1f} ~ {max(rates):.1f})")
        else:
            p50 = [v[0] for _, v in picked]; p95 = [v[1] for _, v in picked]
            print(f"  p50 {statistics.median(p50):.1f}ms ({min(p50)} ~ {max(p50)}), p95 {statistics.median(p95):.1f}ms ({min(p95)} ~ {max(p95)})")
$ cd ~/.cache/search-ranking-lab/issue14-speed && python3 -I <임시 폴더>/speed14.py summary-1-3.log summary-4.log
torch passages: 쓴 회차 [1, 3, 4], 버린 회차 [2]
  1408.6초 (1403.8 ~ 1437.9), 79.9문단/초 (78.3 ~ 80.2)
torch latency: 쓴 회차 [1, 3, 4], 버린 회차 [2]
  p50 11.3ms (11.2 ~ 11.4), p95 13.4ms (12.8 ~ 13.9)
onnx passages: 쓴 회차 [1, 2, 3], 버린 회차 []
  882.7초 (872.7 ~ 887.9), 127.6문단/초 (126.8 ~ 129.0)
onnx latency: 쓴 회차 [2, 3, 4], 버린 회차 [1]
  p50 4.3ms (4.3 ~ 4.7), p95 6.0ms (5.8 ~ 6.2)
```

- p50 · p95의 중앙값과 범위는 출력에 0.1ms 단위로 반올림된 값에서 냈다.
- 부분집합 전체의 속도(PyTorch 79.9, ONNX Runtime 127.6문단/초)는 이슈 #9에서 표본 1,000문단으로 잰 속도(71.1, 105.6문단/초)보다 빠르다. 입력(표본과 부분집합 전체)이 달라서, 두 값의 차이가 부하에서 왔는지는 확인하지 못했다. 같은 입력에서 ONNX Runtime은 PyTorch보다 걸린 시간이 1.60배(1408.6 / 882.7) 짧았다. 이슈 #9의 표본에서는 1.49배(105.6 / 71.1)였다.
- 이슈 #13에서 부하가 높을 때 잰 값(37.6문단/초)은 쓰지 않는다(이슈 #13을 다시 연 뒤의 결정).
- 이슈 #9와 #13의 값은 이 기록의 두 절에서 옮겼다.

```
$ grep -n -o "small torch: 71.1문단/초\|small onnx: 105.6문단/초\|2,995.7초(37.6문단/초)" docs/log.md
1560:small torch: 71.1문단/초
1561:small onnx: 105.6문단/초
3797:2,995.7초(37.6문단/초)
```

**다시 만든 벡터**

같은 방식으로 네 번 만든 벡터 파일의 해시는 방식마다 모두 같았고(위 출력), PyTorch의 해시는 이슈 #13의 해시(`59b30eda…`, `d4d6b7d5…`)와 같다. 회차마다 복사한 목록 파일도 방식마다 같고, PyTorch의 목록 파일은 커밋된 파일과 같다. 그래서 벡터 줄의 목록 파일(`artifacts/runs/vector.json`)이 입력으로 적은 해시(`699d9b6c…`, 아래 마지막 출력)도 그대로이고, 벡터 줄은 다시 만들지 않았다.

```
$ git status --short artifacts/
?? artifacts/embeddings/e5-small-onnx.json
$ cd ~/.cache/search-ranking-lab/issue14-speed && sha256sum [1234]-*.json
d3de718bf3cf1f97ca91cc9bffbe5c3673eebc9cd0a90dadde84a3dbaf259890  1-onnx.json
699d9b6c97fd2f541430c8781fab43810ab9145131a856dbd8f52004ae5659fc  1-torch.json
d3de718bf3cf1f97ca91cc9bffbe5c3673eebc9cd0a90dadde84a3dbaf259890  2-onnx.json
699d9b6c97fd2f541430c8781fab43810ab9145131a856dbd8f52004ae5659fc  2-torch.json
d3de718bf3cf1f97ca91cc9bffbe5c3673eebc9cd0a90dadde84a3dbaf259890  3-onnx.json
699d9b6c97fd2f541430c8781fab43810ab9145131a856dbd8f52004ae5659fc  3-torch.json
d3de718bf3cf1f97ca91cc9bffbe5c3673eebc9cd0a90dadde84a3dbaf259890  4-onnx.json
699d9b6c97fd2f541430c8781fab43810ab9145131a856dbd8f52004ae5659fc  4-torch.json
$ git show HEAD:artifacts/embeddings/e5-small-torch.json | sha256sum
699d9b6c97fd2f541430c8781fab43810ab9145131a856dbd8f52004ae5659fc  -
$ grep -n "e5-small-torch.json" artifacts/runs/vector.json
13:    "artifacts/embeddings/e5-small-torch.json": "699d9b6c97fd2f541430c8781fab43810ab9145131a856dbd8f52004ae5659fc"
```

ONNX Runtime의 목록 파일이다.

```
$ cat artifacts/embeddings/e5-small-onnx.json
{
  "model": "intfloat/multilingual-e5-small",
  "revision": "614241f622f53c4eeff9890bdc4f31cfecc418b3",
  "backend": "onnx",
  "onnx_file": "onnx/model.onnx",
  "dims": 384,
  "versions": {
    "sentence-transformers": "5.7.0",
    "torch": "2.15.0+cpu",
    "onnxruntime": "1.32.0",
    "optimum-onnx": "0.1.0"
  },
  "limit": null,
  "outputs": {
    "passages": {
      "path": "embeddings/e5-small-onnx/passages.f32",
      "sha256": "28cbe3a0b5946bb85aa961fb073598db4a8bf706e6f17a0b6ea184d95427883c",
      "count": 112601,
      "norm": {
        "min": 0.9999998211860657,
        "max": 1.0000001192092896
      },
      "truncated": 731
    },
    "queries": {
      "path": "embeddings/e5-small-onnx/queries.f32",
      "sha256": "ff685e027e2706ffe6f174e3343a60308fd5115949c917b10c1848c9d9c234b0",
      "count": 213,
      "norm": {
        "min": 0.9999998807907104,
        "max": 1.0000001192092896
      },
      "truncated": 0
    }
  },
  "inputs": {
    "embed/model_onnx.toml": "2c89eaedfc767ed33a2ea3c6f6f077da96427571e9e051e61ca0858ee98e0b93",
    "artifacts/subset.json": "e849a3646c1bce46432f2318549a9169316dbb6b3583f1140598642c83c527f7",
    "data/miracl-ko-dev/topics.miracl-v1.0-ko-dev.tsv": "a365552cfc997a8915e948a3b5994883f641e7c3f12b6af87bbfaf89729e32a8"
  }
}
```

**색인과 검색**

OpenSearch를 띄우고 ONNX Runtime의 임베딩으로 `vector_onnx` 색인을 만들어 검색했다. 첫 번째는 4회차 임베딩이 끝난 직후여서 1분 부하 평균이 9.67이었다. 그 부하는 측정이 남긴 값이지만, 이슈 #13은 부하가 낮을 때만 같은 결과를 확인했으므로 1분 부하 평균이 1 미만이 된 뒤에 한 번 더 만들었다. 두 검색 결과 파일의 해시가 같다(`21157e2c…`). 색인 시간(65.7초, 67.9초)은 한 번씩 잰 값이고, 색인 시간은 이슈 #16이 잰다.

```
$ make opensearch-start 2>&1 | tail -1
떴다: http://127.0.0.1:9200
$ (uptime; make index INDEX=vector_onnx 2>&1 | tail -1; make search INDEX=vector_onnx 2>&1 | tail -1; sha256sum artifacts/runs/vector_onnx.trec artifacts/runs/vector.trec; curl -s "http://127.0.0.1:9200/_cat/segments/vector_onnx?h=segment,docs.count"; uptime) 2>&1 | tee <임시 폴더>/onnx-index1.log
 13:02:53 up 13:44,  0 user,  load average: 9.67, 12.61, 11.86
색인 vector_onnx: 문서 112,601개, 샤드 1개, 복제본 0개, 색인을 만들고 넣고 새로 고치는 데 67.9초
검색 결과 vector_onnx: 질의 213개, 결과가 100건보다 적은 질의 0개 (결과가 없는 질의 []), 검색 0.4초
21157e2c1e1fceee0d97a4851a93916bf9adf361f1e9f3bbdc8edf62751cdc13  artifacts/runs/vector_onnx.trec
609e6104a712a03bc8f024be90d492f0cb27efa1e69aa30c5ce752aa55311c03  artifacts/runs/vector.trec
_c 112601
 13:04:05 up 13:45,  0 user,  load average: 3.84, 10.18, 11.07
$ until awk '{exit !($1 < 1)}' /proc/loadavg; do sleep 10; done; (uptime; make index INDEX=vector_onnx 2>&1 | tail -1; make search INDEX=vector_onnx 2>&1 | tail -1; sha256sum artifacts/runs/vector_onnx.trec; git status --short artifacts/; uptime) 2>&1 | tee <임시 폴더>/onnx-index2.log
 13:06:12 up 13:47,  0 user,  load average: 0.97, 7.00, 9.79
색인 vector_onnx: 문서 112,601개, 샤드 1개, 복제본 0개, 색인을 만들고 넣고 새로 고치는 데 65.7초
검색 결과 vector_onnx: 질의 213개, 결과가 100건보다 적은 질의 0개 (결과가 없는 질의 []), 검색 0.1초
21157e2c1e1fceee0d97a4851a93916bf9adf361f1e9f3bbdc8edf62751cdc13  artifacts/runs/vector_onnx.trec
?? artifacts/embeddings/e5-small-onnx.json
?? artifacts/runs/vector_onnx.json
?? artifacts/runs/vector_onnx.trec
 13:07:22 up 13:48,  0 user,  load average: 1.14, 5.79, 9.17
```

**두 방식의 차이**

두 방식의 벡터와 두 검색 결과 파일을 저장소 밖의 스크립트로 비교했다. 상위 10건은 두 가지로 셌다: 저장소의 두 검색 결과 파일(근사 검색)과, 두 벡터로 모든 문단과의 내적을 계산해 낸 정확한 상위 10건이다. 벡터의 길이는 1에 가깝다(목록 파일의 `norm`이 0.9999998 ~ 1.0000001). 그래서 내적의 순서는 `l2` 거리의 순서와 거의 같고, 점수가 아주 가까운 문단끼리는 순서가 다를 수 있다(추론). 두 방식의 정확한 상위 10건은 같은 내적으로 냈으므로, 그 비교에는 이 차이가 들어가지 않는다.

```
$ cat <임시 폴더>/compare14.py
"""이슈 #14: PyTorch와 ONNX Runtime 임베딩의 차이와, 상위 10건이 달라진 질의의 수. 저장소에 넣지 않는다.

1. 문단 · 질의마다 두 벡터의 코사인 유사도(최솟값, 하위 백분위, 중앙값)와 성분 차이의 최댓값.
2. 코사인이 가장 낮은 문단 10개의 토큰 수(512토큰에서 잘린 문단인지).
3. 상위 10건이 달라진 질의의 수: 저장소의 두 검색 결과 파일(근사 검색)과, 두 벡터로 따로 낸 정확한 상위 10건(모든 문단과의 내적).
   순서까지 같은지와 집합이 같은지를 따로 센다.
"""
import json
import os

import numpy as np

from corpus.subset import CACHE, REPO
from eval.run_file import read_run
from search.run import TOPICS, read_topics


def load(name: str, kind: str) -> np.ndarray:
    return np.fromfile(CACHE / "embeddings" / name / f"{kind}.f32", dtype="<f4").reshape(-1, 384)


def changed(a: dict, b: dict, k: int = 10) -> tuple[int, int]:
    """(순서까지 따져 상위 k건이 다른 질의의 수, 상위 k건의 집합이 다른 질의의 수)."""
    return sum(a[q][:k] != b[q][:k] for q in a), sum(set(a[q][:k]) != set(b[q][:k]) for q in a)


vectors = {}
for kind in ("passages", "queries"):
    t, o = load("e5-small-torch", kind), load("e5-small-onnx", kind)
    vectors[kind] = (t, o)
    cos = (t * o).sum(1) / (np.linalg.norm(t, axis=1) * np.linalg.norm(o, axis=1))
    print(
        f"{kind} {len(cos):,}개: 코사인 최솟값 {cos.min():.7f}, 0.1백분위 {np.percentile(cos, 0.1):.7f}, "
        f"중앙값 {np.median(cos):.7f}, 최댓값 {cos.max():.7f}, 성분 차이의 절댓값 최대 {np.abs(t - o).max():.2e}, "
        f"두 벡터가 바이트까지 같은 줄 {(t == o).all(1).sum():,}개"
    )
    if kind == "passages":
        os.environ["HF_HOME"] = str(CACHE / "huggingface")
        from transformers import AutoTokenizer

        tokenizer = AutoTokenizer.from_pretrained(
            "intfloat/multilingual-e5-small", revision="614241f622f53c4eeff9890bdc4f31cfecc418b3"
        )
        with (CACHE / "subset" / "passages.jsonl").open(encoding="utf-8") as lines:
            rows = [json.loads(line) for line in lines]
        lowest = np.argsort(cos)[:10]
        texts = [f"passage: {rows[i]['title']}\n{rows[i]['text']}" for i in lowest]
        lengths = [len(ids) for ids in tokenizer(texts)["input_ids"]]
        print("  코사인이 가장 낮은 문단 10개(문단 ID, 코사인, 토큰 수):")
        for i, length in zip(lowest, lengths):
            print(f"    {rows[i]['docid']} {cos[i]:.7f} {length}")
        docids = [row["docid"] for row in rows]

topics = list(read_topics(TOPICS))
runs = [read_run(REPO / "artifacts" / "runs" / f"{name}.trec", topics) for name in ("vector", "vector_onnx")]
print("검색 결과 파일(근사 검색, HNSW) vector와 vector_onnx: 상위 10건이 다른 질의 %d개(순서까지), %d개(집합)" % changed(*runs))
exact = []
for p, q in zip(vectors["passages"], vectors["queries"]):
    scores = q @ p.T  # 길이가 1인 벡터여서 내적의 순서가 l2 거리의 순서와 같다
    top = np.argsort(-scores, axis=1, kind="stable")[:, :10]
    exact.append({query: [docids[i] for i in row] for query, row in zip(topics, top)})
print("정확한 상위 10건(PyTorch 벡터와 ONNX Runtime 벡터): 다른 질의 %d개(순서까지), %d개(집합)" % changed(*exact))
for name, run, ex in zip(("vector", "vector_onnx"), runs, exact):
    print(f"{name}: 검색 결과 파일과 정확한 상위 10건이 다른 질의 %d개(순서까지), %d개(집합)" % changed(run, ex))
$ PYTHONPATH=. uv run --group embed python <임시 폴더>/compare14.py 2>&1 | grep -v -i warn
passages 112,601개: 코사인 최솟값 0.9999998, 0.1백분위 0.9999999, 중앙값 1.0000000, 최댓값 1.0000002, 성분 차이의 절댓값 최대 1.68e-07, 두 벡터가 바이트까지 같은 줄 0개
  코사인이 가장 낮은 문단 10개(문단 ID, 코사인, 토큰 수):
    714946#3 0.9999998 254
    503521#4 0.9999998 99
    1623365#0 0.9999998 85
    1604626#0 0.9999998 124
    56310#2 0.9999998 119
    230323#5 0.9999998 18
    1395319#5 0.9999998 112
    723142#4 0.9999999 49
    727359#1 0.9999999 64
    33866#3 0.9999999 194
queries 213개: 코사인 최솟값 0.9999999, 0.1백분위 0.9999999, 중앙값 1.0000000, 최댓값 1.0000001, 성분 차이의 절댓값 최대 1.53e-07, 두 벡터가 바이트까지 같은 줄 0개
검색 결과 파일(근사 검색, HNSW) vector와 vector_onnx: 상위 10건이 다른 질의 3개(순서까지), 3개(집합)
정확한 상위 10건(PyTorch 벡터와 ONNX Runtime 벡터): 다른 질의 0개(순서까지), 0개(집합)
vector: 검색 결과 파일과 정확한 상위 10건이 다른 질의 23개(순서까지), 23개(집합)
vector_onnx: 검색 결과 파일과 정확한 상위 10건이 다른 질의 23개(순서까지), 23개(집합)
```

- 같은 문단의 두 벡터 가운데 바이트까지 같은 것은 없었다. 문단마다 잰 코사인 유사도의 최솟값은 0.9999998, 질의는 0.9999999였다. 성분마다의 차이는 절댓값이 1.68e-07 이하였다. 코사인이 1보다 큰 값(1.0000002)은 32비트 실수로 저장한 벡터의 반올림에서 온 것으로 본다(추론).
- 코사인이 가장 낮은 문단 10개는 토큰 수가 18 ~ 254로, 512토큰에서 잘린 문단(731개)이 아니다.
- 두 검색 결과 파일에서 상위 10건이 달라진 질의는 3개이고, 순서로 세어도 집합으로 세어도 같았다. 두 벡터로 낸 정확한 상위 10건은 213개 질의에서 모두 같았다. 그래서 그 3개의 차이는 두 벡터의 순위가 달라서가 아니라, 조금 다른 벡터로 만든 HNSW 그래프가 서로 달라서 생긴 것으로 본다(추론). 두 검색 결과 파일은 각각 정확한 상위 10건과 23개 질의에서 다르다. 이 차이는 주로 근사 검색에서 왔다고 본다(추론). 위에 적은 내적과 `l2` 거리의 차이와, 아래에 적은 동점 처리의 차이도 섞여 있을 수 있다. 이 이슈에서 근사 검색은 바꾸지 않았다.
- 정확한 상위 10건은 점수가 같은 문단을 부분집합 파일의 순서로 놓는다. 검색 결과 파일은 문단 ID의 순서로 놓는다(계획 4.1절 22번). 점수가 같은 문단이 있었는지는 확인하지 못했다.

**결과 표**

`make eval`로 결과 표와 질의별 변화 표를 다시 만들었다. ONNX Runtime 줄의 nDCG@10은 벡터 줄과 같은 0.6962이고, 직전 줄과의 차이는 +0.0000 [+0.0000, +0.0001]이다. 질의별로는 213개 가운데 1개가 오르고 212개가 같았다. 상위 10건이 달라진 3개 가운데 2개는 nDCG@10이 바뀌지 않았다(추론: 상위 10건이 같은 질의는 nDCG@10도 같으므로, 오른 1개는 그 3개 가운데 있다).

```
$ make eval 2>&1 | tail -3; sed -n '/make eval이 이 줄부터 「결과 표 끝」/,/질의별 변화 표 끝/p' README.md | grep -E '^\| (multi|BM25)'
| BM25 + nori 형태소 분석 | BM25 기준선 (형태소 분석 없음) | 126 | 24 | 63 |
| multilingual-e5-small 벡터 검색 (근사, HNSW) | BM25 기준선 (형태소 분석 없음) | 145 | 20 | 48 |
| multilingual-e5-small 벡터 검색 (근사, HNSW, ONNX Runtime) | multilingual-e5-small 벡터 검색 (근사, HNSW) | 1 | 0 | 212 |
| BM25 기준선 (형태소 분석 없음) | [`eval/experiments/baseline.toml`](eval/experiments/baseline.toml) | 0.3401 |  |  | 0.6099 | 0.3871 |  |
| BM25 + nori 형태소 분석 | [`eval/experiments/nori.toml`](eval/experiments/nori.toml) | 0.5801 | +0.2400 [+0.1950, +0.2863] | +0.2400 [+0.1950, +0.2863] | 0.9546 | 0.5759 |  |
| multilingual-e5-small 벡터 검색 (근사, HNSW) | [`eval/experiments/vector.toml`](eval/experiments/vector.toml) | 0.6962 | +0.3561 [+0.3047, +0.4076] | +0.3561 [+0.3047, +0.4076] | 0.9763 | 0.7563 |  |
| multilingual-e5-small 벡터 검색 (근사, HNSW, ONNX Runtime) | [`eval/experiments/vector_onnx.toml`](eval/experiments/vector_onnx.toml) | 0.6962 | +0.0000 [+0.0000, +0.0001] | +0.3561 [+0.3047, +0.4077] | 0.9763 | 0.7563 |  |
```

처음 세 줄은 `make eval`이 출력하는 표의 끝(질의별 변화 표)이고, 나머지 네 줄은 README의 결과 표다. `sed`의 범위는 질의별 변화 표의 시작 표시에도 「질의별 변화 표 끝」이라는 글자가 있어서 그 줄에서 멈추었다. `make eval`을 한 번 더 실행하기 전과 뒤의 README 해시가 같다(아래 출력). 재검토 뒤에 README의 속도 절을 마지막으로 고친 다음에 실행했다. 「상위 10건이 달라진 3개 가운데 2개는 nDCG@10이 바뀌지 않았다」는 위 질의별 변화 표(오른 질의 1개, 같은 질의 212개)와 「두 방식의 차이」의 3개에서 낸 것이다.

```
$ sha256sum README.md > <임시 폴더>/readme-before.sha; make eval > /dev/null 2>&1; sha256sum README.md | diff - <임시 폴더>/readme-before.sha && echo "README 그대로"
README 그대로
```

**README**

결과 표의 설명에 ONNX Runtime 줄을 더했고, 결과 표 밖(`make eval`이 다시 쓰지 않는 곳)에 「임베딩 속도: PyTorch와 ONNX Runtime」 절을 더했다. 속도 표의 값은 위 「측정」의 `speed14.py` 출력이다.

**확인하지 못한 것과 미룬 일**

- 시험 실행 두 번과 측정의 두 실행(1회차 ONNX Runtime, 2회차 PyTorch)에서 다른 프로세스가 1코어 넘게 CPU를 썼는데, 무엇이었는지는 확인하지 못했다.
- WSL 밖(Windows)에서 쓴 CPU는 버리는 기준이 잡지 못한다고 본다(추론). WSL이 가상 머신에서 돌고 `/proc/stat`이 그 가상 머신의 CPU 시간을 센다는 것은 이 기록에서 출처로 확인하지 못했다. 호스트가 가상 머신의 CPU를 빼앗은 시간은 steal 칸에 나올 수 있는데(추론), 부팅한 뒤부터 쌓인 그 칸이 측정을 시작하기 전(02:35)에도 측정이 끝난 뒤(13:31)에도 0이었다(아래 출력). 그 칸이 이 PC에서 실제로 채워지는지는 확인하지 못했다.
- PyTorch와 ONNX Runtime의 속도는 이 PC의 스레드 12, 배치 32에서만 쟀다. 다른 스레드 수와 배치 크기에서 두 방식의 차이가 같은지는 확인하지 못했다.
- 질의 지연 시간은 질의 임베딩만 잰 것이다. 검색까지 든 지연 시간은 이슈 #16이 잰다.
- `make rebuild`는 ONNX Runtime의 임베딩과 `vector_onnx` 색인을 아직 만들지 않는다. 1단계의 `make rebuild`에 넣는 일은 이슈 #17이 맡는다.
- 계획 3절은 1 · 2단계 뒤에 임베딩을 ONNX Runtime으로 고정한다. 이 이슈는 ONNX Runtime의 벡터 줄을 만들었을 뿐이고, `make embed`의 기본값(`EMBED`)은 여전히 PyTorch다. 뒤의 단계가 ONNX Runtime의 결과를 쓰게 하는 일은 이슈 #15(ONNX Runtime 벡터 검색 결과를 RRF의 입력으로 쓴다)와 이슈 #17(`make rebuild`가 두 방식의 임베딩을 만든다)이 맡는다.

```
$ head -1 /proc/stat; uptime   # 측정을 시작하기 전, 승인을 받기 전에 실행했다
cpu  9908544 0 272332 18055087 6595 0 183464 0 0 0
 02:35:30 up  3:16,  0 user,  load average: 0.50, 0.48, 0.80
$ date +%T; head -1 /proc/stat   # 측정과 색인이 모두 끝난 뒤
13:31:02
cpu  21470110 0 867927 100103902 16660 0 490242 0 0 0
```

두 줄 모두 여덟째 칸(steal)이 0이다.

**검토**

`code-review`의 두 축(표준, 명세)을 병렬로 돌렸다. 표준 축은 `CODING_STANDARDS.md`의 「잰 범위」, 「출력」, 「명령 출력 옮기기」, 「인용과 추론」을 인용했다.

| 지적 | 축 | 처리 |
|---|---|---|
| 「평균 11.99코어」에 한 번 잰 범위가 없고, ONNX Runtime이 12코어를 넘은 구간(12.62, 14.29)을 적지 않음. README의 「스레드 12」와 걸림 | 표준 | 범위와 두 값을 적고, 스레드 12는 모델을 실행하는 스레드라고 이 절과 README에 밝혔다 |
| `cmp`, `who_uses_cpu.py`, 두 번째 `make eval`에 명령과 출력이 없음 | 표준 | 명령과 출력을 넣었다. `who_uses_cpu.py`로 겹치지 않았다고 본 것은 추론이라고 밝혔다 |
| 쉬는 상태의 CPU를 잰 명령을 자리표시로 바꿔 적음 | 표준 | 실제 명령으로 바꾸었다 |
| 추론 표시가 없음: 근사 검색의 차이, 셈의 단위와 음수, WSL 밖의 CPU, 「벡터의 길이가 1」 | 표준 | 추론이라고 밝히고, `getconf CLK_TCK`의 출력과 목록 파일의 `norm` 범위를 근거로 적었다 |
| 이전 값(이슈 #9의 속도, #13의 속도, 검사 수)이 같은 절에 없음 | 표준 | 이슈 #9 · #13의 값은 `grep` 출력으로 옮겼고, 검사 수는 이전 값(5개)을 문장에 적었다 |
| 「부하가 낮았던」 시험 실행의 1분 부하 평균이 2.22였음 | 표준(판단) | 다른 프로세스의 CPU로 고쳐 적고, 부하 평균이 기준보다 높았다고 적었다 |
| 「앞의 세 값」 규칙을 누가 언제 정했는지 없음 | 표준(판단) · 명세 | 사용자에게 묻지 않고 1 ~ 3회차를 본 뒤 4회차 전에 정했다고 적고, 회차를 통째로 버렸을 때의 값(ONNX Runtime 872.9초)을 적었다 |
| 이름: 실행 방식을 담는 사전 `run`(이 저장소에서 run은 검색 결과 파일), 질의문 파일 검사의 이름에 있는 「vector files」 | 표준(판단) | `runtime`, `test_onnx_vector_index_and_search_files_are_the_same_as_the_torch_ones`로 바꾸었다 |
| `embed/speed.py`와 같은 ONNX Runtime 인자 블록, 위치로 읽는 `Snapshot` 튜플, 측정 함수가 벡터 모듈에 있음, 실행 방식을 더하려면 여섯 곳을 고쳐야 함 | 표준(판단) | 고치지 않았다(판단). 닫힌 이슈의 `embed/speed.py`는 고치지 않으려 했다. 여섯 곳을 고쳐야 하는 것은 승인한 설계(색인 이름이 임베딩 설정을 고른다)에서 온다. `Snapshot` 튜플과 측정 함수의 위치는 승인받은 것이 아니라 구현하면서 고른 것이다 |
| 계획 3절의 「ONNX Runtime으로 고정」이 README 문장 하나뿐이고 `make embed`의 기본값은 PyTorch | 명세 | 「확인하지 못한 것과 미룬 일」에 이슈 #15와 #17이 맡는다고 적었다 |
| `python -m embed.vectors 1000`의 예전 형식이 실패하고, 목록 파일에 optimum-onnx의 판이 더 적힘 | 명세 | 고치지 않았다. 실행 방법은 모듈 설명과 `Makefile`에 있다 |
| 닫는 댓글이 아직 없음 | 명세 | 이슈를 닫을 때 단다 |

검토 뒤에 바꾼 코드는 두 이름뿐이다. 목록 파일에 쓰는 열쇠와 값이 바뀌지 않으므로 임베딩, 색인, 검색은 다시 하지 않았다. 아래 전체 검사가, 바꾼 이름의 코드와 지금 저장소에 있는 두 임베딩 목록 파일(PyTorch는 커밋된 파일과 같고 ONNX Runtime은 아직 커밋하지 않았다)로 통과한다. README의 속도 절을 고친 뒤에 `make eval`을 다시 실행해 README의 해시가 바뀌지 않는 것을 위 「결과 표」에서 보였다.

**재검토**

계획 9절 4번에 따라, 검토를 반영한 뒤 표준 축 하나로 이 절을 다시 검토했다. 위반 네 가지와 판단 다섯 가지가 나왔다.

- 위반:
  - 두 번째 `make eval`의 근거가 HEAD와 비교한 `git diff --stat`이었다. 실행 전후의 README 해시로 바꾸었다.
  - 「커밋한 목록 파일로 통과한다」고 썼지만 ONNX Runtime의 목록 파일은 커밋 전이다. 그렇게 고쳐 적었다.
  - 「0.2코어쯤」이 구간 여덟 개 가운데 두 개(0.59, 0.31)와 맞지 않았다. 구간마다의 범위로 적었다.
  - 「나머지는 승인한 설계다」에 승인받지 않은 `Snapshot` 튜플이 섞여 있었다. 승인한 것과 구현하면서 고른 것을 나누어 적었다.
- 판단:
  - 벡터 줄의 목록 파일에 `699d9b6c…`가 적혀 있다는 출력을 넣었다.
  - 고치지 않은 네 검사가 통과한 근거를 아래 전체 검사로 밝혔다.
  - 「확인하지 않았다」 「가리지 않는다」를 「확인하지 못했다」로 고쳤다.
  - 「3개 가운데 2개」에 추론 표시를 했다.
  - WSL에 관한 문장의 출처가 없다고 적었고, 측정이 끝난 뒤의 steal 칸을 다시 받았다. README의 같은 문장도 「보이지 않는 것으로 본다」로 고쳤다.

재검토 뒤에는 코드를 바꾸지 않았고, 문장과 README만 고쳤다. 고친 뒤에 재검토는 다시 하지 않았다. 재검토 뒤에 「측정」에 이 세션이 측정하는 동안 한 작업을 더했고, README의 「모든 문단과의 거리를 재어」를 「모든 문단과의 내적을 계산해」로 고쳤다(정확한 상위 10건은 내적으로 냈다). 이 두 가지는 재검토를 받지 않았다.

**전체 검사와 타입 검사**

이 절을 쓴 뒤에 실행했다. OpenSearch는 떠 있었고, `embed` 묶음이 설치된 이 PC의 가상 환경에서 실행했다.

```
$ make test typecheck
uv run pytest
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0
rootdir: <저장소>
configfile: pyproject.toml
testpaths: eval, corpus, search, checks, embed
collected 92 items

eval/test_bootstrap.py ......                                            [  6%]
eval/test_metrics.py .........                                           [ 16%]
eval/test_probes.py ....x...                                             [ 25%]
eval/test_public_tool.py ......                                          [ 31%]
eval/test_run_file.py .......                                            [ 39%]
eval/test_table.py .........                                             [ 48%]
corpus/test_data_counts.py ...                                           [ 52%]
corpus/test_subset.py .........                                          [ 61%]
search/test_index.py .....                                               [ 67%]
search/test_queries_readme.py ...                                        [ 70%]
search/test_run.py .....                                                 [ 76%]
checks/test_log.py ..                                                    [ 78%]
checks/test_public_text.py ..........                                    [ 89%]
embed/test_speed.py ..                                                   [ 91%]
embed/test_vectors.py ........                                           [100%]

======================== 91 passed, 1 xfailed in 12.24s ========================
uv run mypy eval corpus search checks embed
Success: no issues found in 30 source files
```

### 회고: 이슈 #14 세션

사용자가 이 세션의 회고(`/retro`)를 요청했고, 회고가 제안한 네 가지를 모두 적용하도록 정했다(2026-12-06).

| 바꾼 것 | 하는 일 |
|---|---|
| `CODING_STANDARDS.md`의 「측정 조건」(새 항목) | 이슈 #13에서 부하가 높을 때 잰 속도를 적고 넘어간 것을 사용자가 지적했다. 이슈 #14에서는 「측정하는 동안 다른 작업을 하지 않는다」는 조건을 지켰는지, 검토의 두 축이 모두 잡지 못했다. 검토자는 변경만 보고 세션은 보지 못한다. 커밋한 뒤의 점검에서 드러났고, 076ce83에서 이 세션이 한 작업과 그 시각을 이슈 #14 절에 더했다. 이제 검토자가 속도와 지연 시간에 부하와 기준을 넘은 값의 처리가 있는지, 「정한 것」의 측정 조건마다 지킨 근거나 지키지 못한 사실이 있는지 본다 |
| 이 세션의 메모(저장소 밖) | 승인한 기준이 「버리고 다시 잰다」까지여서, 다시 잰 값을 고르는 규칙을 1 ~ 3회차를 본 뒤 작업 중에 정했다(이슈 #14 절의 「측정」). 이제 측정 계획은 버린 값의 대체 규칙까지 승인받고, 규칙의 빈 곳은 다음 값을 보기 전에 묻는다 |
| `CODING_STANDARDS.md`의 「명령 출력 옮기기」 | 쉬는 상태의 CPU를 잰 명령을 설명으로 바꿔 적었고, 규칙에 없는 자리표시(`<프로젝트>`)를 새로 썼다. 표준 축이 지적했다. 이제 명령은 실행한 그대로 옮기고, `<저장소>`와 `<임시 폴더>` 밖의 자리표시는 처음 나오는 곳에 무엇인지 적는다 |
| `AGENTS.md`의 라벨 안내 줄 | 이 세션이 이슈 #27의 라벨을 `ready-for-agent`로 바꾸자고 제안했고 사용자가 승인했다. 그런데 `docs/agents/triage-labels.md`는 「검사 지점」 절을 승인한 티켓에만 그 라벨을 붙인다고 정한다. 바꾸기 직전에 그 문서를 읽고 라벨은 그대로 두었다(본문의 완료 조건 한 줄만 고쳤다). 안내 줄이 그 규칙을 드러내지 않아서, 언제 그 문서를 읽어야 하는지 알 수 없었다. 이제 안내 줄에 그 규칙을 적었다 |

제안하지 않은 것: 대기 명령의 `pgrep -f`가 자기 명령줄과 맞아 끝나지 않은 일(일반적인 셸의 함정), `embed/vectors.py`에 측정 함수가 있는 위치(코드 구조의 문제이고 이슈 #16에서 같은 함수를 쓸 때 정한다).

### 남은 결정: 이슈 #14 세션 뒤

사용자가 이 저장소의 결과가 유의미한지 물었고, 기준을 「검색 시스템의 네 영역(여러 검색 방식의 결합, 질의 이해와 순위화, 파이프라인 · 색인 · 서빙 · API, 평가와 지속 개선)을 시제품 수준으로 만들고, 검증할 수 있고, 평가하며, 지속해서 개선하는가」로 정했다. 이 세션이 그 기준으로 지금 상태를 보였다: 후보 검색과 평가 체계는 만들고 검증하고 평가했지만, 순위화 · 질의 이해와 파이프라인 · 서빙 · API는 닫힌 티켓이 없고, 지속 개선이 가장 약하다. 이슈를 12-03부터 12-06까지 14개 닫았고, 3 ~ 8단계는 티켓이 없다. 그 위에서 이 세션이 권한 네 가지(D1 ~ D4)를 사용자가 받아들였다(2026-12-06). 사용자는 그 기준을 맞춰야 할 목록이 아니라 참고할 기준이라고 했다.

| 물은 것 | 정한 것 |
|---|---|
| D1 남은 일의 모양 | 네 영역마다 결과 표 한 줄과 필수 검사 하나로 끝까지 잇는 얇은 조각을 먼저 만들고, 깊이는 그 뒤에 더한다. 단계 순서(1 → 2 → 4 → 8 → 6 → 5 → 7 → 3)는 그대로다. 뒤로 미루는 것은 재순위화 모델의 ONNX 전후(이슈 #20)와 후보 수(k)별 지연 시간과 그림(이슈 #21)이다 |
| D2 계획에 없거나 제외된 것 | 정확 일치: 4단계 순위 학습의 피처(제목의 정확 일치 등)로 넣는다. sparse 벡터 검색: 첫 작업으로 한국어를 다루는 공개 sparse 모델이 있는지 확인하고, 없으면 한계로 적는다. 다국어 검색: 다른 언어의 질의로 한국어 문단을 찾는 평가의 정답이 MIRACL에 있는지 첫 작업으로 확인하고, 없으면 한계로 적는다(이 세션은 없다고 알고 있으나 확인하지 못했다). 문단 쪽 속성 추출: 하지 않고 한계로 적는다. 질의 쪽만 한다(이 세션이 권한 근거는 계획 5절의 추정: 판정된 문단만 해도 최소 약 10시간). 로그 분석: 제외를 유지하고, 지표가 낮은 질의와 그 원인(이슈 #25)을 분석의 자리에 둔다. 멀티모달: 하지 않고 한계로 적는다(말뭉치가 글뿐이다) |
| D3 티켓 하나의 엄격함 | 결과 표의 줄, 95% 구간, 검사 5, 검사를 먼저 쓰는 것은 그대로다. 속도를 세 번씩 재는 것은 그 줄의 목적이 속도일 때만 한다. 검토 뒤의 재검토(계획 9절 4번)는 작업 기록의 근거를 크게 고쳤을 때만 한다 |
| D4 결과를 둘 곳 | 계획에만 반영한다(`/to-spec`은 쓰지 않는다, 계획 9절). 4단계부터의 티켓 목록은 계획에서 만들어 승인을 받는다 |

같은 날 사용자가 더 정한 것:

- **A/B 판정**: 측정할 수 있는 것은 A/B 테스트의 기준으로, 고쳐서 진행한다. 결과 표의 줄마다 A는 직전 줄, B는 그 줄이다. 측정하기 전에 그 줄의 실험 설정 파일에 가설, 주된 지표, 판정 규칙, 함께 지켜볼 지표를 적는다. 판정 규칙의 숫자(채택의 문턱, 「같다」의 허용 폭, 지켜볼 지표가 내려도 되는 폭)는 아직 정하지 않았고, 그 티켓의 검사 지점과 함께 승인을 받는다. 지금 표의 네 줄은 규칙을 정하기 전에 잰 것이어서 판정을 사후의 것으로 표시하거나 비워 둔다. ONNX Runtime 줄도 「같다」의 허용 폭 없이 잰 줄이다.
- **RSI 적용**: 평가 도구의 재귀적 자가 개선(이슈 #26의 정의: 자기 평가 → 수정 → 검증을 반복하고, 개선하는 능력 자체가 나아지는지 검증할 수 있어야 한다)을 A/B 판정에 적용한다. 그래서 2회차를 「4단계 뒤에 다시 본다」(위 「남은 결정: 이슈 #12 세션 뒤」 아래의 결정, 이슈 #13을 다시 연 뒤)에서 앞당긴다. 2회차 티켓은 초안을 써서 승인을 받는다.
- **push**: 이슈 #14의 두 커밋을 push했고 CI가 통과했다(아래 출력).

```
$ git log origin/main..HEAD --oneline && git push origin main 2>&1 | tail -2 && sleep 5 && gh run list --limit 1 --json databaseId,headSha,status,conclusion --jq '.[] | "\(.databaseId) \(.headSha[0:7]) \(.status) \(.conclusion)"'
076ce83 #14 측정 중에 이 세션이 한 작업과 그 시각을 기록하고, README의 정확한 상위 10건을 내적으로 바로잡음 (#14)
2c76889 임베딩을 ONNX Runtime으로 만든 벡터 줄과, 두 방식의 속도를 부하 기준으로 세 번씩 잰 기록 (#14)
To https://github.com/procloudkim/2026-search-ranking-lab.git
   0cff9c1..076ce83  main -> main
47630015496 076ce83 in_progress
$ gh run view 47630015496 --json status,conclusion,headSha --jq '"\(.headSha[0:7]) \(.status) \(.conclusion)"'; gh run view 47630015496 --log 2>/dev/null | grep -E "passed|Success: no issues" | sed 's/^[^\t]*\t[^\t]*\t//' | head -2; grep -rln "eval/experiments" artifacts/ | head
076ce83 completed success
2026-12-06T08:51:37.4120151Z ======================== 91 passed, 1 xfailed in 12.98s ========================
2026-12-06T08:51:41.4685977Z Success: no issues found in 30 source files
```

마지막 `grep`은 아무것도 내지 않았다. 목록 파일 가운데 실험 설정 파일의 해시를 적은 것이 없으므로, 실험 설정 파일에 판정 칸을 더해도 깨지는 해시는 없다.

D1로 계획과 어긋나게 된 이슈는 #20(재순위화 모델의 ONNX 전후)과 #21(후보 수별 지연 시간과 그림)이다. 두 이슈의 본문은 사용자의 지시가 있을 때 고친다. D2에서 한계로 적기로 한 것(sparse 벡터 검색과 다국어 검색은 확인한 뒤에, 문단 쪽 속성 추출과 멀티모달)을 README에 적는 일과 두 확인 작업은 아직 맡은 이슈가 없다. 4단계부터의 티켓 목록(D4)에 넣어 승인을 받는다. 계획 2절 원칙 11, 3절, 4.3절, 8절, 9절 4번에 이 절의 결정을 옮겼다.

**일괄 승인 뒤에 한 것 (사용자, 2026-12-06)**

사용자가 남은 제안을 한꺼번에 승인했다: 커밋 45c8765의 push, RSI 2회차 티켓의 발행과 #15 앞에 두기, #20 · #21의 본문 고침, 회고의 효과를 재는 값.

- RSI 2회차는 이슈 #28로 `needs-triage` 라벨을 붙여 발행했다. 「검사 지점」 절은 구현 직전에 승인받는다. #15가 #28에 막히게 했다. 받은 본문은 올린 파일과 끝의 빈 줄 하나만 다르다(`diff`의 `49d48 <`, 이슈 #25 · #26 때와 같다).
- #20 · #21의 본문 첫 줄 다음에 「계획 3절의 『남은 일의 모양』에 따라 네 영역마다 얇은 조각을 다 만든 뒤로 미룬다」는 줄을 넣었다.
- 회고의 효과를 재는 값: 이슈마다 표준 축의 첫 검토가 「위반」으로 보고한 항목의 수를 그 이슈 절의 「검토」에 적는다. 「판단」은 세지 않는다. 재검토를 했으면 그 위반 수도 적는다. 이슈 #14는 첫 검토 5건, 재검토 4건이다(이슈 #14 절의 「검토」와 「재검토」). 이슈 하나가 한 값이고 검토자가 항목을 묶는 방식에 따라 수가 달라지므로, 몇 이슈의 값을 모은 뒤에 비교한다.

```
$ git log origin/main..HEAD --oneline && git push origin main 2>&1 | tail -1 && sleep 5 && gh run list --limit 1 --json databaseId,headSha,status --jq '.[] | "\(.databaseId) \(.headSha[0:7]) \(.status)"'
45c8765 이슈 #14 세션의 회고 네 가지와, 남은 일의 범위 · 줄마다의 A/B 판정 · RSI 2회차를 앞당긴 결정을 계획에 반영
   076ce83..45c8765  main -> main
47631588127 45c8765 in_progress
$ T='[1단계] `make eval`의 재귀적 자가 개선 2회차: 줄마다 A/B 판정과 함께 지켜볼 지표' && printf '%s\n' "$T" > <임시 폴더>/title-rsi2.txt && uv run python -m checks.public_text issue <임시 폴더>/title-rsi2.txt && uv run python -m checks.public_text issue <임시 폴더>/ticket-rsi2.md && gh issue create --title "$T" --body-file <임시 폴더>/ticket-rsi2.md --label needs-triage
https://github.com/procloudkim/2026-search-ranking-lab/issues/28
$ R=repos/procloudkim/2026-search-ranking-lab && id=$(gh api $R/issues/28 --jq .id) && gh api --method POST $R/issues/15/dependencies/blocked_by -F issue_id=$id --jq .number && gh api $R/issues/15/dependencies/blocked_by --jq '[.[] | "\(.number) \(.state)"]' && gh issue view 28 --json labels --jq '[.labels[].name]' && diff <(gh issue view 28 --json body --jq .body) <임시 폴더>/ticket-rsi2.md && echo "본문 같음"
15
["12 closed","14 closed","27 open","28 open"]
["needs-triage"]
49d48
< 
```

`diff`가 0이 아닌 값으로 끝나서 「본문 같음」은 나오지 않았다. #20 · #21은 이슈마다 본문을 받아 첫 줄 다음에 위의 줄을 넣고, 공개 글 검사를 거쳐 올린 뒤 그 줄이 있는지 셌다(두 이슈 모두 1).

### 이슈 #27: 색인이 지금의 입력으로 만들어졌는지 검색할 때 확인

**정한 것 (사용자, 2026-12-06)**

구현하기 전에 검사 지점의 초안을 보였고, 사용자가 권장안대로 승인했다. 승인한 검사 지점은 이슈 본문의 「검사 지점」 절에 넣었고, `docs/agents/triage-labels.md`에 따라 라벨을 `needs-triage`에서 `ready-for-agent`로 바꾸었다. 올릴 본문은 받은 본문에서 「검사 지점」 절의 한 줄을 승인한 초안(`seams-27.md`)으로 바꾸어 만들고 공개 글 검사를 거쳤다. 받은 본문은 올린 파일과 끝의 빈 줄 하나만 다르다(`diff`의 `34d33 <`, 이슈 #28 때와 같다).

```
$ S=<임시 폴더> && gh issue view 27 --json body --jq .body > $S/body-27-live.md && python3 -I - "$S" <<'EOF'
import sys, pathlib
s = pathlib.Path(sys.argv[1])
body = (s / "body-27-live.md").read_text(encoding="utf-8")
old = "## 검사 지점\n\n구현하기 직전에 사용자의 승인을 받아 이 절에 적는다.\n"
assert body.count(old) == 1
new = (s / "seams-27.md").read_text(encoding="utf-8")
(s / "body-27-new.md").write_text(body.replace(old, new), encoding="utf-8")
EOF
uv run python -m checks.public_text issue $S/body-27-new.md && diff $S/body-27-live.md $S/body-27-new.md | head -5
17c17,27
< 구현하기 직전에 사용자의 승인을 받아 이 절에 적는다.
---
> 2026-12-06 승인. 입력 해시는 `search/index.py`의 함수 하나(`index_inputs`)가 정하고, `make index`는 그 값을 쓰고 `make search`는 같은 함수로 다시 계산해 대조한다. `_meta`는 코드가 색인을 만드는 요청에 넣고 `queries/`의 설정 파일은 고치지 않는다(설정 파일을 고치면 네 검색 결과 목록 파일의 입력 해시가 맞지 않게 된다).
>
$ S=<임시 폴더> && gh issue edit 27 --body-file $S/body-27-new.md --remove-label needs-triage --add-label ready-for-agent && diff <(gh issue view 27 --json body --jq .body) $S/body-27-new.md; gh issue view 27 --json labels --jq '[.labels[].name]'
https://github.com/procloudkim/2026-search-ranking-lab/issues/27
34d33
< 
["ready-for-agent"]
```

| 정할 것 | 고른 것 |
|---|---|
| 해시를 정하는 곳 | `search/index.py`의 함수 하나(`index_inputs`)가 색인 설정 파일의 경로를 받아 입력 파일과 해시를 낸다. `make index`는 그 값을 쓰고, `make search`는 같은 함수로 다시 계산해 대조한다 |
| `_meta`를 적는 곳 | 코드가 색인을 만드는 요청에 넣는다. `queries/`의 설정 파일은 고치지 않는다. 설정 파일을 고치면 네 검색 결과 목록 파일에 적힌 설정 파일의 해시가 맞지 않게 된다 |
| 완료 조건 4번에서 바꿀 입력 | `artifacts/subset.json`의 끝에 공백 하나를 더하고 기준선을 검색한다. 네 색인이 모두 쓰는 입력이고, JSON의 값이 같아서 기존의 매핑 대조와 문서 수 대조를 통과하므로 멈춘 것이 새 대조 때문임을 보일 수 있다. 버린 대안은 임베딩의 목록 파일(`artifacts/embeddings/e5-small-torch.json`)이었다 |
| 벡터 줄의 검색 결과가 달라지면 | 거기서 멈추고, 되돌리거나 다시 만들지 않은 채 사용자에게 알린다. 아래 「네 색인을 다시 만들고 다시 검색」에서 달라지지 않았다 |

이 결과 표에 줄을 더하는 이슈가 아니므로 A/B 판정 규칙(계획 원칙 11)은 정하지 않았다.

구현하기 전에, 이 서버(OpenSearch 3.10.1, 판은 아래 「검토 뒤의 출력」에서 받았다)가 매핑의 `_meta`를 저장하고 `GET _mapping`에서 그대로 돌려주는지 임시 색인 하나로 확인했다(색인 이름 `meta-check`, 확인한 뒤 지웠다).

```
$ cd <임시 폴더> 2>/dev/null || mkdir -p <임시 폴더>; U=http://127.0.0.1:9200; curl -fs -XPUT $U/meta-check -H 'Content-Type: application/json' -d '{"settings":{"index":{"number_of_shards":1,"number_of_replicas":0}},"mappings":{"_meta":{"inputs":{"a.json":"abc"}},"dynamic":"strict","properties":{"docid":{"type":"keyword"}}}}'; echo; curl -fs $U/meta-check/_mapping; echo; curl -fs -XDELETE $U/meta-check; echo; curl -fs $U/baseline/_mapping
{"acknowledged":true,"shards_acknowledged":true,"index":"meta-check"}
{"meta-check":{"mappings":{"dynamic":"strict","_meta":{"inputs":{"a.json":"abc"}},"properties":{"docid":{"type":"keyword"}}}}}
{"acknowledged":true}
{"baseline":{"mappings":{"dynamic":"strict","properties":{"contents":{"type":"text","analyzer":"standard"},"docid":{"type":"keyword"},"text":{"type":"text","copy_to":["contents"],"analyzer":"standard"},"title":{"type":"text","copy_to":["contents"],"analyzer":"standard"}}}}}
```

**구현**

- `search/index.py`: `index_inputs`는 색인 설정 파일, 부분집합의 목록 파일(`artifacts/subset.json`), 그리고 색인 이름이 `embed/vectors.py`의 `EMBEDDINGS`에 있으면 그 임베딩 설정이 가리키는 목록 파일의 해시를 낸다. 부분집합 파일과 벡터 파일은 저장소 밖에 있어서 직접 해시하지 않고, 그 해시를 적은 목록 파일을 해시한다. `make index`는 색인을 만들기 전에 부분집합 파일을 목록 파일과 대조하고, 벡터 파일은 `vector_file`이 임베딩의 목록 파일과 대조한다. 두 대조는 이 이슈 전부터 있었다. `main`은 설정 파일을 읽어 `mappings._meta`에 `{"inputs": index_inputs(...)}`를 넣은 본문으로 색인을 만든다. `make index`가 상대 경로를 넘기므로 `index_inputs`는 경로를 절대 경로로 바꾼 뒤 저장소 기준 경로를 낸다.
- `search/run.py`: `changed_inputs`는 `_meta`의 해시와 지금의 해시가 다른 파일을 낸다. 한쪽에만 있는 파일도 다르다고 보므로, `_meta`가 없는 색인에서는 모든 입력이 나온다. `_check_index`는 매핑에서 `_meta`를 떼어 낸 뒤 이 대조를 먼저 하고, 남은 매핑을 전처럼 설정 파일과 대조한다.
- `docs/00-PLAN.md` 6절의 `search/` 설명에 이 대조를 한 문장으로 더했다.

**검사**

승인한 검사 지점마다 실패를 먼저 보고 구현했다. 두 검사 모두 아직 없는 함수를 불러오지 못해 수집에서 멈춘 실패다.

```
$ uv run pytest search/test_index.py -q 2>&1 | tail -4
=========================== short test summary info ============================
ERROR search/test_index.py
!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
1 error in 0.26s
$ uv run pytest search/test_index.py -q 2>&1 | grep -E "Error" | head -3
ImportError while importing test module '<저장소>/search/test_index.py'.
E   ImportError: cannot import name 'index_inputs' from 'search.index' (<저장소>/search/index.py)
$ uv run pytest search/test_run.py -q 2>&1 | grep -E "^E +ImportError|passed|failed|error" | tail -3
E   ImportError: cannot import name 'changed_inputs' from 'search.run' (<저장소>/search/run.py)
!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
1 error in 0.28s
```

- `search/test_index.py`: 네 설정 파일마다 `index_inputs`가 내는 파일이 기준선과 nori는 설정 파일과 `artifacts/subset.json` 두 개이고, `vector`는 `artifacts/embeddings/e5-small-torch.json`, `vector_onnx`는 `artifacts/embeddings/e5-small-onnx.json`이 더해진 세 개인지, 해시가 지금 파일의 것인지 본다.
- `search/test_run.py`: `changed_inputs`가 같으면 빈 목록, 해시 하나가 다르면 그 파일, `_meta`가 없으면 모든 입력, 한쪽에만 있는 파일은 그 파일을 내는지 본다.
- 두 검사는 서버가 `_meta`를 저장하는지, 멈출 때의 말, 매핑 대조에서 `_meta`를 빼는지는 보지 못한다. 이 세 가지는 아래 세 실행에서 보인다.

**`_meta`가 없는 색인**

구현한 뒤에, 이 이슈 전에 만든 네 색인(`_meta`가 없다)에 `make search`를 실행했다. 네 색인 모두 검색하기 전에 멈췄다. 처음 실행했을 때의 말은 「색인 baseline을 만든 입력이 지금 파일과 다르다」였는데, `_meta`가 없는 색인에는 맞지 않는 말이어서 「적힌 입력 해시가 지금 파일과 다르거나 빠졌다」로 고치고 다시 실행했다. 첫 명령은 고치기 전의 말을, 둘째 명령은 고친 뒤의 말을 낸다. 첫 명령에서 실행하기 전의 검색 결과 파일과 목록 파일의 해시를 임시 폴더에 받아 두었다.

```
$ sha256sum artifacts/runs/* | tee <임시 폴더>/runs-before.txt && for i in baseline nori vector vector_onnx; do make search INDEX=$i 2>&1 | tail -2; done
47bd06edbeec61be3803dc1b11906ab95d63f2f4fae3d8b42faf9c5dadc8c26f  artifacts/runs/baseline.json
de30cdd5252f9e2770a3d1defe0703b8a65e6b423fa2e6aa5eb5640fe368d4a5  artifacts/runs/baseline.trec
9fec7c9e415c862d0d39e756e6351206a9ef45ea798bc11ccc5de89340b343a8  artifacts/runs/nori.json
f93237ad620765bb509dcc986308f51a6f9024851fa885ea015d81006c12c64e  artifacts/runs/nori.trec
2ae95456d63c14d9813889adb11c1f7e08065c6050d2db9c02c6b83f339d0c43  artifacts/runs/vector.json
609e6104a712a03bc8f024be90d492f0cb27efa1e69aa30c5ce752aa55311c03  artifacts/runs/vector.trec
fb5b13310af7d7d7deba0c546cdbf83b460227b0eca95d5ccba8f46c315c5ef7  artifacts/runs/vector_onnx.json
21157e2c1e1fceee0d97a4851a93916bf9adf361f1e9f3bbdc8edf62751cdc13  artifacts/runs/vector_onnx.trec
색인 baseline을 만든 입력이 지금 파일과 다르다: ['artifacts/subset.json', 'queries/opensearch/index/baseline.json']. make index INDEX=baseline로 다시 만든다.
make: *** [Makefile:92: search] Error 1
색인 nori을 만든 입력이 지금 파일과 다르다: ['artifacts/subset.json', 'queries/opensearch/index/nori.json']. make index INDEX=nori로 다시 만든다.
make: *** [Makefile:92: search] Error 1
색인 vector을 만든 입력이 지금 파일과 다르다: ['artifacts/embeddings/e5-small-torch.json', 'artifacts/subset.json', 'queries/opensearch/index/vector.json']. make index INDEX=vector로 다시 만든다.
make: *** [Makefile:92: search] Error 1
색인 vector_onnx을 만든 입력이 지금 파일과 다르다: ['artifacts/embeddings/e5-small-onnx.json', 'artifacts/subset.json', 'queries/opensearch/index/vector_onnx.json']. make index INDEX=vector_onnx로 다시 만든다.
make: *** [Makefile:92: search] Error 1
$ for i in baseline nori vector vector_onnx; do make search INDEX=$i 2>&1 | tail -2; done; git status --short
색인 baseline에 적힌 입력 해시가 지금 파일과 다르거나 빠졌다: ['artifacts/subset.json', 'queries/opensearch/index/baseline.json']. 다시 만든다: make index INDEX=baseline
make: *** [Makefile:92: search] Error 1
색인 nori에 적힌 입력 해시가 지금 파일과 다르거나 빠졌다: ['artifacts/subset.json', 'queries/opensearch/index/nori.json']. 다시 만든다: make index INDEX=nori
make: *** [Makefile:92: search] Error 1
색인 vector에 적힌 입력 해시가 지금 파일과 다르거나 빠졌다: ['artifacts/embeddings/e5-small-torch.json', 'artifacts/subset.json', 'queries/opensearch/index/vector.json']. 다시 만든다: make index INDEX=vector
make: *** [Makefile:92: search] Error 1
색인 vector_onnx에 적힌 입력 해시가 지금 파일과 다르거나 빠졌다: ['artifacts/embeddings/e5-small-onnx.json', 'artifacts/subset.json', 'queries/opensearch/index/vector_onnx.json']. 다시 만든다: make index INDEX=vector_onnx
make: *** [Makefile:92: search] Error 1
 M search/index.py
 M search/run.py
 M search/test_index.py
 M search/test_run.py
```

**네 색인을 다시 만들고 다시 검색**

네 색인을 하나씩 다시 만들고, 만들 때마다 매핑의 `_meta`를 받은 뒤 검색했다. 끝에 검색 결과 파일과 목록 파일의 해시를 실행하기 전의 것과 비교했다.

```
$ for i in baseline nori vector vector_onnx; do echo "== $i, 시작할 때 1분 부하 평균 $(cut -d' ' -f1 /proc/loadavg)"; make index INDEX=$i 2>&1 | grep -v '^uv run'; curl -fs "http://127.0.0.1:9200/$i/_mapping?filter_path=*.mappings._meta"; echo; make search INDEX=$i 2>&1 | grep -v '^uv run'; done; sha256sum artifacts/runs/* | diff <임시 폴더>/runs-before.txt - && echo "검색 결과 파일과 목록 파일의 해시가 전과 같다"; git status --short
== baseline, 시작할 때 1분 부하 평균 3.31
색인 baseline: 문서 112,601개, 샤드 1개, 복제본 0개, 색인을 만들고 넣고 새로 고치는 데 6.9초
{"baseline":{"mappings":{"_meta":{"inputs":{"queries/opensearch/index/baseline.json":"c236d19c84d34a8fe55a35a205650a4f8062a447745e03cabbe8c2671f569661","artifacts/subset.json":"e849a3646c1bce46432f2318549a9169316dbb6b3583f1140598642c83c527f7"}}}}}
검색 결과 baseline: 질의 213개, 결과가 100건보다 적은 질의 23개 (결과가 없는 질의 ['1202']), 검색 0.4초
== nori, 시작할 때 1분 부하 평균 3.20
색인 nori: 문서 112,601개, 샤드 1개, 복제본 0개, 색인을 만들고 넣고 새로 고치는 데 31.0초
{"nori":{"mappings":{"_meta":{"inputs":{"artifacts/subset.json":"e849a3646c1bce46432f2318549a9169316dbb6b3583f1140598642c83c527f7","queries/opensearch/index/nori.json":"54503ddfe0e10826830a6e9ec59b1a965afbedcb8b721aec393f6f5897138cef"}}}}}
검색 결과 nori: 질의 213개, 결과가 100건보다 적은 질의 1개 (결과가 없는 질의 []), 검색 0.2초
== vector, 시작할 때 1분 부하 평균 2.91
색인 vector: 문서 112,601개, 샤드 1개, 복제본 0개, 색인을 만들고 넣고 새로 고치는 데 84.9초
{"vector":{"mappings":{"_meta":{"inputs":{"artifacts/embeddings/e5-small-torch.json":"699d9b6c97fd2f541430c8781fab43810ab9145131a856dbd8f52004ae5659fc","artifacts/subset.json":"e849a3646c1bce46432f2318549a9169316dbb6b3583f1140598642c83c527f7","queries/opensearch/index/vector.json":"2f900025453e877fee9586ba73d056587f9b0d7cd4ad1e2fa498513e8aceaa45"}}}}}
검색 결과 vector: 질의 213개, 결과가 100건보다 적은 질의 0개 (결과가 없는 질의 []), 검색 0.1초
== vector_onnx, 시작할 때 1분 부하 평균 2.78
색인 vector_onnx: 문서 112,601개, 샤드 1개, 복제본 0개, 색인을 만들고 넣고 새로 고치는 데 80.5초
{"vector_onnx":{"mappings":{"_meta":{"inputs":{"queries/opensearch/index/vector_onnx.json":"2f900025453e877fee9586ba73d056587f9b0d7cd4ad1e2fa498513e8aceaa45","artifacts/subset.json":"e849a3646c1bce46432f2318549a9169316dbb6b3583f1140598642c83c527f7","artifacts/embeddings/e5-small-onnx.json":"d3de718bf3cf1f97ca91cc9bffbe5c3673eebc9cd0a90dadde84a3dbaf259890"}}}}}
검색 결과 vector_onnx: 질의 213개, 결과가 100건보다 적은 질의 0개 (결과가 없는 질의 []), 검색 0.1초
검색 결과 파일과 목록 파일의 해시가 전과 같다
 M search/index.py
 M search/run.py
 M search/test_index.py
 M search/test_run.py
```

- 네 색인의 `_meta`에 완료 조건 1번의 파일과 해시가 있다. 기준선과 nori는 두 개, 두 벡터 색인은 세 개다. `_meta`가 있는 매핑으로 검색이 통과했으므로 매핑 대조에서 `_meta`를 뺀다고 본다(출력과 코드를 읽고 한 추론이다).
- 검색 결과 파일 네 개와 목록 파일 네 개의 해시가 실행하기 전과 같았고, `git status --short`에 `artifacts/`의 파일이 없다. 검사 지점은 「`git status --short`가 비어 있다」였지만, 이때 코드를 아직 커밋하지 않아 `search/`의 네 파일이 나온다. 그래서 `artifacts/`의 파일이 없는지만 보았다. 아래 「입력 하나를 바꾸고 검색」에서도 같은 까닭으로 `git status --short artifacts`를 실행했다.
- 검사 지점은 벡터 줄의 `.trec`가 달라지면 거기서 멈춘다고 했지만, 위 명령은 해시를 네 색인을 모두 다시 만든 뒤에 한 번만 비교했다. 달라진 파일이 없었으므로 결과에는 영향이 없다.
- 시작할 때의 1분 부하 평균은 2.78 ~ 3.31이었다. 「이슈 #13 (다시 연 뒤)」 절은 고친 절차로 벡터 색인을 세 번 다시 만든 실행을 「세 번을 돌리기 전과 뒤에 잰 1분 부하 평균은 2 미만이었다. 부하가 높을 때 같은지는 확인하지 못했다」고 적었다. 이번에는 2.91(`vector`)과 2.78(`vector_onnx`)에서 한 번씩 만들어 검색 결과가 같았다. 무엇이 그 부하를 냈는지는 확인하지 못했다.
- 색인 시간은 이 이슈에서 비교하지 않는다. 출력에 함께 나와서 옮겼다. 벡터 색인의 시간 84.9초와 80.5초는 「이슈 #13 (다시 연 뒤)」 절이 「색인 시간(약 70초)은 한 번씩 잰 값이고」라고 적은 값보다 길지만, 부하가 다른 때에 한 번 잰 값이다.

**입력 하나를 바꾸고 검색**

`artifacts/subset.json`을 임시 폴더에 복사해 두고, 끝에 공백 하나를 더한 뒤 색인을 다시 만들지 않은 채 기준선을 검색했다. 그다음 복사해 둔 파일로 되돌리고 다시 검색했다.

```
$ cp -p artifacts/subset.json <임시 폴더>/subset.json.orig && printf ' ' >> artifacts/subset.json && python3 -I -c 'import json,sys; a,b=(json.load(open(p)) for p in sys.argv[1:]); print("JSON 값이 같다:", a == b)' <임시 폴더>/subset.json.orig artifacts/subset.json && sha256sum artifacts/subset.json && make search 2>&1 | grep -v '^uv run'; cp -p <임시 폴더>/subset.json.orig artifacts/subset.json && sha256sum artifacts/subset.json && git status --short artifacts && make search 2>&1 | grep -v '^uv run' && sha256sum artifacts/runs/* | diff <임시 폴더>/runs-before.txt - && echo "검색 결과 파일과 목록 파일의 해시가 전과 같다"
JSON 값이 같다: True
c21cb94dec8f2c1a8b9d304b158579821988f24944148c2b77f287411906b843  artifacts/subset.json
색인 baseline에 적힌 입력 해시가 지금 파일과 다르거나 빠졌다: ['artifacts/subset.json']. 다시 만든다: make index INDEX=baseline
make: *** [Makefile:92: search] Error 1
e849a3646c1bce46432f2318549a9169316dbb6b3583f1140598642c83c527f7  artifacts/subset.json
검색 결과 baseline: 질의 213개, 결과가 100건보다 적은 질의 23개 (결과가 없는 질의 ['1202']), 검색 0.1초
검색 결과 파일과 목록 파일의 해시가 전과 같다
```

- JSON의 값이 같으므로 문서 수 대조(`passages.subset`)는 통과하고, 설정 파일을 고치지 않았으므로 매핑 대조도 통과한다. 그래서 검색이 멈춘 것은 새 대조 때문이다(코드를 읽고 한 추론이다. 고치기 전의 코드로 같은 변경을 검색해 보지는 않았다).
- 되돌린 뒤 `artifacts/subset.json`의 해시는 원래 값(`e849a364…`)이고, `git status --short artifacts`는 아무것도 내지 않았다. 다시 검색한 뒤에도 검색 결과 파일과 목록 파일의 해시가 전과 같았다.

**확인하지 못한 것과 미룬 일**

- `_meta`에는 색인을 만든 입력 파일의 해시가 있을 뿐이고, 색인에 든 문서 자체의 해시는 없다. 색인을 만든 뒤에 서버에서 문서를 고친 경우는 이 대조로 잡지 못하고, 문서 수 대조만 남는다. 색인 자체의 해시를 낼 방법은 확인하지 못했다.
- 검색할 때 부분집합 파일(`~/.cache/search-ranking-lab/subset/passages.jsonl`)을 다시 해시하지는 않는다. 색인을 만들 때 그 파일이 목록 파일과 같았는지는 `make index`가 보고, 검색할 때는 목록 파일의 해시만 대조한다.
- 이 이슈 뒤에 `make index`를 실행하지 않은 다른 PC의 색인은 `_meta`가 없어서 `make search`가 멈춘다. `make index`를 한 번 다시 실행하면 된다. `make rebuild`는 기준선 색인만 `make search` 전에 `make index`로 다시 만들므로(아래 `Makefile`의 줄), 기준선에서는 이 대조로 멈추지 않는다고 본다(추론이다. `make rebuild`는 이 이슈에서 실행하지 않았다). nori와 벡터의 색인과 검색은 아직 `make rebuild`에 없다(이슈 #17).

```
rebuild: opensearch-start
	time $(MAKE) --no-print-directory subset
	time $(MAKE) --no-print-directory index INDEX=baseline
	time $(MAKE) --no-print-directory search INDEX=baseline
```

**검토**

`/code-review`로 두 축(표준, 명세)을 따로 검토했다. 표준 축의 첫 검토는 「위반」 3건과 「판단」 5건을 보고했다. 명세 축은 일부만 한 것 2건과 요청하지 않은 동작 2건(계획 6절의 한 문장, 임시 색인 `meta-check`)을 보고했고, 둘 다 문제가 없다고 했다. 틀린 구현은 없다고 했다.

- 표준 축의 위반:
  - 이슈 본문을 고치고 라벨을 바꾼 데 명령과 출력이 없었다. 「정한 것」에 두 명령과 출력을 옮겼다.
  - 이슈 #13의 부하와 색인 시간을 값 없이 적었고, 첫 이슈 #13 절의 색인 시간과는 맞지 않는 범위였다. 「이슈 #13 (다시 연 뒤)」 절의 문장을 따옴표로 옮겨 그 절로 좁혔다.
  - 근거 없이 단정한 문장 둘: 「이 세션은 실행하는 동안 다른 작업을 하지 않았다」는 지웠고, `make rebuild`에 관한 문장은 `Makefile`의 줄을 옮기고 기준선으로 좁혀 추론으로 표시했다.
- 표준 축의 판단:
  - 매핑 대조에서 `_meta`를 뺀다는 문장을 추론으로 표시했다.
  - 「`git status --short`가 비어 있다」를 `artifacts/`로 좁힌 것을 밝혔다(명세 축의 첫째 지적과 같다).
  - 서버의 판(3.10.1)을 적었다.
  - 같은 값의 경로(`artifacts/subset.json`)가 `search/index.py`에 두 번, `search/run.py`에 상수로 있었다. 상수 `SUBSET_MANIFEST`를 `search/index.py`로 옮기고 `search/run.py`와 `embed/vectors.py`가 그것을 불러오게 했다. `embed/speed.py`의 같은 상수는 이 이슈의 변경 밖이어서 두었다. 색인 이름으로 임베딩 목록 파일의 경로를 내는 모양이 `vector_file`과 겹친다는 지적은 반영하지 않았다. `vector_file`은 같은 설정에서 차원(`dims`)도 읽으므로, 경로만 내는 함수를 두어도 설정을 읽는 줄은 남는다.
  - 왜를 적은 주석 두 곳: `_check_index`에서 `_meta`를 떼어 내는 까닭과, 설정 파일에 `_meta`를 적지 않는 까닭을 적었다.
- 명세 축의 둘째 지적(검색 결과를 벡터 줄마다가 아니라 끝에 한 번 비교한 것)은 「네 색인을 다시 만들고 다시 검색」에 밝혔다.

재검토는 하지 않았다. 작업 기록의 근거를 크게 고친 것이 아니라, 있던 문장에 출력과 원문을 옮기고 범위를 좁혔다(계획 9절 4번).

**검토 뒤의 출력**

검토를 반영해 코드를 바꾼 것은 상수의 위치, 주석 두 곳, `embed/vectors.py`의 import 줄이다. 네 색인을 다시 검색해 검색 결과가 같은지 보았다. 이 검색은 고친 코드의 `index_inputs`가 낸 해시를 검토 전의 코드가 색인에 쓴 `_meta`와 대조해 통과했으므로, `make index`는 다시 실행하지 않았다. 서버의 판도 받았다.

```
$ uv run mypy eval corpus search checks embed && for i in baseline nori vector vector_onnx; do make search INDEX=$i 2>&1 | grep -v '^uv run'; done; sha256sum artifacts/runs/* | diff <임시 폴더>/runs-before.txt - && echo "검색 결과 파일과 목록 파일의 해시가 전과 같다"; curl -fs 'http://127.0.0.1:9200/?filter_path=version.number'; echo; git status --short
Success: no issues found in 30 source files
검색 결과 baseline: 질의 213개, 결과가 100건보다 적은 질의 23개 (결과가 없는 질의 ['1202']), 검색 0.1초
검색 결과 nori: 질의 213개, 결과가 100건보다 적은 질의 1개 (결과가 없는 질의 []), 검색 0.1초
검색 결과 vector: 질의 213개, 결과가 100건보다 적은 질의 0개 (결과가 없는 질의 []), 검색 0.1초
검색 결과 vector_onnx: 질의 213개, 결과가 100건보다 적은 질의 0개 (결과가 없는 질의 []), 검색 0.1초
검색 결과 파일과 목록 파일의 해시가 전과 같다
{
  "version" : {
    "number" : "3.10.1"
  }
}

 M docs/00-PLAN.md
 M docs/log.md
 M embed/vectors.py
 M search/index.py
 M search/run.py
 M search/test_index.py
 M search/test_run.py
```

`make embed`는 다시 실행하지 않았다(부분집합 전체를 다시 임베딩한다). 대신 `embed/vectors.py`의 `main`이 함수 안에서 부르는 두 import 줄만 실행했다.

```
$ uv run python -c 'from search.index import SUBSET_MANIFEST
from search.run import TOPICS, read_topics
print(SUBSET_MANIFEST.name, TOPICS.name, len(read_topics(TOPICS)))'
subset.json topics.miracl-v1.0-ko-dev.tsv 213
```

**전체 검사와 타입 검사**

이 절을 쓴 뒤에 실행했다. OpenSearch는 떠 있었다.

```
$ make test typecheck
uv run pytest
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0
rootdir: <저장소>
configfile: pyproject.toml
testpaths: eval, corpus, search, checks, embed
collected 94 items

eval/test_bootstrap.py ......                                            [  6%]
eval/test_metrics.py .........                                           [ 15%]
eval/test_probes.py ....x...                                             [ 24%]
eval/test_public_tool.py ......                                          [ 30%]
eval/test_run_file.py .......                                            [ 38%]
eval/test_table.py .........                                             [ 47%]
corpus/test_data_counts.py ...                                           [ 51%]
corpus/test_subset.py .........                                          [ 60%]
search/test_index.py ......                                              [ 67%]
search/test_queries_readme.py ...                                        [ 70%]
search/test_run.py ......                                                [ 76%]
checks/test_log.py ..                                                    [ 78%]
checks/test_public_text.py ..........                                    [ 89%]
embed/test_speed.py ..                                                   [ 91%]
embed/test_vectors.py ........                                           [100%]

======================== 93 passed, 1 xfailed in 14.53s ========================
uv run mypy eval corpus search checks embed
Success: no issues found in 30 source files
```

### 공개 화면 정리와 계획 원칙 개정 (사용자 지시, 2026-12-06)

결과 줄을 새로 만들지 않고, 계획의 원칙과 완료 검사, README 첫 화면, 작업 기록 규칙, 공개 글 검사를 고쳤다. 고칠 문안은 반영하기 전에 사용자가 승인했다.

**바꾼 것**

- `docs/00-PLAN.md`: 원칙 3(영역마다 한 줄을 먼저), 원칙 7(줄마다 작성자가 쓰는 결정 기록, `docs/decisions/`), 원칙 11(이름을 「평가 출력 개선」으로 바꾸고 옛 이름을 한 줄 남김)을 고치고, 원칙 12(줄마다 README의 해석 문단)와 원칙 13(역할)을 더했다. 3절 표에 「상태」 칸을 더하고, 3절 아래 목록, 6절의 README와 결정 기록, 7절 검사 7을 고치고 검사 8을 더했으며, 9절 3 · 4번을 고쳤다.
- `README.md`: 제목 아래의 세 줄 요약, 「역할」, 「진행 상황」, 질의별 변화 표 다음의 「줄마다 해석」을 더했다. 결과 표, 질의별 변화 표, 임베딩 속도, 다시 돌리는 방법, 한계는 고치지 않았다. 해석의 수치는 `make eval`이 쓴 결과 표 · 질의별 변화 표와 임베딩 속도 표의 값이다.
- `CODING_STANDARDS.md`: 작업 기록 규칙에 「적는 범위」를 더했다.
- `checks/public_text.py`: 낱말 범주 하나를 코드에서 빼고, 저장소 밖 파일 `~/.cache/search-ranking-lab/checks/local-words.txt`(한 줄에 정규식 하나)가 있으면 그 줄들로 범주 「저장소 밖 낱말」을 만들게 했다. 범위는 README · docs · 이슈이고 커밋 메시지는 보지 않는다. 파일이 없는 곳(CI, 새로 내려받은 곳)에서는 그 범주를 건너뛴다. 그 규칙의 문장은 `AGENTS.md`에서 뺐다. `checks/test_public_text.py`는 그 범주의 낱말을 쓰지 않고 중립 낱말로 `local_rule`을 본다.
- `eval/test_probes.py`: 모듈 설명의 이름을 원칙 11에 맞췄다.

**검사**

검사를 먼저 고쳐 실패를 본 뒤 구현했다. 아직 없는 `local_rule`을 불러오지 못해 수집에서 멈춘 실패다.

```
$ uv run pytest checks/test_public_text.py -q 2>&1 | grep -E "^E +ImportError|passed|failed|error" | tail -3
E   ImportError: cannot import name 'local_rule' from 'checks.public_text' (<저장소>/checks/public_text.py)
!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
1 error in 0.22s
```

구현한 뒤, 낱말 파일을 다른 이름으로 옮겨 CI와 같은 조건에서 검사를 실행하고, 되돌린 뒤 그 파일의 한 줄을 넣은 임시 문서를 검사했다. 맞은 낱말은 명령 안의 `sed`가 `<낱말>`로 바꾸어 출력했다.

```
$ S=<임시 폴더> && C=~/.cache/search-ranking-lab/checks && mv $C/local-words.txt $C/local-words.txt.off && uv run python -c 'from checks.public_text import RULES; print(list(RULES))' && uv run pytest checks -q 2>&1 | tail -1; mv $C/local-words.txt.off $C/local-words.txt && sed -n 7p $C/local-words.txt > $S/word-check.md && uv run python -m checks.public_text docs $S/word-check.md | sed 's/'"'"'.*'"'"'/<낱말>/'; echo "종료 코드 ${PIPESTATUS[0]}"; rm $S/word-check.md; ls $C
['개인 경로', '저장소 경로', '호스트 이름', '주장 경계']
12 passed in 0.33s
word-check.md:1: 저장소 밖 낱말 <낱말>
종료 코드 1
local-words.txt
```

파일이 없을 때는 범주 네 개로 `checks`의 검사 12개가 통과했고, 파일이 있을 때는 그 낱말에서 종료 코드 1로 멈췄다.

**README와 계획의 확인**

`make eval`을 두 번 실행해도 README의 해시가 바뀌지 않았다. 옛 이름은 계획의 원칙 11에만 남았고, `explain.md`를 가리키는 곳은 계획과 README에 없다.

```
$ sha256sum README.md && make eval >/dev/null 2>&1 && sha256sum README.md && make eval >/dev/null 2>&1 && sha256sum README.md && grep -n "재귀적 자가 개선\|RSI" README.md docs/00-PLAN.md | cut -c1-80; grep -n "explain.md" docs/00-PLAN.md README.md; echo "grep 끝"
710747e32c3e06c7fb230679478a7635cc3717433157238f208c848bd8622be7  README.md
710747e32c3e06c7fb230679478a7635cc3717433157238f208c848bd8622be7  README.md
710747e32c3e06c7fb230679478a7635cc3717433157238f208c848bd8622be7  README.md
docs/00-PLAN.md:34:11. **줄마다 A/B로 판정한다.** 결과 표의 줄마�
grep 끝
```

`cut -c1-80`이 바이트로 잘라 넷째 줄의 끝 글자가 깨졌다. 그 줄은 원칙 11이다.

**확인하지 못한 것**

- 지난 커밋에는 뺀 규칙의 문장과 정규식이 그대로 있다. git 기록은 고치지 않았다.
- 이미 쓴 절(0단계의 회고 절 등)은 「적는 범위」를 적용하지 않고 그대로 두었다.

**전체 검사와 타입 검사**

이 절을 쓴 뒤에 실행했다.

```
$ make test typecheck
uv run pytest
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0
rootdir: <저장소>
configfile: pyproject.toml
testpaths: eval, corpus, search, checks, embed
collected 94 items

eval/test_bootstrap.py ......                                            [  6%]
eval/test_metrics.py .........                                           [ 15%]
eval/test_probes.py ....x...                                             [ 24%]
eval/test_public_tool.py ......                                          [ 30%]
eval/test_run_file.py .......                                            [ 38%]
eval/test_table.py .........                                             [ 47%]
corpus/test_data_counts.py ...                                           [ 51%]
corpus/test_subset.py .........                                          [ 60%]
search/test_index.py ......                                              [ 67%]
search/test_queries_readme.py ...                                        [ 70%]
search/test_run.py ......                                                [ 76%]
checks/test_log.py ..                                                    [ 78%]
checks/test_public_text.py ..........                                    [ 89%]
embed/test_speed.py ..                                                   [ 91%]
embed/test_vectors.py ........                                           [100%]

======================== 93 passed, 1 xfailed in 12.69s ========================
uv run mypy eval corpus search checks embed
Success: no issues found in 30 source files
```

**검토로 고친 것**

- `checks/public_text.py`: 낱말 파일의 줄을 `|`로 그냥 이어 붙이면, 끝이 역슬래시인 줄이 다음 줄과 이어져 다른 정규식이 된다. 줄마다 `(?:…)`로 묶어, 그런 줄이 있으면 정규식 오류로 멈추게 했다. `checks/test_public_text.py`에 그 경우를 더했다. 파일이 없으면 범주를 건너뛰는 것은 그대로 두었다. 낱말 목록을 저장소에 두지 않는 것이 이 변경의 목적이어서, CI와 새로 내려받은 곳에서는 그 범주를 검사하지 못한다.
- `docs/00-PLAN.md` 3절: 1단계의 「상태」 칸에서 빠진 실패 사례(이슈 #25)와 평가 출력 개선 2회차(이슈 #28)를 더했다.

고친 뒤에 다시 실행했다.

```
$ make test typecheck
uv run pytest
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0
rootdir: <저장소>
configfile: pyproject.toml
testpaths: eval, corpus, search, checks, embed
collected 94 items

eval/test_bootstrap.py ......                                            [  6%]
eval/test_metrics.py .........                                           [ 15%]
eval/test_probes.py ....x...                                             [ 24%]
eval/test_public_tool.py ......                                          [ 30%]
eval/test_run_file.py .......                                            [ 38%]
eval/test_table.py .........                                             [ 47%]
corpus/test_data_counts.py ...                                           [ 51%]
corpus/test_subset.py .........                                          [ 60%]
search/test_index.py ......                                              [ 67%]
search/test_queries_readme.py ...                                        [ 70%]
search/test_run.py ......                                                [ 76%]
checks/test_log.py ..                                                    [ 78%]
checks/test_public_text.py ..........                                    [ 89%]
embed/test_speed.py ..                                                   [ 91%]
embed/test_vectors.py ........                                           [100%]

======================== 93 passed, 1 xfailed in 13.11s ========================
uv run mypy eval corpus search checks embed
Success: no issues found in 30 source files
```

**정한 것 (사용자, 2026-12-06, 개정을 반영한 뒤)**

| 물은 것 | 정한 것 |
|---|---|
| 결정 기록의 티켓 | 단계마다 한 티켓(#8, #18, #23)에 두고, 그 단계의 줄마다 완료 조건을 한 줄씩 둔다. 계획 3절 아래 목록, 7절 검사 7, 9절 3번을 이에 맞게 고쳤다 |
| 「적는 범위」와 「정한 것」 | 사용자가 정한 것은 작업 방식이 아니므로 계속 적는다. `CODING_STANDARDS.md`의 「적는 범위」에 넣었다 |

```
$ make test typecheck
======================== 93 passed, 1 xfailed in 12.67s ========================
Success: no issues found in 30 source files
```

### 이슈 #28: `make eval`이 줄마다 A/B 판정과 함께 지켜볼 지표를 쓴다 (평가 출력 개선 2회차)

이 티켓은 `make eval`(평가 도구)을 평가 출력 개선의 2회차로 고친다. 고친 것은 평가 도구이고 검색 설정은 바꾸지 않았다. 이 절의 수치를 보고 검색 설정을 고르지 않는다(원칙 6).

**정한 것 (사용자, 2026-12-06)**

사용자가 「검사 지점」 절의 초안에 딸린 네 질문에 모두 권장안을 골랐다. 셋째 질문의 답은 초안의 나머지(탐침마다 기대 판정, 「드러냄」을 세는 규칙, 검증 네 가지)에 대한 승인이기도 하다. 아래 표의 끝에서 셋째와 둘째 줄은 검토 뒤에, 마지막 줄은 커밋 e98e5ca 뒤에 정했다.

| 물은 것 | 정한 것 |
|---|---|
| 판정 규칙의 숫자 | 주된 지표 nDCG@10, 「같음」의 허용 폭 0.01, 채택의 문턱 0, 함께 지켜볼 지표 Recall@100, 그 지표가 내려도 되는 폭 0.01. 탐침과 이미 잰 세 줄에만 적용하고, #15부터는 줄마다 그 티켓에서 승인한다 |
| 판정 칸의 모양 | 구간 전체가 0보다 아래인 줄에 「기각」을 더한다(티켓과 원칙 11의 세 판정에 없던 이름). 지켜볼 지표의 평균 차이가 내려도 되는 폭보다 내리면 판정을 「지켜볼 지표 내림」으로 덮어쓴다 |
| 규칙을 정하기 전에 잰 세 줄 | 「사후」로 판정한다. 세 설정 파일에 같은 숫자의 규칙과 `posthoc = true`를 넣고 판정 칸에 「(사후)」를 붙인다 |
| 다음 회차의 탐침 | 꼬리 위험(P7): 판정은 채택인데 직전 줄에서 맞히던 질의가 0이 된 변화 |
| 가설과 측정 전 승인을 맡을 이슈 (검토 뒤) | #15의 완료 조건에 한 줄을 더한다: 측정하기 전에 이 줄의 가설(설정 파일의 `hypothesis` 칸)과 `[rule]`의 숫자를 검사 지점과 함께 승인받아 설정 파일에 적는다 |
| 3회차 티켓 (검토 뒤) | 지금은 발행하지 않는다. 작업 기록과 P7의 strict xfail로만 남긴다 |
| 검사 지점 밖에 묻지 않고 넣은 것 (커밋 뒤) | 네 가지 모두 유지한다: 판정 표의 글을 보는 검사, 검사 지점보다 엄격한 `[rule]` 검사(모르는 칸, 음수 폭, 참 · 거짓이 아닌 `posthoc`에도 멈춤)와 그 검사 세 경우, 잘못된 `previous`의 검사가 멈춘 이유까지 보는 것, 계획 원칙 11의 「기각」과 4.1절 25번의 문안 |

판정 규칙의 순서와 경계, 탐침마다 만든 방법과 반올림 전 값과 기대 판정은 이슈 #28 본문의 「검사 지점」 절에 있다. 숫자를 제안하기 전에 이 세션이 벡터 줄과 ONNX Runtime 줄의 반올림 전 값을 보았다는 것도 그 절에 적었다. 같음 폭과 내려도 되는 폭을 0.005 · 0.01 · 0.02 가운데 무엇으로 해도 탐침의 판정은 같다(아래 출력). 그래서 탐침의 수는 규칙의 구조를 검증하고 숫자를 검증하지 않는다. 이 출력은 검토 뒤에, 구현한 `verdict`와 탐침 함수로 받았다. 스크립트는 저장소 밖에 두었고 손으로 한 번 실행했다.

```
$ cat <임시 폴더>/options28.py
"""#28: 같음 폭과 내려도 되는 폭의 세 안에서 탐침 일곱 개의 판정을 내고, 판정이 바뀌는 지점을 낸다. 저장소에 넣지 않는다."""
from eval.bootstrap import paired_bootstrap
from eval.table import verdict
from eval.test_probes import (
    BASELINE, NORI, _per_query, _reversed, cancelling, cut_at_10, emptied, one_query_down, swap_9_and_10,
)

PROBES = {
    "P1": NORI, "P2": cancelling(), "P3": one_query_down(), "P4": _reversed(BASELINE),
    "P5": cut_at_10(), "P6": swap_9_and_10(), "P7": emptied(),
}
values = {
    name: (
        paired_bootstrap(_per_query(probe), _per_query(BASELINE)),
        paired_bootstrap(_per_query(probe, "recall@100"), _per_query(BASELINE, "recall@100")),
    )
    for name, probe in PROBES.items()
}
for width in (0.005, 0.01, 0.02):
    rule = {"primary": "ndcg@10", "watch": "recall@100", "same": width, "adopt": 0.0, "watch_drop": width, "posthoc": False}
    print(f"같음 폭 = 내려도 되는 폭 = {width}:", {name: verdict(*pair, rule) for name, pair in values.items()})
# 같음이 되는 가장 작은 폭은 max(-하한, 상한)이고, 지켜볼 지표 내림이 풀리는 폭은 -(평균 차이)다
for name in ("P2", "P3", "P6"):
    _, low, high = values[name][0]
    print(name, "같음이 되는 가장 작은 같음 폭:", f"{max(-low, high):.5f}")
print("P5 지켜볼 지표 내림이 풀리는 가장 작은 내려도 되는 폭:", f"{-values['P5'][1][0]:.5f}")
$ PYTHONPATH=. uv run python <임시 폴더>/options28.py
같음 폭 = 내려도 되는 폭 = 0.005: {'P1': '채택', 'P2': '보류', 'P3': '같음', 'P4': '기각', 'P5': '지켜볼 지표 내림', 'P6': '같음', 'P7': '채택'}
같음 폭 = 내려도 되는 폭 = 0.01: {'P1': '채택', 'P2': '보류', 'P3': '같음', 'P4': '기각', 'P5': '지켜볼 지표 내림', 'P6': '같음', 'P7': '채택'}
같음 폭 = 내려도 되는 폭 = 0.02: {'P1': '채택', 'P2': '보류', 'P3': '같음', 'P4': '기각', 'P5': '지켜볼 지표 내림', 'P6': '같음', 'P7': '채택'}
P2 같음이 되는 가장 작은 같음 폭: 0.06586
P3 같음이 되는 가장 작은 같음 폭: 0.00159
P6 같음이 되는 가장 작은 같음 폭: 0.00007
P5 지켜볼 지표 내림이 풀리는 가장 작은 내려도 되는 폭: 0.21558
```

탐침의 반올림 전 값은 아래 스크립트로 냈다. 스크립트는 저장소 밖에 두었고 손으로 한 번 실행했다. P6 · P7 후보는 둘째 스크립트로 냈다. 기대 판정의 근거가 되는 값(P2 · P3 · P6의 구간, P5의 84, P6의 질의 1003, P7의 하한과 0이 된 질의 13)은 `eval/test_probes.py`의 `test_probes_are_built_as_specified`가 단언한다.

```
$ cat <임시 폴더>/facts28.py
"""#28 검사 지점 초안을 위한 사실: 탐침과 지금 줄의 반올림 전 값. 저장소에 넣지 않는다."""
from eval.bootstrap import paired_bootstrap
from eval.test_probes import BASELINE, NORI, QRELS, QUERIES, _counts, _per_query, _reversed, cancelling, cut_at_10, one_query_down
from eval.metrics import evaluate
from eval.run_file import read_run
from corpus.subset import REPO

def runs(name):
    return read_run(REPO / "artifacts" / "runs" / f"{name}.trec", QRELS.keys())

def show(name, after, before):
    for m in ("ndcg@10", "recall@100", "mrr@10"):
        a, b = _per_query(after, m), _per_query(before, m)
        mean, lo, hi = paired_bootstrap(a, b)
        diffs = [x - y for x, y in zip(a, b)]
        print(f"{name} {m}: mean {mean!r} lo {lo!r} hi {hi!r} up {sum(d>1e-12 for d in diffs)} down {sum(d<-1e-12 for d in diffs)} min {min(diffs):+.4f}")

for name, probe in [("P1", NORI), ("P2", cancelling()), ("P3", one_query_down()), ("P4", _reversed(BASELINE)), ("P5", cut_at_10())]:
    show(name, probe, BASELINE)
show("vector", runs("vector"), BASELINE)
show("vector_onnx", runs("vector_onnx"), runs("vector"))
$ PYTHONPATH=. uv run python <임시 폴더>/facts28.py
P1 ndcg@10: mean 0.23996105134967177 lo 0.19503035365895025 hi 0.28631542076719435 up 126 down 24 min -0.6438
P1 recall@100: mean 0.3447655630754222 lo 0.29103566686313165 hi 0.39886113820972974 up 109 down 1 min -1.0000
P1 mrr@10: mean 0.18876592890677396 lo 0.1336475333482376 hi 0.2449405693419778 up 103 down 28 min -0.8333
P2 ndcg@10: mean 0.0021556332553149655 lo -0.0627489894108802 hi 0.06586109568125051 up 81 down 68 min -1.0000
P2 recall@100: mean 0.21917498255526424 lo 0.16932178932178932 hi 0.2694270251136448 up 66 down 1 min -1.0000
P2 mrr@10: mean -0.041795215738877706 lo -0.1113713764065877 hi 0.027564833445115133 up 66 down 69 min -1.0000
P3 ndcg@10: mean -0.0005297893960043909 lo -0.0015893681880131728 hi 0.0 up 0 down 1 min -0.1128
P3 recall@100: mean 0.0 lo 0.0 hi 0.0 up 0 down 0 min +0.0000
P3 mrr@10: mean -0.0004694835680751174 lo -0.0014084507042253524 hi 0.0 up 0 down 1 min -0.1000
P4 ndcg@10: mean -0.32337981996502757 lo -0.3775124992880476 hi -0.2720955073680667 up 6 down 115 min -1.0000
P4 recall@100: mean 0.0 lo 0.0 hi 0.0 up 0 down 0 min +0.0000
P4 mrr@10: mean -0.3683079961248975 lo -0.42788727736791116 hi -0.30975473209628135 up 6 down 114 min -1.0000
P5 ndcg@10: mean 0.0 lo 0.0 hi 0.0 up 0 down 0 min +0.0000
P5 recall@100: mean -0.21558339938621626 lo -0.2593907129646566 hi -0.1727927667012174 up 0 down 84 min -1.0000
P5 mrr@10: mean 0.0 lo 0.0 hi 0.0 up 0 down 0 min +0.0000
vector ndcg@10: mean 0.35609092722536584 lo 0.30468912537432635 hi 0.40764184123077174 up 145 down 20 min -0.6438
vector recall@100: mean 0.3664400544682235 lo 0.3121249974595045 hi 0.41960254794761837 up 111 down 1 min -0.3333
vector mrr@10: mean 0.3691649899396378 lo 0.30765486437141365 hi 0.4320684756688277 up 127 down 18 min -0.8333
vector_onnx ndcg@10: mean 2.6361499659066645e-05 lo 0.0 hi 7.908449897719994e-05 up 1 down 0 min +0.0000
vector_onnx recall@100: mean 0.0 lo 0.0 hi 0.0 up 0 down 0 min +0.0000
vector_onnx mrr@10: mean 0.0 lo 0.0 hi 0.0 up 0 down 0 min +0.0000
$ cat <임시 폴더>/facts28b.py
"""#28 새 탐침 후보(P6 · P7)의 반올림 전 값. 저장소에 넣지 않는다."""
from eval.bootstrap import paired_bootstrap
from eval.test_probes import BASELINE, NORI, QRELS, QUERIES, _per_query

def rel(q, p):
    return QRELS[q].get(p, 0) > 0

# P6: 10위가 관련 문단이고 9위가 아닌 첫 질의(ID 순)의 9위와 10위를 맞바꾼다
q6 = next(q for q in QUERIES if len(BASELINE.get(q, [])) >= 10 and rel(q, BASELINE[q][9]) and not rel(q, BASELINE[q][8]))
r = list(BASELINE[q6]); r[8], r[9] = r[9], r[8]
p6 = {**BASELINE, q6: r}
# P7: nori에서, 기준선의 nDCG@10이 0보다 큰 질의 가운데 ID 순 처음 10개의 결과를 비운다
base = dict(zip(QUERIES, _per_query(BASELINE)))
emptied = [q for q in QUERIES if base[q] > 0][:10]
p7 = {q: rk for q, rk in NORI.items() if q not in emptied}
for name, probe in [("P6", p6), ("P7", p7)]:
    for m in ("ndcg@10", "recall@100"):
        a, b = _per_query(probe, m), _per_query(BASELINE, m)
        mean, lo, hi = paired_bootstrap(a, b)
        d = [x - y for x, y in zip(a, b)]
        zeroed = sum(1 for x, y in zip(a, b) if y > 0 and x == 0)
        print(f"{name} {m}: mean {mean!r} lo {lo!r} hi {hi!r} up {sum(x>1e-12 for x in d)} down {sum(x<-1e-12 for x in d)} 0이 된 질의 {zeroed}")
print("P6 질의", q6, "P7 비운 질의", emptied)
# nori 자체에서 기준선 > 0 이고 nori = 0 인 질의
n = _per_query(NORI)
print("nori에서 0이 된 질의", sum(1 for x, y in zip(n, _per_query(BASELINE)) if y > 0 and x == 0))
$ PYTHONPATH=. uv run python <임시 폴더>/facts28b.py
P6 ndcg@10: mean 2.1929405668975933e-05 lo 0.0 hi 6.57882170069278e-05 up 1 down 0 0이 된 질의 0
P6 recall@100: mean 0.0 lo 0.0 hi 0.0 up 0 down 0 0이 된 질의 0
P7 ndcg@10: mean 0.2019324221118725 lo 0.1499140386207326 hi 0.25386927285911903 up 121 down 33 0이 된 질의 13
P7 recall@100: mean 0.2978172062679105 lo 0.2335577945789214 hi 0.36121583033554866 up 107 down 11 0이 된 질의 11
P6 질의 1003 P7 비운 질의 ['1003', '1009', '1010', '1019', '1021', '1033', '1058', '1059', '1068', '1076']
nori에서 0이 된 질의 3
```

P3의 상한과 ONNX Runtime 줄 · P6의 하한은 반올림한 값이 아니라 정확히 `0.0`이다. 그래서 반올림 전 값으로 판정하는지와 0에서의 경계는 탐침이 아니라 판정 함수에 손으로 만든 값을 넣는 검사로 본다(검사 지점). P7의 「0이 된 질의」 13개는 비운 10개와, nori에서 원래 0이 된 3개다.

티켓 본문의 「검사 지점」 절을 승인한 글로 바꾸고 라벨을 `ready-for-agent`로 바꾸었다. 받은 본문은 올린 파일과 끝의 빈 줄 하나만 다르다.

```
$ uv run python -m checks.public_text issue <임시 폴더>/28-new.md && echo "공개 글 검사 통과"
공개 글 검사 통과
$ gh issue edit 28 --body-file <임시 폴더>/28-new.md && gh issue edit 28 --remove-label needs-triage --add-label ready-for-agent && diff <(gh issue view 28 --json body --jq .body) <임시 폴더>/28-new.md; gh issue view 28 --json labels --jq '[.labels[].name]'
https://github.com/procloudkim/2026-search-ranking-lab/issues/28
https://github.com/procloudkim/2026-search-ranking-lab/issues/28
82d81
< 
["ready-for-agent"]
```

**자기 평가: 바꾸기 전 값**

`eval/table.py`를 고치기 전에 README의 기존 두 표 부분의 해시를 받았다. 시작 표시가 같은 앞부분으로 시작하므로, `sed`의 시작 패턴은 표마다 끝 표시의 이름까지 넣어 좁혔다(이슈 #26 절).

```
$ git status --short && sed -n '/<!-- make eval이 이 줄부터 「결과 표 끝」/,/<!-- 결과 표 끝 -->/p' README.md | sha256sum | tee <임시 폴더>/before-results.sha && sed -n '/<!-- make eval이 이 줄부터 「질의별 변화 표 끝」/,/<!-- 질의별 변화 표 끝 -->/p' README.md | sha256sum | tee <임시 폴더>/before-counts.sha && bash -c 'time make eval' 2>&1 | tail -4
7c0c5b6140844d417b33365c9457cc6679cb39435a06cb65350b90fc6d28a348  -
5b11c00e5accda4d32633526dc5b252b88be31cbbe9f42f33f05d1406ce17841  -

real	0m1.585s
user	0m1.158s
sys	0m0.059s
```

`git status --short`는 아무것도 내지 않았다. 그다음 `eval/test_probes.py`만 2회차의 판정으로 고치고(P1 ~ P3에 기대 판정을 더하고, P5의 판정을 판정 표의 칸으로 바꾸고, P6 · P7을 더했다), 고치지 않은 `eval/table.py`로 돌렸다. 탐침 줄의 설정 파일에 넣은 `[rule]` 표는 지금의 `eval/table.py`가 읽지 않고 지나간다.

```
$ git status --short; uv run pytest eval/test_probes.py -v -p no:cacheprovider 2>&1 | grep -E "PASS|FAIL|XFAIL|XPASS|ERROR|passed|failed|^E +[A-Za-z]+Error" | grep -v "^FAILED" | sed 's/^\(E *[A-Za-z]*Error\).*/\1/'; git status --short
 M eval/test_probes.py
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P1 \ud3c9\uade0\uc740 \uc624\ub974\uace0 \ub0b4\ub9b0 \uc9c8\uc758\uac00 \uc788\uc74c] FAILED [  9%]
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P2 \uc624\ub984\uacfc \ub0b4\ub9bc\uc774 \uc0c1\uc1c4\ub428] FAILED [ 18%]
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P3 \uc9c8\uc758 \ud558\ub098\ub9cc \ub0b4\ub9bc] FAILED [ 27%]
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P4 \ub300\uc870: \ubaa8\ub4e0 \uc9c8\uc758\ub97c \ub4a4\uc9d1\uc74c] PASSED [ 36%]
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P5 Recall@100\ub9cc \ub0b4\ub9bc] FAILED [ 45%]
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P6 \uc9c8\uc758 \ud558\ub098\uac00 \uc870\uae08 \uc624\ub984] FAILED [ 54%]
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P7 \ud3c9\uade0\uc740 \ucc44\ud0dd\uc778\ub370 \ub9de\ud788\ub358 \uc9c8\uc758\uac00 0\uc774 \ub428] XFAIL [ 63%]
eval/test_probes.py::test_probes_are_built_as_specified PASSED           [ 72%]
eval/test_probes.py::test_cell_reads_a_column_of_the_named_row_from_the_table_that_has_the_column PASSED [ 81%]
eval/test_probes.py::test_p5_judge_is_true_only_when_the_output_has_the_watch_verdict_and_the_true_recall_count PASSED [ 90%]
eval/test_probes.py::test_p7_judge_is_true_only_when_the_output_has_the_true_zeroed_count PASSED [100%]
=================================== FAILURES ===================================
E       AssertionError
E       AssertionError
E       AssertionError
E       AssertionError
E       AssertionError
==================== 5 failed, 5 passed, 1 xfailed in 4.31s ====================
 M eval/test_probes.py
```

바꾸기 전에 드러낸 탐침은 일곱 개 가운데 하나(P4)다. 실패한 다섯은 모두 예외가 아니라 단언에서 실패했다. 1회차는 1회차의 판정으로 다섯 개 가운데 넷을 드러내고 끝났다. 2회차의 판정은 P1 ~ P3에 판정 칸을 더 요구하고 P5 · P6을 새로 세므로, 같은 코드에서 넷이 하나가 되었다. 검사 파일을 돌린 앞뒤로 `git status`가 같아서, 판정이 진짜 README를 고치지 않은 것도 보였다.

**수정**

- `eval/table.py`: 판정 함수 `verdict`(검사 지점의 순서와 경계)와, 설정 파일의 `[rule]`을 읽고 칸이 빠지거나 더 있거나 값이 맞지 않으면 멈추는 `_rule`을 더했다. `rows()`는 nDCG@10만이 아니라 세 지표의 질의별 값을 모두 두고, 기준선이 아닌 줄마다 그 줄의 규칙이 가리키는 두 지표로 직전 줄과의 차이와 95% 구간(`paired_bootstrap`), 판정, 지켜볼 지표의 오른 · 내린 · 같은 수(`count_changes`)를 내어 줄의 여섯째 칸에 둔다. 기준선 줄의 그 칸은 `None`이다. `previous`를 먼저 확인하고 그 뒤에 규칙을 확인한다. `build_verdict_table`이 판정 표를 만들고, `with_tables`와 `main`은 세 표를 쓰고 출력한다. 숫자의 기본값은 두지 않았다.
- `eval/experiments/`의 `nori.toml` · `vector.toml` · `vector_onnx.toml`: 승인한 숫자의 `[rule]`과 `posthoc = true`를 더했다. `baseline.toml`은 고치지 않았다.
- `README.md`: 질의별 변화 절 다음에 「줄마다 판정」 절(판정의 순서와 경계, 「(사후)」의 뜻)과 새 표시 한 쌍을 두었다. 「역할」과 「진행 상황」에서 #28을 앞으로 할 일로 적은 두 문장을 고쳤다. 기존 두 표시 사이의 글은 바꾸지 않았다.
- 검사: `eval/test_table.py`에 판정 함수를 손으로 정한 값 열 가지로 보는 검사(각각 `posthoc`일 때 「(사후)」가 붙는지도 본다), 규칙이 잘못된 여섯 경우에 멈추는 검사, 판정 표의 글을 보는 검사를 더했다. 판정 표의 검사는 셋째 줄의 주된 지표와 지켜볼 지표를 바꾸고(MRR@10, nDCG@10) 숫자도 바꾸어, 그 줄의 설정 파일에서 읽는지 본다. 기대값은 이슈 #26 절과 위 스크립트의 P4 값이다. 검사 3의 자식 프로세스는 판정 표의 글도 낸다. 잘못된 `previous`의 검사는 둘째 설정 파일에 규칙을 넣고 멈춘 이유가 `previous`인지 본다. `eval/test_public_tool.py`는 줄마다 지켜볼 지표의 세 수도 공개 평가 도구로 따로 세어 대조한다.
- `docs/00-PLAN.md`: 원칙 11의 판정 이름에 기각을 더하고, 3절 1단계의 상태, 4.1절 25번(판정 규칙), 4.3절의 판정 규칙 줄, 6절의 `eval/` 줄을 고쳤다.

**검증 (수치)**

바꾼 뒤의 `make eval`이다. 앞의 두 표는 바꾸기 전과 같으므로 판정 표만 옮겼다. 기존 두 표 부분의 해시는 바꾸기 전의 값과 같다.

```
$ bash -c 'time make eval' > <임시 폴더>/after-eval.txt 2>&1; cat <임시 폴더>/after-eval.txt | tail -9; sed -n '/<!-- make eval이 이 줄부터 「결과 표 끝」/,/<!-- 결과 표 끝 -->/p' README.md | sha256sum; sed -n '/<!-- make eval이 이 줄부터 「질의별 변화 표 끝」/,/<!-- 질의별 변화 표 끝 -->/p' README.md | sha256sum; cat <임시 폴더>/before-results.sha <임시 폴더>/before-counts.sha
| 줄 | 직전 줄 | 판정 | 판정 규칙 | 주된 지표의 차이 [95% 구간] | 지켜볼 지표의 차이 [95% 구간] | 지켜볼 지표가 오른 질의 | 지켜볼 지표가 내린 질의 | 지켜볼 지표가 같은 질의 |
|---|---|---|---|---|---|---|---|---|
| BM25 + nori 형태소 분석 | BM25 기준선 (형태소 분석 없음) | 채택 (사후) | 같음 ±0.01 · 채택 하한 > 0 · 지켜볼 지표 평균 ≥ -0.01 | nDCG@10 +0.2400 [+0.1950, +0.2863] | Recall@100 +0.3448 [+0.2910, +0.3989] | 109 | 1 | 103 |
| multilingual-e5-small 벡터 검색 (근사, HNSW) | BM25 기준선 (형태소 분석 없음) | 채택 (사후) | 같음 ±0.01 · 채택 하한 > 0 · 지켜볼 지표 평균 ≥ -0.01 | nDCG@10 +0.3561 [+0.3047, +0.4076] | Recall@100 +0.3664 [+0.3121, +0.4196] | 111 | 1 | 101 |
| multilingual-e5-small 벡터 검색 (근사, HNSW, ONNX Runtime) | multilingual-e5-small 벡터 검색 (근사, HNSW) | 같음 (사후) | 같음 ±0.01 · 채택 하한 > 0 · 지켜볼 지표 평균 ≥ -0.01 | nDCG@10 +0.0000 [+0.0000, +0.0001] | Recall@100 +0.0000 [+0.0000, +0.0000] | 0 | 0 | 213 |

real	0m2.523s
user	0m2.084s
sys	0m0.076s
7c0c5b6140844d417b33365c9457cc6679cb39435a06cb65350b90fc6d28a348  -
5b11c00e5accda4d32633526dc5b252b88be31cbbe9f42f33f05d1406ce17841  -
7c0c5b6140844d417b33365c9457cc6679cb39435a06cb65350b90fc6d28a348  -
5b11c00e5accda4d32633526dc5b252b88be31cbbe9f42f33f05d1406ce17841  -
```

`make eval`을 한 번 더 실행해도 README의 해시가 바뀌지 않았다.

```
$ sha256sum README.md; make eval >/dev/null && sha256sum README.md
0ee5dd311ef994522e5388f4a06057b9d9ee4f53b131fc75e008679e5a9899b0  README.md
0ee5dd311ef994522e5388f4a06057b9d9ee4f53b131fc75e008679e5a9899b0  README.md
```

바꾼 뒤의 탐침 검사다. 드러낸 탐침은 일곱 개 가운데 여섯(P1 ~ P6)이고, P7은 예정대로 놓쳤다. P5의 strict xfail 표시는 지웠다. P7은 판정이 예외가 아니라 단언에서 실패한다.

```
$ uv run pytest eval/test_probes.py -v -p no:cacheprovider 2>&1 | grep -E "PASS|FAIL|XFAIL|XPASS|ERROR|passed|failed"
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P1 \ud3c9\uade0\uc740 \uc624\ub974\uace0 \ub0b4\ub9b0 \uc9c8\uc758\uac00 \uc788\uc74c] PASSED [  9%]
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P2 \uc624\ub984\uacfc \ub0b4\ub9bc\uc774 \uc0c1\uc1c4\ub428] PASSED [ 18%]
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P3 \uc9c8\uc758 \ud558\ub098\ub9cc \ub0b4\ub9bc] PASSED [ 27%]
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P4 \ub300\uc870: \ubaa8\ub4e0 \uc9c8\uc758\ub97c \ub4a4\uc9d1\uc74c] PASSED [ 36%]
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P5 Recall@100\ub9cc \ub0b4\ub9bc] PASSED [ 45%]
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P6 \uc9c8\uc758 \ud558\ub098\uac00 \uc870\uae08 \uc624\ub984] PASSED [ 54%]
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P7 \ud3c9\uade0\uc740 \ucc44\ud0dd\uc778\ub370 \ub9de\ud788\ub358 \uc9c8\uc758\uac00 0\uc774 \ub428] XFAIL [ 63%]
eval/test_probes.py::test_probes_are_built_as_specified PASSED           [ 72%]
eval/test_probes.py::test_cell_reads_a_column_of_the_named_row_from_the_table_that_has_the_column PASSED [ 81%]
eval/test_probes.py::test_p5_judge_is_true_only_when_the_output_has_the_watch_verdict_and_the_true_recall_count PASSED [ 90%]
eval/test_probes.py::test_p7_judge_is_true_only_when_the_output_has_the_true_zeroed_count PASSED [100%]
======================== 10 passed, 1 xfailed in 6.59s =========================
$ uv run pytest eval/test_probes.py --runxfail -k "P7 and reveals" -q -p no:cacheprovider 2>&1 | grep -E "^E +[A-Za-z]+Error|passed|failed" | sed 's/^\(E *[A-Za-z]*Error\).*/\1/' | head -3
E       AssertionError
1 failed, 10 deselected in 1.06s
```

공개 평가 도구와의 대조(줄마다 nDCG@10과 지켜볼 지표 Recall@100의 세 수), 해시 시드가 다른 두 프로세스의 판정 표, README 대조다. 지켜볼 지표의 세 수는 nori 109 / 1 / 103, 벡터 111 / 1 / 101, ONNX Runtime 0 / 0 / 213이다(위 판정 표).

```
$ uv run pytest "eval/test_public_tool.py::test_counts_of_each_row_match_counts_from_public_tool_values" "eval/test_table.py::test_table_values_are_the_same_in_two_new_processes_and_read_only_repository_files" "eval/test_table.py::test_readme_has_the_table_that_make_eval_makes" -v -p no:cacheprovider 2>&1 | grep -E "PASS|FAIL|passed|failed"
eval/test_public_tool.py::test_counts_of_each_row_match_counts_from_public_tool_values PASSED [ 33%]
eval/test_table.py::test_table_values_are_the_same_in_two_new_processes_and_read_only_repository_files PASSED [ 66%]
eval/test_table.py::test_readme_has_the_table_that_make_eval_makes PASSED [100%]
============================== 3 passed in 9.75s ===============================
```

**검사가 실패할 수 있는지**

`eval/table.py`와 README를 저장소 밖에 복사해 두고 한 곳씩 일부러 망가뜨린 뒤 관련 검사 세 파일을 돌리고, 복사본으로 되돌렸다. 이 확인은 손으로 한 번 했다. 명령이 2분 제한을 넘어 M5부터는 백그라운드에서 끝났고, 아래는 그 출력 파일의 내용이다.

```
$ cp eval/table.py <임시 폴더>/table.py.bak && cp README.md <임시 폴더>/README.md.bak && run() { uv run pytest eval/test_table.py eval/test_public_tool.py eval/test_probes.py -q -p no:cacheprovider 2>&1 | grep -E "^FAILED|passed|failed" | sed 's/ - .*//'; } && echo "== M1: 같음을 지켜볼 지표보다 먼저 봄" && python3 - <<'PY'
import pathlib
p = pathlib.Path("eval/table.py"); s = p.read_text(encoding="utf-8")
old = '''    if watch[0] < -rule["watch_drop"]:
        found = "지켜볼 지표 내림"
    elif -rule["same"] <= low and high <= rule["same"]:
        found = "같음"
'''
new = '''    if -rule["same"] <= low and high <= rule["same"]:
        found = "같음"
    elif watch[0] < -rule["watch_drop"]:
        found = "지켜볼 지표 내림"
'''
assert s.count(old) == 1; p.write_text(s.replace(old, new), encoding="utf-8")
PY
run; cp <임시 폴더>/table.py.bak eval/table.py; \
echo "== M2: 채택의 경계를 닫힌 부등호로 바꿈"; sed -i 's/    elif low > rule\["adopt"\]:/    elif low >= rule["adopt"]:/' eval/table.py; grep -c 'low >= rule\["adopt"\]' eval/table.py; run; cp <임시 폴더>/table.py.bak eval/table.py; \
echo "== M3: 지켜볼 지표의 세 수를 주된 지표로 셈"; sed -i 's/count_changes(after\[rule\["watch"\]\], before\[rule\["watch"\]\])/count_changes(after[rule["primary"]], before[rule["primary"]])/' eval/table.py; grep -c 'count_changes(after\[rule\["primary"\]\]' eval/table.py; run; cp <임시 폴더>/table.py.bak eval/table.py; \
echo "== M4: 판정을 기준선과 비교해 냄"; sed -i 's/        primary = paired_bootstrap(after\[rule\["primary"\]\], before\[rule\["primary"\]\])/        primary = paired_bootstrap(after[rule["primary"]], values[baseline][rule["primary"]])/' eval/table.py; grep -c 'values\[baseline\]\[rule\["primary"\]\]' eval/table.py; run; cp <임시 폴더>/table.py.bak eval/table.py; \
echo "== M5: 반올림한 하한으로 채택을 판정함"; sed -i 's/    elif low > rule\["adopt"\]:/    elif round(low, 4) > rule["adopt"]:/' eval/table.py; grep -c 'round(low, 4)' eval/table.py; run; cp <임시 폴더>/table.py.bak eval/table.py; \
echo "== 되돌린 뒤"; cmp eval/table.py <임시 폴더>/table.py.bak && cmp README.md <임시 폴더>/README.md.bak && echo "두 파일 되돌림"; run
== M1: 같음을 지켜볼 지표보다 먼저 봄
FAILED eval/test_table.py::test_verdict_follows_the_approved_rule_on_values_before_rounding[primary7-watch7-\uc9c0\ucf1c\ubcfc \uc9c0\ud45c \ub0b4\ub9bc]
FAILED eval/test_probes.py::test_make_eval_output_reveals_the_probe[P5 Recall@100\ub9cc \ub0b4\ub9bc]
2 failed, 40 passed, 1 xfailed in 23.54s
== M2: 채택의 경계를 닫힌 부등호로 바꿈
1
FAILED eval/test_table.py::test_verdict_follows_the_approved_rule_on_values_before_rounding[primary1-watch1-\ubcf4\ub958]
1 failed, 41 passed, 1 xfailed in 23.77s
== M3: 지켜볼 지표의 세 수를 주된 지표로 셈
1
FAILED eval/test_table.py::test_readme_has_the_table_that_make_eval_makes
FAILED eval/test_table.py::test_verdict_table_judges_each_row_against_its_previous_row_with_the_rule_in_its_config
FAILED eval/test_public_tool.py::test_counts_of_each_row_match_counts_from_public_tool_values
FAILED eval/test_probes.py::test_make_eval_output_reveals_the_probe[P5 Recall@100\ub9cc \ub0b4\ub9bc]
4 failed, 38 passed, 1 xfailed in 23.13s
== M4: 판정을 기준선과 비교해 냄
1
FAILED eval/test_table.py::test_readme_has_the_table_that_make_eval_makes
FAILED eval/test_table.py::test_verdict_table_judges_each_row_against_its_previous_row_with_the_rule_in_its_config
2 failed, 40 passed, 1 xfailed in 24.66s
== M5: 반올림한 하한으로 채택을 판정함
1
FAILED eval/test_table.py::test_verdict_follows_the_approved_rule_on_values_before_rounding[primary0-watch0-\ucc44\ud0dd]
1 failed, 41 passed, 1 xfailed in 24.50s
== 되돌린 뒤
두 파일 되돌림
42 passed, 1 xfailed in 25.45s
```

M1의 스크립트는 `verdict`에서 「지켜볼 지표 내림」 갈래와 「같음」 갈래의 순서를 바꾼다. M1은 P5가, M2 · M5는 판정 함수의 손 계산 검사가, M3은 공개 평가 도구와의 대조와 P5와 판정 표의 검사가, M4는 판정 표의 검사와 README 대조가 잡았다. M4를 탐침이 잡지 못한 것은 탐침의 직전 줄이 모두 기준선이기 때문이다.

**확인하지 못한 것**

- 판정 규칙의 숫자(0.01, 0, 0.01)가 적절한지는 탐침으로 확인하지 못했다. 세 안 모두에서 탐침의 판정이 같다(위 「정한 것」).
- 「(사후)」는 작성자가 설정 파일에 적는 값이다. 규칙을 측정한 뒤에 적었거나 고쳤는지를 `make eval`은 확인하지 못한다.
- 원칙 11의 「가설」은 이 티켓의 판정 규칙 칸(주된 지표, 판정 규칙, 지켜볼 지표)에 없어서 설정 파일에 두지 않았다. 다음 줄부터 맡는 이슈는 #15다(위 「정한 것」, 아래 「검토」). `make eval`은 `[rule]`이 없는 줄에서 멈추므로 칸은 강제되지만, 측정하기 전에 승인받았는지와 가설은 강제하지 못한다.
- 사람이 판정 표를 읽고 판정을 알아보는지는 판정하지 않았다. 탐침의 판정은 칸의 글이 기대 판정과 같은지만 본다.

**반복: 다음 회차의 목표**

바꾼 뒤의 출력으로도 알아볼 수 없는 변화는 P7이다. 판정은 채택(+0.2019 [+0.1499, +0.2539])인데, 직전 줄에서 nDCG@10이 0보다 컸던 질의 13개가 0이 되었다. 질의별 변화 표는 내린 질의의 수(33)만 보여 주고, 얼마나 내렸는지는 보여 주지 않는다. 다음 회차의 목표는 직전 줄에서 맞히던 질의가 0이 된 수처럼, 평균이 가리는 큰 하락을 드러내는 것이다. 다음 회차는 이 티켓에서 하지 않았고, 맡은 이슈는 없다. 사용자가 지금은 발행하지 않기로 정했다(위 「정한 것」).

| 회차 | 탐침 수 | 드러낸 탐침 수 (전 → 후) | 놓친 탐침 | 바꾼 코드의 줄 수 | `make eval`의 실행 시간 (전 → 후) |
|---|---|---|---|---|---|
| 1 | 5 | 1 → 4 | P5 (Recall@100만 내림) | `eval/table.py` 45줄 더함, 14줄 지움 | 0.831초 → 0.812초 (각각 한 번 잰 값) |
| 2 | 7 | 1 → 6 | P7 (평균은 채택인데 맞히던 질의가 0이 됨) | `eval/table.py` 96줄 더함, 16줄 지움 | 1.585초 → 2.523초 (각각 한 번 잰 값) |

2회차의 줄 수는 아래 「검토」 끝의 `git diff --numstat` 출력의 `eval/table.py` 줄이다. 두 회차는 「드러냄」의 판정이 달라서(2회차는 판정 칸을 더 요구한다), 드러낸 탐침의 수를 회차 사이에 비교할 수 없다. 그래서 개선하는 능력 자체가 나아졌는지는 확인하지 못했다. 2회차의 실행 시간이 늘어난 것은 줄마다 부트스트랩을 두 번 더 하기 때문으로 본다(추론). 각각 한 번 잰 값이고, 잰 때의 부하는 기록하지 않았다. 그래서 이 칸으로는 실행 시간이 달라졌는지 말할 수 없고, 늘어난 이유도 확인하지 않았다.

**검토**

이 절을 쓴 뒤 코드 검토(`/code-review`)를 표준 축과 명세 축으로 한 번씩 돌렸다. 검토로 고친 것이다.

| 지적 | 축 | 고친 것 |
|---|---|---|
| 「바꾸기 전 값」의 출력에서 매개변수 ID가 pytest가 낸 꼴(한글을 이스케이프한 꼴)과 다르다 | 표준 | 받은 출력의 꼴로 되돌렸다. 「바꾼 뒤」의 출력과 같은 꼴이다 |
| 이 절과 `eval/test_table.py`의 주석이 인용하는 P4의 MRR@10 값이 절에 없다 | 표준 | 첫 스크립트 출력의 MRR@10 줄을 옮겼다 |
| 실행 시간에 잰 때의 부하가 없다 | 표준 | 부하를 기록하지 않았다는 것과, 그래서 비교할 수 없다는 것을 적었다 |
| 가설과 #15의 일, 다음 회차에 맡은 이슈가 없다 | 표준 | 사용자에게 물었다. #15 본문에 완료 조건 한 줄을 더했고(아래 출력), 3회차는 발행하지 않기로 정했다(「정한 것」) |
| 계획 4.1절 25번의 근거(세 안에서 판정이 같다)를 받치는 출력이 없다 | 표준 | `options28.py`의 출력을 「정한 것」에 더했다 |
| 세션의 진행을 적은 문장이 있다 | 표준(판단) | 승인의 범위만 남겼다 |
| `rows()`의 `ndcg`가 질의별 값의 사전에서 지표 이름으로 뜻이 바뀌었다 | 표준(판단) | 지표 이름을 그대로 썼다 |
| 공개 평가 도구와의 대조가 판정의 넷째 칸을 위치 번호로 읽는다 | 표준(판단) | 풀어서 `watch_counts`라는 이름을 붙였다 |
| 판정 규칙 칸에 기각이 없고, 평균 차이를 「평균」이라고 적었다 | 명세 | 「기각 상한 < 0」을 더하고 「지켜볼 지표 평균 차이」로 고쳤다 |
| P6의 설명이 코드의 조건과 다르고, 질의 1003을 단언하지 않는다 | 명세 | 설명을 조건에 맞추고, 바뀐 질의가 1003이며 그 상위 10건 가운데 관련 문단이 10위 하나뿐임을 단언했다 |
| P5의 84와 P7의 기대 판정(채택)의 근거를 실제 값으로 단언하지 않는다 | 명세 | P5에서 Recall@100이 내린 질의가 84임과, P7의 Recall@100 평균 차이가 양수임을 단언했다 |

#15 본문에 더한 줄이다. 아래 명령의 `<완료 조건의 …>`은 그 스크립트를 줄인 표시이고, 넣은 줄은 바로 뒤 `diff`의 출력에 있다. 받은 본문은 올린 파일과 끝의 빈 줄 하나만 다르다.

```
$ gh issue view 15 --json body --jq .body > <임시 폴더>/15-old.md && python3 - <<'PY'
<완료 조건의 마지막 줄 앞에 한 줄을 넣어 <임시 폴더>/15-new.md에 쓰는 스크립트>
PY
diff <임시 폴더>/15-old.md <임시 폴더>/15-new.md; uv run python -m checks.public_text issue <임시 폴더>/15-new.md && echo "공개 글 검사 통과"
14a15
> - [ ] 측정하기 전에 이 줄의 가설(실험 설정 파일의 `hypothesis` 칸)과 판정 규칙(`[rule]`의 숫자)을 검사 지점과 함께 승인받아 설정 파일에 적는다(계획 원칙 11, #28). `make eval`의 판정 표에 이 줄의 판정이 「(사후)」 없이 나온다.
공개 글 검사 통과
$ gh issue edit 15 --body-file <임시 폴더>/15-new.md && diff <(gh issue view 15 --json body --jq .body) <임시 폴더>/15-new.md; gh issue view 15 --json body --jq .body | grep -c "hypothesis"
https://github.com/procloudkim/2026-search-ranking-lab/issues/15
24d23
<
1
```

검토 뒤에 다시 받은 출력이다. 판정 규칙 칸의 글이 바뀌어 README의 해시가 바뀌었고, 판정 칸과 숫자 칸은 위 「검증 (수치)」와 같다. 기존 두 표 부분의 해시는 바꾸기 전과 같다. 「검사가 실패할 수 있는지」의 M1 ~ M5는 다시 돌리지 않았다. 검토 뒤에 `eval/table.py`에서 바뀐 것은 변수 이름 하나와 판정 규칙 칸의 글이고, M1 ~ M5가 망가뜨리는 줄(`verdict`의 갈래, 지켜볼 지표의 `count_changes`, 주된 지표의 `paired_bootstrap`)은 바뀌지 않았다.

```
$ make eval | tail -3
| BM25 + nori 형태소 분석 | BM25 기준선 (형태소 분석 없음) | 채택 (사후) | 같음 ±0.01 · 채택 하한 > 0 · 기각 상한 < 0 · 지켜볼 지표 평균 차이 ≥ -0.01 | nDCG@10 +0.2400 [+0.1950, +0.2863] | Recall@100 +0.3448 [+0.2910, +0.3989] | 109 | 1 | 103 |
| multilingual-e5-small 벡터 검색 (근사, HNSW) | BM25 기준선 (형태소 분석 없음) | 채택 (사후) | 같음 ±0.01 · 채택 하한 > 0 · 기각 상한 < 0 · 지켜볼 지표 평균 차이 ≥ -0.01 | nDCG@10 +0.3561 [+0.3047, +0.4076] | Recall@100 +0.3664 [+0.3121, +0.4196] | 111 | 1 | 101 |
| multilingual-e5-small 벡터 검색 (근사, HNSW, ONNX Runtime) | multilingual-e5-small 벡터 검색 (근사, HNSW) | 같음 (사후) | 같음 ±0.01 · 채택 하한 > 0 · 기각 상한 < 0 · 지켜볼 지표 평균 차이 ≥ -0.01 | nDCG@10 +0.0000 [+0.0000, +0.0001] | Recall@100 +0.0000 [+0.0000, +0.0000] | 0 | 0 | 213 |
$ sha256sum README.md; make eval >/dev/null && sha256sum README.md; sed -n '/<!-- make eval이 이 줄부터 「결과 표 끝」/,/<!-- 결과 표 끝 -->/p' README.md | sha256sum; sed -n '/<!-- make eval이 이 줄부터 「질의별 변화 표 끝」/,/<!-- 질의별 변화 표 끝 -->/p' README.md | sha256sum; uv run pytest eval/test_probes.py eval/test_public_tool.py eval/test_table.py -q -p no:cacheprovider 2>&1 | tail -1; git diff --numstat
876b31a93a00db8e26505fdbda0e370034ae3b8c51d6d471919157175ffe101c  README.md
876b31a93a00db8e26505fdbda0e370034ae3b8c51d6d471919157175ffe101c  README.md
7c0c5b6140844d417b33365c9457cc6679cb39435a06cb65350b90fc6d28a348  -
5b11c00e5accda4d32633526dc5b252b88be31cbbe9f42f33f05d1406ce17841  -
42 passed, 1 xfailed in 24.01s
22	2	README.md
5	4	docs/00-PLAN.md
391	0	docs/log.md
10	0	eval/experiments/nori.toml
10	0	eval/experiments/vector.toml
10	0	eval/experiments/vector_onnx.toml
96	16	eval/table.py
102	19	eval/test_probes.py
20	15	eval/test_public_tool.py
92	9	eval/test_table.py
```

`git diff --numstat`의 `docs/log.md` 줄은 이 「검토」를 쓰기 전의 값이다.

**전체 검사와 타입 검사**

이 절을 고친 뒤에 실행했다.

```
$ make test typecheck
uv run pytest
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0
rootdir: <저장소>
configfile: pyproject.toml
testpaths: eval, corpus, search, checks, embed
collected 114 items

eval/test_bootstrap.py ......                                            [  5%]
eval/test_metrics.py .........                                           [ 13%]
eval/test_probes.py ......x....                                          [ 22%]
eval/test_public_tool.py ......                                          [ 28%]
eval/test_run_file.py .......                                            [ 34%]
eval/test_table.py ..........................                            [ 57%]
corpus/test_data_counts.py ...                                           [ 59%]
corpus/test_subset.py .........                                          [ 67%]
search/test_index.py ......                                              [ 72%]
search/test_queries_readme.py ...                                        [ 75%]
search/test_run.py ......                                                [ 80%]
checks/test_log.py ..                                                    [ 82%]
checks/test_public_text.py ..........                                    [ 91%]
embed/test_speed.py ..                                                   [ 92%]
embed/test_vectors.py ........                                           [100%]

======================= 113 passed, 1 xfailed in 25.80s ========================
uv run mypy eval corpus search checks embed
Success: no issues found in 30 source files
```

**커밋 뒤의 확인**

「바꾸기 전 값」은 그 뒤에 고친 탐침 파일보다 앞의 판으로 셌다. 그 뒤에 판정(`PROBES`)과 `RULE`은 바꾸지 않았고, 탐침이 정의대로 만들어졌는지 보는 단언과 P6의 설명만 바꾸었다. 커밋한 `eval/test_probes.py`를 바꾸기 전의 커밋(d4a9bd8)에 넣어 다시 돌렸다. 가상 환경은 저장소의 것을 썼고, 임시 작업 폴더는 지웠다. 드러낸 탐침은 일곱 개 가운데 P4 하나로 같다.

```
$ R=$(pwd) && git worktree add -q --detach <임시 폴더>/wt-before d4a9bd8 && cp eval/test_probes.py <임시 폴더>/wt-before/eval/ && (cd <임시 폴더>/wt-before && git log --oneline -1 && git status --short && grep -c "def verdict" eval/table.py; $R/.venv/bin/python -m pytest eval/test_probes.py -v -p no:cacheprovider 2>&1 | grep -E "PASS|FAIL|XFAIL|XPASS|ERROR|passed|failed|^E +[A-Za-z]+Error" | grep -v "^FAILED" | sed 's/^\(E *[A-Za-z]*Error\).*/\1/'); git worktree remove --force <임시 폴더>/wt-before; git worktree list
d4a9bd8 결정 기록은 단계마다 한 티켓에 줄마다 완료 조건 한 줄로 두고, 작업 기록에 사용자가 정한 것을 적는 범위에 넣음
 M eval/test_probes.py
0
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P1 \ud3c9\uade0\uc740 \uc624\ub974\uace0 \ub0b4\ub9b0 \uc9c8\uc758\uac00 \uc788\uc74c] FAILED [  9%]
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P2 \uc624\ub984\uacfc \ub0b4\ub9bc\uc774 \uc0c1\uc1c4\ub428] FAILED [ 18%]
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P3 \uc9c8\uc758 \ud558\ub098\ub9cc \ub0b4\ub9bc] FAILED [ 27%]
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P4 \ub300\uc870: \ubaa8\ub4e0 \uc9c8\uc758\ub97c \ub4a4\uc9d1\uc74c] PASSED [ 36%]
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P5 Recall@100\ub9cc \ub0b4\ub9bc] FAILED [ 45%]
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P6 \uc9c8\uc758 \ud558\ub098\uac00 \uc870\uae08 \uc624\ub984] FAILED [ 54%]
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P7 \ud3c9\uade0\uc740 \ucc44\ud0dd\uc778\ub370 \ub9de\ud788\ub358 \uc9c8\uc758\uac00 0\uc774 \ub428] XFAIL [ 63%]
eval/test_probes.py::test_probes_are_built_as_specified PASSED           [ 72%]
eval/test_probes.py::test_cell_reads_a_column_of_the_named_row_from_the_table_that_has_the_column PASSED [ 81%]
eval/test_probes.py::test_p5_judge_is_true_only_when_the_output_has_the_watch_verdict_and_the_true_recall_count PASSED [ 90%]
eval/test_probes.py::test_p7_judge_is_true_only_when_the_output_has_the_true_zeroed_count PASSED [100%]
=================================== FAILURES ===================================
E       AssertionError
E       AssertionError
E       AssertionError
E       AssertionError
E       AssertionError
==================== 5 failed, 5 passed, 1 xfailed in 4.57s ====================
<저장소>  e98e5ca [main]
```

`grep -c "def verdict"`의 0은 그 커밋의 `eval/table.py`에 판정 함수가 없다는 것이다.

### 이슈 #15: RRF 결합 한 줄

이 티켓은 nori 키워드 검색과 ONNX Runtime 벡터 검색의 검색 결과 파일을 RRF로 결합해 결과 표에 한 줄을 더한다. RRF의 상수는 기본값으로 고정하고 dev 지표를 보고 바꾸지 않는다(원칙 6).

**정한 것 (사용자, 2026-12-06)**

검사 지점의 M1 ~ M8은 모두 권장안을 골랐고, 구현 세부 S1 ~ S9를 승인했다. 정한 것의 전문과 근거의 인용은 이슈 #15 본문의 「검사 지점」 절에 있다.

| # | 정한 것 |
|---|---|
| M1 | 직전 줄(A)은 ONNX Runtime 벡터 줄이다. nori 줄과의 차이는 값만 적고 판정하지 않는다 |
| M2 | 주된 지표 nDCG@10, 지켜볼 지표 Recall@100 |
| M3 | 지켜볼 지표는 평균 차이로 판정한다(가드레일을 비열등 검정으로 판정하는 방식과 다르다는 한계를 적는다) |
| M4 | 같음 폭 0.01, 채택 문턱 0, 내려도 되는 폭 0.01 |
| M5 | 다중 비교를 보정하지 않는다. 이유: 줄마다 미리 정한 주된 비교가 하나이고, 지켜볼 지표는 판정을 덮어쓸 뿐 「채택」을 만들지 않는다. 이 이유를 계획 4.1절 25번에 적는다 |
| M6 | 가설은 설정 파일의 `hypothesis`에 작성자가 쓰고, `make eval`이 판정 표의 「가설」 칸에 옮긴다 |
| M7 | 두 검색 결과 파일을 합치는 코드로 계산한다. k = 60, 입력마다 상위 100건, 결과 100건. k의 출처와 코드로 계산하는 이유는 아래 「근거의 원문과 계산」에 있다 |
| M8 | 설정 파일은 `eval/experiments/rrf.toml`이다 |
| S1 ~ S9 | 파일과 명령, 계산(순위는 1부터, 상위 건수 밖의 문단은 그 입력에서 0), 분수 계산과 문단 ID 오름차순, 입력 해시 확인, 판정 표의 가설 칸, 평가 도구의 변경을 먼저 커밋, 측정 전의 고정, README 문안의 확인, 계획의 고침 |

가설 문장은 아직 받지 않았다. 측정 전의 고정(S7)에 따라, 작성자의 가설을 이슈 본문에 올리기 전에는 실제 검색 결과 파일로 결합을 실행하지 않는다. 승인한 검사 지점을 이슈 본문에 올렸다. 가설 자리는 「측정하기 전에 작성자가 이 자리에 적는다」로 두었다. 받은 본문은 올린 파일과 끝의 빈 줄 하나만 다르다.

```
$ gh issue edit 15 --body-file <임시 폴더>/15-new2.md && diff <(gh issue view 15 --json body --jq .body) <임시 폴더>/15-new2.md; gh issue view 15 --json labels,updatedAt --jq '[.labels[].name], .updatedAt'
https://github.com/procloudkim/2026-search-ranking-lab/issues/15
74d73
< 
["ready-for-agent"]
2026-12-06T12:47:45Z
```

**S5: 판정 표의 가설 칸 (S6에 따라 따로 커밋한다)**

- `eval/table.py`: `_check_hypothesis`를 더했다. `posthoc = false`인 줄에 `hypothesis`가 없거나, 가설이 비었거나, `|` · 줄바꿈이 있으면 멈춘다. 판정 표의 끝에 「가설」 칸을 두고, 가설이 없는 사후 줄은 비워 둔다.
- `eval/test_table.py`: 시험 설정 파일의 규칙 앞에 가설 한 줄을 두었고, 판정 표 검사가 「가설」 칸(가설이 없는 사후 줄은 빈 칸)을 보게 했다. 가설이 잘못된 네 경우에 멈추는 검사를 더했다. `eval/test_probes.py`: 탐침 줄의 설정 파일에 가설 한 줄을 더했다. 탐침의 판정은 바꾸지 않았다.
- `README.md`: 「줄마다 판정」의 설명에 「가설」 칸의 뜻을 한 문장 더했다. `docs/00-PLAN.md` 6절의 `eval/` 줄에 가설 칸을 적었다.

바꾸기 전에 README의 기존 두 표와 판정 표를 받았다.

```
$ git status --short; sed -n '/<!-- make eval이 이 줄부터 「결과 표 끝」/,/<!-- 결과 표 끝 -->/p' README.md | sha256sum; sed -n '/<!-- make eval이 이 줄부터 「질의별 변화 표 끝」/,/<!-- 질의별 변화 표 끝 -->/p' README.md | sha256sum; sed -n '/<!-- make eval이 이 줄부터 「판정 표 끝」/,/<!-- 판정 표 끝 -->/p' README.md | tee <임시 폴더>/verdicts-before.md | sha256sum
7c0c5b6140844d417b33365c9457cc6679cb39435a06cb65350b90fc6d28a348  -
5b11c00e5accda4d32633526dc5b252b88be31cbbe9f42f33f05d1406ce17841  -
e3a24f886069c94a7f26b7d621641c2814aa3278ba81c87a51db20355532b361  -
```

`git status --short`는 아무것도 내지 않았다. 검사를 먼저 고쳐 실패를 보았다.

```
$ uv run pytest eval/test_table.py -q -p no:cacheprovider 2>&1 | grep -E "^FAILED|passed|failed" | sed 's/ - .*//'
FAILED eval/test_table.py::test_verdict_table_judges_each_row_against_its_previous_row_with_the_rule_in_its_config
FAILED eval/test_table.py::test_a_row_ruled_before_measurement_without_a_valid_hypothesis_stops_the_table[no hypothesis]
FAILED eval/test_table.py::test_a_row_ruled_before_measurement_without_a_valid_hypothesis_stops_the_table[empty]
FAILED eval/test_table.py::test_a_row_ruled_before_measurement_without_a_valid_hypothesis_stops_the_table[pipe]
FAILED eval/test_table.py::test_a_row_ruled_before_measurement_without_a_valid_hypothesis_stops_the_table[newline]
5 failed, 25 passed in 17.04s
```

구현한 뒤 `make eval > /dev/null`을 실행하고, `sed -n '/<!-- make eval이 이 줄부터 「판정 표 끝」/,/<!-- 판정 표 끝 -->/p' README.md > <임시 폴더>/verdicts-after.md`로 판정 표를 받았다. 그 표를 칸 단위로 읽어 바꾸기 전과 비교했다. 비교 스크립트는 저장소 밖에 두었다.

```
$ cat <임시 폴더>/compare_verdicts.py
"""#15 S6: 판정 표의 줄마다 「가설」 칸을 뺀 칸이 바꾸기 전의 판정 표와 같은지 본다. 저장소에 넣지 않는다."""
import sys


def table(path: str) -> list[list[str]]:
    with open(path, encoding="utf-8") as lines:
        return [[cell.strip() for cell in line.strip().strip("|").split("|")] for line in lines if line.startswith("|")]


before, after = table(sys.argv[1]), table(sys.argv[2])
print("칸 수: 바꾸기 전", sorted({len(row) for row in before}), "뒤", sorted({len(row) for row in after}))
print("마지막 칸을 뺀 표가 바꾸기 전과 같다:", [row[:-1] for row in after] == before)
print("마지막 칸: 머리글", repr(after[0][-1]), "줄마다", [row[-1] for row in after[2:]])
```

```
$ sed -n '/<!-- make eval이 이 줄부터 「결과 표 끝」/,/<!-- 결과 표 끝 -->/p' README.md | sha256sum; sed -n '/<!-- make eval이 이 줄부터 「질의별 변화 표 끝」/,/<!-- 질의별 변화 표 끝 -->/p' README.md | sha256sum; python3 <임시 폴더>/compare_verdicts.py <임시 폴더>/verdicts-before.md <임시 폴더>/verdicts-after.md; uv run pytest eval/test_probes.py -q -p no:cacheprovider 2>&1 | tail -1
7c0c5b6140844d417b33365c9457cc6679cb39435a06cb65350b90fc6d28a348  -
5b11c00e5accda4d32633526dc5b252b88be31cbbe9f42f33f05d1406ce17841  -
칸 수: 바꾸기 전 [9] 뒤 [10]
마지막 칸을 뺀 표가 바꾸기 전과 같다: True
마지막 칸: 머리글 '가설' 줄마다 ['', '', '']
10 passed, 1 xfailed in 6.63s
```

기존 결과 표와 질의별 변화 표 부분의 해시는 바꾸기 전과 같다. 판정 표는 마지막 칸(「가설」)을 빼면 바꾸기 전과 같고, 세 사후 줄의 그 칸은 비어 있다. 탐침은 일곱 개 가운데 여섯(P1 ~ P6)을 드러내고 P7은 strict xfail이다.

```
$ uv run pytest eval/test_probes.py -v -p no:cacheprovider 2>&1 | grep -E 'reveals_the_probe|passed|failed'
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P1 \ud3c9\uade0\uc740 \uc624\ub974\uace0 \ub0b4\ub9b0 \uc9c8\uc758\uac00 \uc788\uc74c] PASSED [  9%]
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P2 \uc624\ub984\uacfc \ub0b4\ub9bc\uc774 \uc0c1\uc1c4\ub428] PASSED [ 18%]
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P3 \uc9c8\uc758 \ud558\ub098\ub9cc \ub0b4\ub9bc] PASSED [ 27%]
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P4 \ub300\uc870: \ubaa8\ub4e0 \uc9c8\uc758\ub97c \ub4a4\uc9d1\uc74c] PASSED [ 36%]
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P5 Recall@100\ub9cc \ub0b4\ub9bc] PASSED [ 45%]
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P6 \uc9c8\uc758 \ud558\ub098\uac00 \uc870\uae08 \uc624\ub984] PASSED [ 54%]
eval/test_probes.py::test_make_eval_output_reveals_the_probe[P7 \ud3c9\uade0\uc740 \ucc44\ud0dd\uc778\ub370 \ub9de\ud788\ub358 \uc9c8\uc758\uac00 0\uc774 \ub428] XFAIL [ 63%]
======================== 10 passed, 1 xfailed in 6.63s =========================
```

**전체 검사와 타입 검사**

이 절을 쓴 뒤에 실행했다.

```
$ make test typecheck
uv run pytest
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0
rootdir: <저장소>
configfile: pyproject.toml
testpaths: eval, corpus, search, checks, embed
collected 120 items

eval/test_bootstrap.py ......                                            [  5%]
eval/test_metrics.py .........                                           [ 12%]
eval/test_probes.py ......x....                                          [ 21%]
eval/test_public_tool.py ......                                          [ 26%]
eval/test_run_file.py .......                                            [ 32%]
eval/test_table.py ..............................                        [ 57%]
corpus/test_data_counts.py ...                                           [ 60%]
corpus/test_subset.py .........                                          [ 67%]
search/test_index.py ......                                              [ 72%]
search/test_queries_readme.py ...                                        [ 75%]
search/test_run.py ......                                                [ 80%]
checks/test_log.py ..                                                    [ 81%]
checks/test_log_block.py ..                                              [ 83%]
checks/test_public_text.py ..........                                    [ 91%]
embed/test_speed.py ..                                                   [ 93%]
embed/test_vectors.py ........                                           [100%]

======================= 119 passed, 1 xfailed in 27.54s ========================
uv run mypy eval corpus search checks embed
Success: no issues found in 32 source files
```

**S1 ~ S4: 결합 코드 (측정 전에 커밋한다)**

- `search/fuse.py`: `rrf`가 문단마다 입력별 1 / (k + 순위)를 분수로 더하고, 점수의 내림차순, 같으면 문단 ID의 오름차순으로 놓아 결과 건수에서 자른다. 순위는 1부터 세고, 입력의 상위 건수 밖의 문단은 그 입력에서 0을 받는다. `main`은 입력 파일의 해시를 그 목록 파일과 대조해 다르면 멈추고, `artifacts/runs/<설정 파일 이름>.trec`과 목록 파일(결과 해시, 설정 파일과 입력 파일의 해시, k · depth · size)을 쓴다.
- `search/rrf.toml`: 입력(nori, ONNX Runtime 벡터), k = 60, 입력마다 100건, 결과 100건. k의 출처를 주석에 옮겼다.
- `Makefile`: `make fuse`.
- `search/test_fuse.py`: 손으로 계산한 예제(한쪽에만 있는 문단, 한쪽에 결과가 없는 질의, 점수가 같아 문단 ID로 놓이는 문단, 받는 건수와 결과 건수), 순위를 1부터 세는지(1부터 세면 두 점수가 정확히 같아지는 예제), 산출물과 목록 파일, 입력 해시가 다를 때 멈추는지를 본다.

검사를 먼저 써서 실패를 보았다.

```
$ uv run pytest search/test_fuse.py -q -p no:cacheprovider 2>&1 | grep -E "^E +|ImportError|passed|failed|error" | head -4
ImportError while importing test module '<저장소>/search/test_fuse.py'.
E   ImportError: cannot import name 'fuse' from 'search' (<저장소>/search/__init__.py)
!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
1 error in 0.23s
```

처음 쓴 손 계산 예제로는 순위를 0부터 세거나 받는 건수를 무시해도 순서가 같았다. 그래서 그 둘을 가르는 예제를 더한 뒤, 코드를 한 곳씩 망가뜨려 검사가 잡는지 보았다. 스크립트는 저장소 밖에 두었다.

```
$ uv run pytest search/test_fuse.py -v -p no:cacheprovider 2>&1 | grep -E 'PASS|FAIL|passed|failed'; uv run mypy search | tail -1; cat <임시 폴더>/mutate_fuse.sh; bash <임시 폴더>/mutate_fuse.sh
search/test_fuse.py::test_rrf_matches_a_hand_computed_example PASSED     [ 25%]
search/test_fuse.py::test_ranks_start_at_one PASSED                      [ 50%]
search/test_fuse.py::test_make_fuse_writes_the_run_file_and_its_manifest PASSED [ 75%]
search/test_fuse.py::test_make_fuse_stops_when_an_input_differs_from_its_manifest PASSED [100%]
============================== 4 passed in 0.20s ===============================
Success: no issues found in 8 source files
#!/bin/bash
# #15: search/fuse.py를 한 곳씩 망가뜨리고 search/test_fuse.py를 돌린 뒤 되돌린다. 저장소 폴더에서 실행한다.
S=$(dirname "$0")
cp search/fuse.py "$S/fuse.py.bak"
run() { uv run pytest search/test_fuse.py -q -p no:cacheprovider 2>&1 | grep -E "^FAILED|passed|failed" | sed 's/ - .*//'; }
mutate() { echo "== $1"; sed -i "$2" search/fuse.py; cmp -s search/fuse.py "$S/fuse.py.bak" && echo "바뀌지 않음"; run; cp "$S/fuse.py.bak" search/fuse.py; }
mutate "F1: 같은 점수를 입력에 처음 나온 순서로 둠" 's/key=lambda passage: (-scores\[passage\], passage)/key=lambda passage: -scores[passage]/'
mutate "F2: 순위를 0부터 셈" 's/\[:depth\], start=1)/[:depth], start=0)/'
mutate "F3: 받는 건수를 무시함" 's/run.get(query, \[\])\[:depth\]/run.get(query, [])/'
mutate "F4: 입력 해시를 확인하지 않음" 's/        if file_sha256(path) != recorded:/        if False:/'
echo "== 되돌린 뒤"; cmp search/fuse.py "$S/fuse.py.bak" && echo "되돌림"; run
== F1: 같은 점수를 입력에 처음 나온 순서로 둠
FAILED search/test_fuse.py::test_rrf_matches_a_hand_computed_example
FAILED search/test_fuse.py::test_ranks_start_at_one
2 failed, 2 passed in 0.28s
== F2: 순위를 0부터 셈
FAILED search/test_fuse.py::test_ranks_start_at_one
1 failed, 3 passed in 0.28s
== F3: 받는 건수를 무시함
FAILED search/test_fuse.py::test_rrf_matches_a_hand_computed_example
1 failed, 3 passed in 0.26s
== F4: 입력 해시를 확인하지 않음
FAILED search/test_fuse.py::test_make_fuse_stops_when_an_input_differs_from_its_manifest
1 failed, 3 passed in 0.27s
== 되돌린 뒤
되돌림
4 passed in 0.21s
```

이 커밋까지 실제 검색 결과 파일로 결합을 실행하지 않았다(S7). `artifacts/runs/`에 `rrf.trec`이 없다.

```
$ ls artifacts/runs/; git status --short
baseline.json
baseline.trec
nori.json
nori.trec
vector.json
vector.trec
vector_onnx.json
vector_onnx.trec
 M Makefile
?? search/fuse.py
?? search/rrf.toml
?? search/test_fuse.py
```

이 절을 고친 뒤에 실행했다.

```
$ make test typecheck
uv run pytest
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0
rootdir: <저장소>
configfile: pyproject.toml
testpaths: eval, corpus, search, checks, embed
collected 124 items

eval/test_bootstrap.py ......                                            [  4%]
eval/test_metrics.py .........                                           [ 12%]
eval/test_probes.py ......x....                                          [ 20%]
eval/test_public_tool.py ......                                          [ 25%]
eval/test_run_file.py .......                                            [ 31%]
eval/test_table.py ..............................                        [ 55%]
corpus/test_data_counts.py ...                                           [ 58%]
corpus/test_subset.py .........                                          [ 65%]
search/test_fuse.py ....                                                 [ 68%]
search/test_index.py ......                                              [ 73%]
search/test_queries_readme.py ...                                        [ 75%]
search/test_run.py ......                                                [ 80%]
checks/test_log.py ..                                                    [ 82%]
checks/test_log_block.py ..                                              [ 83%]
checks/test_public_text.py ..........                                    [ 91%]
embed/test_speed.py ..                                                   [ 93%]
embed/test_vectors.py ........                                           [100%]

======================= 123 passed, 1 xfailed in 27.32s ========================
uv run mypy eval corpus search checks embed
Success: no issues found in 34 source files
```

**정한 것 (사용자, 2026-12-06, 측정 전)**

| 물은 것 | 정한 것 |
|---|---|
| 가설 | 작업 세션이 낸 두 후보(결합이 더 낫다, 약한 입력이 상쇄한다) 가운데 「결합이 더 낫다」를 골랐다. 문장은 아래 출력의 이슈 본문에 있다. 후보의 근거는 지표와 RRF의 수식이다: nDCG@10의 할인은 1위와 10위의 무게 비가 3.46이고, RRF(k = 60)의 무게는 1.148이며, 두 입력 모두 61위 안에 든 문단은 한쪽에만 있는 문단보다 늘 앞선다(2/121 = 0.016529 > 1/61 = 0.016393, 62위에서 같아진다) |
| 연구를 끝내는 곳 | 1단계(후보 검색)에서 끝낸다. 남은 일은 #15, #25, #17, 작성자의 결정 기록(#8 · #18)이다. #16과 2단계 이후(#19 ~ #23)는 하지 않는다 |

가설을 이슈 본문에 올리고, 그 뒤에 실험 설정 파일 `eval/experiments/rrf.toml`(가설, `[rule]`, `posthoc = false`)을 만들었다. 결합하기 직전에 두 설정 파일과 두 입력의 해시를 받고, `make fuse`를 두 번 실행했다. 두 결과의 해시가 같다.

```
$ diff <임시 폴더>/15-live2.md <임시 폴더>/15-new3.md; gh issue edit 15 --body-file <임시 폴더>/15-new3.md && diff <(gh issue view 15 --json body --jq .body) <임시 폴더>/15-new3.md; gh issue view 15 --json updatedAt --jq .updatedAt; date -u +%Y-%m-%dT%H:%M:%SZ
35c35
< **가설 (작성자)**
---
> **가설 (작성자, 2026-12-06)**
37c37,39
< 측정하기 전에 작성자가 이 자리에 적는다. 그 전에는 실제 검색 결과 파일로 결합을 실행하지 않는다(S7).
---
> > RRF로 nori를 더하면 ONNX Runtime 벡터 줄보다 nDCG@10이 오른다. k = 60인 RRF는 두 입력 모두 61위 안에 든 문단을 한쪽에만 있는 문단보다 늘 앞에 두므로 상위 10건이 두 방식이 함께 찾은 문단으로 바뀌고, 그런 문단이 관련 문단일 가능성이 더 높다고 본다. Cormack 외 2009는 RRF가 가장 나은 입력보다 거의 언제나 낫다고 보고한다.
> 
> 작업 세션이 낸 두 후보(결합이 더 낫다, 약한 입력이 상쇄한다) 가운데 작성자가 골랐다. 61위의 경계는 2/(60+61) > 1/61에서 나온다. 이 가설과 `[rule]`을 이 절에 적은 뒤에 실제 검색 결과 파일로 결합을 처음 실행한다(S7).
https://github.com/procloudkim/2026-search-ranking-lab/issues/15
77d76
< 
2026-12-06T13:24:55Z
2026-12-06T13:24:57Z
```

```
$ date -u +%Y-%m-%dT%H:%M:%SZ; ls artifacts/runs/ | grep -c rrf; sha256sum search/rrf.toml eval/experiments/rrf.toml artifacts/runs/nori.trec artifacts/runs/vector_onnx.trec; make fuse && sha256sum artifacts/runs/rrf.trec && make fuse && sha256sum artifacts/runs/rrf.trec
2026-12-06T13:25:13Z
0
52db5281ed6e73958b43512b830927afdda1ec46c8e2f1c5ed808131832036e5  search/rrf.toml
39c13607da3d9f752a0e51b2cb7cb50bf49d178995dbea41b52651d457be654d  eval/experiments/rrf.toml
f93237ad620765bb509dcc986308f51a6f9024851fa885ea015d81006c12c64e  artifacts/runs/nori.trec
21157e2c1e1fceee0d97a4851a93916bf9adf361f1e9f3bbdc8edf62751cdc13  artifacts/runs/vector_onnx.trec
uv run python -m search.fuse search/rrf.toml
결합 결과 rrf: 질의 213개, 결과가 100건보다 적은 질의 0개
5b5f90958d772f018265697a96597191db3819c74b9423d1ef5a54cc711f9e16  artifacts/runs/rrf.trec
uv run python -m search.fuse search/rrf.toml
결합 결과 rrf: 질의 213개, 결과가 100건보다 적은 질의 0개
5b5f90958d772f018265697a96597191db3819c74b9423d1ef5a54cc711f9e16  artifacts/runs/rrf.trec
```

**측정**

```
$ make eval
uv run python -m eval.table
| 줄 | 설정 파일 | nDCG@10 | 직전 줄과의 차이 [95% 구간] | 기준선과의 차이 [95% 구간] | Recall@100 | MRR@10 | 비고 |
|---|---|---|---|---|---|---|---|
| BM25 기준선 (형태소 분석 없음) | [`eval/experiments/baseline.toml`](eval/experiments/baseline.toml) | 0.3401 |  |  | 0.6099 | 0.3871 |  |
| BM25 + nori 형태소 분석 | [`eval/experiments/nori.toml`](eval/experiments/nori.toml) | 0.5801 | +0.2400 [+0.1950, +0.2863] | +0.2400 [+0.1950, +0.2863] | 0.9546 | 0.5759 |  |
| RRF 결합: BM25 + nori와 벡터 검색(ONNX Runtime), k = 60 | [`eval/experiments/rrf.toml`](eval/experiments/rrf.toml) | 0.7066 | +0.0104 [-0.0220, +0.0414] | +0.3665 [+0.3200, +0.4140] | 0.9778 | 0.7270 |  |
| multilingual-e5-small 벡터 검색 (근사, HNSW) | [`eval/experiments/vector.toml`](eval/experiments/vector.toml) | 0.6962 | +0.3561 [+0.3047, +0.4076] | +0.3561 [+0.3047, +0.4076] | 0.9763 | 0.7563 |  |
| multilingual-e5-small 벡터 검색 (근사, HNSW, ONNX Runtime) | [`eval/experiments/vector_onnx.toml`](eval/experiments/vector_onnx.toml) | 0.6962 | +0.0000 [+0.0000, +0.0001] | +0.3561 [+0.3047, +0.4077] | 0.9763 | 0.7563 |  |

| 줄 | 직전 줄 | 오른 질의 | 내린 질의 | 같은 질의 |
|---|---|---|---|---|
| BM25 + nori 형태소 분석 | BM25 기준선 (형태소 분석 없음) | 126 | 24 | 63 |
| RRF 결합: BM25 + nori와 벡터 검색(ONNX Runtime), k = 60 | multilingual-e5-small 벡터 검색 (근사, HNSW, ONNX Runtime) | 79 | 61 | 73 |
| multilingual-e5-small 벡터 검색 (근사, HNSW) | BM25 기준선 (형태소 분석 없음) | 145 | 20 | 48 |
| multilingual-e5-small 벡터 검색 (근사, HNSW, ONNX Runtime) | multilingual-e5-small 벡터 검색 (근사, HNSW) | 1 | 0 | 212 |

| 줄 | 직전 줄 | 판정 | 판정 규칙 | 주된 지표의 차이 [95% 구간] | 지켜볼 지표의 차이 [95% 구간] | 지켜볼 지표가 오른 질의 | 지켜볼 지표가 내린 질의 | 지켜볼 지표가 같은 질의 | 가설 |
|---|---|---|---|---|---|---|---|---|---|
| BM25 + nori 형태소 분석 | BM25 기준선 (형태소 분석 없음) | 채택 (사후) | 같음 ±0.01 · 채택 하한 > 0 · 기각 상한 < 0 · 지켜볼 지표 평균 차이 ≥ -0.01 | nDCG@10 +0.2400 [+0.1950, +0.2863] | Recall@100 +0.3448 [+0.2910, +0.3989] | 109 | 1 | 103 |  |
| RRF 결합: BM25 + nori와 벡터 검색(ONNX Runtime), k = 60 | multilingual-e5-small 벡터 검색 (근사, HNSW, ONNX Runtime) | 보류 | 같음 ±0.01 · 채택 하한 > 0 · 기각 상한 < 0 · 지켜볼 지표 평균 차이 ≥ -0.01 | nDCG@10 +0.0104 [-0.0220, +0.0414] | Recall@100 +0.0015 [-0.0108, +0.0114] | 5 | 2 | 206 | RRF로 nori를 더하면 ONNX Runtime 벡터 줄보다 nDCG@10이 오른다. k = 60인 RRF는 두 입력 모두 61위 안에 든 문단을 한쪽에만 있는 문단보다 늘 앞에 두므로 상위 10건이 두 방식이 함께 찾은 문단으로 바뀌고, 그런 문단이 관련 문단일 가능성이 더 높다고 본다. Cormack 외 2009는 RRF가 가장 나은 입력보다 거의 언제나 낫다고 보고한다. |
| multilingual-e5-small 벡터 검색 (근사, HNSW) | BM25 기준선 (형태소 분석 없음) | 채택 (사후) | 같음 ±0.01 · 채택 하한 > 0 · 기각 상한 < 0 · 지켜볼 지표 평균 차이 ≥ -0.01 | nDCG@10 +0.3561 [+0.3047, +0.4076] | Recall@100 +0.3664 [+0.3121, +0.4196] | 111 | 1 | 101 |  |
| multilingual-e5-small 벡터 검색 (근사, HNSW, ONNX Runtime) | multilingual-e5-small 벡터 검색 (근사, HNSW) | 같음 (사후) | 같음 ±0.01 · 채택 하한 > 0 · 기각 상한 < 0 · 지켜볼 지표 평균 차이 ≥ -0.01 | nDCG@10 +0.0000 [+0.0000, +0.0001] | Recall@100 +0.0000 [+0.0000, +0.0000] | 0 | 0 | 213 |  |
```

RRF 줄의 판정은 보류다. 주된 지표 nDCG@10의 차이가 +0.0104 [-0.0220, +0.0414]로 0을 포함하고 같음 폭을 넘는다. 지켜볼 지표 Recall@100은 +0.0015 [-0.0108, +0.0114]다. 미리 정하지 않은 지표인 MRR@10은 0.7563에서 0.7270으로 내렸고, 판정에는 쓰지 않는다. 가설(채택 기대)은 이 규칙으로 지지되지 않았다.

측정한 뒤에 nori 줄과의 차이(값만, M1)와, 크게 내린 질의에서 관련 문단의 순위가 어떻게 바뀌었는지를 냈다. 스크립트는 저장소 밖에 두었고 손으로 한 번 실행했다. 같은 명령에서 `eval/`의 검사(공개 평가 도구와의 대조가 `rrf.trec`에도 적용된다)를 돌렸다.

```
$ cat <임시 폴더>/rrf_facts.py
"""#15 측정 뒤의 사실: nori 줄과의 차이(값만), 크게 내린 질의에서 관련 문단의 순위가 어떻게 바뀌었는지. 저장소에 넣지 않는다."""
from corpus.subset import REPO, read_qrels
from eval.bootstrap import paired_bootstrap
from eval.metrics import evaluate
from eval.run_file import read_run
from eval.table import QRELS

qrels = read_qrels(QRELS)
runs = {name: read_run(REPO / "artifacts" / "runs" / f"{name}.trec", qrels.keys()) for name in ("nori", "vector_onnx", "rrf")}
per = {name: evaluate(qrels, run)[0] for name, run in runs.items()}
queries = sorted(qrels)
for metric in ("ndcg@10", "recall@100", "mrr@10"):
    mean, low, high = paired_bootstrap([per["rrf"][q][metric] for q in queries], [per["nori"][q][metric] for q in queries])
    print(f"RRF - nori {metric}: {mean:+.4f} [{low:+.4f}, {high:+.4f}]")


def first_relevant(name: str, query: str) -> int | None:
    ranking = runs[name].get(query, [])
    return next((i for i, p in enumerate(ranking, start=1) if qrels[query].get(p, 0) > 0), None)


diffs = sorted(queries, key=lambda q: per["rrf"][q]["ndcg@10"] - per["vector_onnx"][q]["ndcg@10"])
print("크게 내린 질의 다섯 개 (nDCG@10 벡터 → RRF, 첫 관련 문단의 순위 벡터 / nori / RRF, RRF 상위 10건 가운데 두 입력 모두 61위 안에 있는 문단 수)")
for q in diffs[:5]:
    both = sum(
        1 for p in runs["rrf"][q][:10]
        if p in runs["vector_onnx"].get(q, [])[:61] and p in runs["nori"].get(q, [])[:61]
    )
    print(
        q, f"{per['vector_onnx'][q]['ndcg@10']:.3f} → {per['rrf'][q]['ndcg@10']:.3f}",
        first_relevant("vector_onnx", q), first_relevant("nori", q), first_relevant("rrf", q), both,
    )
down = [q for q in queries if per["rrf"][q]["ndcg@10"] < per["vector_onnx"][q]["ndcg@10"] - 1e-12]
pushed = [q for q in down if first_relevant("vector_onnx", q) == 1 and (first_relevant("rrf", q) or 999) > 1]
print("내린 질의", len(down), "개 가운데 벡터의 1위가 관련 문단이었는데 RRF에서 1위가 아닌 질의:", len(pushed))
```

```
$ PYTHONPATH=. uv run python <임시 폴더>/rrf_facts.py; uv run pytest eval -q -p no:cacheprovider 2>&1 | tail -1
RRF - nori ndcg@10: +0.1265 [+0.0995, +0.1546]
RRF - nori recall@100: +0.0232 [+0.0074, +0.0426]
RRF - nori mrr@10: +0.1512 [+0.1133, +0.1913]
크게 내린 질의 다섯 개 (nDCG@10 벡터 → RRF, 첫 관련 문단의 순위 벡터 / nori / RRF, RRF 상위 10건 가운데 두 입력 모두 61위 안에 있는 문단 수)
247 1.000 → 0.000 1 None 27 9
263 0.631 → 0.000 2 None 15 8
1176 0.920 → 0.307 1 13 3 10
1195 0.790 → 0.185 1 33 9 10
268 1.000 → 0.431 1 9 4 10
내린 질의 61 개 가운데 벡터의 1위가 관련 문단이었는데 RRF에서 1위가 아닌 질의: 25
69 passed, 1 xfailed in 29.42s
```

이 출력에서 확인한 것: 내린 61개 질의 가운데 25개는 벡터의 1위가 관련 문단이었는데 RRF에서 1위가 아니다. 질의 247은 벡터 1위의 관련 문단을 nori가 상위 100건에서 찾지 못했고 RRF에서 27위가 되었으며, RRF 상위 10건 가운데 9건이 두 입력 모두 61위 안에 있는 문단이고 nDCG@10은 0이다. 질의 263도 같은 모양이다. 추론: 두 방식이 함께 찾은 문단을 앞에 두는 RRF의 성질이 벡터만 찾은 관련 문단을 밀어냈다. 내린 61개를 모두 하나씩 보지는 않았다.

**README와 계획 (사용자가 문안을 승인한 뒤)**

- `README.md`: 세 줄 요약에 RRF 줄의 판정 한 줄, 「역할」의 사후 줄 설명, 「진행 상황」(1단계에서 끝낸다, 남은 일), 「줄마다 해석」의 RRF 문단, 새 절 「다음 연구」.
- `docs/00-PLAN.md`: 1절(1단계에서 끝낸다), 3절의 단계 상태와 「진행 순서」, 4.1절 25번(다중 비교를 보정하지 않는 이유)과 26번(RRF 결합), 6절의 `search/` · `artifacts/`, 8절(하지 않는 것).

**근거의 원문과 계산 (검토 뒤에 받았다)**

가설, 계획 4.1절 26번, `search/rrf.toml`의 주석이 인용한 원문을 저장소 밖의 빈 폴더에 내려받아, 인용한 문장이 그대로 있는지 찾았다. RRF 원 논문(Cormack, Clarke, Büttcher, SIGIR 2009)의 1쪽이다.

```
$ curl -sL -o <임시 폴더>/sources/rrf.pdf https://plg.uwaterloo.ca/~gvcormac/cormacksigir09-rrf.pdf && sha256sum <임시 폴더>/sources/rrf.pdf && pdftotext -l 1 <임시 폴더>/sources/rrf.pdf - | tr '\n' ' ' | grep -o -E 'each a permutation on 1\.\.\|D\|, we compute|where k = 60 was fixed during a pilot investigation and not altered during subsequent validation|k = 60 was near-optimal, but that the choice was not critical|almost invariably improved on the best of the combined results'
5c1f9f1fe0d80f67d82041bbe151ea17437bc7a7d9a920564cf122d1b09eafb5  <임시 폴더>/sources/rrf.pdf
almost invariably improved on the best of the combined results
each a permutation on 1..|D|, we compute
where k = 60 was fixed during a pilot investigation and not altered during subsequent validation
k = 60 was near-optimal, but that the choice was not critical
```

OpenSearch의 RRF 처리기(`score-ranker-processor`)의 기본 상수와 소개 판이다. 그 처리기의 코드는 neural-search 플러그인의 저장소(`opensearch-project/neural-search`, 태그 3.10.1.0)에 있고, 이 PC의 OpenSearch에 설치된 플러그인은 `analysis-nori`와 `opensearch-knn`뿐이다. 그래서 결합을 코드로 계산한다(M7). 문서는 기본 브랜치에서 받았다.

```
$ ls ~/.cache/search-ranking-lab/opensearch/opensearch-3.10.1/plugins/; curl -sL https://raw.githubusercontent.com/opensearch-project/neural-search/3.10.1.0/src/main/java/org/opensearch/neuralsearch/processor/normalization/RRFScoreNormalizer.java -o <임시 폴더>/sources/RRFScoreNormalizer.java && grep -n 'RANK_CONSTANT = ' <임시 폴더>/sources/RRFScoreNormalizer.java; curl -sL https://raw.githubusercontent.com/opensearch-project/documentation-website/main/_search-plugins/search-pipelines/score-ranker-processor.md -o <임시 폴더>/sources/score-ranker-processor.md && grep -o -E 'Introduced [0-9.]+|Default is `60`|\[1, 10000\]' <임시 폴더>/sources/score-ranker-processor.md | sort -u
analysis-nori
opensearch-knn
32:    public static final int DEFAULT_RANK_CONSTANT = 60;
33:    public static final String PARAM_NAME_RANK_CONSTANT = "rank_constant";
34:    public static final int MIN_RANK_CONSTANT = 1;
35:    public static final int MAX_RANK_CONSTANT = 10_000;
Default is `60`
Introduced 2.19
[1, 10000]
```

M3의 한계에 인용한 문장이다(Schultzberg, Ankargren, Frånberg, arXiv 2402.11609v1, 2.1절).

```
$ curl -sL https://arxiv.org/html/2402.11609v1 -o <임시 폴더>/sources/2402.11609v1.html && sed 's/<[^>]*>//g' <임시 폴더>/sources/2402.11609v1.html | tr -s ' \n' ' ' | grep -o -E 'Metrics that we do not want to see deteriorate more than a certain threshold, tested with non-inferiority tests' | head -1
Metrics that we do not want to see deteriorate more than a certain threshold, tested with non-inferiority tests
```

가설의 근거로 쓴 수식의 값이다.

```
$ python3 -c "
from math import log2
print('nDCG 할인 1위 / 10위:', round(1 / (1 / log2(11)), 2))
print('RRF 무게 1위 / 10위:', round((1 / 61) / (1 / 70), 3))
for r in (61, 62):
    print(f'두 입력 모두 {r}위 {2 / (60 + r):.6f}, 한쪽 1위만 {1 / 61:.6f}, 앞섬 {2 / (60 + r) > 1 / 61}')
"
nDCG 할인 1위 / 10위: 3.46
RRF 무게 1위 / 10위: 1.148
두 입력 모두 61위 0.016529, 한쪽 1위만 0.016393, 앞섬 True
두 입력 모두 62위 0.016393, 한쪽 1위만 0.016393, 앞섬 False
```

설정 파일과 검색 결과 파일의 1:1 대응 검사와 공개 평가 도구와의 대조(검사 4)가 `rrf.trec`에도 적용되어 통과했다.

```
$ uv run pytest 'eval/test_table.py::test_readme_rows_experiment_configs_and_run_files_correspond_one_to_one' 'eval/test_public_tool.py' -v -p no:cacheprovider 2>&1 | grep -E 'one_to_one|rrf|public_tool_values|passed|failed'
eval/test_table.py::test_readme_rows_experiment_configs_and_run_files_correspond_one_to_one PASSED [ 12%]
eval/test_public_tool.py::test_run_file_matches_public_tool[rrf.trec] PASSED [ 62%]
eval/test_public_tool.py::test_counts_of_each_row_match_counts_from_public_tool_values PASSED [100%]
============================== 8 passed in 4.42s ===============================
```

**한계와 확인하지 못한 것**

- 지켜볼 지표는 평균 차이로 판정했다(M3). 가드레일 지표를 "Metrics that we do not want to see deteriorate more than a certain threshold, tested with non-inferiority tests"로 다루는 방식(Schultzberg 외, arXiv 2402.11609v1, 2.1절, 아래 「근거의 원문과 계산」)과 다르다. 이 줄에서 Recall@100의 구간은 [-0.0108, +0.0114]여서, 비열등 검정이었다면 하한이 내려도 되는 폭(-0.01)보다 낮아 통과하지 못했을 것이다(추론, 이 줄의 출력에서 계산).
- 61위의 경계는 입력이 둘이고 k = 60일 때의 값이다.
- 내린 61개 질의 가운데 원인을 하나씩 본 것은 위 출력의 다섯 개다.
- MRR@10은 미리 정한 지표가 아니어서 판정하지 않았다.
- 결정 기록 `docs/decisions/rrf.md`는 #18이, `make rebuild`에 결합을 넣는 일은 #17이 맡는다.

이 절을 고친 뒤에 실행했다.

```
$ make test typecheck
uv run pytest
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0
rootdir: <저장소>
configfile: pyproject.toml
testpaths: eval, corpus, search, checks, embed
collected 125 items

eval/test_bootstrap.py ......                                            [  4%]
eval/test_metrics.py .........                                           [ 12%]
eval/test_probes.py ......x....                                          [ 20%]
eval/test_public_tool.py .......                                         [ 26%]
eval/test_run_file.py .......                                            [ 32%]
eval/test_table.py ..............................                        [ 56%]
corpus/test_data_counts.py ...                                           [ 58%]
corpus/test_subset.py .........                                          [ 65%]
search/test_fuse.py ....                                                 [ 68%]
search/test_index.py ......                                              [ 73%]
search/test_queries_readme.py ...                                        [ 76%]
search/test_run.py ......                                                [ 80%]
checks/test_log.py ..                                                    [ 82%]
checks/test_log_block.py ..                                              [ 84%]
checks/test_public_text.py ..........                                    [ 92%]
embed/test_speed.py ..                                                   [ 93%]
embed/test_vectors.py ........                                           [100%]

======================= 124 passed, 1 xfailed in 30.89s ========================
uv run mypy eval corpus search checks embed
Success: no issues found in 34 source files
```

**검토**

이 절을 쓴 뒤 코드 검토(`/code-review`)를 표준 축과 명세 축으로 한 번씩 돌렸다. 검토로 고친 것이다.

| 지적 | 축 | 고친 것 |
|---|---|---|
| 계획 4.1절 26번의 근거(원 논문의 인용, OpenSearch의 기본값, 플러그인이 없다는 것)가 이 절에 없다. 완료 조건의 「상수의 값과 출처」 「계산하는 곳의 이유」도 이 절에 없다 | 표준 · 명세 | 원문을 내려받아 인용한 문장을 찾은 출력과 플러그인 폴더의 목록을 「근거의 원문과 계산」에 더했다 |
| 가설 검증의 두 경우(사후 줄의 가설에 `|`, 문자열이 아닌 가설)에 검사가 없다 | 표준 | S5의 「가설에 `|`나 줄바꿈이 있으면 멈춘다」가 모든 가설에 걸린다고 보고, 두 경우의 검사를 더했다 |
| M3 한계의 인용에 따옴표와 판이 없다 | 표준 | 원문의 문장과 판(v1)을 넣었다 |
| 계획 4.1절 25번에 더한 이유가 이 절에 없다 | 표준 | M5 줄에 이유를 적었다 |
| S5 비교에 쓴 파일을 만든 명령이 없다 | 표준 | 그 명령을 적었다 |
| 검사 4가 `rrf.trec`에 적용된 출력이 없다 | 표준 | 그 검사의 출력을 더했다 |
| 할인 비와 RRF 무게를 받치는 출력이 없다 | 표준 | 계산의 출력을 더했다 |
| README의 「가설」 칸 설명이 작업 세션이 후보를 낸 것과 맞지 않는다 | 표준 | 「작성자가 측정하기 전에 정해 둔 문장」으로 고쳤다 |
| 계획 6절의 README 구성이 「세 줄 요약」과 「다음 연구」가 없는 옛 구성이다 | 표준 | 고쳤다 |
| README 판정 설명의 「지금의 세 줄은 … #15부터는」과 계획 3절의 「최소 완성본」이 범위 A와 어긋난다 | 명세 | 고쳤다 |

검토 뒤에 다시 받은 출력은 이 절의 「근거의 원문과 계산」과 아래 「전체 검사와 타입 검사」다. `search/fuse.py`와 검색 결과 파일은 검토 뒤에 바꾸지 않았으므로 `make fuse`는 다시 실행하지 않았다. README의 판정 설명과 계획을 고친 뒤 `make eval`을 다시 실행했고, 표는 바뀌지 않았다(README 대조 검사가 아래에서 통과한다).

**전체 검사와 타입 검사 (검토 뒤)**

```
$ make test typecheck
uv run pytest
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0
rootdir: <저장소>
configfile: pyproject.toml
testpaths: eval, corpus, search, checks, embed
collected 127 items

eval/test_bootstrap.py ......                                            [  4%]
eval/test_metrics.py .........                                           [ 11%]
eval/test_probes.py ......x....                                          [ 20%]
eval/test_public_tool.py .......                                         [ 25%]
eval/test_run_file.py .......                                            [ 31%]
eval/test_table.py ................................                      [ 56%]
corpus/test_data_counts.py ...                                           [ 59%]
corpus/test_subset.py .........                                          [ 66%]
search/test_fuse.py ....                                                 [ 69%]
search/test_index.py ......                                              [ 74%]
search/test_queries_readme.py ...                                        [ 76%]
search/test_run.py ......                                                [ 81%]
checks/test_log.py ..                                                    [ 82%]
checks/test_log_block.py ..                                              [ 84%]
checks/test_public_text.py ..........                                    [ 92%]
embed/test_speed.py ..                                                   [ 93%]
embed/test_vectors.py ........                                           [100%]

======================= 126 passed, 1 xfailed in 31.98s ========================
uv run mypy eval corpus search checks embed
Success: no issues found in 34 source files
```

**커밋 b154f22 뒤**

README의 RRF 문단이 질의 247의 상위 10건을 「비관련 문단」이라고 적었는데, 위 출력은 nDCG@10이 0이라는 것만 보인다. 판정이 없는 문단과 비관련으로 판정된 문단을 나누어 세었고, 상위 10건 가운데 판정이 있는 문단의 비율도 벡터 줄과 RRF 줄에서 비교했다. 스크립트는 저장소 밖에 두었고 손으로 한 번 실행했다.

```
$ cat <임시 폴더>/rrf_judged.py
"""#15: 질의 247의 RRF 상위 10건에서 비관련 판정과 판정 없음의 수, 그리고 상위 10건 가운데 판정이 있는 문단의 비율(벡터 줄과 RRF 줄). 저장소에 넣지 않는다."""
from corpus.subset import REPO, read_qrels
from eval.run_file import read_run
from eval.table import QRELS

qrels = read_qrels(QRELS)
runs = {name: read_run(REPO / "artifacts" / "runs" / f"{name}.trec", qrels.keys()) for name in ("vector_onnx", "rrf")}
top = runs["rrf"]["247"][:10]
print("질의 247의 RRF 상위 10건: 관련", sum(qrels["247"].get(p) == 1 for p in top),
      "비관련 판정", sum(qrels["247"].get(p) == 0 for p in top), "판정 없음", sum(p not in qrels["247"] for p in top))
for name, run in runs.items():
    pairs = [(q, p) for q in qrels for p in run.get(q, [])[:10]]
    judged = sum(p in qrels[q] for q, p in pairs)
    print(f"{name}: 상위 10건 {len(pairs)}개 가운데 판정이 있는 문단 {judged}개 ({judged / len(pairs):.3f})")
```

```
$ PYTHONPATH=. uv run python <임시 폴더>/rrf_judged.py
질의 247의 RRF 상위 10건: 관련 0 비관련 판정 4 판정 없음 6
vector_onnx: 상위 10건 2130개 가운데 판정이 있는 문단 1355개 (0.636)
rrf: 상위 10건 2130개 가운데 판정이 있는 문단 1490개 (0.700)
```

질의 247의 RRF 상위 10건에는 관련으로 판정된 문단이 없고, 비관련 판정이 4건, 판정 없음이 6건이다. README의 문장을 이 수에 맞게 고쳤다(사용자가 승인한 문안의 사실을 바로잡은 것이다). 상위 10건 가운데 판정이 있는 문단의 비율은 RRF 줄(0.700)이 벡터 줄(0.636)보다 높으므로, 판정이 없는 문단이 RRF 쪽에 더 많아 내린 것으로 보이지는 않는다. 원인의 추론은 그대로 둔다.

사용자가 승인한 범위 A에 따라, 하지 않기로 한 여섯 이슈를 완료 조건의 상자를 채우지 않고 「not planned」로 닫았다. 닫는 댓글은 한 줄이고, 공개 글 검사를 거쳤다.

```
$ for n in 16 19 20 21 22 23; do gh api repos/procloudkim/2026-search-ranking-lab/issues/$n --jq '"#\(.number) \(.state) \(.state_reason) 댓글 \(.comments)개"'; done
#16 closed not_planned 댓글 1개
#19 closed not_planned 댓글 1개
#20 closed not_planned 댓글 1개
#21 closed not_planned 댓글 1개
#22 closed not_planned 댓글 1개
#23 closed not_planned 댓글 1개
```

```
$ make test typecheck
uv run pytest
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0
rootdir: <저장소>
configfile: pyproject.toml
testpaths: eval, corpus, search, checks, embed
collected 127 items

eval/test_bootstrap.py ......                                            [  4%]
eval/test_metrics.py .........                                           [ 11%]
eval/test_probes.py ......x....                                          [ 20%]
eval/test_public_tool.py .......                                         [ 25%]
eval/test_run_file.py .......                                            [ 31%]
eval/test_table.py ................................                      [ 56%]
corpus/test_data_counts.py ...                                           [ 59%]
corpus/test_subset.py .........                                          [ 66%]
search/test_fuse.py ....                                                 [ 69%]
search/test_index.py ......                                              [ 74%]
search/test_queries_readme.py ...                                        [ 76%]
search/test_run.py ......                                                [ 81%]
checks/test_log.py ..                                                    [ 82%]
checks/test_log_block.py ..                                              [ 84%]
checks/test_public_text.py ..........                                    [ 92%]
embed/test_speed.py ..                                                   [ 93%]
embed/test_vectors.py ........                                           [100%]

======================= 126 passed, 1 xfailed in 32.27s ========================
uv run mypy eval corpus search checks embed
Success: no issues found in 34 source files
```
