"""결과 표(make eval)의 검사: 계획 7절 검사 2 · 3과 이슈 #6의 완료 조건."""

import json
import os
import subprocess
import sys
import tomllib
from typing import Any

from corpus.subset import REPO
from eval.table import END, EXPERIMENTS, README, START, build_table, rows, with_table

# 새 프로세스에서 표의 값을 계산하고, 계산하는 동안 연 파일과 연결한 주소를 감사 훅으로 모아 함께 낸다.
# 훅은 모듈을 불러온 뒤에 걸어서, Python과 패키지의 파일을 읽는 것은 세지 않는다.
CHILD = """
import json, sys
from eval.table import rows
events = []
sys.addaudithook(lambda event, args: events.append([event, str(args[0] if event == "open" else args[1])])
                 if event in ("open", "socket.connect") else None)
print(json.dumps({"rows": rows(), "events": events}, ensure_ascii=False))
"""


def test_readme_has_the_table_that_make_eval_makes() -> None:
    # 검사 2: 저장소 안의 산출물에서 다시 만든 표가 README의 표와 같다. 검색 결과 파일을 바꾸고 make eval을 잊으면 실패한다.
    readme = README.read_text(encoding="utf-8")
    assert with_table(readme, build_table(rows())) == readme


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
    # 이슈 #6의 완료 조건 1: 계산하는 동안 OpenSearch에 연결하지 않고, 저장소 밖의 파일을 읽지 않는다.
    assert [address for event, address in first["events"] if event == "socket.connect"] == []
    opened = [REPO / path for event, path in first["events"] if event == "open"]  # 자식의 작업 폴더가 REPO다
    assert opened, "감사 훅이 연 파일을 하나도 세지 않았다"
    assert [path for path in opened if not path.resolve().is_relative_to(REPO)] == []
