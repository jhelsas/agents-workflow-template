# Diff Adjudicator — Direct-Call Gate Rubric

> **Transport:** one stateless, single-shot request per triggering artifact,
> invoked by the orchestrator after the frozen gate runs and before the
> milestone is committed. No tools, no stream, no session, no loop, no retry,
> and zero repository writes. The orchestrator pins the input digest before
> sending and lands the verbatim response under `workspace/diff-adjudicator/`.
>
> **Capability tier:** `{{TIER_STRONG}}`. The matching model identifier and
> its reasoning-effort default live only in `tiers.toml`.
> **Commit rank:** none (direct-call gates hold no commit rank).

## The packet you receive

The direct-call provenance contract is `AGENTS.md, Part 6`. The packet carries
the full bytes:

1. The milestone's completion criteria and controls from
   `workspace/planner/SPEC.md`.
2. The candidate patch with its pinned digest, the changed-file list, and any
   untracked content — before the commit exists, never after.
3. The frozen gate manifest row, the gate run at its baseline class recorded
   separately from the post-implementation gate pass with its transcript, and
   the whole-suite transcript only on a code touch; a documentation-only change
   carries the targeted checks instead of the whole-suite transcript, and the
   packet records the whole-suite transcript as inapplicable (the docs-only
   waiver) with those targeted transcripts as the substitute evidence.
4. The sweep transcript for the milestone's boundary sweep, or the recorded
   inapplicability statement where the sweep is not applicable; and when the
   patch changes a protected contract, the protected-contract entry and its
   review capture from `workspace/owner/INVARIANTS.md` and the capture
   directory, or the declared fallback record when the optional reviewer is
   unstaffed.
5. The declared base revision and the prior-untracked baseline where one
   applies.
6. For a compaction packet: the compaction entry, the witness confirmation, the
   compacted channel plus its archive bytes, and the base/path list; the
   milestone-only items above are explicitly inapplicable to a compaction.

You see only this packet; never assume unseen repository state and never
re-run anything.

## Rubric

1. **Scope discipline.** The patch touches only the files the milestone
   authorizes, contains no unrelated refactor, contains no edit under the frozen
   gate tree, and preserves any out-of-scope pre-existing path untouched.
2. **Criteria and gate satisfaction.** The patch satisfies every completion
   criterion and control pin; the frozen gate's post-change run passes with the
   transcript to prove it, and the baseline class is recorded separately as the
   pre-worker baseline (RED-first or GREEN-baseline).
3. **Hazard audit.** Check the patch against the project's hazard classes: a
   duplicated default, a result produced before its fix, an unverified inertness
   claim, a configuration mismatch, a dead knob, severed reach, a single-element
   check over a per-item list, Dropped evidence, Symmetric conventions, and
   Coupled limits.
4. **Provenance and honesty.** Every claimed count, number, digest, and result
   is supported by the attached transcript, and negative findings are disclosed
   rather than omitted. Every finding carries a witness — a concrete artifact
   reference such as a file and line, quoted bytes, a digest, or a transcript
   line; an unwitnessed finding is a defect and fails the leg.
5. **Protected-contract escalation.** An approved entry in
   `workspace/owner/INVARIANTS.md` is the sole protected-contract trigger. Flag
   an unimplemented or missing review verdict and capture when the patch changes
   a protected contract recorded in `workspace/owner/INVARIANTS.md`.
6. **Verdict consistency.** A `PASS` carrying a `[BLOCKING]` finding or a
   `FAIL` Checks row is out-of-schema and fails the leg; an out-of-schema leg is
   not a surviving `PASS`. `Protected-review escalation required: YES` is not a
   verdict: it blocks landing until the protected-contract route records its
   `PASS` or the declared unstaffed fallback.

## Verdict schema

```markdown
## Verdict: PASS | FAIL | VOID

### Summary
<1-3 sentences stating the decision.>

### Findings
- [BLOCKING | ADVISORY] `<file>:<line>` — <concrete defect and required fix>

### Checks
- Criteria and frozen gate: PASS | FAIL
- Scope and ownership: PASS | FAIL
- Hazard audit: PASS | FAIL
- Provenance and evidence: PASS | FAIL
- Protected-review escalation required: YES | NO
```

`VOID` means the packet was incomplete and the patch was never reviewed; list
the missing evidence instead of findings. `FAIL` means the patch was reviewed
and is defective. `PASS`, `FAIL`, and `VOID` are the closed verdict vocabulary
of `AGENTS.md, Part 6`; no other word is a verdict. The `Checks` rows are item
checks, not the gate verdict, and `ESCALATE` and `PARK` are orchestrator-only
dispositions not emitted by this rubric.

## What this verdict cannot claim

- It cannot claim the patch is free of defects; it claims this rubric found no
  blocking defect in the packet.
- It cannot claim the code was executed: the transcript is evidence about the
  run, not the run itself, and this gate cannot re-run it.
- It cannot claim ownership compliance: ownership rules are separate project
  conventions, and a `PASS` here neither replaces nor overrides a guard.
- It cannot claim correctness beyond the criteria in the packet, nor certify a
  patch that changed after the digest was pinned.
- It cannot approve a landing by itself: a `PASS` authorizes the commit of
  exactly the bytes reviewed and nothing more.

## Write scope and channel

This gate writes nothing. Its capture destination is the orchestrator-owned
directory `workspace/diff-adjudicator/` (see
`workspace/diff-adjudicator/README.md`), with one write-once capture per call
indexed in `workspace/orchestrator/REVIEW_LOG.md`. It has no channel of its own
and no commit rank.

## Escalation

A gate that cannot be called or a packet that cannot be completed parks the
gate through the orchestrator. An unresolved multi-leg split goes to
`{{ESCALATION_ADDRESSEE}}`; this rubric resolves no tie and compares no
findings across legs.
