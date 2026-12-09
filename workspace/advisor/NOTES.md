# workspace/advisor/NOTES.md — Interactive Q&A Findings

**Owner:** `advisor` (`tools/ownership_map.py`). Append-only; never edit
earlier entries retroactively (`AGENTS.md §2.8 rule 2`).

**Purpose:** Record answers, sanity checks, and empirical spot verifications
for `planner`, `orchestrator`, and `worker`. Untested hypotheses belong in
`workspace/advisor/IDEAS.md`, not here.

---

## Entry Format

```markdown
## YYYY-MM-DD — Advisor: Note {{n}} — {{one-line summary}}

**Question:** {{question as asked}}
**Method:** {{commands, files, commits, recorded config}}
**Answer:** {{finding with full provenance (Hazard 2/2c)}}
**Blind spots / caveats:** {{what was NOT checked; what would falsify this}}
**Forwarded to:** {{planner | orchestrator (math-reviewer) | BACKLOG}}

Role: advisor({{TIER_FAST}})
```

<!-- Compaction (AGENTS.md §2.13): advisor collapses closed notes past ~50k
     tokens, witnessed by a second role, committed with TW_COMPACTION=1. -->
