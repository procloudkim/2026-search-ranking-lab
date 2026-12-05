"""임베딩(embed/vectors.py)의 검사. 모델을 실행하지 않는 부분(입력 글, 벡터 파일, 목록 파일)만 본다(이슈 #13)."""

import json
import tomllib
from pathlib import Path

import pytest

from corpus.subset import REPO, file_sha256
from embed import vectors as embed_vectors
from embed.vectors import CONFIG, passage_input, query_input, read_vectors, vector_file, write_vectors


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


def test_embedding_manifest_names_the_model_of_the_plan() -> None:
    # 계획 4.1절 23번의 모델, 리비전, 차원, 최대 토큰 수. 결과 표의 벡터 줄은 PyTorch로 만든 벡터를 쓴다(이슈 #13)
    config = tomllib.loads(CONFIG.read_text(encoding="utf-8"))
    assert (config["name"], config["revision"], config["dims"], config["max_tokens"]) == (
        "intfloat/multilingual-e5-small", "614241f622f53c4eeff9890bdc4f31cfecc418b3", 384, 512
    )
    assert (config["passage_prefix"], config["query_prefix"], config["backend"]) == ("passage: ", "query: ", "torch")
    manifest = json.loads((REPO / "artifacts" / "embeddings" / f"{config['output']}.json").read_text(encoding="utf-8"))
    assert {key: manifest[key] for key in ("model", "revision", "backend", "dims", "limit")} == {
        "model": config["name"], "revision": config["revision"], "backend": config["backend"], "dims": config["dims"],
        "limit": None,  # 앞의 몇 문단만 임베딩한 시험 실행이 아니다
    }
    # 입력(모델 설정, 부분집합의 목록 파일, dev 질의)을 바꾸고 make embed를 다시 실행하지 않으면 실패한다
    assert set(manifest["inputs"]) == {
        "embed/model.toml", "artifacts/subset.json", "data/miracl-ko-dev/topics.miracl-v1.0-ko-dev.tsv"
    }
    for path, sha256 in manifest["inputs"].items():
        assert file_sha256(REPO / path) == sha256, path


def test_vector_file_refuses_embeddings_made_from_other_inputs_or_by_a_trial_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # 이슈 #13(다시 연 뒤): 임베딩을 쓰는 시점에 목록 파일의 입력 해시를 지금 파일과 대조한다
    repo, cache = tmp_path / "repo", tmp_path / "cache"
    (repo / "embed").mkdir(parents=True)
    config = repo / "embed" / "model.toml"
    config.write_text('dims = 2\noutput = "t"\n', encoding="utf-8")
    subset = repo / "subset.json"
    subset.write_text("{}", encoding="utf-8")
    vectors = cache / "embeddings" / "t" / "passages.f32"
    vectors.parent.mkdir(parents=True)
    write_vectors(vectors, [[0.5, 1.0], [2.0, -1.0]], dims=2)
    manifest = {
        "limit": None,
        "outputs": {"passages": {"path": "embeddings/t/passages.f32", "sha256": file_sha256(vectors), "count": 2}},
        "inputs": {"embed/model.toml": file_sha256(config), "subset.json": file_sha256(subset)},
    }
    manifest_file = repo / "artifacts" / "embeddings" / "t.json"
    manifest_file.parent.mkdir(parents=True)
    for name, value in [("REPO", repo), ("CACHE", cache), ("CONFIG", config)]:
        monkeypatch.setattr(embed_vectors, name, value)

    manifest_file.write_text(json.dumps(manifest), encoding="utf-8")
    assert vector_file("passages") == (manifest_file, [[0.5, 1.0], [2.0, -1.0]])

    manifest_file.write_text(json.dumps({**manifest, "limit": 1}), encoding="utf-8")
    with pytest.raises(SystemExit, match="시험 실행"):
        vector_file("passages")

    manifest_file.write_text(json.dumps(manifest), encoding="utf-8")
    subset.write_text('{"n": 1}', encoding="utf-8")  # 임베딩을 만든 뒤에 부분집합이 바뀌었다
    with pytest.raises(SystemExit, match="입력이 바뀌었다"):
        vector_file("passages")
