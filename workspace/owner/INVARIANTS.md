# INVARIANTS.md — Owner-Approved Contract Register

> **Owner:** the owner. **Append-only. Never compacted.**
>
> **This is a schema, not a register.** The table ships empty; no entry ships.

---

## 1. Contract-register schema

| contract | scope | witness | status | evidence |
|---|---|---|---|---|

The fields mean:

- **contract:** the protected obligation the owner approves.
- **scope:** the files, behaviors, or decisions the contract covers.
- **witness:** the check that would detect a violation of the contract.
- **status:** whether the contract is approved or retired.
- **evidence:** the dated artifact or record that supports the entry.

An approved entry in this register is the sole protected-contract trigger. The
protected contract is the owner-approved obligation; a change to it is a
protected-contract change. The entry's witness and evidence name any specialist
rubric that gates the contract. A non-mathematical contract uses the
owner-approved witness its entry names, not an assumed math rubric.

When the specialist is unstaffed, the plan records the fallback rather than
implying a review that did not occur: owner review is a dated owner record in the
entry's evidence field or a shared report, and explicit no-review is the plan or
LOG entry. The review precedes the commit that lands the named artifact.

An entry is appended by the owner and never rewritten or compacted. A retired
contract stays in the register as a dated record.
