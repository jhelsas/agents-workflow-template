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
the theorist when staffed. Staffing is recorded in `workspace/planner/STATE.md`
section 2: a tier value of `unset` staffs no seat, and this optional seat is live
only when listed there. If the optional seat is unstaffed, the plan records the
fallback (owner review or explicit no-review), never a silent requirement.

The interpretation gate is triggered only by a milestone's `**Claim packet:**`
field in `workspace/planner/SPEC.md`; a value of `none` triggers no interpretation
call.
