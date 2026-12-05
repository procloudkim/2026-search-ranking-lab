# queries

코드 밖에 둔 질의문의 색인 문서다(docs/00-PLAN.md 원칙 10, 4.1절 8번). 이 폴더의 파일을 파일마다 한 줄씩 적는다. 경로는 이 폴더를 기준으로 적는다.

적힌 파일 목록과 실제 파일 목록이 일치하는지는 `make test`가 검사한다(계획 7절 검사 6).

| 파일 | 무엇을 하는지 | 쓰는 단계 |
|---|---|---|
| `opensearch/index/baseline.json` | 기준선 색인의 설정과 매핑. 샤드 1개, 복제본 0개이고, 제목과 본문을 형태소 분석 없이 `standard` 분석기로 나눈다. 제목과 본문은 `copy_to`로 한 필드(`contents`)에도 넣는다. BM25 매개변수는 적지 않아서 OpenSearch의 기본값을 쓴다 | 0단계 |
| `opensearch/search/baseline.json` | 기준선 검색 질의. `contents` 필드를 `match`로 검색해 질의마다 100건을 받는다. 점수가 같은 문단은 문단 ID의 오름차순으로 놓는다. `{{query}}` 자리에 코드가 질의문을 넣는다 | 0단계 |
| `opensearch/index/nori.json` | nori 키워드 검색 색인의 설정과 매핑. `baseline.json`에서 세 필드의 분석기만 nori 플러그인의 `nori` 분석기로 바꾸었다. 분석기의 설정(`analysis`)은 적지 않아서 분해 방식과 품사 필터는 플러그인의 기본값이다 | 1단계 |
| `opensearch/search/nori.json` | nori 키워드 검색 질의. 내용은 `search/baseline.json`과 같고, `match`가 `contents` 필드의 분석기(`nori`)로 질의문을 나눈다. 파일 이름이 검색할 색인(`nori`)을 정한다 | 1단계 |
