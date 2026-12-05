"""작업 기록(docs/log.md)의 이슈 절마다 `make test`를 실행한 출력이 있는지 검사한다(이슈 #10의 회고).

절은 `##`와 `###` 머리글에서 끊는다. 코드 블록 안의 `# ` 주석에서 끊지 않으려고 `#` 하나짜리 머리글은 보지 않는다.
그 출력이 절을 마지막으로 고친 뒤의 것인지는 검사하지 못한다.
"""

import re

from corpus.subset import REPO


def issue_sections_without_test_run(log: str) -> list[str]:
    """`### 이슈 #`로 시작하는 절 가운데 `$ make test`로 시작하는 줄이 없는 절의 머리글을 돌려준다."""
    parts = re.split(r"(?m)^(#{2,3} .*)$", log)
    return [
        heading
        for heading, body in zip(parts[1::2], parts[2::2], strict=True)
        if heading.startswith("### 이슈 #") and not re.search(r"(?m)^\$ make test", body)
    ]


def test_issue_section_without_test_run_is_reported() -> None:
    log = (
        "### 이슈 #1: 가\n```\n# 주석\n$ make test typecheck\n```\n"
        "### 회고: 나\n검사 출력 없음\n"
        "### 이슈 #2: 다\n$ make eval\n"
        "## 2026-12-06\n$ make test\n"  # 다음 날짜의 출력은 앞 절의 것으로 세지 않는다
        "### 이슈 #3: 라\n$ make test\n"
    )
    assert issue_sections_without_test_run(log) == ["### 이슈 #2: 다"]


def test_every_issue_section_of_the_log_has_a_test_run() -> None:
    assert issue_sections_without_test_run((REPO / "docs" / "log.md").read_text(encoding="utf-8")) == []
