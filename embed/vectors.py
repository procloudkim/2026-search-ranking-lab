"""임베딩: 말뭉치 부분집합과 dev 질의를 임베딩 모델로 벡터로 바꿔 저장소 밖에 두고, 목록 파일을 저장소에 쓴다(이슈 #13).

실행: python -m embed.vectors [문단 수]   (make embed. 문단 수를 주면 앞에서 그만큼만 임베딩한다. 시험용이다)
입력
    embed/model.toml: 모델 이름, 리비전, 접두어, 차원, 최대 토큰 수, 실행 방식, 배치, 스레드
    ~/.cache/search-ranking-lab/subset/passages.jsonl: 말뭉치 부분집합(make subset). 해시를 artifacts/subset.json과 대조한다
    data/miracl-ko-dev/의 dev 질의 파일
출력
    ~/.cache/search-ranking-lab/embeddings/<output>/passages.f32, queries.f32: 벡터를 32비트 실수(리틀 엔디언)로
    이어 쓴 파일. 문단은 부분집합 파일의 줄 순서, 질의는 질의 파일의 줄 순서다(계획 4.1절 15번).
    artifacts/embeddings/<output>.json: 목록 파일. 모델, 리비전, 실행 방식, 벡터 파일의 해시, 입력 해시를 적는다.
입력 글
    문단은 접두어 + 제목 + 줄바꿈 + 본문, 질의는 접두어 + 질의문이다(계획 4.1절 23번).
    torch와 sentence-transformers는 embed 묶음에만 있으므로 함수 안에서 불러온다.
"""

import json
import os
import sys
import time
import tomllib
from array import array
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

from corpus.subset import CACHE, REPO, file_sha256

CONFIG = REPO / "embed" / "model.toml"
CHUNK = 4096  # 한 번에 임베딩해 파일에 이어 쓰는 문단 수


def passage_input(passage: Mapping[str, str], prefix: str) -> str:
    return f"{prefix}{passage['title']}\n{passage['text']}"


def query_input(text: str, prefix: str) -> str:
    return prefix + text


def write_vectors(path: Path, vectors: Iterable[Sequence[float]], dims: int, append: bool = False) -> None:
    """벡터들을 32비트 실수(리틀 엔디언)로 이어 쓴다."""
    values = array("f")
    for vector in vectors:
        if len(vector) != dims:
            raise ValueError(f"벡터의 차원이 {dims}이 아니다: {len(vector)}")
        values.extend(vector)
    if sys.byteorder == "big":
        values.byteswap()
    with path.open("ab" if append else "wb") as file:
        values.tofile(file)


def read_vectors(path: Path, dims: int) -> list[list[float]]:
    """write_vectors가 쓴 파일을 벡터 목록으로 읽는다."""
    values = array("f", path.read_bytes())
    if sys.byteorder == "big":
        values.byteswap()
    if len(values) % dims:
        raise ValueError(f"{path.name}의 실수 개수({len(values)})가 차원({dims})의 배수가 아니다.")
    return [values[i:i + dims].tolist() for i in range(0, len(values), dims)]


def manifest_path(config: Mapping[str, Any]) -> Path:
    return REPO / "artifacts" / "embeddings" / f"{config['output']}.json"


def vector_file(kind: str) -> tuple[Path, list[list[float]]]:
    """(임베딩 목록 파일의 경로, kind("passages" 또는 "queries")의 벡터).
    먼저 목록 파일이 시험 실행의 것이 아닌지, 목록 파일에 적힌 입력(모델 설정, 부분집합의 목록 파일, 질의)이 지금 파일과
    같은지, 벡터 파일의 해시가 목록 파일과 같은지 대조한다. 하나라도 다르면 오래된 임베딩이므로 멈춘다."""
    config = tomllib.loads(CONFIG.read_text(encoding="utf-8"))
    path = manifest_path(config)
    manifest = json.loads(path.read_text(encoding="utf-8"))
    if manifest["limit"] is not None:
        raise SystemExit(f"{path.name}은 앞의 {manifest['limit']}문단만 임베딩한 시험 실행의 것이다. make embed를 다시 실행한다.")
    changed = [name for name, sha256 in manifest["inputs"].items() if file_sha256(REPO / name) != sha256]
    if changed:
        raise SystemExit(f"{path.name}을 만든 뒤에 입력이 바뀌었다: {changed}. make embed를 다시 실행한다.")
    output = manifest["outputs"][kind]
    if file_sha256(CACHE / output["path"]) != output["sha256"]:
        raise SystemExit(f"{output['path']}의 해시가 {path.name}과 다르다. make embed를 다시 실행한다.")
    vectors = read_vectors(CACHE / output["path"], config["dims"])
    if len(vectors) != output["count"]:
        raise SystemExit(f"{output['path']}의 벡터 수({len(vectors)})가 {path.name}의 수({output['count']})와 다르다.")
    return path, vectors


