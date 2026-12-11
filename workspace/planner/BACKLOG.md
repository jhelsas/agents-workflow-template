# BACKLOG — Deferred Milestones and Evidenced Write-Offs

> **Owner:** `planner` (`tools/ownership_map.py`). Append-only register of
> deferred milestones, parked todos, and deliberate write-offs. Active work
> lives in [`workspace/planner/SPEC.md`](../SPEC.md); untested ideas live in
> [`workspace/test-creator/IDEAS.md`](../test-creator/IDEAS.md) and the **archival**
> [`workspace/advisor/IDEAS.md`](../advisor/IDEAS.md) (retired seat — cite only).
>
> **Write-off rule:** An item may be written off only with an explicit reason
> and a pointer to committed evidence (report, commit, or falsification run).

---

## Deferred Milestones

| Item | Description | Source | Unblock Condition / Gate | Status |
|---|---|---|---|---|
| `{{id}}` | {{one line}} | `workspace/planner/SPEC.md` Round `{{N}}` | {{condition}} | deferred |

## Deferred Todos

- **{{todo}}** — {{one line; owner; gate condition}}.

## Written-Off Items (Do-Not-Re-Propose Register)

| Item | Reason | Evidence |
|---|---|---|
| `{{id}}` | {{refuted / superseded / out of scope}} | {{report or commit hash}} |

<!-- Compaction (AGENTS.md §2.13): planner compacts closed items past ~50k
     tokens, witnessed by a second role, committed with TW_COMPACTION=1. -->
