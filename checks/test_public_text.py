"""공개 글의 규칙(AGENTS.md)을 검사하는 코드의 검사."""

import re
import socket
from pathlib import Path

import pytest

from checks.public_text import HOST_CHECKED, find_violations, local_rule, repo_violations
from corpus.subset import REPO


@pytest.mark.parametrize(
    ("scope", "text", "rule"),
    [
        ("docs", "출력: /home/someone/.cache/x", "개인 경로"),
        ("docs", r"C:\Users\someone\Documents", "개인 경로"),
        ("commit", "노드 DESKTOP-ABC1234에서 실행했다", "호스트 이름"),
        ("readme", "대규모 데이터", "주장 경계"),
        ("issue", "실사용자 지표", "주장 경계"),
    ],
)
def test_find_violations_finds_each_rule(scope: str, text: str, rule: str) -> None:
    assert [found for _, found, _ in find_violations(text, scope)] == [rule]


def test_find_violations_finds_the_repository_path() -> None:
    # 저장소가 홈 폴더 아래에 있으면 개인 경로에도 맞는다(GitHub Actions의 작업 폴더가 그렇다)
    assert "저장소 경로" in [rule for _, rule, _ in find_violations(f"{REPO}/docs/log.md", "docs")]


@pytest.mark.skipif(not HOST_CHECKED, reason="이름이 짧거나 localhost여서 규칙이 이 이름을 보지 않는다")
def test_find_violations_finds_this_hosts_name() -> None:
    assert [rule for _, rule, _ in find_violations(socket.gethostname(), "commit")] == ["호스트 이름"]


def test_find_violations_applies_each_rule_only_where_agents_md_does() -> None:
    # docs/에는 주장 경계의 낱말을 쓸 수 있다(계획 원칙 8이 그 낱말을 인용한다).
    assert find_violations("「운영」 「대규모」라는 낱말", "docs") == []
    # 커밋 메시지는 경로와 호스트 이름만 본다.
    assert find_violations("대규모", "commit") == []
    # 홈 폴더 아래는 ~/로 적으면 된다.
    assert find_violations("~/.cache/search-ranking-lab/", "issue") == []


def test_local_rule_joins_the_lines_of_the_file_outside_the_repository(tmp_path: Path) -> None:
    # 저장소 밖 낱말: 낱말 목록은 저장소에 두지 않으므로 이 검사는 중립 낱말을 쓴다
    words = tmp_path / "local-words.txt"
    assert local_rule(words) is None  # 파일이 없는 곳(CI, 새로 내려받은 곳)에서는 범주를 만들지 않는다
    words.write_text("가나다\n\n(?i:abc)\n", encoding="utf-8")
    rule = local_rule(words)
    assert rule is not None and [match.group() for match in rule.finditer("가나다 ABC 라마")] == ["가나다", "ABC"]
    words.write_text("\n", encoding="utf-8")
    assert local_rule(words) is None  # 빈 파일이 모든 글에 맞는 빈 정규식이 되지 않게 한다
    # 끝이 역슬래시인 줄이 다음 줄과 이어져 다른 정규식이 되지 않고, 오류로 멈춘다
    words.write_text("가나다\\\n라마\n", encoding="utf-8")
    with pytest.raises(re.error):
        local_rule(words)


def test_repository_readme_and_docs_follow_the_rules() -> None:
    assert repo_violations() == []
