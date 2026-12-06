"""임베딩(embed/vectors.py)의 검사. 모델을 실행하지 않는 부분(입력 글, 벡터 파일, 목록 파일)만 본다(이슈 #13)."""

import json
import tomllib
from pathlib import Path

import pytest

from corpus.subset import REPO, file_sha256
from embed import vectors as embed_vectors
from embed.vectors import (
    CONFIG, ONNX_CONFIG, busy_seconds, other_cores, passage_input, percentiles, query_input, read_vectors, vector_file, write_vectors
)


def test_passage_and_query_inputs_have_the_model_card_prefixes() -> None:
    passage = {"docid": "5#0", "title": "지미 카터", "text": "제임스 얼 카터 주니어는 미국의 제39대 대통령이다."}
    assert passage_input(passage, "passage: ") == "passage: 지미 카터\n제임스 얼 카터 주니어는 미국의 제39대 대통령이다."
    assert query_input("지미 카터는 몇 대 대통령인가?", "query: ") == "query: 지미 카터는 몇 대 대통령인가?"


def test_vectors_come_back_in_the_order_and_dimension_they_were_written(tmp_path: Path) -> None:
    path = tmp_path / "vectors.f32"
    # 32비트 실수로 정확히 나타나는 값만 쓴다. 두 번에 나눠 써서 이어 쓰기도 본다
    first, second = [[0.5, -1.0, 0.25], [2.0, 0.0, -0.125]], [[1.5, 3.0, -2.5]]
    write_vectors(path, first, dims=3)
    write_vectors(path, second, dims=3, append=True)
    assert path.stat().st_size == 3 * 3 * 4
    assert read_vectors(path, dims=3) == first + second


@pytest.mark.parametrize("config_path", [CONFIG, ONNX_CONFIG], ids=["torch", "onnx"])
def test_embedding_manifest_names_the_model_of_the_plan(config_path: Path) -> None:
    # 계획 4.1절 23번의 모델, 리비전, 차원, 최대 토큰 수. 벡터 줄은 PyTorch로(이슈 #13), ONNX Runtime 줄은 ONNX Runtime으로
    # 만든 벡터를 쓴다(이슈 #14). 두 설정이 실행 방식만 다르다는 것은 아래 검사가 본다
    config = tomllib.loads(config_path.read_text(encoding="utf-8"))
    assert (config["name"], config["revision"], config["dims"], config["max_tokens"]) == (
        "intfloat/multilingual-e5-small", "614241f622f53c4eeff9890bdc4f31cfecc418b3", 384, 512
    )
    assert (config["passage_prefix"], config["query_prefix"]) == ("passage: ", "query: ")
    manifest = json.loads((REPO / "artifacts" / "embeddings" / f"{config['output']}.json").read_text(encoding="utf-8"))
    assert {key: manifest[key] for key in ("model", "revision", "backend", "dims", "limit")} == {
        "model": config["name"], "revision": config["revision"], "backend": config["backend"], "dims": config["dims"],
        "limit": None,  # 앞의 몇 문단만 임베딩한 시험 실행이 아니다
    }
    if config["backend"] == "onnx":  # 모델 저장소의 어느 ONNX 파일을 어느 판의 ONNX Runtime으로 실행했는지
        assert manifest["onnx_file"] == config["onnx_file"]
        assert {"onnxruntime", "optimum-onnx"} <= set(manifest["versions"])
    # 입력(모델 설정, 부분집합의 목록 파일, dev 질의)을 바꾸고 make embed를 다시 실행하지 않으면 실패한다
    assert set(manifest["inputs"]) == {
        config_path.relative_to(REPO).as_posix(), "artifacts/subset.json", "data/miracl-ko-dev/topics.miracl-v1.0-ko-dev.tsv"
    }
    for path, sha256 in manifest["inputs"].items():
        assert file_sha256(REPO / path) == sha256, path


