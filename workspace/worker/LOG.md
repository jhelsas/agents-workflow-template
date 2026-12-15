# LOG.md — Handovers and Reservations

> **Owner:** `worker`. **Append-only:** a correction appends at the tail.
> **Seat tier:** `{{TIER_FAST}}`. Model identifiers live only in `tiers.toml`.
>
> **The handover is uncommitted.** A milestone's change set is handed over for
> adjudication and is committed only after the diff adjudicator returns `PASS`.
> Committing first inverts the gate.
>
> **This is a schema, not a log.** The entry below is a format to copy; no entry
> ships.

---

## 1. Entry format

```text
## <YYYY-MM-DD> — `<milestone-id>` — `<one-line outcome>`

- **Files changed:** `<repo-relative paths>`
- **Frozen gate:** `gates/R<NN>/<milestone-id>/gen-<NN>/` — the frozen generation is taken from the PASS manifest row; baseline class recorded at class; post-change result `<PASS | FAIL>`
- **Commands and results:** `<exact commands>` — `<passed count> passed, <failed count> failed`
- **Boundary sweep:** `<modules — command — live negative control result>`
- **Boundary sweep inapplicable:** `Boundary sweep: inapplicable — <reason>` when the named check does not apply; a recorded inapplicability statement replaces the run, never a silent skip, and one sweep is run per milestone.
- **Runaway count:** `<count — zero is a valid value>`
- **Measured values with provenance:** `<each number with the revision and the command that produced it>`
- **Negative results:** `<what did not work, recorded honestly>`
- **Reservations:** `<paths still in progress, or none>`
- **Handover:** `<uncommitted and ready for adjudication | blocked on ...>`

Role: worker(<model>)
Lane: W<n> <agent-id>(<model>)
```

---

## 2. Serial lane handoffs

When a compile dispatches serial lanes, each lane appends its own handover and
`Lane: W<n> <agent-id>(<model>)` line to this log serially; no two lanes write
this log concurrently. The `Role:` line carries the authoring seat and its model
identifier, never a capability-tier symbol and never a double-brace token.

---

## 3. Non-negotiables

- **Only the milestone's files.** A path the milestone does not name is not mine
  to write.
- **Permanent tests only when named in the milestone.** The worker may write
  `tests/` only when the milestone names the path, including new files; the worker
  never writes `gates/`.
- **Baseline class and post-change result are separate.** The frozen gate's
  baseline class is recorded at its declared class (RED-first or GREEN-baseline),
  and the post-change pass is recorded separately after the change.
- **Never edit a frozen gate.** A gate that looks wrong stops the milestone; a
  rejected gate tree opens a fresh test-creator generation (the planner
  recompiles plans only, and never writes gate trees). Making a failing gate
  green by changing the oracle is not an option.
- **One change at a time**, so attribution stays clean.
- **A switch lands with its reach check.** A new option that no output reflects is
  an unfinished milestone.
- **The last-failed loop.** Inside a milestone, run the milestone's test; on a
  failure, re-run the recorded failing target with `--lf` where a selector exists,
  otherwise re-issue the explicit recorded target (the explicit-target fallback);
  repeat only that until it passes.
- **Report a negative result as a result.** Never quietly drop what did not work.

---

## 4. Compaction eligibility

This worker log is not compaction-eligible and stays as written. Only closed
rounds in `workspace/planner/SPEC.md` and closed index entries in
`workspace/orchestrator/REVIEW_LOG.md` are eligible for compaction.
