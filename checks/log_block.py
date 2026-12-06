"""작업 기록(docs/log.md)에 옮길 명령과 출력의 코드 블록을 만든다(CODING_STANDARDS.md 「명령 출력 옮기기」).

실행: uv run python -m checks.log_block [--tmp <임시 폴더>] '<명령>' >> docs/log.md
명령을 bash로 실행하고, 「$ 명령」 줄과 표준 출력 · 표준 오류를 합친 출력을 코드 블록 하나로 낸다.
저장소 경로는 <저장소>, --tmp로 준 폴더는 <임시 폴더>, 홈 폴더는 ~로 바꾸고, 그 밖의 출력은 그대로 둔다.
이름에 KEY · TOKEN · SECRET · PASS · CRED · AUTH가 들어간 환경 변수의 값(8자 이상)과 URL의 사용자 정보(호스트 앞의 @까지)는
<비밀값>으로 가린다. 해시는 가리지 않는다. 가리는 것은 글자 그대로의 값뿐이다(인코딩한 값은 가리지 못한다). 그래서 이 출력은
정화된 산출물이 아니고, 작업 기록에 넣기 전에 읽어 본다.
코드 블록의 울타리는 출력 안의 가장 긴 백틱 줄보다 길게 해, 출력이 블록을 닫지 못하게 한다.
실패한 명령의 출력도 기록하므로 블록은 늘 내고, 종료 코드는 명령의 것을 돌려준다.
"""

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

from corpus.subset import REPO


SECRET_NAME = re.compile(r"KEY|TOKEN|SECRET|PASS|CRED|AUTH", re.IGNORECASE)
# URL에서 호스트 앞의 마지막 @까지(사용자, 비밀번호, 토큰). 경로 뒤의 @는 맞지 않는다
URL_USERINFO = re.compile(r"(?<=://)[^/\s]*(?=@[^/@\s]*(?:[/\s]|$))")


def block(command: str, output: str, tmp: Path | None) -> str:
    text = f"$ {command}\n{output}"
    for name, value in os.environ.items():
        if SECRET_NAME.search(name) and len(value) >= 8:
            text = text.replace(value, "<비밀값>")
    text = URL_USERINFO.sub("<비밀값>", text)
    # 임시 폴더가 홈 폴더 아래일 수 있으므로 홈 폴더를 마지막에 바꾼다
    for path, mark in [(REPO, "<저장소>"), *([(tmp, "<임시 폴더>")] if tmp else []), (Path.home(), "~")]:
        text = re.sub(re.escape(str(path)) + r"(?![\w.-])", mark, text)
    fence = "`" * max(3, 1 + max((len(run) for run in re.findall(r"`+", text)), default=0))
    return f"{fence}\n{text.rstrip(chr(10))}\n{fence}\n"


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
