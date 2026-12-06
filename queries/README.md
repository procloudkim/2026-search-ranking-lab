# queries

코드 밖에 둔 질의문의 색인 문서다(docs/00-PLAN.md 원칙 10, 4.1절 8번). 이 폴더의 파일을 파일마다 한 줄씩 적는다. 경로는 이 폴더를 기준으로 적는다.

적힌 파일 목록과 실제 파일 목록이 일치하는지는 `make test`가 검사한다(계획 7절 검사 6).

| 파일 | 무엇을 하는지 | 쓰는 단계 |
|---|---|---|
| `opensearch/index/baseline.json` | 기준선 색인의 설정과 매핑. 샤드 1개, 복제본 0개이고, 제목과 본문을 형태소 분석 없이 `standard` 분석기로 나눈다. 제목과 본문은 `copy_to`로 한 필드(`contents`)에도 넣는다. BM25 매개변수는 적지 않아서 OpenSearch의 기본값을 쓴다 | 0단계 |
| `opensearch/search/baseline.json` | 기준선 검색 질의. `contents` 필드를 `match`로 검색해 질의마다 100건을 받는다. 점수가 같은 문단은 문단 ID의 오름차순으로 놓는다. `{{query}}` 자리에 코드가 질의문을 넣는다 | 0단계 |
| `opensearch/index/nori.json` | nori 키워드 검색 색인의 설정과 매핑. `baseline.json`에서 세 필드의 분석기만 nori 플러그인의 `nori` 분석기로 바꾸었다. 분석기의 설정(`analysis`)은 적지 않아서 분해 방식과 품사 필터는 플러그인의 기본값이다 | 1단계 |
| `opensearch/search/nori.json` | nori 키워드 검색 질의. 내용은 `search/baseline.json`과 같고, `match`가 `contents` 필드의 분석기(`nori`)로 질의문을 나눈다. 파일 이름이 검색할 색인(`nori`)을 정한다 | 1단계 |
| `opensearch/index/vector.json` | 벡터 검색 색인의 설정과 매핑. k-NN 플러그인의 `knn_vector` 필드에 문단의 임베딩(384차원)을 넣는다. 엔진만 `lucene`으로 적고 거리(`l2`)와 HNSW 매개변수는 플러그인의 기본값이다. 엔진을 적지 않은 색인은 `faiss`의 네이티브 라이브러리를 찾지 못해 서버가 멈췄다(`docs/log.md`의 이슈 #13). 샤드 1개, 복제본 0개다. 다시 만들어도 같은 그래프가 되도록 시간에 따라 세그먼트를 만드는 세 가지를 막는다: 자동 새로 고침은 끄고(`refresh_interval` -1), 백그라운드 병합(티어마다 세그먼트 100개까지)과 translog 크기로 하는 플러시(문턱 10gb)는 문턱을 올린다. 세그먼트는 `search/index.py`가 문서 10,000개마다 새로 고쳐 나누고, 끝에 한 세그먼트로 병합한다 | 1단계 |
| `opensearch/search/vector.json` | 벡터 검색 질의. 질의의 임베딩으로 가까운 문단 100건을 근사 검색(HNSW)으로 받는다. 정렬은 `search/baseline.json`과 같다. `{{vector}}` 자리에 코드가 질의 벡터를 넣는다 | 1단계 |
| `opensearch/index/vector_onnx.json` | ONNX Runtime 벡터 검색 색인의 설정과 매핑. 내용은 `index/vector.json`과 같고, 넣는 임베딩만 다르다: 같은 모델을 ONNX Runtime으로 실행해 만든 임베딩(`embed/model_onnx.toml`)이다. 파일 이름이 색인 이름(`vector_onnx`)을 정하고, 색인 이름마다 넣는 임베딩은 `embed/vectors.py`의 `EMBEDDINGS`가 정한다 | 1단계 |
| `opensearch/search/vector_onnx.json` | ONNX Runtime 벡터 검색 질의. 내용은 `search/vector.json`과 같고, `{{vector}}` 자리에 ONNX Runtime으로 만든 질의 벡터가 들어간다 | 1단계 |
