"""RRF 결합(search/fuse.py)의 검사: 손으로 계산한 예제, 산출물, 입력 해시의 확인(이슈 #15의 검사 지점 S2 ~ S4)."""

import json
from pathlib import Path

import pytest

from corpus.subset import file_sha256
from eval.run_file import format_run, read_run
from search import fuse

# 두 입력. k = 60이면 점수는 순위 r마다 1/(60 + r)의 합이다(손 계산)
A = {"q1": ["a", "b", "c"], "q2": ["y", "x"], "q3": ["z"], "q4": ["p", "q"]}
B = {"q1": ["c", "a", "d"], "q2": ["x", "y"], "q3": ["w"]}


def test_rrf_matches_a_hand_computed_example() -> None:
    assert fuse.rrf([A, B], k=60, depth=100, size=100) == {
        # a = 1/61 + 1/62 > c = 1/63 + 1/61 > b = 1/62 > d = 1/63
        "q1": ["a", "c", "b", "d"],
        # x와 y는 둘 다 1/61 + 1/62로 같아서, 입력의 순서가 아니라 문단 ID의 오름차순으로 놓는다
        "q2": ["x", "y"],
        # 한쪽 입력에만 있는 두 문단은 둘 다 1/61이다
        "q3": ["w", "z"],
        # 한쪽 입력에 결과가 없는 질의는 다른 입력의 점수만 받는다
        "q4": ["p", "q"],
    }
    # 입력마다 상위 2건만 받으면 c는 점수가 없다: b = 1/62 + 1/61 > a = 1/61 > d = 1/62.
    # 3건을 받으면 c = 1/63 + 1/63이 a보다 크다. 결과는 2건에서 자른다
    shallow = [{"q": ["a", "b", "c"]}, {"q": ["b", "d", "c"]}]
    assert fuse.rrf(shallow, k=60, depth=2, size=2) == {"q": ["b", "a"]}
    assert fuse.rrf(shallow, k=60, depth=3, size=2) == {"q": ["b", "c"]}


def test_ranks_start_at_one() -> None:
    # 순위를 1부터 세면 한쪽의 1위 n = 1/61과 양쪽의 62위 m = 1/122 + 1/122가 정확히 같아서 문단 ID 순서로 m이 앞선다.
    # 0부터 세면 n = 1/60 > m = 2/121이 되어 n이 앞선다
    fillers = [f"f{i}" for i in range(61)]
    ranking = fuse.rrf([{"q": ["n", *fillers[:60], "m"]}, {"q": [*fillers, "m"]}], k=60, depth=100, size=100)["q"]
    assert ranking.index("m") < ranking.index("n")


def _repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, recorded_b: str | None = None) -> Path:
    """임시 폴더를 저장소로 삼아 질의 파일, 두 입력과 그 목록 파일, 설정 파일을 둔다. recorded_b가 있으면 B의 목록 파일에 그 해시를 적는다."""
    (tmp_path / "topics.tsv").write_text("".join(f"{q}\t질의 {q}\n" for q in ["q1", "q2", "q3", "q4"]), encoding="utf-8")
    runs = tmp_path / "artifacts" / "runs"
    runs.mkdir(parents=True)
    for name, run in (("a", A), ("b", B)):
        (runs / f"{name}.trec").write_text(format_run(run, name), encoding="utf-8")
        sha256 = recorded_b if name == "b" and recorded_b else file_sha256(runs / f"{name}.trec")
        (runs / f"{name}.json").write_text(json.dumps({"sha256": sha256}), encoding="utf-8")
    config = tmp_path / "search" / "rrf.toml"
    config.parent.mkdir()
    config.write_text(
        'inputs = ["artifacts/runs/a.trec", "artifacts/runs/b.trec"]\nk = 60\ndepth = 100\nsize = 100\n', encoding="utf-8"
    )
    monkeypatch.setattr(fuse, "REPO", tmp_path)
    monkeypatch.setattr(fuse, "TOPICS", tmp_path / "topics.tsv")
    return config


def test_make_fuse_writes_the_run_file_and_its_manifest(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    config = _repo(tmp_path, monkeypatch)
    fuse.main(config)
    out = tmp_path / "artifacts" / "runs" / "rrf.trec"
    assert read_run(out, ["q1", "q2", "q3", "q4"]) == fuse.rrf([A, B], k=60, depth=100, size=100)
    manifest = json.loads(out.with_suffix(".json").read_text(encoding="utf-8"))
    assert manifest["output"] == "artifacts/runs/rrf.trec" and manifest["sha256"] == file_sha256(out)
    assert manifest["inputs"] == {
        path: file_sha256(tmp_path / path) for path in ["search/rrf.toml", "artifacts/runs/a.trec", "artifacts/runs/b.trec"]
    }
    assert manifest["rrf"] == {"k": 60, "depth": 100, "size": 100}


def test_make_fuse_stops_when_an_input_differs_from_its_manifest(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # 입력 검색 결과 파일을 다시 만들고 목록 파일을 고치지 않았거나, 그 반대인 경우다
    config = _repo(tmp_path, monkeypatch, recorded_b="0" * 64)
    with pytest.raises(SystemExit, match=r"artifacts/runs/b\.trec"):
        fuse.main(config)
    assert not (tmp_path / "artifacts" / "runs" / "rrf.trec").exists()
