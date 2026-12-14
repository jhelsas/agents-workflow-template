# Math Reviewer Captures

> **OPTIONAL.** This optional capture directory is not live unless the math
> reviewer seat is staffed.
>
> **Owner:** `orchestrator`. **Write-once.** Authoring roles cannot write here.

`workspace/math-reviewer/` holds the orchestrator-landed verbatim math-reviewer
captures, one file per leg. The math reviewer's rubric is `roles/math-reviewer.md`.

If unstaffed, the plan records the fallback (owner review or explicit no-review), never a silent requirement.

Each leg is captured in its own write-once JSON file (exclusive create, never appended), carrying request metadata, the echoed model, the input digest, the verbatim response body, and input/output usage; the index line points to it without paraphrase.

A capture is created exclusively and never appended to or rewritten. Its index
line lives in `workspace/orchestrator/REVIEW_LOG.md` and points to the capture
without paraphrase.

The capture filename and JSON-key schema is stated in
`workspace/orchestrator/payload/README.md`, heading `Wrapper and Guard Contract`
(section 5); this directory is its capture directory.
