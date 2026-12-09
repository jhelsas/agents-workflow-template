# IDEAS-REVIEWER — Test-Creator Untested Ideas

> **Owner:** `test-creator` (`tools/ownership_map.py`). Append-only channel for
> edge cases, invariants, hypotheses, and candidate falsifiers noticed while
> designing frozen acceptance gates. Earlier entries are never edited; when an
> idea graduates into `workspace/planner/SPEC.md`, append a graduation line citing the round and
> milestone.

---

## Entry Format

```markdown
## YYYY-MM-DD — {{title}}

- **Source:** {{gate design | invariant audit | report}}
- **Status:** parked | proposed | graduated
- **Observation:** {{grounded evidence with provenance}}
- **Candidate mechanism:** {{precise falsifiable claim}}
- **Cheap falsifier:** {{smallest test or probe that could refute it}}

Role: test-creator({{TIER_STRONG}})
```

<!-- Compaction (AGENTS.md §2.13): test-creator collapses graduated/refuted
     entries past ~50k tokens, witnessed by a second role, TW_COMPACTION=1. -->
