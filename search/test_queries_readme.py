"""queries/README.md에 적힌 파일 목록과 실제 파일 목록을 대조한다(계획 7절 검사 6).

색인 문서는 표의 첫 칸에 `queries/` 기준의 경로를 백틱으로 적는다.
"""

import re
from pathlib import Path


def compare_readme_with_files(queries_dir: Path) -> tuple[set[str], set[str]]:
    """(색인 문서에 적지 않은 파일, 적혀 있지만 없는 파일)을 돌려준다."""
    readme = (queries_dir / "README.md").read_text(encoding="utf-8")
    listed = set(re.findall(r"^\| `([^`]+)` \|", readme, flags=re.MULTILINE))
    actual = {
        path.relative_to(queries_dir).as_posix()
        for path in queries_dir.rglob("*")
        if path.is_file()
    } - {"README.md"}  # 색인 문서 자신만 뺀다. 하위 폴더의 README.md는 적어야 한다.
    return actual - listed, listed - actual


def test_file_not_listed_in_readme_is_reported(tmp_path: Path) -> None:
    (tmp_path / "README.md").write_text("| `a.json` | 설명 | 0단계 |\n", encoding="utf-8")
    (tmp_path / "a.json").write_text("{}")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "b.json").write_text("{}")
    (tmp_path / "sub" / "README.md").write_text("하위 폴더의 문서")

    unlisted, missing = compare_readme_with_files(tmp_path)

    assert unlisted == {"sub/b.json", "sub/README.md"}
    assert missing == set()


def test_listed_file_that_does_not_exist_is_reported(tmp_path: Path) -> None:
    readme = "| `a.json` | 설명 | 0단계 |\n| `gone.json` | 설명 | 0단계 |\n"
    (tmp_path / "README.md").write_text(readme, encoding="utf-8")
    (tmp_path / "a.json").write_text("{}")

    unlisted, missing = compare_readme_with_files(tmp_path)

    assert unlisted == set()
    assert missing == {"gone.json"}


def test_queries_readme_matches_actual_files() -> None:
    queries_dir = Path(__file__).resolve().parent.parent / "queries"

    assert compare_readme_with_files(queries_dir) == (set(), set())
