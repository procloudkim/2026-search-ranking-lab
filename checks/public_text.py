"""공개 글의 규칙(AGENTS.md)을 검사한다.

규칙
    개인 경로     홈 폴더 아래의 절대 경로. 홈 폴더 아래는 ~/로 적는다
    저장소 경로   이 저장소의 절대 경로. 명령 출력에서는 <저장소>로 바꾼다
    호스트 이름   이 PC의 이름. OpenSearch의 로그와 일부 응답에 들어 있다
    저장소 밖 낱말  ~/.cache/search-ranking-lab/checks/local-words.txt에 둔 낱말(한 줄에 정규식 하나).
                  파일이 없는 곳(CI, 새로 내려받은 곳)에서는 이 범주를 건너뛴다
    주장 경계     「운영」 「실사용자」 「프로덕션」 「대규모」
범위 (AGENTS.md가 규칙마다 정한 글의 종류)
    readme  README 파일         모든 규칙
    docs    docs/의 문서        주장 경계를 뺀 규칙
    issue   이슈의 본문과 댓글  모든 규칙
    commit  커밋 메시지         개인 경로, 저장소 경로, 호스트 이름
이 파일도 공개되므로, 이 PC의 저장소 경로와 호스트 이름은 적지 않고 실행할 때 알아낸다.

실행: python -m checks.public_text issue <파일>   (커밋 메시지는 .githooks/commit-msg가 같은 방법으로 검사한다)
"""

import re
import socket
import sys
from pathlib import Path

from corpus.subset import CACHE, REPO

LOCAL_WORDS = CACHE / "checks" / "local-words.txt"


def local_rule(path: Path) -> re.Pattern[str] | None:
    """path의 줄마다 있는 정규식을 하나로 묶는다. 파일이 없거나 빈 줄뿐이면 None이다."""
    if not path.exists():
        return None
    patterns = [line for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    # 줄마다 묶어서, 한 줄의 끝(예: 역슬래시)이 다음 줄과 이어져 다른 정규식이 되지 않게 한다
    return re.compile("|".join(f"(?:{pattern})" for pattern in patterns)) if patterns else None


_LOCAL = local_rule(LOCAL_WORDS)
_HOST = socket.gethostname()
# 이름이 짧거나 흔하면 아무 글에나 맞으므로 그때는 Windows의 기본 이름 형식만 본다
HOST_CHECKED = len(_HOST) >= 6 and _HOST != "localhost"
RULES = {
    "개인 경로": re.compile(r"/home/[\w.-]+|/Users/[\w.-]+|[A-Za-z]:\\Users\\"),
    "저장소 경로": re.compile(re.escape(str(REPO))),
    "호스트 이름": re.compile(r"DESKTOP-[A-Z0-9]{7}" + (f"|{re.escape(_HOST)}" if HOST_CHECKED else "")),
    "주장 경계": re.compile(r"운영|실사용자|프로덕션|대규모"),
} | ({"저장소 밖 낱말": _LOCAL} if _LOCAL else {})
SCOPES = {
    "readme": list(RULES),
    "docs": [rule for rule in RULES if rule != "주장 경계"],
    "issue": list(RULES),
    "commit": ["개인 경로", "저장소 경로", "호스트 이름"],
}


def find_violations(text: str, scope: str) -> list[tuple[int, str, str]]:
    """(줄 번호, 규칙, 맞은 글자)의 목록을 돌려준다."""
    return [
        (number, rule, match.group())
        for number, line in enumerate(text.splitlines(), start=1)
        for rule in SCOPES[scope]
        for match in RULES[rule].finditer(line)
    ]


def repo_violations() -> list[str]:
    """저장소 안의 README 파일과 docs/의 문서를 검사한다."""
    readmes = [path for folder in REPO.iterdir() if folder.is_dir() and not folder.name.startswith(".")
               for path in folder.rglob("README.md")]
    if (REPO / "README.md").exists():
        readmes.append(REPO / "README.md")
    files = [(path, "readme") for path in readmes] + [(path, "docs") for path in (REPO / "docs").rglob("*.md")]
    return [
        f"{path.relative_to(REPO)}:{number}: {rule} {found!r}"
        for path, scope in files
        for number, rule, found in find_violations(path.read_text(encoding="utf-8"), scope)
    ]


def main(scope: str, path: Path) -> None:
    lines = path.read_text(encoding="utf-8").splitlines()
    if scope == "commit":  # git은 #으로 시작하는 줄을 커밋 메시지에서 지운다
        lines = [line for line in lines if not line.startswith("#")]
    violations = find_violations("\n".join(lines), scope)
    for number, rule, found in violations:
        print(f"{path.name}:{number}: {rule} {found!r}")
    if violations:
        raise SystemExit(1)


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]))
