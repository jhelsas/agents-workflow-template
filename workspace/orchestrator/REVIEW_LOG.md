# REVIEW_LOG.md — Mechanical Index of Gate Verdicts

> **Owner:** `orchestrator`. **Append-only.**
> **Seat tier:** `{{TIER_MID}}`. Model identifiers live only in `tiers.toml`.
>
> **One entry per gate verdict.** A verdict's full text lives in exactly one
> file under that seat's directory; this file indexes it and never paraphrases
> it.
>
> The entry's heading is its index key, and the field lines beneath it are that
> single record: the heading and its fields are read together as one entry, never
> as separate entries.
>
> A valid-capture entry follows a write-once capture whose metadata and usage
> records check out. A failed call has no valid rubric verdict and uses the
> separate failed-call/PARK form with `capture: <path | none>`. Each leg is captured in its own write-once JSON file (exclusive create, never appended), carrying request metadata, the echoed model, the input digest, the verbatim response body, and input/output usage; the index line points to it without paraphrase.
>
> `Capture: none` is used **only** when no response bytes were received (a
> transport failure before any response). Truncation, missing usage, model
> mismatch, invalid schema, unwitnessed findings, PASS+blocking, and failed Checks
> rows all produced a response: that response is captured write-once at the
> canonical capture path and the index points to it. The failed-call form never
> invents a verdict, usage count, or capture.
>
> **Unavailable fields and malformed responses.** Every returned response is
> captured write-once at the canonical capture path before indexing, including a
> JSON, non-JSON, truncated, or missing-usage response. A field unavailable from
> the returned response is JSON null with a named absence reason in
> `absence_reasons`; never invent a value, never substitute zero for missing
> usage, and never fabricate a captured field. The capture file is valid JSON
> even when the provider response is not, and the exact raw response bytes stay
> recoverable under one rule for every returned response: `raw_body_base64` is
> always required and always holds base64 of the exact raw response bytes, with
> `raw_body_encoding` always set to `base64`. `raw_body` is only a convenience
> field, never a replacement for `raw_body_base64`: when the response bytes
> decode as UTF-8 text, including when the response parses as JSON, `raw_body`
> may carry that text verbatim as a JSON string; when the bytes do not decode as
> UTF-8 — including a non-JSON or truncated response cut mid-character —
> `raw_body` is null with its named absence reason. When the response parses as
> JSON, `response_body` holds the parsed response and never replaces the raw
> byte record; when the response does not parse as JSON, `response_body` is
> null with a named absence reason, and every unavailable JSON-derived field is
> null with its own named absence reason. Missing usage is a failed call. The
> failed-call record's `Capture:` field points at the write-once capture that
> holds the response verbatim; `Capture: none` remains reserved for a transport
> failure that produced no response bytes at all.
>
> **This is a schema, not an index.** The entries below are formats to copy; no
> entry ships.

---

## 1. Index entry format — one heading key plus its field lines, one record

```text
## <YYYY-MM-DD> — gate: <seat> / round <N> / <milestone-id> — attempt <id> / leg <id> — rubric verdict: <PASS | FAIL | VOID>
- **Input digest (SHA-256):** <hex> over <the exact bytes sent>
- **Capture path:** <workspace/<capture-directory>/<file>>
- **Requested model:** <identifier>
- **Model echo:** <as returned> — matches the request: <yes | no>
- **Usage:** input <count> / output <count> tokens
- **Findings:** <count> blocking — full text at the capture path
- **Disposition:** <ESCALATE | PARK | blank>
- **Next action:** <prose>

## <YYYY-MM-DD> — gate: <seat> / round <N> / <milestone-id> — failed call (no rubric verdict) — attempt <id> / leg <id>
- **Attempt:** <id>
- **Leg:** <id>
- **Failure:** <transport | truncation | missing usage | model mismatch | invalid schema | unwitnessed | PASS with blocking finding | failed Checks row>
- **Input digest (SHA-256):** <hex or none>
- **Capture:** <path | none>
- **Disposition:** PARK
- **Next action:** <new owner word required / escalated>

Role: orchestrator(<model>)
```

The `Capture:` field points at the canonical capture path whenever the response
returned any bytes, including a non-JSON, truncated, or missing-usage response;
`none` appears only when no response bytes were received at all.

