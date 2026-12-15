# Theorist Session Workspace

> **OPTIONAL.** This optional session workspace is not live unless the theorist
> seat is staffed.

`workspace/theorist/` is the theorist-owned session workspace for long-form
derivations, technical notes, falsifiable predictions, and review reports. One
note per claim records its assumptions, domain, evidential status, and the
cheapest observation that would falsify it.

Interpretation verdicts are not written here: the orchestrator lands each
verbatim interpretation capture write-once in `workspace/interpretation/`, and
indexes it in `workspace/orchestrator/REVIEW_LOG.md`.

This directory is read-open under the coordination convention; writes belong to
the theorist when staffed. Session staffing is recorded in the `Theorist session
workspace` field of `workspace/planner/STATE.md` section 2: a tier value of
`unset` staffs no seat, and this optional seat is live only when listed there. If
the optional seat is unstaffed, the plan records the fallback (owner review or
explicit no-review), never a silent requirement.

The interpretation gate is triggered by a `**Claim packet:**` field in
`workspace/planner/SPEC.md`; a value of `none` triggers no interpretation call.
For a milestone, the gate is triggered once at milestone level by the consolidated
Claim packet, and task-level claims are inputs to that packet, not separate
triggers. A standalone theorist report that carries a claim but no milestone
triggers the gate once through its own claim/report packet, stated in the report
itself, and the gate is called before the report's record-only commit.

When the interpretation transport is unstaffed, that standalone packet takes the
owner-authorized fallback — owner review, recorded as a dated owner record, or
explicit no-review — and, because no plan exists to carry it, the orchestrator
records the decision in `workspace/orchestrator/LOG.md` with its date, its text or
reason, and the packet digest; the report's record-only commit is permitted only
after the gate returns `PASS` or that recorded fallback exists, and a `FAIL` or
`VOID`, or an unstaffed gate with no recorded fallback, blocks it.
