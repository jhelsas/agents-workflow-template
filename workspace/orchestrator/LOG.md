# LOG.md — Dispatch and Gate Ledger

> **Owner:** `orchestrator`. **Append-only:** a correction is a new entry that
> supersedes by id.
> **Seat tier:** `{{TIER_MID}}`. Model identifiers live only in `tiers.toml`.
>
> **Records:** every round opened, every gate dispatched with its pinned digest,
> every delegation authorized, every manual-mode copy creation and its
> step-0/consume handshake record, every manual-mode check equivalent and its
> recorded evidence, every owner word, every hatch record, every handover, every
> gate run and its transcript, every adjudication, every record-only commit and
> every gated commit, every panel-outcome record, and every escalation.
>
> **Also records, and this is not optional:** before a delegated session is
> dispatched, the archive check for that generation — the exact command and its
> exit status — or, in manual mode, the equivalent recorded byte and envelope
> checks with their evidence.
>
> **Mechanical landing record.** This LOG, not `workspace/planner/SPEC.md`, is
> the mechanical landing record. On round close the orchestrator records the
> round-close declaration and close-dispatches the planner; the close-dispatched
> planner appends the status transition and the closed-round row in
> `workspace/planner/SPEC.md`, while this ledger keeps the execution history.
>
> **P3 transcript sources.** The worker runs the whole-suite command and the
> boundary sweep at P2 and produces the suite/sweep transcripts the orchestrator
> forwards at P3; the orchestrator's manifest-scoped gate run is the second
> source; one sweep per milestone. The whole-suite run is required only on a code
> touch: for a documentation-only milestone the worker does not run the whole
> suite, the whole-suite transcript is recorded in the packet as inapplicable and
> replaced by the targeted checks (the milestone's exact targeted command and the
> boundary sweep), and the packet carries those targeted transcripts instead.
>
> **This is a schema, not a ledger.** The entry below is a format to copy; no
> entry ships.

---

## 1. Entry format

```text
## <YYYY-MM-DD> — round <N> / <milestone-id> — <opened | gated | handed over | committed | parked>

- **Delegation dispatched:** `<agent-id>`, generation `<NN>`, session `<session-id>`
  - archive check: `<exact command>` -> exit `<0 | non-zero>` *(recorded before dispatch; in manual mode the equivalent check is performed and recorded before the first dispatch)*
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
Record-only commits are path-disjoint from the pending change set, and the base
check is per-path blob equality, so a path-disjoint record may land at any time. A
record-only commit's revision is cited by the next record; the round's final record
is cited by the next round's opening entry. Manual-mode payload work records its
own copy creation and its step-0/consume handshake. The two rejected-generation
record-only commits land separately: the rejected bytes under the test-creator
trailer and the verdict capture under the orchestrator trailer.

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
- **Panel-outcome record:** the leg count, each leg's capture path, the PASS, FAIL, VOID, or failed tally, the outcome, and the escalation ruling pointer when the disposition is `ESCALATE`.
- **ESCALATE ruling record:** an ESCALATE authorizes no landing; the addressee may return the artifact for rework or relay a new owner word for a re-call, only a later gate PASS authorizes landing, and the ruling text is recorded verbatim here with its date and artifact digest.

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
