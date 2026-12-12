# MATH-REVIEW — Formal Math Gate Ledger (Optional)

> **Append-only contract.** Owned by `orchestrator` (`tools/ownership_map.py`):
> in stateless direct-call mode (§2.17) it is the single writer of this ledger
> and lands each verdict under `workspace/math-reviewer/`. Earlier entries are
> never edited or deleted; corrections append as new dated sections.
>
> **Routing (`AGENTS.md §2.8 rule 9`):** Any role that spots a mathematical
> doubt logs a one-line pointer in its own channel. The `orchestrator` packages
> the equation, assumptions, or core-math diff (`bin/tw-review-diff`) and
> invokes `math-reviewer` directly as a stateless gate before execution or
> commit.

---

## Entry Format

```markdown
## YYYY-MM-DD — Math Reviewer: {{item}} — {{PASS | FAIL | VOID}}

- **Target:** {{SPEC milestone / derivation / candidate diff}}
- **Assumptions checked:** {{domain, coordinate frame, conventions, edge cases}}
- **Findings:** {{exact equation/line errors or counterexamples, or none}}
- **Proposal:** {{minimal corrected formula or check to land via worker/planner}}

Role: orchestrator({{TIER_MID}})
```

<!-- Compaction (AGENTS.md §2.13): collapse closed entries past ~50k tokens,
     witnessed by a second role, committed with TW_COMPACTION=1. -->
