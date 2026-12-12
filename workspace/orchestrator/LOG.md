# ORCHESTRATOR_LOG — Round Dispatch & Gate Ledger

> **Append-only contract.** Owned by `orchestrator` (`tools/ownership_map.py`).
> Records round starts, direct-call gate dispatches (`plan-reviewer`,
> `test-validator`, `diff-adjudicator`, `math-reviewer`, `theorist`), worker
> handoffs, commit hashes, and escalations. Earlier entries are never edited or
> deleted (compacted on schedule per `AGENTS.md §2.13`).

---

## Entry Format

```markdown
## YYYY-MM-DD — Round {{N}} / Milestone {{m}} — {{status}}

- **Plan review:** {{PASS | FAIL | VOID}} (`workspace/plan-reviewer/{{file}}`)
- **Frozen gate:** `gates/R{{N}}/m{{m}}/test_gate.py` — validator {{PASS | FAIL | VOID}}
- **Worker patch & suite:** `bin/tw-suite` {{count}} passed
- **Diff adjudication:** {{PASS | FAIL | VOID}} (`workspace/diff-adjudicator/{{file}}`)
- **Math review (if applicable):** {{PASS | FAIL | VOID | N/A}} (`workspace/math-reviewer/{{file}}`)
- **Commit:** `{{hash}}`
- **Next action:** {{next milestone | escalate to planner | round closed}}

Role: orchestrator({{TIER_MID}})
```
