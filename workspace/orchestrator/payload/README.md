# payload/ — Canonical Archive of Delegated Scope

> **Owner:** `orchestrator`. **Contract text write-once; implementation records
> append-only.** Sections 1–5 are the write-once contract text and are never
> rewritten; implementation and platform records are appended only in section 6
> as dated entries.
> **Read-open, scope-closed.**

---

## 1. Archive layout and ownership

One file per generated delegation payload, at the literal path:

`workspace/orchestrator/payload/<agent-id>/gen-<NN>-<session>.md`

- `<agent-id>` is the routing id used in both paths — the role directory name or
  a `<role>-<lane>` id. The `charter` key names the role charter, and
  charter/rank/ownership follow the named charter; the same identifier is the
  one the payload helper's `--agent-id` option carries.
- `<NN>` is the generation number, zero-padded to two digits. The generation
  number derives from the archive, never from a caller's assertion.
- `<session>` is the dispatching session's identifier.

Each archived file is a byte copy of the live payload at generation time. The
archive is tracked: an untracked archive would not survive a clone. A generation
exists as a record only when its archive file exists. The archive is write-once:
a second archive of the same generation is refused, and the archived bytes stay
unchanged.

---

## 2. Live copy and canonical archive

- **Live copy:** `.agents/payloads/<agent-id>.md` is disposable host state,
  written, verified, and consumed only by the payload helper. There is one live
  file per agent-id; serial lanes may still use distinct agent ids.
- **Canonical archive:** the tracked path above is the scope-authorization
  record, one file per generation, created exclusively and never overwritten.

The envelope is a JSON object between the opening and closing `---` fences,
identical in both copies except for the permitted status transition. Required
keys: agent_id, session, generation, status, expiry, charter. expiry is an
RFC 3339 UTC timestamp; an absent or past expiry fails verification. charter is
the role charter path; a <role>-<lane> agent id is a routing id only. The body
is Markdown with the required sections Task, Deliverable, Owned files, and
Acceptance. After a successful Step 0, the delegate invokes consume before any
task work; the live status becomes consumed and the archive keeps the generated
state. That consume instruction governs normal mode only: in manual mode the
delegate performs no helper command, including no `consume` call; the
orchestrator marks the live copy's `status` field `active` to `consumed` and
records the transition in `workspace/orchestrator/LOG.md` before any task work,
and the archive stays unchanged at its generated state.

**Consume-on-claim.** The live payload is consumed after a successful Step 0 and
before any task work; the only permitted live mutation is the status field's
`active` to `consumed` transition, and the archive keeps the generated state.
In normal mode the delegate invokes consume; in manual mode the delegate
performs no helper command (no consume) and the orchestrator marks the live
copy's status `active` to `consumed`, recording the transition in
`workspace/orchestrator/LOG.md` before any task work, while the archive stays
unchanged at its generated state.
Consumption is conditional on a recorded successful Step 0 in both modes: a
non-zero check consumes nothing, starts no task work, and parks the delegation
for a new generation.
A `<role>-<lane>` agent id is a routing id only: charter, rank, and ownership
follow the role charter it names.

---

## 3. Agreement, checks, and parking

1. **Pre-dispatch check.** Before dispatch, the archive check for that
   generation exits 0 and the orchestrator records the exact command and exit
   status in `workspace/orchestrator/LOG.md`. A missing or non-zero record means
   no dispatch. In manual mode the same precondition binds with the equivalent
   check: before the first dispatch the orchestrator performs the recorded byte
   and envelope equivalence check between the live copy and the archive and
   records it with its evidence in `workspace/orchestrator/LOG.md`.
2. **Delegate step 0.** A delegated session's first action is the helper verify
   and the same archive check for its own envelope; both must exit 0 before any
   task work. Absent, expired, mismatched, already consumed, or disagreeing:
   stop and report; never improvise scope. A non-zero result starts no task work,
   leaves the live copy unconsumed, and parks the delegation for a new generation.
