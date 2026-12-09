# WORKER_LOG — Worker Handoffs and Reservations

> **Append-only contract.** Owned by `worker` (`tools/ownership_map.py`).
> Records milestone execution summaries, test results, negative findings, math
> doubts (as one-line pointers for the orchestrator), and explicit in-progress
> path reservations. Earlier entries are never edited or deleted.

---

## Entry Format

```markdown
## YYYY-MM-DD — Worker: {{round / milestone}} — {{one-line outcome}}

- **Files changed:** {{repo-relative paths}}
- **Frozen gate:** `workspace/test-creator/gates/R{{N}}/m{{m}}/test_gate.py` — {{PASS | FAIL}}
- **Tests run:** `bin/tw-test ...` + `bin/tw-suite` ({{count}} passed)
- **Measured numbers:** {{values with artifact & commit provenance (Hazard 2)}}
- **Negative results:** {{what did not work, recorded honestly}}
- **Reservations:** {{paths still in progress, or none}}
- **Handoff:** {{ready for diff-adjudicator | blocked on {{X}}}}

Role: worker({{TIER_FAST}})
```

<!-- Compaction (AGENTS.md §2.13): worker collapses closed entries past ~50k
     tokens, witnessed by a second role, committed with TW_COMPACTION=1. -->
