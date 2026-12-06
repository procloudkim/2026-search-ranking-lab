"""임베딩: 말뭉치 부분집합과 dev 질의를 임베딩 모델로 벡터로 바꿔 저장소 밖에 두고, 목록 파일을 저장소에 쓴다(이슈 #13).

실행: python -m embed.vectors <설정 파일> [문단 수]
    (make embed는 embed/model.toml, make embed EMBED=embed/model_onnx.toml은 ONNX Runtime이다.
    문단 수를 주면 앞에서 그만큼만 임베딩한다. 시험용이다)
입력
    설정 파일: 모델 이름, 리비전, 접두어, 차원, 최대 토큰 수, 실행 방식(PyTorch, ONNX Runtime과 그 ONNX 파일), 배치, 스레드.
    embed/model.toml은 PyTorch, embed/model_onnx.toml은 같은 모델을 ONNX Runtime으로 실행한다(이슈 #14)
    ~/.cache/search-ranking-lab/subset/passages.jsonl: 말뭉치 부분집합(make subset). 해시를 artifacts/subset.json과 대조한다
    data/miracl-ko-dev/의 dev 질의 파일
출력
    ~/.cache/search-ranking-lab/embeddings/<output>/passages.f32, queries.f32: 벡터를 32비트 실수(리틀 엔디언)로
    이어 쓴 파일. 문단은 부분집합 파일의 줄 순서, 질의는 질의 파일의 줄 순서다(계획 4.1절 15번).
    artifacts/embeddings/<output>.json: 목록 파일. 모델, 리비전, 실행 방식, 벡터 파일의 해시, 입력 해시를 적는다.
입력 글
    문단은 접두어 + 제목 + 줄바꿈 + 본문, 질의는 접두어 + 질의문이다(계획 4.1절 23번).
속도와 부하 (이슈 #14)
    문단 전체와 질의 전체를 임베딩한 시간, 질의를 하나씩 임베딩한 지연 시간(p50 · p95)을 출력만 한다. 시작할 때의 1분 부하 평균과,
    시간을 잰 구간마다 이 프로세스 말고 다른 프로세스가 쓴 CPU(/proc/stat의 일한 시간 - 이 프로세스의 CPU 시간, 평균 코어 수)도
    출력해서, 부하가 높을 때 잰 값을 가려낸다.
    torch와 sentence-transformers는 embed 묶음에만 있으므로 함수 안에서 불러온다.
"""

import json
import os
import statistics
import sys
import time
import tomllib
from array import array
from importlib import metadata
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

from corpus.subset import CACHE, REPO, file_sha256

CONFIG = REPO / "embed" / "model.toml"
ONNX_CONFIG = REPO / "embed" / "model_onnx.toml"  # 같은 모델을 ONNX Runtime으로 실행한다(이슈 #14)
# 벡터 색인의 이름 → 그 색인에 넣고 그 색인으로 검색하는 임베딩의 설정 파일. 결과 표의 줄마다 색인이 하나다
EMBEDDINGS = {"vector": CONFIG, "vector_onnx": ONNX_CONFIG}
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


def percentiles(values: Sequence[float]) -> tuple[float, float]:
    """(p50, p95). 정렬한 값 사이를 선형 보간한다(statistics.quantiles의 inclusive 방법)."""
    cuts = statistics.quantiles(values, n=20, method="inclusive")
    return cuts[9], cuts[18]


def busy_seconds(stat: str, hz: int) -> float:
    """/proc/stat 첫 줄(모든 코어의 합)에서 일한 시간(초). idle과 iowait를 빼고, guest는 user에 들어 있어 더하지 않는다."""
    user, nice, system, _idle, _iowait, irq, softirq, steal = map(int, stat.split()[1:9])
    return (user + nice + system + irq + softirq + steal) / hz


# (경과 시간, 모든 코어가 일한 시간, 이 프로세스가 쓴 CPU 시간). 모두 초다
Snapshot = tuple[float, float, float]


def cpu_snapshot() -> Snapshot:
    times = os.times()  # 이 프로세스의 모든 스레드(PyTorch, ONNX Runtime, 토크나이저)가 쓴 시간이다
    busy = busy_seconds(Path("/proc/stat").read_text(), os.sysconf("SC_CLK_TCK"))
    return time.perf_counter(), busy, times.user + times.system


def other_cores(start: Snapshot, end: Snapshot) -> float:
    """두 시점 사이에 이 프로세스 말고 다른 프로세스가 쓴 CPU를 경과 시간으로 나눈 값(평균 코어 수)."""
    return ((end[1] - start[1]) - (end[2] - start[2])) / (end[0] - start[0])


def manifest_path(config: Mapping[str, Any]) -> Path:
    return REPO / "artifacts" / "embeddings" / f"{config['output']}.json"


