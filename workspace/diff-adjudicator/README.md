# Diff Adjudicator Captures

> **Owner:** `orchestrator`. **Write-once.** Authoring roles cannot write here.

`workspace/diff-adjudicator/` holds the orchestrator-landed verbatim
diff-adjudicator captures, one file per call. The diff adjudicator's rubric is
`roles/diff-adjudicator.md`.

Each leg is captured in its own write-once JSON file (exclusive create, never appended), carrying request metadata, the echoed model, the input digest, the verbatim response body, and input/output usage; the index line points to it without paraphrase.

A capture is created exclusively and never appended to or rewritten. Its index
line lives in `workspace/orchestrator/REVIEW_LOG.md` and points to the capture
without paraphrase.

The capture filename and JSON-key schema is stated in
`workspace/orchestrator/payload/README.md`, heading `Wrapper and Guard Contract`
(section 5); this directory is its capture directory.
