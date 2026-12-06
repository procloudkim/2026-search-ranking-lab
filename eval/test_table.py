"""결과 표(make eval)의 검사: 계획 7절 검사 2 · 3 · 4와 이슈 #6 · #11의 완료 조건."""

import json
import os
import subprocess
import sys
import tomllib
from pathlib import Path
from typing import Any

import pytest

from corpus.subset import REPO, read_qrels
from eval import table
from eval.run_file import format_run, read_run
from eval.table import (
    END, EXPERIMENTS, QRELS, README, START, build_table, build_verdict_table, count_changes, rows, verdict, with_tables,
)

# 새 프로세스에서 표의 값을 계산하고, 계산하는 동안 연 파일과 연결한 주소를 감사 훅으로 모아 함께 낸다.
# 훅은 모듈을 불러온 뒤에 걸어서, Python과 패키지의 파일을 읽는 것은 세지 않는다.
CHILD = """
import json, sys
from eval.table import build_verdict_table, rows
events = []
sys.addaudithook(lambda event, args: events.append([event, str(args[0] if event == "open" else args[1])])
                 if event in ("open", "socket.connect") else None)
measured = rows()
print(json.dumps({"rows": measured, "verdicts": build_verdict_table(measured), "events": events}, ensure_ascii=False))
"""
# 가설과 판정 규칙의 칸. 숫자는 이슈 #28의 검사 지점에서 승인한 것이다. 측정 전 줄(posthoc = false)은 가설이 꼭 있어야 한다(#15)
HYPOTHESIS = 'hypothesis = "시험 줄의 가설"\n'
RULE_TOML = "\n" + HYPOTHESIS + """[rule]
primary = "ndcg@10"
watch = "recall@100"
same = 0.01
adopt = 0.0
watch_drop = 0.01
posthoc = false
"""


def test_readme_has_the_table_that_make_eval_makes() -> None:
    # 검사 2: 저장소 안의 산출물에서 다시 만든 결과 표와 질의별 변화 표가 README의 표와 같다.
    # 검색 결과 파일을 바꾸고 make eval을 잊으면 실패한다.
    readme = README.read_text(encoding="utf-8")
    assert with_tables(readme, rows()) == readme


def test_readme_rows_experiment_configs_and_run_files_correspond_one_to_one() -> None:
    block = README.read_text(encoding="utf-8").partition(START)[2].partition(END)[0]
    readme_rows = [line for line in block.splitlines() if line.startswith("|")][2:]  # 머리글과 구분 줄을 뺀다
    configs = sorted(EXPERIMENTS.glob("*.toml"))
    assert len(readme_rows) == len(configs)
    for line, config in zip(readme_rows, configs, strict=True):
        assert f"`{config.relative_to(REPO).as_posix()}`" in line
    # 설정 파일이 가리키지 않는 검색 결과 파일은 표에 나오지 않는다. 지표가 그대로인 실험도 표에 남긴다(계획 원칙 3)
    runs = sorted(tomllib.loads(config.read_text(encoding="utf-8"))["run"] for config in configs)
    assert runs == sorted(run.relative_to(REPO).as_posix() for run in (REPO / "artifacts" / "runs").glob("*.trec"))


