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
판정 표
    기준선이 아닌 줄마다, 그 설정 파일의 [rule]로 직전 줄(A)과 그 줄(B)을 판정해 README의 별도 표에 쓴다(계획 원칙 11, 이슈 #28).
    [rule]의 칸: primary(주된 지표), watch(함께 지켜볼 지표. 둘 다 METRICS의 열쇠), same(「같음」의 허용 폭),
    adopt(채택의 문턱), watch_drop(지켜볼 지표가 내려도 되는 폭), posthoc(측정한 뒤에 적은 규칙이면 true).
    숫자는 줄마다 그 티켓에서 승인하므로 이 파일에 기본값을 두지 않는다. 칸이 빠지거나 더 있으면 멈춘다.
    두 지표의 차이와 95% 구간은 「직전 줄과의 차이」 칸과 같은 방법(eval/bootstrap.py)으로 내고, 판정은 verdict가 한다.
    지켜볼 지표가 오른 · 내린 · 같은 질의의 수도 질의별 변화 표와 같은 방법(count_changes)으로 센다.
    마지막 칸은 설정 파일의 맨 위 칸 hypothesis(작성자의 가설)다. posthoc = false인 줄은 가설이 꼭 있어야 하고(이슈 #15),
    가설은 표의 칸 하나에 들어가도록 비어 있지 않고 |와 줄바꿈이 없어야 한다. 가설이 없는 사후 줄의 칸은 비어 있다.
읽는 파일
    실험 설정 파일, 검색 결과 파일, dev 정답, README.md. 모두 저장소 안의 파일이고 OpenSearch에는 묻지 않는다
    (계획 4.1절 12 · 15번).
"""

import tomllib
from collections.abc import Mapping, Sequence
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
VERDICTS_START = "<!-- make eval이 이 줄부터 「판정 표 끝」까지 다시 쓴다 -->"
VERDICTS_END = "<!-- 판정 표 끝 -->"
# 지표 코드(eval/metrics.py)의 이름 → 표에 쓰는 이름. 판정 규칙의 primary와 watch는 이 열쇠 가운데 하나다
METRICS = {"ndcg@10": "nDCG@10", "recall@100": "Recall@100", "mrr@10": "MRR@10"}
RULE_FIELDS = {"primary", "watch", "same", "adopt", "watch_drop", "posthoc"}
# 질의별 차이의 절댓값이 이 값 이하이면 「같은 질의」로 센다. 지표 코드와 공개 평가 도구의 허용 오차(eval/test_public_tool.py)와 같다
SAME = 1e-12

# (판정, 주된 지표의 차이와 95% 구간, 지켜볼 지표의 차이와 95% 구간, 지켜볼 지표가 오른 질의 · 내린 질의 · 같은 질의의 수)
Judgment = tuple[str, Difference, Difference, tuple[int, int, int]]
# (실험 설정 파일의 저장소 안 경로, 설정, 세 지표의 평균, {"previous" · "baseline": nDCG@10 차이와 95% 구간},
#  직전 줄과 비교해 nDCG@10이 오른 질의 · 내린 질의 · 같은 질의의 수, 판정)
# 기준선 줄의 넷째 칸은 빈 사전이고 마지막 두 칸은 None이다.
Row = tuple[
    str, dict[str, Any], dict[str, float], dict[str, Difference], tuple[int, int, int] | None, Judgment | None
]


def rows() -> list[Row]:
    """실험 설정 파일마다 한 줄을 파일 이름의 순서로 돌려준다."""
    qrels = read_qrels(QRELS)
    measured = []  # (설정 파일의 저장소 안 경로, 설정, 세 지표의 평균)
    # 설정 파일의 저장소 안 경로 → 지표 → 질의 ID 순서로 놓은 질의별 값. 두 줄의 같은 위치가 같은 질의다
    values: dict[str, dict[str, list[float]]] = {}
    for file in sorted(EXPERIMENTS.glob("*.toml")):
        path = file.relative_to(REPO).as_posix()
        config = tomllib.loads(file.read_text(encoding="utf-8"))
        per_query, mean = evaluate(qrels, read_run(REPO / config["run"], qrels.keys()))
        values[path] = {metric: [per_query[query][metric] for query in sorted(per_query)] for metric in METRICS}
        measured.append((path, config, mean))
    baselines = [path for path, config, _ in measured if "previous" not in config]
    if len(baselines) != 1:
        raise SystemExit(f"previous가 없는 설정 파일(기준선)이 하나여야 하는데 {len(baselines)}개다: {baselines}")
    baseline = baselines[0]
    result: list[Row] = []
    for path, config, mean in measured:
        if path == baseline:
            result.append((path, config, mean, {}, None, None))
            continue
        previous = config["previous"]
        if previous not in values or previous == path:
            raise SystemExit(f"{path}의 previous가 다른 설정 파일의 저장소 안 경로가 아니다: {previous}")
        after, before = values[path], values[previous]
        differences = {
            "previous": paired_bootstrap(after["ndcg@10"], before["ndcg@10"]),
            "baseline": paired_bootstrap(after["ndcg@10"], values[baseline]["ndcg@10"]),
        }
        rule = _rule(path, config)
        _check_hypothesis(path, config, rule)
        primary = paired_bootstrap(after[rule["primary"]], before[rule["primary"]])
        watch = paired_bootstrap(after[rule["watch"]], before[rule["watch"]])
        judgment = (verdict(primary, watch, rule), primary, watch, count_changes(after[rule["watch"]], before[rule["watch"]]))
        result.append((path, config, mean, differences, count_changes(after["ndcg@10"], before["ndcg@10"]), judgment))
    return result


def _check_hypothesis(path: str, config: Mapping[str, Any], rule: Mapping[str, Any]) -> None:
    """측정 전 줄의 가설이 없거나, 가설이 판정 표의 칸 하나에 들어가지 않으면 멈춘다."""
    hypothesis = config.get("hypothesis")
    if hypothesis is None and rule["posthoc"]:
        return
    if not (isinstance(hypothesis, str) and hypothesis.strip() and not set(hypothesis) & set("|\r\n")):
        raise SystemExit(
            f"{path}의 hypothesis는 posthoc = false인 줄에 꼭 있어야 하고, 비어 있지 않으며 |와 줄바꿈이 없는 글이어야 한다: {hypothesis!r}"
        )


def _rule(path: str, config: Mapping[str, Any]) -> dict[str, Any]:
    """설정 파일의 판정 규칙. 칸이 빠지거나 더 있거나 값이 맞지 않으면 멈춘다."""
    rule = config.get("rule")
    if not (
        isinstance(rule, dict) and rule.keys() == RULE_FIELDS
        and rule["primary"] in METRICS and rule["watch"] in METRICS
        and all(type(rule[field]) in (int, float) and rule[field] >= 0 for field in ("same", "adopt", "watch_drop"))
        and isinstance(rule["posthoc"], bool)
    ):
        raise SystemExit(
            f"{path}의 판정 규칙 [rule]은 {sorted(RULE_FIELDS)}의 칸을 꼭 가져야 한다. primary와 watch는 {list(METRICS)} 가운데 하나, "
            f"same · adopt · watch_drop은 0 이상의 수, posthoc은 true나 false다: {rule}"
        )
    return rule


def count_changes(after: Sequence[float], before: Sequence[float]) -> tuple[int, int, int]:
    """질의별 값 두 목록(같은 질의를 같은 순서로 놓은 것)에서 오른 질의, 내린 질의, 같은 질의의 수를 센다."""
    diffs = [a - b for a, b in zip(after, before, strict=True)]
    return sum(d > SAME for d in diffs), sum(d < -SAME for d in diffs), sum(abs(d) <= SAME for d in diffs)


def verdict(primary: Difference, watch: Difference, rule: Mapping[str, Any]) -> str:
    """주된 지표와 지켜볼 지표의 차이(반올림하기 전의 값)를 판정 규칙으로 판정한다(이슈 #28의 검사 지점).

    위에서부터 처음 맞는 것이 판정이다. 같음은 경계에 닿아도 같음이고, 나머지는 닿기만 하면 해당하지 않는다.
    """
    _, low, high = primary
    if watch[0] < -rule["watch_drop"]:
        found = "지켜볼 지표 내림"
    elif -rule["same"] <= low and high <= rule["same"]:
        found = "같음"
    elif low > rule["adopt"]:
        found = "채택"
    elif high < -rule["adopt"]:
        found = "기각"
    else:
        found = "보류"
    return f"{found} (사후)" if rule["posthoc"] else found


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
    for path, config, mean, differences, *_ in measured:
        lines.append(
            f"| {config['name']} | [`{path}`]({path}) | {mean['ndcg@10']:.4f} "
            f"| {_difference_cell(differences.get('previous'))} | {_difference_cell(differences.get('baseline'))} "
            f"| {mean['recall@100']:.4f} | {mean['mrr@10']:.4f} | {config.get('note', '')} |"
        )
    return "\n".join(lines) + "\n"


def build_counts_table(measured: list[Row]) -> str:
    names = {path: config["name"] for path, config, *_ in measured}
    lines = ["| 줄 | 직전 줄 | 오른 질의 | 내린 질의 | 같은 질의 |", "|---|---|---|---|---|"]
    for _, config, _, _, counts, _ in measured:
        if counts is not None:
            up, down, same = counts
            lines.append(f"| {config['name']} | {names[config['previous']]} | {up} | {down} | {same} |")
    return "\n".join(lines) + "\n"


def build_verdict_table(measured: list[Row]) -> str:
    names = {path: config["name"] for path, config, *_ in measured}
    lines = [
        "| 줄 | 직전 줄 | 판정 | 판정 규칙 | 주된 지표의 차이 [95% 구간] | 지켜볼 지표의 차이 [95% 구간] "
        "| 지켜볼 지표가 오른 질의 | 지켜볼 지표가 내린 질의 | 지켜볼 지표가 같은 질의 | 가설 |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for _, config, _, _, _, judgment in measured:
        if judgment is None:
            continue
        found, primary, watch, (up, down, same) = judgment
        rule = config["rule"]
        lines.append(
            f"| {config['name']} | {names[config['previous']]} | {found} "
            f"| 같음 ±{rule['same']:g} · 채택 하한 > {rule['adopt']:g} · 기각 상한 < {0.0 - rule['adopt']:g} "
            f"· 지켜볼 지표 평균 차이 ≥ {0.0 - rule['watch_drop']:g} "
            f"| {METRICS[rule['primary']]} {_difference_cell(primary)} | {METRICS[rule['watch']]} {_difference_cell(watch)} "
            f"| {up} | {down} | {same} | {config.get('hypothesis', '')} |"
        )
    return "\n".join(lines) + "\n"


def with_table(readme: str, table: str, start_mark: str = START, end_mark: str = END) -> str:
    """README의 두 표시 사이를 표로 바꾼 글을 돌려준다."""
    before, start, rest = readme.partition(start_mark)
    _, end, after = rest.partition(end_mark)
    if not (start and end):
        raise SystemExit(f"README.md에 {start_mark}와 {end_mark}가 차례로 있어야 한다.")
    return f"{before}{start_mark}\n{table}{end_mark}{after}"


def with_tables(readme: str, measured: list[Row]) -> str:
    """README의 결과 표, 질의별 변화 표, 판정 표를 다시 쓴 글을 돌려준다."""
    readme = with_table(readme, build_table(measured))
    readme = with_table(readme, build_counts_table(measured), COUNTS_START, COUNTS_END)
    return with_table(readme, build_verdict_table(measured), VERDICTS_START, VERDICTS_END)


def main() -> None:
    measured = rows()
    README.write_text(with_tables(README.read_text(encoding="utf-8"), measured), encoding="utf-8")
    print(build_table(measured), build_counts_table(measured), build_verdict_table(measured), sep="\n", end="")


if __name__ == "__main__":
    main()
