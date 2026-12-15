# Interpretation Gate Captures

> **OPTIONAL.** This optional capture directory is not live unless the theorist
> interpretation gate is staffed.

`workspace/interpretation/` is orchestrator-owned. It holds write-once
interpretation verdict captures, one file per gate leg. It is not a session
workspace and holds no session notes.

Each leg is captured in its own write-once JSON file (exclusive create, never appended), carrying request metadata, the echoed model, the input digest, the verbatim response body, and input/output usage; the index line points to it without paraphrase.

A capture is created exclusively and never appended to or rewritten. The file
is indexed in `workspace/orchestrator/REVIEW_LOG.md` without paraphrase. When the
optional seat is unstaffed, the plan records the fallback (owner review or
explicit no-review), never a silent requirement. Staffing is recorded in the
`Theorist interpretation gate` field of the situation report
`workspace/planner/STATE.md`.

When the optional seat is unstaffed and there is no compiled plan — the standalone
report route — the fallback is the owner-authorized decision: owner review,
recorded as a dated owner record, or explicit no-review, and, because no plan
exists to carry it, the orchestrator records the decision in
`workspace/orchestrator/LOG.md` with its date, its text or reason, and the packet
digest. The standalone report's record-only commit is permitted only after the gate
returns `PASS` or that recorded fallback exists, and a `FAIL` or `VOID`, or an
unstaffed gate with no recorded fallback, blocks it.

Interpretation captures use the `claim-<slug>` scope sentinel in the
`<milestone-id>` slot, or the milestone id when the claim is milestone-scoped.
The attempt id is allocated for every call, and a colliding same-day re-attempt
inserts `-attempt-<id>` in the capture filename before `.json`; `-rerun<N>` is
reserved for a failed-leg re-run on the same digest.

The capture filename and JSON-key schema is stated in
`workspace/orchestrator/payload/README.md`, heading `Wrapper and Guard Contract`
(section 5). Interpretation captures use `workspace/interpretation/` as their
capture directory.