3. **One permitted difference.** The live and archived envelopes are compared
   with only the `status` field excluded. The body and every other envelope
   field must be identical. Only `status` may differ, and only as the live
   `active` to `consumed` transition; in normal mode consume is that field's
   only writer, in manual mode the orchestrator's recorded transition is that
   field's only writer, and the archive keeps the generated state.
4. **No repair mode.** Any other difference, any other status value, or a
   missing archive parks the delegation and requires a new generation. An
   archive is never edited to match a live file.
5. **Not a gate.** Direct-call gates are single requests whose verdicts are
   captured write-once in their seat directories; they generate no payload and
   get no archive entry.
6. **Manual mode.** Where the payload helper, archive writer, or archive check is
   not yet implemented, equivalent recorded byte and envelope checks replace the
   zero-exit commands until the mechanisms exist; scope verification is never
   waived, and the recorded checks stay with the dispatch record. The pre-dispatch
   check (item 1) still binds: before the first dispatch the orchestrator performs
   its own recorded byte and envelope equivalence check between the live copy and
   the exclusive-created archive, and records that check with its evidence in
   `workspace/orchestrator/LOG.md`; this orchestrator-side pre-dispatch check is
   distinct from the delegate's Step 0 and is never replaced by it, and a missing
   or non-zero record means no dispatch. In manual mode the orchestrator (or the
   human committer acting for it) also writes both copies — the live copy and the
   exclusive-created archive — before dispatch. The delegate's first turn is
   step-0-only: it performs only the equivalent Step 0 check, reports the result,
   and stops, and the delegate performs no helper command, including no `consume`
   call. The orchestrator records that result in `workspace/orchestrator/LOG.md` —
   the orchestrator is the writer of the delegate's LOG record — marks the live
   copy consumed, and re-dispatches for task work under the recorded Step 0; this
   is not a second verification. Only a recorded Step 0 check that exited zero
   reaches that transition: a reported live/archive mismatch — at the
   orchestrator's pre-dispatch check or at the delegate's Step 0 — or any other
   non-zero Step 0 result leaves the live copy unconsumed, starts no task work,
   and parks the delegation for a new generation. In manual mode that recorded
   orchestrator transition is the only writer of the live copy's `status` field,
   and the archive stays unchanged at its generated state.

---

## 4. Read-open, scope-closed

Every role may read this archive, including payloads aimed at another role.
Reading grants no scope: authorization binds at the delegate's step-0 check,
never at read time. Writes are channel-owner-only: channel ownership is absolute,
rank never widens a write scope, and the hatch applies only to owner-ranked or
frozen paths.

---

## 5. Wrapper and Guard Contract

No executable wrapper, guard, archive helper, or test ships with this skeleton.
Before the first gated delegation, the project must implement the obligations below
or record in the implementation and platform record of this file that the mechanism
is unavailable; an unavailable mechanism is not mechanically enforced. Project-created
paths use angle-bracket forms and are not skeleton files.

1. **Targeted and suite runners.** `<your-test-command> <target>` runs only the named
   target. `<your-suite-command>` runs the whole suite before a code handoff. The
   targeted runner records a last-failure marker bound to the canonical checkout and
   target selection; `--lf` refuses without that marker and clears only on the same
   selection passing. `--lf` is the runner idiom to map to the project runner's own
   last-failure selection — the mapped idiom, not a mandatory switch; where a
   selector exists, re-run the recorded failing target with
   `<your-test-command> --lf <target>`, otherwise re-issue the explicit recorded
   target. The suite command never substitutes for the targeted loop.
2. **Gate runner.** `<your-gate-runner>` reads the frozen manifest, re-hashes every
   gate file, refuses a mismatch, and runs the exact declared command. It distinguishes
   `RED-first` from `GREEN-baseline`; a collection or import error is not a RED
   baseline. The gate runner is manifest-scoped: only the manifest's frozen
   generation paths are collected, and non-manifest generation paths are records,
   never live checks.
3. **Commit wrapper.** `<your-commit-command>` requires the `Role:` body line and the
   declared co-authorship trailer, cross-checks the authoring identity, and commits only
   the paths claimed for that artifact. A missing or mismatched claim fails closed.
