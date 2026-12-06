"""작업 기록(docs/log.md)에 옮길 명령과 출력의 코드 블록을 만든다(CODING_STANDARDS.md 「명령 출력 옮기기」).

실행: uv run python -m checks.log_block [--tmp <임시 폴더>] '<명령>' >> docs/log.md
명령을 bash로 실행하고, 「$ 명령」 줄과 표준 출력 · 표준 오류를 합친 출력을 코드 블록 하나로 낸다.
저장소 경로는 <저장소>, --tmp로 준 폴더는 <임시 폴더>, 홈 폴더는 ~로 바꾸고, 그 밖의 출력은 그대로 둔다.
실패한 명령의 출력도 기록하므로 블록은 늘 내고, 종료 코드는 명령의 것을 돌려준다.
"""

import argparse
import re
import subprocess
import sys
from pathlib import Path

from corpus.subset import REPO


def block(command: str, output: str, tmp: Path | None) -> str:
    text = f"$ {command}\n{output}"
    # 임시 폴더가 홈 폴더 아래일 수 있으므로 홈 폴더를 마지막에 바꾼다
    for path, mark in [(REPO, "<저장소>"), *([(tmp, "<임시 폴더>")] if tmp else []), (Path.home(), "~")]:
        text = re.sub(re.escape(str(path)) + r"(?![\w.-])", mark, text)
    return f"```\n{text.rstrip(chr(10))}\n```\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--tmp", type=Path, help="<임시 폴더>로 바꿀 폴더")
    parser.add_argument("command", help="bash로 실행할 명령")
    args = parser.parse_args()
    done = subprocess.run(
        ["bash", "-c", args.command], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace"
    )
    sys.stdout.write(block(args.command, done.stdout, args.tmp.resolve() if args.tmp else None))
    return done.returncode


if __name__ == "__main__":
    sys.exit(main())