The heading's `attempt <id>` and `leg <id>` slots carry the allocated attempt id
and leg id for that call. For a gate with no milestone, the `<milestone-id>` slot
carries `round-<N>` for plan review, `compaction-<channel>` for compaction, or
`claim-<slug>` for an interpretation call; for a gate with no round, the `<round>`
slot carries `none`. A colliding same-day re-attempt inserts `-attempt-<id>` in
the capture filename before `.json`, while `-rerun<N>` is reserved for a
failed-leg re-run on the same digest and is never used for ordinary rework.

---

## 2. The closed verdict vocabulary

`PASS`, `FAIL`, and `VOID` are the only rubric verdicts and occupy the entry's
verdict slot. `ESCALATE` and `PARK` are orchestrator-only dispositions and
appear only in the disposition field, never in the verdict slot.

| token | who emits it | what it means |
|---|---|---|
| `PASS` | a rubric | the artifact was reviewed and satisfies the rubric |
| `FAIL` | a rubric | the artifact was reviewed and does not |
| `VOID` | a rubric | the artifact was never reviewed: the packet was incomplete |
| `ESCALATE` | the orchestrator (disposition only) | the surviving PASS/FAIL split escalates to the addressed escalation recipient |
| `PARK` | the orchestrator (disposition only) | a leg returned no valid capture |

No other word is a verdict. A response carrying one is out of schema, and its
leg is failed.

---

## 3. Capture schema, metadata ownership, witness, and extraction rules

- **Capture filename and JSON keys.** The capture filename and JSON-key schema is
  stated in `workspace/orchestrator/payload/README.md`, heading `Wrapper and Guard
  Contract` (section 5). The capture directory is `<capture-directory>`; the
  theorist interpretation gate uses `workspace/interpretation/`.
- **Unavailable and malformed fields.** Every returned response, including a
  JSON, non-JSON, truncated, or missing-usage response, is captured write-once
  verbatim at the canonical capture path before indexing, and the failed-call
  record points at it. A field unavailable from the returned response is JSON
  null with a named absence reason (`absence_reasons`); `raw_body_base64` is
  always required and always holds base64 of the exact raw response bytes, with
  `raw_body_encoding` always set to `base64`, while `raw_body` is only a
  convenience field carrying the verbatim UTF-8 text as a JSON string when the
  bytes decode as UTF-8 (including when the response parses as JSON) and null
  with a named absence reason otherwise (including a response cut mid-character);
  parsed `response_body` never replaces the raw byte record; missing usage is a
  failed call; no value, count, echo, digest, or body is ever invented.
- **Capture-vs-index metadata ownership.** The write-once capture owns the full
  request metadata (provider, requested model, max_tokens, temperature,
  reasoning_effort), the echoed model, the input digest, the verbatim response
  body, and input/output usage; this index carries the input digest, requested
  model, echo-match result, usage, and a pointer to the capture, never a
  paraphrase of the verdict.
- **Witness.** A finding witness is a concrete artifact reference — a file and
  line, quoted bytes, a digest, or a transcript line. A finding without a witness
  is unwitnessed and fails the leg.
- **Extraction and assembly.** `verdict_text` is the assistant text projected from
  `response_body` by the provider binding recorded in the implementation and
  platform record; the exactly-one-verdict-heading and required-section tests run
  on `verdict_text`, never on the serialized response object, and an unavailable
  projection is null with its named absence reason and fails the leg. The
  one-message prompt assembly and the required-section rules are stated in
  `AGENTS.md, Part 6` and in `workspace/orchestrator/payload/README.md` section 5.

---

## 4. Limits this index states plainly

- **A verdict binds to one input digest.** A changed artifact needs a new call; a
  verdict is never reused across digests.
- **An entry here is not a judgement by the orchestrator.** It records what a
  gate seat returned and where the bytes are.
- **A capture that is truncated is a failed call**, never a partial pass.
- **A verdict with no witness for a finding is failed**, not accepted.
- **A multi-leg panel has one gate-level outcome record.** The index records the
  leg count, each leg's capture paths, the PASS/FAIL/VOID/failed tally, the panel
  outcome, and, when the disposition is `ESCALATE`, an escalation ruling pointer
  to the recorded ruling.
