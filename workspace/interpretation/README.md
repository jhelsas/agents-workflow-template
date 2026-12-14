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
explicit no-review), never a silent requirement.

The capture filename and JSON-key schema is stated in
`workspace/orchestrator/payload/README.md`, heading `Wrapper and Guard Contract`
(section 5). Interpretation captures use `workspace/interpretation/` as their
capture directory.