def _rows_in_new_process(hash_seed: str) -> dict[str, Any]:
    env = {**os.environ, "PYTHONHASHSEED": hash_seed}
    done = subprocess.run([sys.executable, "-c", CHILD], cwd=REPO, env=env, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    result: dict[str, Any] = json.loads(done.stdout)
    return result


def test_table_values_are_the_same_in_two_new_processes_and_read_only_repository_files() -> None:
    # 검사 3. 문자열의 해시 시드를 다르게 주어 두 프로세스에서 집합을 도는 순서가 달라지게 한다.
    first, second = _rows_in_new_process("1"), _rows_in_new_process("2")
    assert first["rows"] == second["rows"]
    # 이슈 #28: 판정 표의 글도 같다
    assert first["verdicts"] == second["verdicts"] and first["verdicts"].startswith("| 줄 | 직전 줄 | 판정 |")
    # 이슈 #6의 완료 조건 1: 계산하는 동안 OpenSearch에 연결하지 않고, 저장소 밖의 파일을 읽지 않는다.
    assert [address for event, address in first["events"] if event == "socket.connect"] == []
    opened = [REPO / path for event, path in first["events"] if event == "open"]  # 자식의 작업 폴더가 REPO다
    assert opened, "감사 훅이 연 파일을 하나도 세지 않았다"
    assert [path for path in opened if not path.resolve().is_relative_to(REPO)] == []


def _experiments(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, configs: dict[str, str]) -> None:
    """임시 폴더를 저장소로 삼아 설정 파일을 둔다. 검색 결과 파일은 기준선과, 기준선의 질의마다 순위를 뒤집은 것이다."""
    run = read_run(REPO / "artifacts" / "runs" / "baseline.trec", read_qrels(QRELS).keys())
    (tmp_path / "baseline.trec").write_text(format_run(run, "baseline"), encoding="utf-8")
    reversed_run = {query: ranking[::-1] for query, ranking in run.items()}
    (tmp_path / "reversed.trec").write_text(format_run(reversed_run, "reversed"), encoding="utf-8")
    experiments = tmp_path / "eval" / "experiments"
    experiments.mkdir(parents=True)
    for name, text in configs.items():
        (experiments / name).write_text(text, encoding="utf-8")
    monkeypatch.setattr(table, "REPO", tmp_path)
    monkeypatch.setattr(table, "EXPERIMENTS", experiments)


def test_difference_columns_compare_with_the_previous_row_in_the_config_and_with_the_baseline(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # 둘째 줄의 직전 줄은 바로 위의 줄이 아니라 셋째 줄(뒤집은 결과)이고, 둘째 줄의 검색 결과 파일은 기준선과 같다
    _experiments(tmp_path, monkeypatch, {
        "1-baseline.toml": 'name = "기준선"\nrun = "baseline.trec"\n',
        "2-same.toml": 'name = "같음"\nrun = "baseline.trec"\nprevious = "eval/experiments/3-reversed.toml"\n' + RULE_TOML,
        "3-reversed.toml": 'name = "뒤집음"\nrun = "reversed.trec"\nprevious = "eval/experiments/1-baseline.toml"\n' + RULE_TOML,
    })
    lines = build_table(rows()).splitlines()
    assert lines[0] == (
        "| 줄 | 설정 파일 | nDCG@10 | 직전 줄과의 차이 [95% 구간] | 기준선과의 차이 [95% 구간] "
        "| Recall@100 | MRR@10 | 비고 |"
    )
    assert [line.split(" | ")[3:5] for line in lines[2:]] == [
        ["", ""],  # 기준선 줄의 두 칸은 비어 있다
        ["+0.3234 [+0.2721, +0.3775]", "+0.0000 [+0.0000, +0.0000]"],
        ["-0.3234 [-0.3775, -0.2721]", "-0.3234 [-0.3775, -0.2721]"],
    ]
    # 질의별 변화의 세 수도 기준선이 아니라 previous가 가리키는 줄과 비교해 센다(이슈 #26).
    # 기준선을 뒤집으면 nDCG@10이 오른 질의 6개, 내린 질의 115개, 같은 질의 92개다(docs/log.md 이슈 #26 절의 P4)
    assert [row[4] for row in rows()] == [None, (115, 6, 92), (6, 115, 92)]


@pytest.mark.parametrize("configs", [
    {"a.toml": 'name = "가"\nrun = "baseline.trec"\n', "b.toml": 'name = "나"\nrun = "reversed.trec"\n'},
    {"a.toml": 'name = "가"\nrun = "baseline.trec"\n',
     "b.toml": 'name = "나"\nrun = "reversed.trec"\nprevious = "eval/experiments/c.toml"\n' + RULE_TOML},
    {"a.toml": 'name = "가"\nrun = "baseline.trec"\n',
     "b.toml": 'name = "나"\nrun = "reversed.trec"\nprevious = "eval/experiments/b.toml"\n' + RULE_TOML},
], ids=["two rows without previous", "unknown previous", "previous is itself"])
def test_wrong_previous_stops_the_table(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, configs: dict[str, str]
) -> None:
    _experiments(tmp_path, monkeypatch, configs)
    with pytest.raises(SystemExit, match="previous"):
        rows()


@pytest.mark.parametrize("rule", [
    "",
    RULE_TOML.replace('watch = "recall@100"', 'watch = "recall@1000"'),
    RULE_TOML.replace("posthoc = false\n", ""),
    RULE_TOML + "watchdrop = 0.01\n",
    RULE_TOML.replace("same = 0.01", "same = -0.01"),
    RULE_TOML.replace("posthoc = false", 'posthoc = "false"'),
], ids=["no rule", "unknown metric", "missing field", "unknown field", "negative width", "posthoc not a boolean"])
def test_a_row_without_a_valid_rule_stops_the_table(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, rule: str) -> None:
    # 이슈 #28: 기준선이 아닌 줄은 판정 규칙이 꼭 있어야 하고, 그 숫자를 eval/table.py의 기본값으로 채우지 않는다
    _experiments(tmp_path, monkeypatch, {
        "a.toml": 'name = "가"\nrun = "baseline.trec"\n',
        "b.toml": 'name = "나"\nrun = "reversed.trec"\nprevious = "eval/experiments/a.toml"\n' + rule,
    })
    with pytest.raises(SystemExit, match=r"eval/experiments/b\.toml.*\[rule\]"):
        rows()


def test_verdict_table_judges_each_row_against_its_previous_row_with_the_rule_in_its_config(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # 셋째 줄은 주된 지표와 지켜볼 지표를 바꾸고 숫자도 바꾸어, 그 줄의 설정 파일에서 읽는지 본다.
    # 기대값은 docs/log.md 이슈 #26 · #28 절의 P4(기준선을 뒤집음) 값이다: nDCG@10 -0.3234 [-0.3775, -0.2721],
    # MRR@10 -0.3683 [-0.4279, -0.3098], nDCG@10이 오른 6 · 내린 115 · 같은 92, Recall@100은 213개 모두 같음
    _experiments(tmp_path, monkeypatch, {
        "1-baseline.toml": 'name = "기준선"\nrun = "baseline.trec"\n',
        "2-same.toml": 'name = "같음"\nrun = "baseline.trec"\nprevious = "eval/experiments/3-reversed.toml"\n'
        + RULE_TOML.replace("posthoc = false", "posthoc = true").replace(HYPOTHESIS, ""),  # 가설이 없는 사후 줄
        "3-reversed.toml": 'name = "뒤집음"\nrun = "reversed.trec"\nprevious = "eval/experiments/1-baseline.toml"\n'
        + RULE_TOML.replace('"ndcg@10"', '"mrr@10"').replace('"recall@100"', '"ndcg@10"')
        .replace("same = 0.01", "same = 0.02").replace("watch_drop = 0.01", "watch_drop = 0.005"),
    })
    lines = build_verdict_table(rows()).splitlines()
    assert lines[0] == (
        "| 줄 | 직전 줄 | 판정 | 판정 규칙 | 주된 지표의 차이 [95% 구간] | 지켜볼 지표의 차이 [95% 구간] "
        "| 지켜볼 지표가 오른 질의 | 지켜볼 지표가 내린 질의 | 지켜볼 지표가 같은 질의 | 가설 |"
    )
    assert lines[2:] == [  # 기준선 줄은 판정하지 않는다. 가설이 없는 사후 줄의 가설 칸은 비어 있다
        "| 같음 | 뒤집음 | 채택 (사후) | 같음 ±0.01 · 채택 하한 > 0 · 기각 상한 < 0 · 지켜볼 지표 평균 차이 ≥ -0.01 "
        "| nDCG@10 +0.3234 [+0.2721, +0.3775] | Recall@100 +0.0000 [+0.0000, +0.0000] | 0 | 0 | 213 |  |",
        "| 뒤집음 | 기준선 | 지켜볼 지표 내림 | 같음 ±0.02 · 채택 하한 > 0 · 기각 상한 < 0 · 지켜볼 지표 평균 차이 ≥ -0.005 "
        "| MRR@10 -0.3683 [-0.4279, -0.3098] | nDCG@10 -0.3234 [-0.3775, -0.2721] | 6 | 115 | 92 | 시험 줄의 가설 |",
    ]


def test_differences_that_round_to_zero_are_written_without_a_minus_sign() -> None:
    mean = {"ndcg@10": 0.5, "recall@100": 0.5, "mrr@10": 0.5}
    row = ("eval/experiments/x.toml", {"name": "가"}, mean,
           {"previous": (-0.00004, -0.0001, 0.00002), "baseline": (-0.0, -0.00004, 0.0)}, (0, 0, 1), None)
    assert build_table([row]).splitlines()[2].split(" | ")[3:5] == [
        "+0.0000 [-0.0001, +0.0000]", "+0.0000 [+0.0000, +0.0000]"
    ]


def test_count_changes_counts_queries_that_went_up_down_or_stayed_within_1e_12() -> None:
    # 질의별 차이(앞 - 뒤): +0.5, +0.1, -0.25, 0, +1e-12, -1e-12, +2e-12, -2e-12.
    # 오른 질의와 내린 질의의 수를 다르게 두어, 둘을 바꿔 세는 실수도 잡는다
    after = [0.5, 0.6, 0.25, 0.3, 1e-12, 0.0, 2e-12, 0.0]
    before = [0.0, 0.5, 0.5, 0.3, 0.0, 1e-12, 0.0, 2e-12]
    assert count_changes(after, before) == (3, 2, 3)  # (오른 질의, 내린 질의, 같은 질의)


RULE = {"primary": "ndcg@10", "watch": "recall@100", "same": 0.01, "adopt": 0.0, "watch_drop": 0.01, "posthoc": False}


@pytest.mark.parametrize(("primary", "watch", "expected"), [
    ((0.015, 0.00004, 0.03), (0.0, 0.0, 0.0), "채택"),  # 하한을 반올림하면 +0.0000이지만 반올림하기 전의 값은 0보다 크다
    ((0.015, 0.0, 0.03), (0.0, 0.0, 0.0), "보류"),  # 하한이 0에 닿기만 했다
    ((-0.015, -0.03, 0.0), (0.0, 0.0, 0.0), "보류"),  # 상한이 0에 닿기만 했다
    ((0.0, -0.01, 0.01), (0.0, 0.0, 0.0), "같음"),  # 구간이 같음 폭의 경계에 닿았다
    ((-0.002, -0.0101, 0.005), (0.0, 0.0, 0.0), "보류"),  # 하한이 같음 폭을 조금 넘었고 구간이 0을 포함한다
    ((0.008, 0.005, 0.0101), (0.0, 0.0, 0.0), "채택"),  # 상한이 같음 폭을 조금 넘었고 하한이 0보다 크다
    ((-0.02, -0.05, -0.001), (0.0, 0.0, 0.0), "기각"),
    ((0.0, 0.0, 0.0), (-0.0101, -0.02, 0.0), "지켜볼 지표 내림"),  # 주된 지표만 보면 같음이다
    ((0.2, 0.15, 0.25), (-0.0101, -0.02, 0.0), "지켜볼 지표 내림"),  # 주된 지표만 보면 채택이다
    ((0.0, 0.0, 0.0), (-0.01, -0.02, 0.0), "같음"),  # 지켜볼 지표의 평균이 내려도 되는 폭에 닿기만 했다
])
def test_verdict_follows_the_approved_rule_on_values_before_rounding(
    primary: tuple[float, float, float], watch: tuple[float, float, float], expected: str
) -> None:
    # 이슈 #28의 검사 지점: 위에서부터 지켜볼 지표 내림, 같음(닫힌 구간), 채택(하한 > 문턱), 기각(상한 < -문턱), 보류
    assert verdict(primary, watch, RULE) == expected
    assert verdict(primary, watch, {**RULE, "posthoc": True}) == f"{expected} (사후)"


@pytest.mark.parametrize("rule", [
    RULE_TOML.replace(HYPOTHESIS, ""),
    RULE_TOML.replace(HYPOTHESIS, 'hypothesis = ""\n'),
    RULE_TOML.replace(HYPOTHESIS, 'hypothesis = "가 | 나"\n'),
    RULE_TOML.replace(HYPOTHESIS, 'hypothesis = "가\\n나"\n'),
    RULE_TOML.replace(HYPOTHESIS, "hypothesis = 3\n"),
    RULE_TOML.replace(HYPOTHESIS, 'hypothesis = "가 | 나"\n').replace("posthoc = false", "posthoc = true"),
], ids=["no hypothesis", "empty", "pipe", "newline", "not a string", "pipe in a post-hoc row"])
def test_a_row_ruled_before_measurement_without_a_valid_hypothesis_stops_the_table(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, rule: str
) -> None:
    # #15 S5: 측정 전에 규칙을 적은 줄(posthoc = false)은 작성자의 가설이 꼭 있어야 한다(빈 글은 없는 것으로 본다).
    # 가설이 있으면 사후 줄이어도 판정 표의 칸 하나에 들어가는 글(|와 줄바꿈이 없는 문자열)이어야 한다
    _experiments(tmp_path, monkeypatch, {
        "a.toml": 'name = "가"\nrun = "baseline.trec"\n',
        "b.toml": 'name = "나"\nrun = "reversed.trec"\nprevious = "eval/experiments/a.toml"\n' + rule,
    })
    with pytest.raises(SystemExit, match=r"eval/experiments/b\.toml.*hypothesis"):
        rows()
