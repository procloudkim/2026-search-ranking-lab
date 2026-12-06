.PHONY: test typecheck eval rebuild subset embed-speed embed opensearch-start opensearch-status opensearch-stop index search fuse close-issue

# OpenSearch 배포본과 데이터 폴더는 저장소 밖에 둔다(docs/00-PLAN.md 4.1절 14번).
OPENSEARCH_HOME := $(HOME)/.cache/search-ranking-lab/opensearch/opensearch-3.10.1
OPENSEARCH_RUN := $(HOME)/.cache/search-ranking-lab/opensearch-run
OPENSEARCH_URL := http://127.0.0.1:9200

test:
	uv run pytest

typecheck:
	uv run mypy eval corpus search checks embed

# 저장소 안의 검색 결과 파일과 dev 정답에서 README의 결과 표를 다시 만든다(docs/00-PLAN.md 4.1절 12번).
# eval/ 폴더가 있으므로 .PHONY에 넣지 않으면 make가 이 명령을 건너뛴다.
eval:
	uv run python -m eval.table

# 옮겨 둔 원본 파일에서 부분집합, 색인, 검색 결과 파일을 차례로 다시 만든다(docs/00-PLAN.md 4.1절 12번).
# 단계마다 걸린 시간과, 끝에 산출물의 해시를 낸다. 앞 단계가 실패하면 멈춘다. OpenSearch는 띄운 채 둔다.
# time은 bash의 것을 쓴다(기본 셸 dash에서는 다른 형식의 /usr/bin/time이 실행된다).
# 부분집합의 해시는 ~/ 아래에서 재어, 출력에 홈 폴더의 절대 경로가 나오지 않게 한다.
# 끝에 baseline.trec의 해시를 내므로, 명령줄에서 INDEX를 주어도 안쪽 make에는 기준선을 준다(nori는 이슈 #17에서 넣는다).
rebuild: SHELL := /bin/bash
rebuild: opensearch-start
	time $(MAKE) --no-print-directory subset
	time $(MAKE) --no-print-directory index INDEX=baseline
	time $(MAKE) --no-print-directory search INDEX=baseline
	cd ~/.cache/search-ranking-lab && sha256sum subset/passages.jsonl
	sha256sum artifacts/runs/baseline.trec

subset:
	uv run python -m corpus.subset

# 후보 임베딩 모델의 CPU 속도를 잰다(이슈 #9). torch 등은 embed 묶음에만 있어서 --group embed로 설치한다.
embed-speed:
	uv run --group embed python -m embed.speed

# 부분집합과 dev 질의를 EMBED의 설정 파일로 임베딩한다(이슈 #13). 벡터는 ~/.cache/search-ranking-lab/embeddings/에,
# 목록 파일은 artifacts/embeddings/에 둔다. embed/ 폴더가 있으므로 .PHONY에 넣는다.
# 기본은 PyTorch이고, make embed EMBED=embed/model_onnx.toml은 같은 모델을 ONNX Runtime으로 실행한다(이슈 #14).
EMBED := embed/model.toml

embed:
	uv run --group embed python -m embed.vectors $(EMBED)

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

# 색인 이름. queries/opensearch/의 index/와 search/에서 같은 이름의 파일을 쓰고, 검색 결과 파일도 이 이름이다.
# 기본은 기준선이고, nori 색인은 make index search INDEX=nori로 만들고 검색한다.
# 벡터 색인(INDEX=vector)은 make embed가 만든 임베딩을 넣고, OpenSearch에 k-NN 플러그인이 있어야 한다(이슈 #13).
# INDEX=vector_onnx는 ONNX Runtime으로 만든 임베딩을 넣는다(이슈 #14). 색인마다 넣는 임베딩은 embed/vectors.py의 EMBEDDINGS가 정한다.
# := 로 정해서, 같은 이름의 환경 변수가 있어도 명령줄에서 주지 않으면 기준선이 된다.
INDEX := baseline

index:
	uv run python -m search.index queries/opensearch/index/$(INDEX).json

search:
	uv run python -m search.run queries/opensearch/search/$(INDEX).json

# nori와 ONNX Runtime 벡터의 검색 결과 파일을 RRF로 합쳐 artifacts/runs/rrf.trec과 그 목록 파일을 만든다(이슈 #15).
# OpenSearch는 쓰지 않는다. 설정(입력, k, 받는 건수, 결과 건수)은 search/rrf.toml에 있다.
fuse:
	uv run python -m search.fuse search/rrf.toml

# 이슈 하나를 닫는다(docs/agents/issue-tracker.md). 인자를 받지 않고 아래 폴더의 세 파일을 읽는다:
# number(이슈 번호), body.md(충족한 완료 조건의 상자만 채운 본문), comment.md(닫는 댓글).
# 에이전트에게는 정확히 `make close-issue`만 허락하므로, 인자로 다른 명령을 끼워 넣을 수 없다.
# 본문은 지금의 본문과 상자의 채움 말고는 같아야 한다. 끝나면 세 파일을 지워 다음 이슈에 같은 파일을 쓰지 않게 한다.
CLOSE_ISSUE := $(HOME)/.cache/search-ranking-lab/close-issue

close-issue: SHELL := /bin/bash
close-issue:
	@set -euo pipefail; d=$(CLOSE_ISSUE); n=$$(cat $$d/number); \
	[[ $$n =~ ^[0-9]+$$ ]] || { echo "number에는 이슈 번호만 적는다: $$n"; exit 1; }; \
	uv run python -m checks.public_text issue $$d/body.md; \
	uv run python -m checks.public_text issue $$d/comment.md; \
	diff -B <(gh issue view $$n --json body --jq .body | sed 's/^- \[x\]/- [ ]/') <(sed 's/^- \[x\]/- [ ]/' $$d/body.md) \
		|| { echo "body.md가 #$$n의 본문과 상자의 채움 말고도 다르다"; exit 1; }; \
	gh issue edit $$n --body-file $$d/body.md; \
	gh issue comment $$n --body-file $$d/comment.md; \
	gh issue close $$n; \
	rm $$d/number $$d/body.md $$d/comment.md
