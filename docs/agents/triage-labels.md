# Triage Labels

The skills speak in terms of five canonical triage roles. This file maps those roles to the actual label strings used in this repo's issue tracker.

| Label in mattpocock/skills | Label in our tracker | Meaning                                  |
| -------------------------- | -------------------- | ---------------------------------------- |
| `needs-triage`             | `needs-triage`       | Maintainer needs to evaluate this issue  |
| `needs-info`               | `needs-info`         | Waiting on reporter for more information |
| `ready-for-agent`          | `ready-for-agent`    | Fully specified, ready for an AFK agent  |
| `ready-for-human`          | `ready-for-human`    | Requires human implementation            |
| `wontfix`                  | `wontfix`            | Will not be actioned                     |

When a skill mentions a role (e.g. "apply the AFK-ready triage label"), use the corresponding label string from this table.

Edit the "Label in our tracker" column to match whatever vocabulary you actually use.

## `ready-for-agent` and test seams

TDD 스킬은 검사를 쓰기 전에 검사 지점(seam)을 사용자와 합의하라고 한다. 이 저장소에서 그 합의는 티켓 본문에 둔다.

- 티켓 본문에 「검사 지점」 절을 둔다. 검사 지점마다 한 줄로, 무엇을 잡고 무엇을 놓치는지 적는다.
- `ready-for-agent`는 사용자가 「검사 지점」 절까지 승인한 티켓에만 붙인다. 절이 없거나 승인 전인 티켓은 `needs-triage`로 둔다.
- `/implement`는 「검사 지점」 절의 검사 지점을 합의된 것으로 보고 그대로 쓴다. 다른 지점에 검사를 더해야 하면, 검사를 쓰기 전에 사용자에게 묻는다.
