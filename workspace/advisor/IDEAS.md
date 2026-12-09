# IDEAS-ADVISOR — Advisor Untested Ideas

> **Owner:** `advisor` (`tools/ownership_map.py`). Append-only channel for
> untested hypotheses and exploratory proposals surfaced during Q&A sessions.
> Verified findings belong in `workspace/advisor/NOTES.md`; this file holds untested
> proposals only.

---

## Entry Format

```markdown
## YYYY-MM-DD — {{title}}

- **Source:** {{workspace/advisor/NOTES.md entry | owner question}}
- **Status:** parked | proposed | graduated
- **Idea:** {{mechanism stated precisely enough to be falsifiable}}
- **Prediction:** {{observable signature if true}}
- **Cheap falsifier:** {{smallest experiment or probe that could kill it}}
- **Handed to:** `planner` (for compile consideration)

Role: advisor({{TIER_FAST}})
```

<!-- Compaction (AGENTS.md §2.13): advisor collapses closed entries past ~50k
     tokens, witnessed by a second role, committed with TW_COMPACTION=1. -->