def vector_file(index: str, kind: str) -> tuple[Path, list[list[float]]]:
    """(임베딩 목록 파일의 경로, kind("passages" 또는 "queries")의 벡터). 임베딩은 색인 이름으로 EMBEDDINGS에서 고른다.
    먼저 목록 파일이 시험 실행의 것이 아닌지, 목록 파일에 적힌 입력(모델 설정, 부분집합의 목록 파일, 질의)이 지금 파일과
    같은지, 벡터 파일의 해시가 목록 파일과 같은지 대조한다. 하나라도 다르면 오래된 임베딩이므로 멈춘다."""
    config = tomllib.loads(EMBEDDINGS[index].read_text(encoding="utf-8"))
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
    started, snapshot = time.perf_counter(), cpu_snapshot()
    for start in range(0, len(texts), CHUNK):
        vectors = encoder.encode(texts[start:start + CHUNK], batch_size=config["batch_size"])
        write_vectors(path, vectors.tolist(), config["dims"], append=True)
        norms.append(numpy.linalg.norm(vectors, axis=1))
        print(f"  {path.name}: {min(start + CHUNK, len(texts)):,} / {len(texts):,}", flush=True)
    seconds, others = time.perf_counter() - started, other_cores(snapshot, cpu_snapshot())
    print(f"  {path.name}: {len(texts):,}개에 {seconds:.1f}초, 다른 프로세스의 CPU 평균 {others:.2f}코어", flush=True)
    all_norms = numpy.concatenate(norms)
    return {
        "path": path.relative_to(CACHE).as_posix(),
        "sha256": file_sha256(path),
        "count": len(texts),
        "norm": {"min": float(all_norms.min()), "max": float(all_norms.max())},
        "truncated": sum(length > config["max_tokens"] for length in lengths),
    }


def _latency(encoder: Any, queries: list[str]) -> None:
    """질의를 하나씩(배치 1) 임베딩하는 지연 시간의 p50 · p95를 출력한다. 목록 파일에는 넣지 않는다(실행마다 달라진다)."""
    encoder.encode(queries[:1])  # 예열: 재는 시간에 넣지 않는다
    latencies = []
    snapshot = cpu_snapshot()
    for query in queries:
        started = time.perf_counter()
        encoder.encode([query])
        latencies.append(time.perf_counter() - started)
    p50, p95 = percentiles(latencies)
    print(
        f"  질의 지연 시간(질의 {len(queries)}개를 하나씩): p50 {p50 * 1000:.1f}ms, p95 {p95 * 1000:.1f}ms, "
        f"다른 프로세스의 CPU 평균 {other_cores(snapshot, cpu_snapshot()):.2f}코어",
        flush=True,
    )


def main(config_path: Path, limit: int | None = None) -> None:
    # 모델 파일을 저장소 밖의 데이터 폴더에 받는다(계획 4.1절 14번). huggingface_hub를 불러오기 전에 정해야 한다
    os.environ["HF_HOME"] = str(CACHE / "huggingface")
    import sentence_transformers
    import torch
    from sentence_transformers import SentenceTransformer

    # search.index와 search.run이 이 모듈을 불러오므로 여기서 부른다
    from search.index import SUBSET_MANIFEST
    from search.run import TOPICS, read_topics

    config = tomllib.loads(config_path.read_text(encoding="utf-8"))
    subset_manifest = json.loads(SUBSET_MANIFEST.read_text(encoding="utf-8"))
    subset_path = CACHE / subset_manifest["output"]
    if file_sha256(subset_path) != subset_manifest["sha256"]:
        raise SystemExit("부분집합 파일의 해시가 artifacts/subset.json과 다르다. make subset을 다시 실행한다.")
    with subset_path.open(encoding="utf-8") as lines:
        passages = [passage_input(json.loads(line), config["passage_prefix"]) for line in lines][:limit]
    queries = [query_input(text, config["query_prefix"]) for text in read_topics(TOPICS).values()]

    torch.set_num_threads(config["threads"])
    versions = {"sentence-transformers": sentence_transformers.__version__, "torch": torch.__version__}
    runtime: dict[str, Any] = {"backend": config["backend"]}
    model_kwargs: dict[str, Any] = {}
    if config["backend"] == "onnx":  # 이슈 #9(embed/speed.py)에서 속도를 잰 것과 같은 인자다
        import onnxruntime

        options = onnxruntime.SessionOptions()
        options.intra_op_num_threads = config["threads"]
        model_kwargs = {"provider": "CPUExecutionProvider", "session_options": options, "file_name": config["onnx_file"]}
        versions |= {"onnxruntime": onnxruntime.__version__, "optimum-onnx": metadata.version("optimum-onnx")}
        runtime["onnx_file"] = config["onnx_file"]
    encoder = SentenceTransformer(
        config["name"], revision=config["revision"], backend=config["backend"], model_kwargs=model_kwargs
    )
    encoder.max_seq_length = config["max_tokens"]
    out_dir = CACHE / "embeddings" / config["output"]
    out_dir.mkdir(parents=True, exist_ok=True)
    print(
        f"{config['name']} ({config['backend']}): 문단 {len(passages):,}개, 질의 {len(queries)}개, "
        f"배치 {config['batch_size']}, 스레드 {config['threads']}, 시작할 때 1분 부하 평균 {os.getloadavg()[0]:.2f}",
        flush=True,
    )
    outputs = {
        "passages": _encode(encoder, passages, config, out_dir / "passages.f32"),
        "queries": _encode(encoder, queries, config, out_dir / "queries.f32"),
    }
    _latency(encoder, queries)
    manifest = {
        "model": config["name"],
        "revision": config["revision"],
        **runtime,  # 실행 방식. ONNX Runtime이면 모델 저장소의 ONNX 파일도 적는다
        "dims": config["dims"],
        "versions": versions,
        "limit": limit,
        "outputs": outputs,
        "inputs": {
            path.relative_to(REPO).as_posix(): file_sha256(path) for path in (config_path, SUBSET_MANIFEST, TOPICS)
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
    main(REPO / sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else None)
