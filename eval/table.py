"""결과 표: 실험 설정 파일마다 검색 결과 파일과 dev 정답에서 세 지표를 계산해 README의 결과 표를 다시 만든다.

실행: python -m eval.table   (make eval)
실험 설정 파일
    eval/experiments/의 TOML 파일 하나가 표의 한 줄이다(계획 원칙 2). 줄은 파일 이름의 순서로 놓는다.
    name은 줄 이름, run은 저장소 안의 검색 결과 파일, note는 비고다(없어도 된다).
    previous는 이 줄과 비교할 직전 줄, 곧 이 기법을 넣기 직전의 설정 파일의 저장소 안 경로다(계획 4.1절 13번).
    previous가 없는 설정 파일이 기준선이고, 꼭 하나여야 한다.
차이의 두 칸
    직전 줄과의 nDCG@10 차이와 기준선과의 nDCG@10 차이를 질의 단위 paired bootstrap의 95% 구간과 함께 적는다
    (eval/bootstrap.py, 계획 7절 검사 4). 차이는 이 줄 - 비교하는 줄이다. 기준선 줄의 두 칸은 비어 있다.
질의별 변화 표
    기준선이 아닌 줄마다, 직전 줄과 비교해 nDCG@10이 오른 질의, 내린 질의, 같은 질의의 수를 README의 별도 표에 쓴다.
    「직전 줄과의 차이」 칸과 같은 질의별 값 목록에서 센다. 차이의 절댓값이 SAME 이하이면 같은 질의다(이슈 #26).
읽는 파일
    실험 설정 파일, 검색 결과 파일, dev 정답, README.md. 모두 저장소 안의 파일이고 OpenSearch에는 묻지 않는다
    (계획 4.1절 12 · 15번).
"""

import tomllib
from collections.abc import Sequence
from typing import Any

from corpus.subset import REPO, read_qrels
from eval.bootstrap import Difference, paired_bootstrap
from eval.metrics import evaluate
from eval.run_file import read_run

EXPERIMENTS = REPO / "eval" / "experiments"
QRELS = REPO / "data" / "miracl-ko-dev" / "qrels.miracl-v1.0-ko-dev.tsv"
README = REPO / "README.md"
START = "<!-- make eval이 이 줄부터 「결과 표 끝」까지 다시 쓴다 -->"
END = "<!-- 결과 표 끝 -->"
COUNTS_START = "<!-- make eval이 이 줄부터 「질의별 변화 표 끝」까지 다시 쓴다 -->"
COUNTS_END = "<!-- 질의별 변화 표 끝 -->"
# 질의별 차이의 절댓값이 이 값 이하이면 「같은 질의」로 센다. 지표 코드와 공개 평가 도구의 허용 오차(eval/test_public_tool.py)와 같다
SAME = 1e-12

# (실험 설정 파일의 저장소 안 경로, 설정, 세 지표의 평균, {"previous" · "baseline": nDCG@10 차이와 95% 구간},
#  직전 줄과 비교해 nDCG@10이 오른 질의 · 내린 질의 · 같은 질의의 수)
# 기준선 줄의 넷째 칸은 빈 사전이고 마지막 칸은 None이다.
Row = tuple[str, dict[str, Any], dict[str, float], dict[str, Difference], tuple[int, int, int] | None]


