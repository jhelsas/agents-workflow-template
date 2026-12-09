# INVARIANTS — Executable Contract Register

> **Purpose:** Every entry states a contract the implementation is *supposed*
> to satisfy, paired with an executable witness test. `test-creator` uses this
> register to author frozen gates (`workspace/test-creator/gates/`); `diff-adjudicator` checks patches
> against it.
>
> **Binding rules:**
> 1. **Contracts, not current behavior:** State the intended mathematical or
>    behavioral law, never whatever the code currently happens to output.
> 2. **Explicit scope:** Enumerate every mode, module, or code path governed by
>    the invariant (never write vague "all modes" without listing them).
> 3. **Owner-approved lifecycle:** Entries are added on owner approval and never
>    silently dropped; retirements require a recorded entry in
>    `workspace/orchestrator/REVIEW_LOG.md`.

---

## Entry Format

```markdown
### INV-{{nnn}}: {{one-line law}}

- **Contract:** {{exact equation or input/output property}}
- **Scope:** {{enumerated list of modes / modules / paths}}
- **Witness:** `tests/test_invariants.py::{{test_name}}` (or frozen gate path)
- **Status:** unimplemented | partially implemented | implemented
- **Evidence:** {{incident, derivation, or report that established the contract}}
```
