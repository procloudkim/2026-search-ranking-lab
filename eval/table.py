"""결과 표: 실험 설정 파일마다 검색 결과 파일과 dev 정답에서 세 지표를 계산해 README의 결과 표를 다시 만든다.

실행: python -m eval.table   (make eval)
실험 설정 파일
    eval/experiments/의 TOML 파일 하나가 표의 한 줄이다(계획 원칙 2). 줄은 파일 이름의 순서로 놓는다.
    name은 줄 이름, run은 저장소 안의 검색 결과 파일, note는 비고다(없어도 된다).
읽는 파일
    실험 설정 파일, 검색 결과 파일, dev 정답, README.md. 모두 저장소 안의 파일이고 OpenSearch에는 묻지 않는다
    (계획 4.1절 12 · 15번).
"""

import tomllib
from typing import Any

from corpus.subset import REPO, read_qrels
from eval.metrics import evaluate
from eval.run_file import read_run

EXPERIMENTS = REPO / "eval" / "experiments"
QRELS = REPO / "data" / "miracl-ko-dev" / "qrels.miracl-v1.0-ko-dev.tsv"
README = REPO / "README.md"
START = "<!-- make eval이 이 줄부터 「결과 표 끝」까지 다시 쓴다 -->"
END = "<!-- 결과 표 끝 -->"

# (실험 설정 파일의 저장소 안 경로, 설정, 세 지표의 평균)
Row = tuple[str, dict[str, Any], dict[str, float]]


def rows() -> list[Row]:
    """실험 설정 파일마다 한 줄을 파일 이름의 순서로 돌려준다."""
    qrels = read_qrels(QRELS)
    result = []
    for path in sorted(EXPERIMENTS.glob("*.toml")):
        config = tomllib.loads(path.read_text(encoding="utf-8"))
        _, mean = evaluate(qrels, read_run(REPO / config["run"], qrels.keys()))
        result.append((path.relative_to(REPO).as_posix(), config, mean))
    return result


def build_table(measured: list[Row]) -> str:
    lines = ["| 줄 | 설정 파일 | nDCG@10 | Recall@100 | MRR@10 | 비고 |", "|---|---|---|---|---|---|"]
    for path, config, mean in measured:
        lines.append(
            f"| {config['name']} | [`{path}`]({path}) | {mean['ndcg@10']:.4f} | {mean['recall@100']:.4f} "
            f"| {mean['mrr@10']:.4f} | {config.get('note', '')} |"
        )
    return "\n".join(lines) + "\n"


def with_table(readme: str, table: str) -> str:
    """README의 두 표시 사이를 표로 바꾼 글을 돌려준다."""
    before, start, rest = readme.partition(START)
    _, end, after = rest.partition(END)
    if not (start and end):
        raise SystemExit(f"README.md에 {START}와 {END}가 차례로 있어야 한다.")
    return f"{before}{START}\n{table}{END}{after}"


def main() -> None:
    table = build_table(rows())
    README.write_text(with_table(README.read_text(encoding="utf-8"), table), encoding="utf-8")
    print(table, end="")


if __name__ == "__main__":
    main()