def _encode(encoder: Any, texts: list[str], config: Mapping[str, Any], path: Path) -> dict[str, Any]:
    """texts를 CHUNK개씩 임베딩해 path에 이어 쓰고, 목록 파일에 적을 값(경로, 해시, 개수, 벡터 길이의 범위, 잘린 입력의 수)을
    돌려준다. 걸린 시간은 출력만 한다. 목록 파일에 넣으면 같은 벡터를 다시 만들어도 목록 파일의 해시가 바뀐다."""
    import numpy

    path.unlink(missing_ok=True)
    lengths = [len(ids) for ids in encoder.tokenizer(texts)["input_ids"]]
    norms = []
    started = time.perf_counter()
    for start in range(0, len(texts), CHUNK):
        vectors = encoder.encode(texts[start:start + CHUNK], batch_size=config["batch_size"])
        write_vectors(path, vectors.tolist(), config["dims"], append=True)
        norms.append(numpy.linalg.norm(vectors, axis=1))
        print(f"  {path.name}: {min(start + CHUNK, len(texts)):,} / {len(texts):,}", flush=True)
    seconds = time.perf_counter() - started
    print(f"  {path.name}: {len(texts):,}개에 {seconds:.1f}초", flush=True)
    all_norms = numpy.concatenate(norms)
    return {
        "path": path.relative_to(CACHE).as_posix(),
        "sha256": file_sha256(path),
        "count": len(texts),
        "norm": {"min": float(all_norms.min()), "max": float(all_norms.max())},
        "truncated": sum(length > config["max_tokens"] for length in lengths),
    }


def main(limit: int | None = None) -> None:
    # 모델 파일을 저장소 밖의 데이터 폴더에 받는다(계획 4.1절 14번). huggingface_hub를 불러오기 전에 정해야 한다
    os.environ["HF_HOME"] = str(CACHE / "huggingface")
    import sentence_transformers
    import torch
    from sentence_transformers import SentenceTransformer

    from search.run import SUBSET_MANIFEST, TOPICS, read_topics  # search.run이 이 모듈을 불러오므로 여기서 부른다

    config = tomllib.loads(CONFIG.read_text(encoding="utf-8"))
    subset_manifest = json.loads(SUBSET_MANIFEST.read_text(encoding="utf-8"))
    subset_path = CACHE / subset_manifest["output"]
    if file_sha256(subset_path) != subset_manifest["sha256"]:
        raise SystemExit("부분집합 파일의 해시가 artifacts/subset.json과 다르다. make subset을 다시 실행한다.")
    with subset_path.open(encoding="utf-8") as lines:
        passages = [passage_input(json.loads(line), config["passage_prefix"]) for line in lines][:limit]
    queries = [query_input(text, config["query_prefix"]) for text in read_topics(TOPICS).values()]

    torch.set_num_threads(config["threads"])
    encoder = SentenceTransformer(config["name"], revision=config["revision"], backend=config["backend"])
    encoder.max_seq_length = config["max_tokens"]
    out_dir = CACHE / "embeddings" / config["output"]
    out_dir.mkdir(parents=True, exist_ok=True)
    print(f"{config['name']} ({config['backend']}): 문단 {len(passages):,}개, 질의 {len(queries)}개", flush=True)
    outputs = {
        "passages": _encode(encoder, passages, config, out_dir / "passages.f32"),
        "queries": _encode(encoder, queries, config, out_dir / "queries.f32"),
    }
    manifest = {
        "model": config["name"],
        "revision": config["revision"],
        "backend": config["backend"],
        "dims": config["dims"],
        "versions": {"sentence-transformers": sentence_transformers.__version__, "torch": torch.__version__},
        "limit": limit,
        "outputs": outputs,
        "inputs": {
            path.relative_to(REPO).as_posix(): file_sha256(path) for path in (CONFIG, SUBSET_MANIFEST, TOPICS)
        },
    }
    path = manifest_path(config)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for name, output in outputs.items():
        print(
            f"{name}: {output['count']:,}개, 벡터 길이 {output['norm']['min']:.6f} ~ "
            f"{output['norm']['max']:.6f}, {config['max_tokens']}토큰에서 잘린 입력 {output['truncated']}개"
        )


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else None)