4. **Ownership and boundary sweep.** The project declares its rank and ownership map
   in `<your-ownership-map>`. Channel ownership is absolute and writes are
   channel-owner-only; rank never widens a write scope. Equal-or-lower-rank
   crossings fail unless the owner supplies the declared hatch and a non-empty
   reason, both logged, and the hatch applies only to owner-ranked or frozen paths.
   `<your-invariant-sweep>` is bounded to named modules, runs at every milestone
   boundary, and has a live negative control proving that it can fail; where the
   named check is not applicable, the recorded inapplicability statement
   `Boundary sweep: inapplicable — <reason>` replaces the run and is never a
   silent skip.
5. **Payload envelope and archive.** `<your-payload-helper>` writes, verifies and
   consumes the live copy; `<your-archive-writer>` exclusive-creates the canonical
   generation. The generation number derives from the archive, not from a caller's
   assertion. Before dispatch, `<your-archive-check>` validates that generation and
   the orchestrator records command and exit status. At delegate step 0, the helper
   verification and the same archive check both exit zero. The check compares the live
   and archived envelopes with only `status` excluded, and permits only the live
   `active` to `consumed` transition; the body and every other field must match.
   Missing archives, disagreement, expiry, reuse, and session or generation mismatch
   park the delegation. There is no repair mode.
6. **Archive self-check and platform.** The archive implementation ships a self-check
   proving byte identity at archive time, refusal of a second archive of the same
   generation, the exact archive path, fail-closed parking after a post-archive live
   edit, and tolerance of only the consume transition. The project records its supported
   interpreter, shell, filesystem semantics, and external dependencies in section 6
   before use; an unrecorded platform assumption is not a verified requirement.
7. **Commit trailer.** Commit messages carry these two exact lines:

   ```text
   Role: <seat>(<model>)
   Co-authored-by: <wrapper-name> <seat>(<model>) @ <host>
   ```

   `<wrapper-name>` is the project's declared automation identity in the
   implementation record; `<host>` is the machine/host identifier. Both lines
   name the authoring seat and its model identifier, not the orchestrator and not
   a capability-tier symbol. In manual mode the human committer appends the same
   two lines by hand, and `<wrapper-name>` is the literal `manual`. Record-only
   commits follow the same two-line trailer for their own authoring seat: the
   orchestrator for captures and logs, the test-creator for rejected gate bytes,
   the planner for close appends and rejected plans, the theorist for session
   reports, the test-creator for gate ideas, and the owner for owner records.
8. **Post-review recheck and the two digests.** The proposal digest is SHA-256
   over the recorded changed-file list in order, then for each path its literal
   path, a newline, and its full bytes. The input digest is SHA-256 over the exact
   one-user-message concatenation defined in item 9. After a passing verdict and
   before the commit, the orchestrator re-hashes the reviewed bytes, compares the
   staged path set, the per-path base blobs and the prior-untracked baseline for a
   new path, and the proposal digest against the reviewed digest/path/base, and
   stops on any change; any post-review change requires a new call on the new
   digest.
