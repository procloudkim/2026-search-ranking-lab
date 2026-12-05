"""CPU 임베딩 속도: 후보 모델마다 부분집합의 문단 표본을 임베딩하는 속도를 재고, N마다 걸릴 시간을 추정한다(이슈 #9).

실행: python -m embed.speed   (make embed-speed)
입력
    embed/candidates.toml: 후보 모델(이름, 리비전, 문단 앞에 붙이는 말, ONNX 파일)과 재는 조건
    ~/.cache/search-ranking-lab/subset/passages.jsonl: 말뭉치 부분집합(make subset)
출력
    모델과 실행 방식(PyTorch, ONNX Runtime)마다 문단/초, 그리고 N마다 걸릴 시간과 벡터 크기의 추정을 출력한다.
    모델 파일은 ~/.cache/search-ranking-lab/huggingface/에 받는다(계획 4.1절 14번).
재는 범위
    임베딩 입력은 제목 + 줄바꿈 + 본문이다(기준선의 contents 필드와 같다, 계획 4.1절 21번).
    모델을 불러오는 시간과 첫 배치(예열)는 빼고, 표본 전체를 임베딩하는 시간만 잰다.
    torch와 sentence-transformers는 embed 묶음에만 있으므로 함수 안에서 불러온다.
"""

import json
import os
import time
import tomllib
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from corpus.subset import CACHE, REPO, select_passages

CONFIG = REPO / "embed" / "candidates.toml"
SUBSET = CACHE / "subset" / "passages.jsonl"
SUBSET_MANIFEST = REPO / "artifacts" / "subset.json"
N_VALUES = [100_000, 200_000, 500_000, 1_000_000]  # 여기에 전체 말뭉치(말뭉치 - 판정된 문단)를 더한다


def sample_texts(path: Path, size: int, seed: int) -> list[str]:
    """부분집합에서 「시드:문단 ID」의 해시가 작은 문단 size개를 골라, 제목 + 줄바꿈 + 본문을 파일 순서로 돌려준다."""
    with path.open(encoding="utf-8") as lines:
        passages = [json.loads(line) for line in lines]
    chosen = select_passages((passage["docid"] for passage in passages), (), size, seed)
    return [f"{p['title']}\n{p['text']}" for p in passages if p["docid"] in chosen]


def estimate(rate: float, dims: int, n_values: Iterable[int], judged: int) -> list[tuple[int, int, float, int]]:
    """N마다 (N, 문단 수, 임베딩에 걸릴 시간(시간), 32비트 실수 벡터의 바이트 수)를 돌려준다. 문단 수는 judged + N이다."""
    return [(n, judged + n, (judged + n) / rate / 3600, (judged + n) * dims * 4) for n in n_values]


def measure(model: dict[str, Any], backend: str, texts: list[str], config: dict[str, Any]) -> dict[str, Any]:
    """모델 하나를 실행 방식 하나로 불러와 texts를 임베딩하는 속도를 잰다."""
    import torch
    from sentence_transformers import SentenceTransformer

    threads = config["threads"]
    torch.set_num_threads(threads)
    kwargs: dict[str, Any] = {}
    if backend == "onnx":
        import onnxruntime

        options = onnxruntime.SessionOptions()
        options.intra_op_num_threads = threads
        kwargs = {"provider": "CPUExecutionProvider", "session_options": options}
        # 쓸 수 있는 ONNX 파일이 모델 저장소에 없으면 불러올 때 optimum으로 내보낸다. 내보내는 시간은 재지 않는다
        kwargs |= {"export": True} if model["onnx"] == "export" else {"file_name": model["onnx"]}
    encoder = SentenceTransformer(model["name"], revision=model["revision"], backend=backend, model_kwargs=kwargs)
    encoder.max_seq_length = config["max_tokens"]
    inputs = [model["prefix"] + text for text in texts]
    lengths = [len(ids) for ids in encoder.tokenizer(inputs)["input_ids"]]

    batch_size = config["batch_size"]
    encoder.encode(inputs[:batch_size], batch_size=batch_size)  # 예열: 재는 시간에 넣지 않는다
    started = time.perf_counter()
    vectors = encoder.encode(inputs, batch_size=batch_size)
    seconds = time.perf_counter() - started
    return {
        "model": model["name"],
        "backend": backend,
        "rate": len(inputs) / seconds,
        "seconds": seconds,
        "dims": vectors.shape[1],
        "truncated": sum(length > config["max_tokens"] for length in lengths),
    }


def main() -> None:
    # 모델 파일을 저장소 밖의 데이터 폴더에 받는다(계획 4.1절 14번). huggingface_hub를 불러오기 전에 정해야 한다
    os.environ["HF_HOME"] = str(CACHE / "huggingface")
    passages = json.loads(SUBSET_MANIFEST.read_text(encoding="utf-8"))["passages"]
    judged, corpus = passages["judged"], passages["corpus"]
    config = tomllib.loads(CONFIG.read_text(encoding="utf-8"))
    texts = sample_texts(SUBSET, config["sample_size"], config["sample_seed"])
    print(
        f"표본 {len(texts)}문단(시드 {config['sample_seed']}), 배치 {config['batch_size']}, "
        f"최대 {config['max_tokens']}토큰, 스레드 {config['threads']}"
    )
    results = []
    for model in config["models"]:
        for backend in ["torch", "onnx"]:
            result = measure(model, backend, texts, config)
            results.append(result)
            print(
                f"{result['model']} {result['backend']}: {result['rate']:.1f}문단/초 "
                f"({result['seconds']:.1f}초), {result['dims']}차원, 잘린 문단 {result['truncated']}개",
                flush=True,
            )

    print(f"\n추정: (판정된 문단 {judged:,}개 + N)을 위의 속도로 임베딩하는 시간과 벡터 크기")
    for result in results:
        for n, count, hours, size in estimate(result["rate"], result["dims"], [*N_VALUES, corpus - judged], judged):
            print(
                f"{result['model']} {result['backend']} N={n:,}: {count:,}문단, "
                f"{hours:.2f}시간, 벡터 {size / 1e9:.2f}GB"
            )


if __name__ == "__main__":
    main()
