## Project

- 정본은 `docs/00-PLAN.md`다. 작업을 시작하기 전에 읽는다.
- 완료 검사: `make eval`(0단계에서 만든다). 통과는 실행한 명령과 출력으로 보인다.
- 색인 데이터, 모델 파일, 말뭉치는 `~/.cache/search-ranking-lab/`에 둔다. 프로젝트 폴더(`/mnt/d`)에 두지 않는다.
- 이 PC에는 Docker와 외장 GPU가 없다. OpenSearch는 단독 실행한다.
- `git push`, 원격 저장소 변경, 이슈 발행은 사용자가 지시할 때만 한다. `git stash`는 쓰지 않는다.
- 이슈를 닫을 때는 충족한 완료 조건의 상자만 채운다. 충족하지 못한 줄은 비워 두고 닫는 댓글에 이유를 한 줄 적는다.
- README와 이슈에 「운영」 「실사용자」 「프로덕션」 「대규모」를 쓰지 않는다.
- 공개되는 글(README, docs/, 이슈, 커밋 메시지)에 계정 이름이나 개인 폴더 이름이 드러나는 절대 경로를 쓰지 않는다. 홈 폴더 아래의 경로는 `~/` 기준으로 적고, 명령 출력에 들어 있으면 고쳐서 옮긴다. GitHub 계정 이름과 `/mnt/d` 같은 일반 경로는 해당하지 않는다.
- README, docs/, 이슈에 입사 지원·구직·포트폴리오에 관한 말을 쓰지 않는다. 기능을 「지원한다」는 뜻의 낱말은 해당하지 않는다.
- 이 프로젝트에는 `CLAUDE.md`를 만들지 않는다. 만들면 이 파일이 읽히지 않는다.

## Agent skills

### Issue tracker

이슈는 이 저장소의 GitHub Issues에 있고, `gh issue view <번호> --json number,title,body,labels,comments`로 읽는다(`--json`이 없으면 이 저장소에서 실패한다). 쓰고 닫는 명령은 `docs/agents/issue-tracker.md`에 있다.

### Triage labels

기본 라벨 다섯 개(`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`)를 이름 그대로 쓰고, `ready-for-agent`는 「검사 지점」 절을 사용자가 승인한 티켓에만 붙인다. See `docs/agents/triage-labels.md`.

### Domain docs

`GLOSSARY.md`와 `docs/adr/`는 아직 없고, 계획 6절의 조건이 생겼을 때만 만든다. See `docs/agents/domain.md`.