9. **Capture schema and prompt assembly.** The capture filename and JSON-key
   schema, the one-message prompt assembly, and the verdict-heading extraction rule
   are:

   ```text
   Capture filename: workspace/<capture-directory>/<YYYY-MM-DD>-<round>-<milestone-id>-<seat>[-leg-<n>][-rerun<N>].json
   Capture JSON keys: request (provider, requested_model, max_tokens,
   temperature, reasoning_effort), echoed_model, input_digest, response_body,
   usage (input, output), raw_body, raw_body_base64, raw_body_encoding,
   absence_reasons, verdict_text. The capture directory is
   the rubric-named directory; the theorist interpretation gate uses
   workspace/interpretation/.
   The one user message is the rubric file bytes, then for each packet item in the
   rubric's listed order the literal separator "--- PACKET ITEM <n> ---" and the
   item's full bytes. The input digest covers that exact concatenation.
   The provider envelope and capture must be valid JSON; the verdict is Markdown
   inside response_body. Exactly one line matching "## Verdict: PASS", "## Verdict:
   FAIL", or "## Verdict: VOID" is required. Every section the rubric declares is
   required; an empty Findings section is valid and means zero findings. Zero or
   multiple verdict headings, a missing required section, or any other verdict
   token fails the leg.
   Unavailable or malformed response representation. Every returned provider
   response is captured write-once at the canonical capture path, including a
   non-JSON, truncated, missing-usage, or otherwise malformed response; a failed
   call whose response returned any bytes points its capture field at that
   write-once capture, and `capture: none` is reserved for a transport failure
   that produced no response bytes at all. A field unavailable from the returned
   response is JSON null, and absence_reasons maps each null field name to a
   named absence reason (for example "absent from response", "usage missing from
   response", or "non-JSON response"); absence_reasons is an empty object when
   every field is available. Never invent a field value: never substitute zero
   for missing usage, and never fabricate an echo, digest, body, or count. The
   capture file itself is valid JSON even when the provider response is not,
   and the exact raw response bytes are always recoverable from it under one
   rule for every returned response: raw_body_base64 is always required and
   always holds base64 of the exact raw response bytes, with raw_body_encoding
   always set to base64. raw_body is only a convenience field, never a
   replacement for raw_body_base64: when the response bytes decode as UTF-8
   text, including when the response parses as JSON, raw_body may carry that
   text verbatim as a JSON string; when the bytes do not decode as UTF-8 —
   including a non-JSON or truncated response cut mid-character — raw_body is
   null with its named absence reason. When the provider response parses as
   JSON, response_body holds the parsed response and never replaces the raw
   byte record; when the response does not parse as JSON, response_body is
   null with its named absence reason, and every unavailable JSON-derived
   field (echoed_model, usage counts) is null with its own named absence
   reason. Base64 is reversible for any byte sequence, so the exact raw bytes
   are recoverable from raw_body_base64 in every case: a JSON response, a
   non-JSON response, a truncation, or a response cut mid-character. Missing
   usage is a failed call. A malformed or partial response is therefore
   captured write-once with its exact bytes recoverable, and the failed-call
   record points at that capture.
   ```

**Attempt and scope.** The orchestrator allocates an attempt id for every call
and records it in the index. The first call for a given date, round, scope, seat,
and leg uses the base filename. A later call whose base path already exists
inserts `-attempt-<id>` before `.json`; `-rerun<N>` is reserved for failed-leg
re-runs on the same digest and is never used for ordinary rework. For a gate with
no milestone, the `<milestone-id>` slot carries `round-<N>` for plan review,
`compaction-<channel>` for compaction, or `claim-<slug>` for an interpretation
call. For a gate with no round, the `<round>` slot carries `none`.

**Extraction.** `verdict_text` is the assistant text projected from
`response_body` by the provider binding recorded in the implementation and
platform record. An unavailable projection is null with its named absence reason
and fails the leg. The exactly-one-heading and required-section tests run on
`verdict_text`, never on the serialized response object; the assembly and
required-section rules are stated above.

---

## 6. Implementation and platform record

This section is append-only. The contract text in sections 1–5 is write-once and
never rewritten; implementation choices and platform facts are recorded here as
dated entries that are appended and never edited in place.

- **<YYYY-MM-DD> — implementation record:** wrapper `<wrapper-name>`, payload
  helper `<your-payload-helper>`, archive writer `<your-archive-writer>`, archive
  check `<your-archive-check>`, commit command `<your-commit-command>`, gate
  runner `<your-gate-runner>`, ownership map `<your-ownership-map>`, invariant
  sweep `<your-invariant-sweep>`, test command `<your-test-command>`, suite
  command `<your-suite-command>`, unavailable mechanism `<name or none>`,
  assistant-text projection `<rule or none>`.
- **<YYYY-MM-DD> — platform record:** interpreter `<version>`, shell `<name and
  version>`, filesystem semantics `<notes>`, external dependencies `<list or none>`.
