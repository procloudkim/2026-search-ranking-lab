"""작업 기록에 옮길 명령과 출력의 코드 블록을 만드는 도구(checks/log_block.py)의 검사."""

import os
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


def test_fence_is_longer_than_any_backtick_run_and_secret_env_values_are_masked() -> None:
    # 출력의 ``` 줄이 블록을 닫지 않게 울타리를 더 길게 하고, 이름이 비밀값을 뜻하는 환경 변수의 값은 가린다.
    # 해시처럼 긴 문자열은 비밀값이 아니므로 그대로 둔다
    # URL의 사용자 정보(사용자:비밀번호@)도 가린다
    sha = "a" * 64
    # 콜론이 없는 토큰(https://토큰@호스트)과, 비밀번호 안의 @도 가린다. 경로 뒤의 @는 사용자 정보가 아니다
    urls = "https://u:p4@ss@example.org/x https://ghp_abc123@github.com/r https://example.org/a@b"
    command = f"printf '```\\n````\\n%s\\n%s\\n' \"$LAB_TOKEN\" \"$DB_PASSWD\"; echo {sha} {urls}"
    done = subprocess.run(
        [sys.executable, "-m", "checks.log_block", command],
        cwd=REPO, capture_output=True, text=True,
        env={**os.environ, "LAB_TOKEN": "s3cr3t-value-123", "DB_PASSWD": "hunter2-hunter2"},
    )
    assert done.returncode == 0
    masked = "https://<비밀값>@example.org/x https://<비밀값>@github.com/r https://example.org/a@b"
    assert done.stdout == (
        "`````\n"
        f"$ printf '```\\n````\\n%s\\n%s\\n' \"$LAB_TOKEN\" \"$DB_PASSWD\"; echo {sha} {masked}\n"
        f"```\n````\n<비밀값>\n<비밀값>\n{sha} {masked}\n"
        "`````\n"
    )
