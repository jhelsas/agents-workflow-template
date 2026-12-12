# State of the Project — {{PROJECT}}

**Date:** {{DATE}} *(re-dated at every compaction checkpoint, `AGENTS.md §2.13`)*
**Branch:** `{{branch}}`
**Audience:** Any agent or human picking this repository up cold. Read this
first, then follow the pointers.

---

> **Provenance notice:** Verify commit provenance (`AGENTS.md` Hazard 2) before
> citing any quantitative figure.

## 1. Project Identity and Priority Ladder

{{ONE_LINER}}. Goals in priority order:

1. **{{Goal 1 — e.g., correctness and reproducibility}}**
2. **{{Goal 2}}**
3. **{{Goal 3}}**

Later goals must never weaken earlier ones.

## 2. Current Standing ({{DATE}})

- **Headline standing claim:** {{claim with artifact & commit provenance}}
- **Key findings:** {{3–6 concise bullet points, each citing commit/artifact}}
- **Active research modules (`AGENTS.md §2.18`):** {{list R1–R4 enabled, or none}}

## 3. Repository Structure

| Path | Contents |
|---|---|
| `{{package}}/` | Core implementation |
| `tests/` | Permanent test suite (baseline verified via `bin/tw-suite`) |
| `gates/` | Frozen pre-execution acceptance gates (`gates/GATE_MANIFEST.md`) |
| `tools/` | Runtime protocol guards & ownership map |
| `roles/` | Canonical host-neutral role definitions and direct-call rubrics |
| `docs/` | Append-only inter-agent channels, specs, reports, theorist notes |
| `bin/` | Workflow wrappers (`tw-test`, `tw-suite`, `tw-commit`, `tw-review-diff`) |

## 4. Inter-Agent Channels (`AGENTS.md §2.8 rule 2`)

| Channel | Owner |
|---|---|
| `workspace/planner/SPEC.md` / `workspace/planner/STATE.md` / `workspace/planner/BACKLOG.md` | `planner` |
| `workspace/orchestrator/LOG.md` / `workspace/orchestrator/REVIEW_LOG.md` | `orchestrator` |
| `workspace/worker/LOG.md` | `worker` |
| `workspace/test-creator/IDEAS.md` / `gates/` | `test-creator` |
| `workspace/advisor/NOTES.md` / `workspace/advisor/IDEAS.md` | `advisor` *(retired — archival record, cite only)* |
| `workspace/theorist/` | `theorist` *(optional)* |
| `workspace/math-reviewer/MATH-REVIEW.md` | `math-reviewer` *(optional)* |
| `workspace/owner/INVARIANTS.md` | owner-approved |

## 5. Active Work

{{Active round in `workspace/planner/SPEC.md`, current milestone status, and next decision point.}}

## 6. Quick Pointers

| Question | Location |
|---|---|
| Operating protocol | [AGENTS.md](../../AGENTS.md) |
| Active milestones | [SPEC.md](SPEC.md) |
| Frozen acceptance gates | [GATE_MANIFEST.md](../../gates/GATE_MANIFEST.md) |
| Gate verdicts index | [REVIEW_LOG.md](../orchestrator/REVIEW_LOG.md) |
| Orchestrator ledger | [ORCHESTRATOR_LOG.md](../orchestrator/LOG.md) |
| Worker handoffs | [WORKER_LOG.md](../worker/LOG.md) |
| Deferred & written-off items | [BACKLOG.md](BACKLOG.md) |
| Executable contracts | [INVARIANTS.md](../owner/INVARIANTS.md) |

## 7. Running Tests and Commands

```bash
bin/tw-suite        # full-suite pre-commit gate (baseline: {{N}} passing)
bin/tw-test <target>  # targeted test run (env prefix + --lf guard)
```

## 8. Housekeeping State ({{DATE}})

{{Channel sizes vs. ~50k-token threshold, scheduled compactions, and open items.}}

## 9. Appended Corrections (this channel is append-only)

A correction is an appended line; the superseded text above is left in place
until the next compaction checkpoints it (`AGENTS.md` §2.6, §2.13).

- **{{DATE}} — channel ownership of the math ledger.** The §4 row above names
  `math-reviewer` beside `workspace/math-reviewer/MATH-REVIEW.md`. The owner is
  **`orchestrator`** (`AGENTS.md` §2.8 rule 2, `tools/ownership_map.py`): in
  direct-call mode the orchestrator is that ledger's single writer and lands
  each verdict under `workspace/math-reviewer/` verbatim. A `MATH-REVIEW.md`
  entry authored by the gate seat is a verdict text the orchestrator lands, not
  a write the seat makes.
- **{{DATE}} — what `docs/` is.** The §3 row above calls `docs/` "append-only
  inter-agent channels". `docs/` is the project's own user-facing
  documentation: it is not harness state, it is not append-only, and deleting
  the coordination layer leaves it untouched (`AGENTS.md` §2.0). The channels
  are the `workspace/` rows of §4 here and of `AGENTS.md` §2.8 rule 2.
