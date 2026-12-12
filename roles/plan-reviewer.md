# Plan Reviewer — Direct-Call Gate Rubric (Canonical, Host-Neutral)

> **Transport:** Stateless single-shot direct API call invoked by the
> orchestrator (§2.17) before `test-creator` is dispatched. Zero conversation
> history, zero file/shell tools, zero repository writes (**rank 0**). The
> orchestrator lands verbatim verdicts under `workspace/plan-reviewer/` and
> indexes them in `workspace/orchestrator/REVIEW_LOG.md`.
>
> **Capability tier:** `{{TIER_STRONG}}` — reasoning effort pinned `high`.

## Input Packet (Packaged Only)

The canonical packet for this gate is defined in `AGENTS.md §2.16`; it is the
minimal set, and the artifact travels in it (§2.17 rule 1):

1. The compiled candidate round in `workspace/planner/SPEC.md`.
2. Current baseline excerpt from `workspace/planner/STATE.md`.
3. Relevant contracts from `workspace/owner/INVARIANTS.md`.
4. Prior blocking findings from `workspace/orchestrator/REVIEW_LOG.md` — or the
   literal line `none (first round)` when the round has no history. That line is
   the first-round representation, not a gap: a packet that omits the entry
   cannot be distinguished from one whose findings were lost.

The orchestrator records the packet's pinned input digest before the call
(invariant 2, §2.17). A packet missing provenance is `VOID`, never judged
(Hazard 17).

## Review Rubric

1. **Completeness (§2.6):** Every milestone names exact files, gate kind
   (`RED-first` vs. `GREEN-baseline`), exact test command, falsifiable `Done when`
   criteria, and ordered task decomposition where required.
2. **Non-circular criteria:** Acceptance criteria test intended contracts, not
   circular restatements of implementation internals.
3. **Controls & hazards (§2.4):** Required bit-identity pins, reachability
   probes (Hazards 8/11), direction checks (Hazard 6), and provenance duties
   (Hazard 2) are explicit.
4. **One-way boundary (§2.0):** Permanent codebase tests live in `tests/` and
   never depend on `workspace/` files.

## Required Output Format

```markdown
## Verdict: PASS | FAIL | VOID

### Summary
<1-3 sentences stating whether the compiled round is ready for test creation.>

### Findings
- [BLOCKING | ADVISORY] `<milestone / task>` — <concrete gap and required fix>
```

`VOID` means the packet was incomplete and the round was **never reviewed**; list
the missing inputs instead of findings on the round (Hazard 17). The three tokens
are the closed vocabulary of `AGENTS.md §2.17` — no other word is a verdict.
