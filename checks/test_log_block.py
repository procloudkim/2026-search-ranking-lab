"""작업 기록에 옮길 명령과 출력의 코드 블록을 만드는 도구(checks/log_block.py)의 검사."""

import subprocess
import sys
from pathlib import Path

from corpus.subset import REPO


def test_block_has_the_command_and_its_output_with_paths_replaced(tmp_path: Path) -> None:
    home = str(Path.home())
    command = f"echo {REPO}/a; echo {tmp_path}/b; echo {home}/c; echo {home}x/d; echo 오류 >&2; exit 3"
    done = subprocess.run(
        [sys.executable, "-m", "checks.log_block", "--tmp", str(tmp_path), command],
        cwd=REPO, capture_output=True, text=True,
    )
    # 명령의 종료 코드를 그대로 돌려주고, 실패한 출력도 블록으로 낸다
    assert done.returncode == 3
    # 홈 폴더 이름으로 시작하는 다른 경로({home}x)는 바꾸지 않는다
    assert done.stdout == (
        "```\n"
        f"$ echo <저장소>/a; echo <임시 폴더>/b; echo ~/c; echo {home}x/d; echo 오류 >&2; exit 3\n"
        f"<저장소>/a\n<임시 폴더>/b\n~/c\n{home}x/d\n오류\n"
        "```\n"
    )
