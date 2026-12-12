# REVIEW_LOG — Mechanical Index of Direct-Call Gate Verdicts

> **Append-only contract.** Owned by `orchestrator` (`tools/ownership_map.py`).
> Records one dated index entry per direct-call gate verdict (`plan-reviewer`,
> `test-validator`, `diff-adjudicator`, `math-reviewer`, `theorist` gate mode).
> Each verbatim verdict body lives in exactly one place — the seat's own
> directory under `workspace/<seat>/` — and this file is its mechanical index.
> Earlier entries are never edited or deleted; corrections append at the tail.

---

## Entry Format

```markdown
## YYYY-MM-DD — Gate: {{seat}} / {{round-milestone}} — {{PASS | FAIL | VOID}}

- **Target:** {{candidate patch digest / SPEC round / gate SHA-256}}
- **Artifact:** `workspace/{{seat}}/YYYY-MM-DD-{{slug}}.md`
- **Blocking findings:** {{count and one-line summary, or none}}
- **Disposition:** {{proceed to next stage | returned to author | VOID: complete packet re-dispatched}}

Role: orchestrator({{TIER_MID}})
```

<!-- Compaction (AGENTS.md §2.13): orchestrator collapses closed entries past
     ~50k tokens, witnessed by a second role, committed with TW_COMPACTION=1. -->
