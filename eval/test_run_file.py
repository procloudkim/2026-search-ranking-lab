"""검색 결과 파일(TREC 형식)을 쓰고 읽는 함수의 검사."""

from pathlib import Path

import pytest

from eval.run_file import format_run, read_run

QUERIES = {"2", "4", "1202"}


def _write(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "run.trec"
    path.write_text(text, encoding="utf-8")
    return path


def test_read_run_returns_passages_in_rank_order_for_each_query(tmp_path: Path) -> None:
    path = _write(
        tmp_path,
        "2 Q0 317339#6 1 3 baseline\n"
        "2 Q0 5#0 2 2 baseline\n"
        "2 Q0 5#1 3 1 baseline\n"
        "4 Q0 9#0 1 1 baseline\n",
    )

    assert read_run(path, QUERIES) == {"2": ["317339#6", "5#0", "5#1"], "4": ["9#0"]}


@pytest.mark.parametrize(
    ("text", "message"),
    [
        pytest.param(
            "2 Q0 5#0 1 2 baseline\n2 Q0 5#0 2 1 baseline\n",
            "한 질의에 같은 문단이 두 번 있다",
            id="중복 문단",
        ),
        pytest.param(
            "3 Q0 5#0 1 1 baseline\n",
            "판정에 없는 질의 ID",
            id="판정에 없는 질의",
        ),
        pytest.param(
            "2 Q0 5#0 2 2 baseline\n2 Q0 5#1 1 1 baseline\n",
            "순위 칸이 줄 순서와 다르다",
            id="순위 칸과 줄 순서",
        ),
        pytest.param(
            "2 Q0 5#0 1 1 baseline\n2 Q0 5#1 2 1 baseline\n",
            "점수가 순위대로 줄어들지 않는다",
            id="같은 점수",
        ),
        pytest.param(
            "2 Q0 5#0 1 1 baseline\n2 Q0 5#1 2 2 baseline\n",
            "점수가 순위대로 줄어들지 않는다",
            id="늘어나는 점수",
        ),
    ],
)
def test_read_run_rejects(tmp_path: Path, text: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        read_run(_write(tmp_path, text), QUERIES)


def test_format_run_writes_a_line_per_passage_with_a_score_that_falls_with_rank() -> None:
    run = {"2": ["317339#6", "5#0", "5#1"], "1202": [], "4": ["9#0"]}

    # 줄: 질의 ID, Q0, 문단 ID, 순위, 점수, 태그. 점수는 결과 수 - 순위 + 1이다.
    # 결과가 없는 질의(1202)는 줄이 없다.
    assert format_run(run, "baseline") == (
        "2 Q0 317339#6 1 3 baseline\n"
        "2 Q0 5#0 2 2 baseline\n"
        "2 Q0 5#1 3 1 baseline\n"
        "4 Q0 9#0 1 1 baseline\n"
    )
