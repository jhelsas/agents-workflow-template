# REVIEW_LOG — Mechanical Index of Direct-Call Gate Verdicts

> **Append-only contract.** Owned by `orchestrator` (`tools/ownership_map.py`).
> Records one dated index entry per direct-call gate verdict (`plan-reviewer`,
> `test-validator`, `diff-adjudicator`, `math-reviewer`, `theorist` gate mode).
> Full verdict bodies live in immutable dated files under `workspace/_shared/reports/`.
> Earlier entries are never edited or deleted; corrections append at the tail.

---

## Entry Format

```markdown
## YYYY-MM-DD — Gate: {{seat}} / {{round-milestone}} — {{PASS | FAIL}}

- **Target:** {{candidate patch digest / SPEC round / gate SHA-256}}
- **Artifact:** `workspace/_shared/reports/YYYY-MM-DD-{{slug}}.md`
- **Blocking findings:** {{count and one-line summary, or none}}
- **Disposition:** {{proceed to next stage | returned to author}}

Role: orchestrator({{TIER_MID}})
```

<!-- Compaction (AGENTS.md §2.13): orchestrator collapses closed entries past
     ~50k tokens, witnessed by a second role, committed with TW_COMPACTION=1. -->