def test_vector_file_reads_the_embedding_of_the_index_and_refuses_stale_or_trial_ones(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # 이슈 #13(다시 연 뒤): 임베딩을 쓰는 시점에 목록 파일의 입력 해시를 지금 파일과 대조한다.
    # 이슈 #14: 색인 이름이 임베딩 설정을 고른다. 두 색인이 서로 다른 방식의 벡터를 읽는다
    repo, cache = tmp_path / "repo", tmp_path / "cache"
    (repo / "embed").mkdir(parents=True)
    subset = repo / "subset.json"
    subset.write_text("{}", encoding="utf-8")
    (repo / "artifacts" / "embeddings").mkdir(parents=True)
    configs, manifests = {}, {}
    for name, rows in [("a", [[0.5, 1.0], [2.0, -1.0]]), ("b", [[-0.25, 4.0], [1.5, 0.0]])]:
        config = configs[f"v{name}"] = repo / "embed" / f"{name}.toml"
        config.write_text(f'dims = 2\noutput = "{name}"\n', encoding="utf-8")
        vectors = cache / "embeddings" / name / "passages.f32"
        vectors.parent.mkdir(parents=True)
        write_vectors(vectors, rows, dims=2)
        manifests[name] = {
            "limit": None,
            "outputs": {"passages": {"path": f"embeddings/{name}/passages.f32", "sha256": file_sha256(vectors), "count": 2}},
            "inputs": {f"embed/{name}.toml": file_sha256(config), "subset.json": file_sha256(subset)},
        }
        (repo / "artifacts" / "embeddings" / f"{name}.json").write_text(json.dumps(manifests[name]), encoding="utf-8")
    for attribute, value in [("REPO", repo), ("CACHE", cache), ("EMBEDDINGS", configs)]:
        monkeypatch.setattr(embed_vectors, attribute, value)
    manifest_a = repo / "artifacts" / "embeddings" / "a.json"

    assert vector_file("va", "passages") == (manifest_a, [[0.5, 1.0], [2.0, -1.0]])
    assert vector_file("vb", "passages") == (repo / "artifacts" / "embeddings" / "b.json", [[-0.25, 4.0], [1.5, 0.0]])

    manifest_a.write_text(json.dumps({**manifests["a"], "limit": 1}), encoding="utf-8")
    with pytest.raises(SystemExit, match="시험 실행"):
        vector_file("va", "passages")

    manifest_a.write_text(json.dumps(manifests["a"]), encoding="utf-8")
    subset.write_text('{"n": 1}', encoding="utf-8")  # 임베딩을 만든 뒤에 부분집합이 바뀌었다
    with pytest.raises(SystemExit, match="입력이 바뀌었다"):
        vector_file("va", "passages")


def test_percentiles_interpolate_between_the_sorted_values() -> None:
    # 이슈 #14: 질의 지연 시간의 p50 · p95. statistics.quantiles의 inclusive 방법으로, 값 사이를 선형 보간한다.
    # 1 ~ 21의 21개: p50은 11번째 값, p95는 (21 - 1) × 0.95 = 19 → 20번째 값이다
    assert percentiles(list(range(21, 0, -1))) == (11, 20)
    # 10과 20: p50은 가운데 15, p95는 10 + 0.95 × 10 = 19.5다
    assert percentiles([20.0, 10.0]) == pytest.approx((15.0, 19.5))


def test_busy_seconds_and_other_cores_leave_out_idle_time_and_this_process() -> None:
    # 이슈 #14: /proc/stat 첫 줄의 칸은 user nice system idle iowait irq softirq steal guest guest_nice이고 단위는 1/hz초다.
    # idle(4000)과 iowait(50)를 빼고, guest(9)는 user에 이미 들어 있어 더하지 않는다: 100 + 20 + 30 + 6 + 7 + 8 = 171
    assert busy_seconds("cpu  100 20 30 4000 50 6 7 8 9 0\ncpu0 1 2 3 4 5 6 7 8 9 0\n", hz=100) == pytest.approx(1.71)
    # 10초 동안 모든 코어가 125초 일했고 그중 이 프로세스가 115초를 썼다: 다른 프로세스는 평균 1코어를 썼다
    assert other_cores(start=(0.0, 1000.0, 50.0), end=(10.0, 1125.0, 165.0)) == pytest.approx(1.0)


def test_onnx_config_differs_from_the_torch_config_only_in_how_the_model_runs() -> None:
    # 이슈 #14: 같은 모델과 입력, 같은 조건(배치, 스레드)으로 실행 방식만 바꾼다. 모델 저장소의 ONNX 파일은 이슈 #9에서 속도를 잰 파일이다
    torch_config = tomllib.loads(CONFIG.read_text(encoding="utf-8"))
    onnx_config = tomllib.loads(ONNX_CONFIG.read_text(encoding="utf-8"))
    assert (onnx_config.pop("backend"), onnx_config.pop("output"), onnx_config.pop("onnx_file")) == (
        "onnx", "e5-small-onnx", "onnx/model.onnx"
    )
    assert (torch_config.pop("backend"), torch_config.pop("output")) == ("torch", "e5-small-torch")
    assert onnx_config == torch_config
