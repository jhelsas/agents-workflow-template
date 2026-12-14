# LOG.md — Dispatch and Gate Ledger

> **Owner:** `orchestrator`. **Append-only:** a correction is a new entry that
> supersedes by id.
> **Seat tier:** `{{TIER_MID}}`. Model identifiers live only in `tiers.toml`.
>
> **Records:** every round opened, every gate dispatched with its pinned digest,
> every delegation authorized, every manual-mode check equivalent and its
> recorded evidence, every owner word, every hatch record, every handover, every
> gate run and its transcript, every adjudication, every record-only commit and
> every gated commit, and every escalation.
>
> **Also records, and this is not optional:** before a delegated session is
> dispatched, the archive check for that generation — the exact command and its
> exit status — or, in manual mode, the equivalent recorded byte and envelope
> checks with their evidence.
>
> **Mechanical landing record.** This LOG, not `workspace/planner/SPEC.md`, is
> the mechanical landing record. On round close the orchestrator makes the close
> handoff to the planner; the close-dispatched planner appends the status
> transition and the closed-round row in `workspace/planner/SPEC.md`, while this
> ledger keeps the execution history.
>
> **This is a schema, not a ledger.** The entry below is a format to copy; no
> entry ships.

---

## 1. Entry format

```text
## <YYYY-MM-DD> — round <N> / <milestone-id> — <opened | gated | handed over | committed | parked>

- **Delegation dispatched:** `<agent-id>`, generation `<NN>`, session `<session-id>`
  - archive check: `<exact command>` -> exit `<0 | non-zero>` *(recorded before dispatch)*
  - manual-mode check evidence: `<equivalent recorded byte and envelope checks, or none>`
- **Gate calls:** `<gate seat>` — input digest `<sha256>` — capture `<path>`
- **Gate run:** `<exact command>` — `<passed count> passed, <failed count> failed`
- **Handover:** `workspace/worker/LOG.md` — `<uncommitted | reserved>`
- **Adjudication:** `<PASS | FAIL | VOID>` — `<capture path>`
- **Record-only commit:** `<revision>` — `<evidence paths only, never mixed with a gated artifact>`
- **Commit:** `<revision>` — `<the paths it owns>`
- **Next action:** `<next milestone | return to the author | escalate | round closed>`

Role: orchestrator(<model>)
```

A record-only commit carries evidence alone — dispatch records, gate logs,
verdict captures, rejected-generation bytes, and FAIL or PARK evidence — and never
mixes with a gated artifact; the orchestrator lands record-only commits separately.

---

## 2. Failed call, PARK, owner-word, and hatch records

A failed call or parked gate uses its own fields inside the ledger and never
invents a verdict, usage count, or capture. Where a response exists it is captured
write-once before indexing; `capture: <path | none>` names the capture path, and
`none` is used only when no response bytes were received.

```text
- **Attempt:** `<id>`
- **Leg:** `<id>`
- **Failure:** `<transport | truncation | missing usage | model mismatch | invalid schema | unwitnessed | PASS with blocking finding | failed Checks row>`
- **Input digest (SHA-256):** `<hex or none>`
- **Capture:** <path | none>
- **Disposition:** PARK
- **Next action:** `<new owner word required / escalated>`
```

- **Owner-word record:** date `<YYYY-MM-DD>`, text `<verbatim owner wording>`, artifact digest `<SHA-256 of the artifact the word speaks to>`. A new call on the same artifact requires a new owner word recorded here with its date, text, and artifact digest.
- **Hatch record:** path `<the crossed path>`, reason `<mandatory non-empty owner reason>`, date `<YYYY-MM-DD>`, artifact digest `<SHA-256 of the artifact the crossing lands>`, authorization flag `<explicit owner hatch authorization flag>`; records the owner-authorized hatch opened for the crossing, with the explicit authorization flag and mandatory non-empty reason both logged alongside the artifact digest and date.

---

## 3. What an entry never contains

- **A paraphrase of a verdict.** The verdict's full text lives in the seat's own
  directory; this ledger points at it.
- **An unrecorded dispatch.** A delegation with no archive-check line above it
  was never authorized.
- **A second status field for the round.** The round's status is the planner's
  appended transition line; this ledger owns the execution history.

---

## 4. Compaction eligibility

This dispatch log is not compaction-eligible and stays as written. Only closed
rounds in `workspace/planner/SPEC.md` and closed index entries in
`workspace/orchestrator/REVIEW_LOG.md` are eligible for compaction; the payload
archive and `gates/GATE_MANIFEST.md` are not eligible either.
