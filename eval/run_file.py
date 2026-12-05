"""검색 결과 파일: TREC 형식으로 쓰고 읽는다.

줄 형식
    질의 ID, Q0, 문단 ID, 순위, 점수, 태그를 공백 하나로 나눈다. 한 질의의 줄은 순위 순서로 놓는다.
점수 칸
    BM25 점수가 아니라 순위로 만든 값(그 질의의 결과 수 - 순위 + 1)을 적는다.
    공개 평가 도구는 점수가 같은 문단의 순서를 지표마다 다르게 정하므로(docs/log.md의 이슈 #2 기록),
    점수가 순위대로 줄어들어야 도구가 파일의 순서를 그대로 쓴다(docs/00-PLAN.md 4.1절 22번).
결과가 없는 질의
    TREC 형식에는 그런 질의를 적을 줄이 없다. 지표 코드와 공개 평가 도구는 모두 그 질의를 0으로 센다.
"""

from collections.abc import Collection, Mapping, Sequence
from pathlib import Path


def read_run(path: Path, queries: Collection[str]) -> dict[str, list[str]]:
    """검색 결과 파일을 {질의 ID: 순위 순서의 문단 ID 목록}으로 읽는다."""
    run: dict[str, list[str]] = {}
    last_score: dict[str, float] = {}
    with path.open(encoding="utf-8") as lines:
        for line in lines:
            query, _, passage, rank, score, _ = line.split()
            if query not in queries:
                raise ValueError(f"판정에 없는 질의 ID: {line.strip()}")
            ranking = run.setdefault(query, [])
            if passage in ranking:
                raise ValueError(f"한 질의에 같은 문단이 두 번 있다: {line.strip()}")
            if int(rank) != len(ranking) + 1:
                raise ValueError(f"순위 칸이 줄 순서와 다르다: {line.strip()}")
            # 같은 점수가 있으면 공개 평가 도구가 파일과 다른 순서로 읽을 수 있다
            if query in last_score and float(score) >= last_score[query]:
                raise ValueError(f"점수가 순위대로 줄어들지 않는다: {line.strip()}")
            last_score[query] = float(score)
            ranking.append(passage)
    return run


def format_run(run: Mapping[str, Sequence[str]], tag: str) -> str:
    """{질의 ID: 순위 순서의 문단 ID 목록}을 TREC 형식의 줄로 바꾼다."""
    lines = []
    for query, ranking in run.items():
        for rank, passage in enumerate(ranking, start=1):
            lines.append(f"{query} Q0 {passage} {rank} {len(ranking) - rank + 1} {tag}\n")
    return "".join(lines)
