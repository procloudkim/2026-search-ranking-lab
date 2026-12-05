.PHONY: test typecheck eval subset opensearch-start opensearch-status opensearch-stop index search

# OpenSearch 배포본과 데이터 폴더는 저장소 밖에 둔다(docs/00-PLAN.md 4.1절 14번).
OPENSEARCH_HOME := $(HOME)/.cache/search-ranking-lab/opensearch/opensearch-3.10.1
OPENSEARCH_RUN := $(HOME)/.cache/search-ranking-lab/opensearch-run
OPENSEARCH_URL := http://127.0.0.1:9200

test:
	uv run pytest

typecheck:
	uv run mypy eval corpus search checks

# 저장소 안의 검색 결과 파일과 dev 정답에서 README의 결과 표를 다시 만든다(docs/00-PLAN.md 4.1절 12번).
# eval/ 폴더가 있으므로 .PHONY에 넣지 않으면 make가 이 명령을 건너뛴다.
eval:
	uv run python -m eval.table

subset:
	uv run python -m corpus.subset

# 데몬이 출력 파이프를 붙잡으면 이 명령의 출력을 받는 쪽이 끝나지 않으므로, 데몬의 출력은 파일로 보낸다.
opensearch-start:
	@if curl -fs -o /dev/null $(OPENSEARCH_URL); then echo "이미 떠 있다: $(OPENSEARCH_URL)"; exit 0; fi; \
	mkdir -p $(OPENSEARCH_RUN); \
	$(OPENSEARCH_HOME)/bin/opensearch -d -p $(OPENSEARCH_RUN)/pid \
		-Epath.data=$(OPENSEARCH_RUN)/data -Epath.logs=$(OPENSEARCH_RUN)/logs \
		-Ediscovery.type=single-node -Enetwork.host=127.0.0.1 -Ehttp.port=9200 \
		> $(OPENSEARCH_RUN)/start.out 2>&1; \
	if curl -fs -o /dev/null --retry 60 --retry-delay 1 --retry-connrefused $(OPENSEARCH_URL); then \
		echo "떴다: $(OPENSEARCH_URL)"; \
	else \
		echo "60초 안에 응답하지 않았다. 띄울 때의 출력과 로그의 끝:"; \
		cat $(OPENSEARCH_RUN)/start.out; tail -n 20 $(OPENSEARCH_RUN)/logs/opensearch.log 2>/dev/null; exit 1; \
	fi

opensearch-status:
	@curl -fs '$(OPENSEARCH_URL)/_cluster/health?filter_path=status,number_of_nodes,unassigned_shards&pretty' \
		|| { echo "응답하지 않는다: $(OPENSEARCH_URL)"; exit 1; }
	@curl -fs '$(OPENSEARCH_URL)/_cat/indices?v&h=health,status,index,pri,rep,docs.count,store.size'

# pid 파일이 낡아 그 번호를 다른 프로세스가 쓰고 있을 수 있으므로, OpenSearch의 프로세스인지 확인한 뒤에만 끝낸다.
opensearch-stop:
	@pid=$$(cat $(OPENSEARCH_RUN)/pid 2>/dev/null); \
	if [ -z "$$pid" ] || ! ps -p $$pid -o args= 2>/dev/null | grep -q org.opensearch.bootstrap.OpenSearch; then \
		if curl -fs -o /dev/null $(OPENSEARCH_URL); then \
			echo "pid 파일로 OpenSearch를 찾지 못했는데 $(OPENSEARCH_URL)은 응답한다. 직접 확인한다."; exit 1; \
		fi; \
		echo "떠 있지 않다"; exit 0; \
	fi; \
	kill $$pid; \
	timeout 60 tail --pid=$$pid -f /dev/null; \
	if curl -fs -o /dev/null $(OPENSEARCH_URL); then echo "60초 안에 내려가지 않았다"; exit 1; fi; \
	echo "내렸다"

index:
	uv run python -m search.index queries/opensearch/index/baseline.json

search:
	uv run python -m search.run queries/opensearch/search/baseline.json
