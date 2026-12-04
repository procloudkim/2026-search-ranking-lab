"""실제 데이터의 수를 계획 4.2절의 값과 대조한다.

dev의 질의와 정답은 저장소 안의 파일을 직접 읽는다. 말뭉치와 train 정답은 저장소 밖에 있으므로,
`make subset`이 읽으면서 세어 목록 파일(artifacts/subset.json)에 적은 수를 대조한다.
"""

import hashlib
import json
import tomllib
from typing import Any

from corpus.subset import REPO, read_qrels

DEV = REPO / "data" / "miracl-ko-dev"


def _manifest() -> dict[str, Any]:
    manifest: dict[str, Any] = json.loads(
        (REPO / "artifacts" / "subset.json").read_text(encoding="utf-8")
    )
    return manifest


def test_dev_files_in_repo_match_plan() -> None:
    topics = (DEV / "topics.miracl-v1.0-ko-dev.tsv").read_text(encoding="utf-8").splitlines()
    qrels = read_qrels(DEV / "qrels.miracl-v1.0-ko-dev.tsv")

    assert len(topics) == 213
    assert {line.split("\t")[0] for line in topics} == set(qrels)
    assert sum(len(judgments) for judgments in qrels.values()) == 3057
    assert sum(relevance > 0 for judgments in qrels.values() for relevance in judgments.values()) == 547


def test_counts_recorded_by_make_subset_match_plan() -> None:
    manifest = _manifest()

    assert manifest["passages"]["corpus"] == 1_486_752
    assert manifest["passages"]["judged"] == 12_601
    assert manifest["qrels"] == {
        "qrels.miracl-v1.0-ko-dev.tsv": {"queries": 213, "judgments": 3057, "relevant": 547},
        "qrels.miracl-v1.0-ko-train.tsv": {"queries": 868, "judgments": 12_767, "relevant": 1973},
    }


def test_manifest_was_built_from_the_current_config_and_dev_file() -> None:
    config = tomllib.loads((REPO / "corpus" / "subset.toml").read_text(encoding="utf-8"))
    manifest = _manifest()
    dev_qrels = (DEV / "qrels.miracl-v1.0-ko-dev.tsv").read_bytes()

    assert (manifest["n"], manifest["seed"]) == (config["n"], config["seed"])
    # 부분집합 = 판정된 문단 전부 + N개
    assert manifest["passages"]["subset"] == manifest["passages"]["judged"] + config["n"]
    assert manifest["inputs"]["qrels.miracl-v1.0-ko-dev.tsv"] == hashlib.sha256(dev_qrels).hexdigest()
