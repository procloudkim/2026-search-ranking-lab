"""RRF 결합: 검색 결과 파일 여럿을 Reciprocal Rank Fusion으로 합쳐 검색 결과 파일 하나와 목록 파일을 만든다(이슈 #15).

실행: python -m search.fuse search/rrf.toml   (make fuse)
설정 파일: inputs(저장소 안의 검색 결과 파일 경로 목록), k, depth(입력마다 받는 상위 건수), size(결과 건수).
    결과 파일의 이름은 설정 파일의 이름(예: rrf)을 따른다.
계산
    문단 d의 점수는 입력마다 1 / (k + r(d))를 더한 것이다. r은 1부터 센 순위다(Cormack 외, SIGIR 2009, 1절).
    원 논문은 입력마다 모든 문서의 순위가 있다고 가정한다. 여기서는 입력의 상위 depth건 안에 없는 문단이 그 입력에서 0을 받는다.
    분수(Fraction)로 계산해 같은 점수가 정확히 같게 하고, 점수의 내림차순, 같으면 문단 ID 문자열의 오름차순으로 놓는다
    (검색 질의 파일의 docid 오름차순과 같은 순서). 질의마다 size건에서 자른다.
입력의 확인
    입력 파일의 SHA-256이 그 입력의 목록 파일(같은 이름의 .json)에 적힌 sha256과 다르면 결과를 쓰기 전에 멈춘다.
산출물
    artifacts/runs/<이름>.trec과 목록 파일 artifacts/runs/<이름>.json(결과 해시, 설정 파일과 입력 파일의 해시, k · depth · size).
"""

import json
import sys
import tomllib
from collections.abc import Mapping, Sequence
from fractions import Fraction
from pathlib import Path

from corpus.subset import REPO, file_sha256
from eval.run_file import format_run, read_run
from search.run import TOPICS, read_topics


def rrf(runs: Sequence[Mapping[str, Sequence[str]]], k: int, depth: int, size: int) -> dict[str, list[str]]:
    """{질의 ID: 순위 순서의 문단 ID 목록} 여럿을 RRF로 합친다. 질의는 입력에 처음 나온 순서로 놓는다."""
    fused = {}
    for query in dict.fromkeys(query for run in runs for query in run):
        scores: dict[str, Fraction] = {}
        for run in runs:
            for rank, passage in enumerate(run.get(query, [])[:depth], start=1):
                scores[passage] = scores.get(passage, Fraction(0)) + Fraction(1, k + rank)
        fused[query] = sorted(scores, key=lambda passage: (-scores[passage], passage))[:size]
    return fused


def main(config_path: Path) -> None:
    name = config_path.stem
    config = tomllib.loads(config_path.read_text(encoding="utf-8"))
    inputs = [REPO / path for path in config["inputs"]]
    for path in inputs:
        recorded = json.loads(path.with_suffix(".json").read_text(encoding="utf-8"))["sha256"]
        if file_sha256(path) != recorded:
            raise SystemExit(f"{path.relative_to(REPO)}의 해시가 그 목록 파일에 적힌 해시와 다르다. 그 검색 결과 파일을 다시 만든다.")
    queries = read_topics(TOPICS).keys()
    run = rrf([read_run(path, queries) for path in inputs], config["k"], config["depth"], config["size"])

    out_path = REPO / "artifacts" / "runs" / f"{name}.trec"
    out_path.write_bytes(format_run(run, name).encode())
    manifest = {
        "output": out_path.relative_to(REPO).as_posix(),
        "sha256": file_sha256(out_path),
        "inputs": {path.relative_to(REPO).as_posix(): file_sha256(path) for path in [config_path.resolve(), *inputs]},
        "rrf": {field: config[field] for field in ("k", "depth", "size")},
    }
    out_path.with_suffix(".json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    short = sum(len(ranking) < config["size"] for ranking in run.values())
    print(f"결합 결과 {name}: 질의 {len(run)}개, 결과가 {config['size']}건보다 적은 질의 {short}개")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
