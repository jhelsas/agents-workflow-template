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
| `SPEC.md` / `docs/STATE-OF-THE-PROJECT.md` / `docs/BACKLOG.md` | `planner` |
| `docs/ORCHESTRATOR_LOG.md` / `docs/REVIEW_LOG.md` | `orchestrator` |
| `docs/WORKER_LOG.md` | `worker` |
| `docs/IDEAS-REVIEWER.md` / `gates/` | `test-creator` |
| `ADVISOR_NOTES.md` / `docs/IDEAS-ADVISOR.md` | `advisor` |
| `docs/theorist/` | `theorist` *(optional)* |
| `math/MATH-REVIEW.md` | `math-reviewer` *(optional)* |
| `docs/INVARIANTS.md` | owner-approved |

## 5. Active Work

{{Active round in `SPEC.md`, current milestone status, and next decision point.}}

## 6. Quick Pointers

| Question | Location |
|---|---|
| Operating protocol | [AGENTS.md](../AGENTS.md) |
| Active milestones | [SPEC.md](../SPEC.md) |
| Frozen acceptance gates | [GATE_MANIFEST.md](../gates/GATE_MANIFEST.md) |
| Gate verdicts index | [REVIEW_LOG.md](REVIEW_LOG.md) |
| Orchestrator ledger | [ORCHESTRATOR_LOG.md](ORCHESTRATOR_LOG.md) |
| Worker handoffs | [WORKER_LOG.md](WORKER_LOG.md) |
| Deferred & written-off items | [BACKLOG.md](BACKLOG.md) |
| Executable contracts | [INVARIANTS.md](INVARIANTS.md) |

## 7. Running Tests and Commands

```bash
bin/tw-suite        # full-suite pre-commit gate (baseline: {{N}} passing)
bin/tw-test <node>  # targeted test run (env prefix + --lf guard)
```

## 8. Housekeeping State ({{DATE}})

{{Channel sizes vs. ~50k-token threshold, scheduled compactions, and open items.}}