def rows() -> list[Row]:
    """실험 설정 파일마다 한 줄을 파일 이름의 순서로 돌려준다."""
    qrels = read_qrels(QRELS)
    measured = []  # (설정 파일의 저장소 안 경로, 설정, 세 지표의 평균)
    ndcg = {}  # 설정 파일의 저장소 안 경로 → 질의 ID 순서로 놓은 질의별 nDCG@10. 두 줄의 같은 위치가 같은 질의다
    for file in sorted(EXPERIMENTS.glob("*.toml")):
        path = file.relative_to(REPO).as_posix()
        config = tomllib.loads(file.read_text(encoding="utf-8"))
        per_query, mean = evaluate(qrels, read_run(REPO / config["run"], qrels.keys()))
        ndcg[path] = [per_query[query]["ndcg@10"] for query in sorted(per_query)]
        measured.append((path, config, mean))
    baselines = [path for path, config, _ in measured if "previous" not in config]
    if len(baselines) != 1:
        raise SystemExit(f"previous가 없는 설정 파일(기준선)이 하나여야 하는데 {len(baselines)}개다: {baselines}")
    baseline = baselines[0]
    result: list[Row] = []
    for path, config, mean in measured:
        if path == baseline:
            result.append((path, config, mean, {}, None))
            continue
        previous = config["previous"]
        if previous not in ndcg or previous == path:
            raise SystemExit(f"{path}의 previous가 다른 설정 파일의 저장소 안 경로가 아니다: {previous}")
        differences = {
            "previous": paired_bootstrap(ndcg[path], ndcg[previous]),
            "baseline": paired_bootstrap(ndcg[path], ndcg[baseline]),
        }
        result.append((path, config, mean, differences, count_changes(ndcg[path], ndcg[previous])))
    return result


def count_changes(after: Sequence[float], before: Sequence[float]) -> tuple[int, int, int]:
    """질의별 값 두 목록(같은 질의를 같은 순서로 놓은 것)에서 오른 질의, 내린 질의, 같은 질의의 수를 센다."""
    diffs = [a - b for a, b in zip(after, before, strict=True)]
    return sum(d > SAME for d in diffs), sum(d < -SAME for d in diffs), sum(abs(d) <= SAME for d in diffs)


def _difference_cell(difference: Difference | None) -> str:
    if difference is None:
        return ""
    # 0으로 반올림되는 음수가 -0.0000으로 나오지 않도록, 반올림한 뒤 0.0을 더해 -0.0을 0.0으로 바꾼다
    mean, low, high = (f"{round(value, 4) + 0.0:+.4f}" for value in difference)
    return f"{mean} [{low}, {high}]"


def build_table(measured: list[Row]) -> str:
    lines = [
        "| 줄 | 설정 파일 | nDCG@10 | 직전 줄과의 차이 [95% 구간] | 기준선과의 차이 [95% 구간] "
        "| Recall@100 | MRR@10 | 비고 |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for path, config, mean, differences, _ in measured:
        lines.append(
            f"| {config['name']} | [`{path}`]({path}) | {mean['ndcg@10']:.4f} "
            f"| {_difference_cell(differences.get('previous'))} | {_difference_cell(differences.get('baseline'))} "
            f"| {mean['recall@100']:.4f} | {mean['mrr@10']:.4f} | {config.get('note', '')} |"
        )
    return "\n".join(lines) + "\n"


def build_counts_table(measured: list[Row]) -> str:
    names = {path: config["name"] for path, config, *_ in measured}
    lines = ["| 줄 | 직전 줄 | 오른 질의 | 내린 질의 | 같은 질의 |", "|---|---|---|---|---|"]
    for _, config, _, _, counts in measured:
        if counts is not None:
            up, down, same = counts
            lines.append(f"| {config['name']} | {names[config['previous']]} | {up} | {down} | {same} |")
    return "\n".join(lines) + "\n"


def with_table(readme: str, table: str, start_mark: str = START, end_mark: str = END) -> str:
    """README의 두 표시 사이를 표로 바꾼 글을 돌려준다."""
    before, start, rest = readme.partition(start_mark)
    _, end, after = rest.partition(end_mark)
    if not (start and end):
        raise SystemExit(f"README.md에 {start_mark}와 {end_mark}가 차례로 있어야 한다.")
    return f"{before}{start_mark}\n{table}{end_mark}{after}"


def with_tables(readme: str, measured: list[Row]) -> str:
    """README의 결과 표와 질의별 변화 표를 다시 쓴 글을 돌려준다."""
    readme = with_table(readme, build_table(measured))
    return with_table(readme, build_counts_table(measured), COUNTS_START, COUNTS_END)


def main() -> None:
    measured = rows()
    README.write_text(with_tables(README.read_text(encoding="utf-8"), measured), encoding="utf-8")
    print(build_table(measured), build_counts_table(measured), sep="\n", end="")


if __name__ == "__main__":
    main()
