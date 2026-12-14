# REGISTRY.md — Optional Process-Finding Register

> **OPTIONAL.** This optional process registry is not active unless the project
> enables it. It is not compaction-eligible and grants no authority.
>
> **Owner:** `orchestrator`. **Append-only:** a correction is a new entry that
> supersedes by id.
>
> This is a process-finding register only and is not the mandatory incident
> register; the project incident register is named with its owner in
> `workspace/planner/STATE.md` section 4.
>
> **This is a schema, not a register.** The table below ships empty; no entry
> ships.

---

## 1. Process-finding schema

| finding id | recorded date | class | channel reference | status |
|---|---|---|---|---|

The `class` column accepts only this closed vocabulary:

- `rule-drift` — a recorded rule drifted from the shipped instruction layer.
- `path-drift` — a literal path drifted from the shipped tree.
- `evidence-gap` — a recorded claim lacks its supporting artifact.
- `schema-gap` — a channel schema lacks a required field.

The `status` column records whether the finding is open or closed. A finding
records a process defect only; it grants no authority, creates no verdict, and
is never a live channel or a compaction-eligible record.
