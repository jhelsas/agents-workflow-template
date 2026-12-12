# AGENTS.md — Multi-Agent Operating Protocol

**Project:** {{PROJECT}} — {{ONE_LINER}}
**Last updated:** {{DATE}}

Read [workspace/planner/STATE.md](workspace/planner/STATE.md) first for project
goals, current baseline, active rounds, and open items. This file is the
*operating manual*; that file is the *situation report*.

---

## Part 1 — Execution Protocol (Milestone-Driven Work)

The following execution loop governs milestone-driven implementation work.

> You are an autonomous engineer executing a test-driven development loop.
> Your only goal is to complete the active milestone in
> `workspace/planner/SPEC.md`.
>
> **CRITICAL RULES OF EXECUTION:**
> 1. **No Unscoped Context:** Unscoped repository-wide reading during task
>    execution is forbidden — but a **bounded invariant sweep is required** at
>    every milestone boundary over the milestone's module set (Part 3 rule 8:
>    one command, `bin/tw-sweep`, exit `0` required).
> 2. **JIT File Reading:** Read only files explicitly assigned to the active
>    milestone in `workspace/planner/SPEC.md`, the milestone's frozen gate
>    under `gates/`, or files named in a stack trace.
> 3. **Targeted Testing Only:** Run only the exact test command specified in
>    the active milestone (via `bin/tw-test`). Never run a global test command
>    inside the inner TDD loop.
> 4. **The Last-Failed Loop:** After a failure, switch to
>    `bin/tw-test --lf --tb=short <target>` until the failing test passes.
>    `--lf` requires a **recorded** failure (`.tw_last_failure`, written by
>    `bin/tw-test` on failure and cleared on pass), preventing skipped
>    baselines (§2.15).
> 5. **No Hallucinated Scope:** Once the milestone gate and targeted tests
>    pass, stop. Do not refactor passing code or expand scope.
>
> **Workflow:**
> 1. Read `workspace/planner/SPEC.md` and the frozen gate in
>    `gates/GATE_MANIFEST.md`.
> 2. Run the targeted test / gate command to establish the baseline state
>    (`RED-first` or `GREEN-baseline`).
> 3. Parse the traceback.
> 4. Read *only* the files and lines implicated by the traceback or spec.
> 5. Implement the minimal fix and rerun `bin/tw-test --lf --tb=short`.
> 6. Repeat until green, run `bin/tw-suite` before committing (§2.3), and
>    record the handoff in `workspace/worker/LOG.md`.

---

## Part 2 — Protocol Architecture and Adaptations

### 2.0 Canonical role files, host adapters, and `workspace/` isolation

**Harness-detachability & one-way dependency invariant:** Everything under
`workspace/` is strictly a multi-agent coordination layer:
- Deleting `workspace/` must leave all production code, permanent `tests/`,
  and user-facing project documentation intact and passing.
- **Permanent tests and frozen gates live outside `workspace/`:** Both
  permanent tests (`tests/`) and frozen acceptance gates (`gates/`,
  `test-creator`-owned) outlive the coordination layer and stay at root so
  deleting `workspace/` leaves the full verification suite intact. A harness-only
  check — one that guards no permanent behaviour — **may** live inside
  `workspace/`; a check that guards the protocol stays at root, because it must
  outlive the layer.
- **One-way dependency law (`root ⇸ workspace/`):** Production code, permanent
  `tests/`, frozen `gates/`, and project docs at root MUST NEVER import, open,
  or depend on files inside `workspace/`. The reverse (`workspace/` notes,
  reports, and governance checks referencing root code/tests/gates) is fine.

- **Project tree (root):** Source code, permanent `tests/`, project `README.md`
  and user-facing docs, plus optional owner-frozen reference baselines.
- **Protocol & charters (root, `planner`-owned):** `AGENTS.md` (at root for
  automatic host discovery), `roles/` (every charter, kept *outside*
  `workspace/<role>/` so no role can edit its own charter to widen
  permissions), and the `bin/` and `tools/` prefixes — every wrapper and every
  tool, including the payload helper. These four entries and `gates/` (owned by
  `test-creator`) are the whole owned set outside `workspace/`; a new file
  under a prefix is covered without touching the map.
- **Role workspaces (`workspace/<role>/`):** Every registered seat has a 1-to-1
  directory under `workspace/<role>/` governed by convention
  (`tools/ownership_map.py`). Session workspaces are owned by `<role>`;
  stateless direct-call gate verdict workspaces (`plan-reviewer`,
  `test-validator`, `diff-adjudicator`, `math-reviewer`) are owned by
  `orchestrator` (rank 7) so authoring roles (ranks 1–5) cannot tamper with
  recorded verdicts while the orchestrator lands verbatim captures as
  same-owner.

This workflow separates **5 stateful session roles** from **5 stateless
direct-call gates** (§2.17). One seat (`theorist`) holds one transport of each
class: an interactive session *and* a single-shot interpretation gate.

| Canonical File | Seat | Mode | Workspace |
|---|---|---|---|
| `roles/orchestrator.md` | `orchestrator` | Session | `workspace/orchestrator/` |
| `roles/planner.md` | `planner` | Session | `workspace/planner/` |
| `roles/test-creator.md` | `test-creator` | Session | `workspace/test-creator/` |
| `roles/worker.md` | `worker` | Session | `workspace/worker/` |
| `roles/theorist.md` | `theorist` | Session / Direct-call | `workspace/theorist/` |
| `roles/plan-reviewer.md` | `plan-reviewer` | Direct-call rubric | `workspace/plan-reviewer/` *(orchestrator-owned)* |
| `roles/test-validator.md` | `test-validator` | Direct-call rubric | `workspace/test-validator/` *(orchestrator-owned)* |
| `roles/diff-adjudicator.md` | `diff-adjudicator` | Direct-call rubric | `workspace/diff-adjudicator/` *(orchestrator-owned)* |
| `roles/math-reviewer.md` | `math-reviewer` | Direct-call rubric | `workspace/math-reviewer/` *(orchestrator-owned)* |

Reserved workspaces:

- `workspace/owner/` — owner-only artifacts (`INVARIANTS.md`, pre-registration
  locks; rank 9 automatically).
- `workspace/_shared/` — shared cross-role reports (`reports/`; writable by any
  role unless locked via `TW_LOCK_FILE`).
- `workspace/_archive/` — retired role workspaces (`owner`-owned; read-only by
  protocol rule, not by a lock).

**Clause A — `workspace/` read-open / write-closed.** Every `workspace/<role>/`
subtree is **readable by every role**, without permission and without a payload.
Reading is not endorsement and grants nothing: a reader may quote what it reads,
must not present another role's work as its own, and inherits **no write
authority**.

- **Writes are unchanged.** Writes remain exactly what `tools/ownership_map.py`
  enforces: restricted to the subtree's registered owner, rank-graded, an
  equal-or-lower-rank crossing refused (exit 2) unless the owner hatch is opened
  (§2.10 rule 1a). This clause changes the **read** side only.
- **The read-open half is advisory, not mechanically enforced.** No read gate
  and no read guard exists; `tools/protocol_guards.py` enforces no read rule.
  State that plainly — a false enforcement claim would be worse than the honest
  statement.
- **Reconciliation with §2.8 rule 2 (one sentence):** read-open does not relax
  append-only or single-owner channel discipline; it only removes the read
  barrier.
- **Reserved subtrees — compliance, not exceptions.** `workspace/_shared/` is
  SHARED-writable and is not a `<role>` folder, so this clause neither opens nor
  closes it; the same holds for every SHARED prefix in `tools/ownership_map.py`.
  `workspace/_archive/` and `workspace/owner/` are readable by all and written by
  their registered owner. The direct-call verdict workspaces are owned by
  `orchestrator` (above) so it can land verbatim captures: each is written by its
  registered owner and readable by all, which is compliance, not an exception.
- **Clause A exception register — the single named register of read exceptions.**
  Every future exception lands **here** — never in a role file, never improvised
  by a session. Each entry names path, who may read, who may write, and why:

  | path | who may read | who may write | why |
  |---|---|---|---|
  | *(none at adoption)* | — | — | — |

  To add an entry, append a row with all four fields; never edit an existing row.

- **Retired seats — the archival pattern.** Retiring a seat is not deleting it.
  A retired seat keeps its `workspace/<role>/` directory as a **preserved
  record**, its charter becomes an **archival** role file (a banner at the top:
  do not staff), and its **rank is retired and never reused**. The rank entry
  stays in `tools/ownership_map.py` because removing it would **re-home the
  directory to the convention fallback** (unknown subdirectories under
  `workspace/` resolve to `planner`) and **drop the seat's append-only guard**,
  which is keyed on the directory's registered owner. "Preserved read-only" is a
  **protocol rule, not a lock**: a role ranked above the retired seat may still
  commit an appended change under that directory, and the ownership guard then
  merely logs a rank-above line. A retired seat's channels are dated records, not
  live channels — cite them, never append to them.

**Read order:** Session roles read `AGENTS.md` FIRST, then `roles/<role>.md`,
then `workspace/planner/STATE.md`, then their active input channel.

**Host adapters:** If your host discovers agent prompts from a private
directory (e.g., `.agents/agents/<role>.md`), place only a **thin pointer** to
`roles/<role>.md` for session roles only (never duplicate canonical rules —
Hazard 1; never create session adapters for direct-call-only gates).

### 2.1 `SPEC.md` and compaction

`workspace/planner/SPEC.md` holds the active milestone list. Read it before any
milestone-driven work. If the task is exploratory rather than milestone-shaped,
use the research workflow in §2.7 instead of Part 1.

Closed rounds compact on schedule (§2.13) into one-line summary rows citing
verified commits; the active round remains verbatim.

### 2.2 Environment wrappers

Never type environment prefixes or raw test commands by hand. Use the wrappers
in `bin/` (adapted once at project adoption). Every wrapper is `bash` over
`python3`; one interpreter name is used throughout, and the bare `python` is
never invoked. The requirements — interpreter, runner, shell, utilities,
version control, platform capability — are declared once at adoption in the
project's own docs, and `bin/tw-sweep --check prereqs` fails when a wrapper
invokes something that is not declared:

- `bin/tw-test <target>` — targeted tests with pinned environment + `--lf` guard.
- `bin/tw-suite` — full test suite for the pre-commit gate (§2.3).
- `bin/tw-gates [--expect-class]` — the frozen corpus, run at its declared class (§2.16).
- `bin/tw-sweep [--check NAME]` — the bounded invariant sweep (Part 3 rule 8).
- `bin/tw-commit "<message>" "<role(model)>"` — guarded commit wrapper (§2.5, §2.15).
- `bin/tw-review-diff <rev-range> [criteria-file]` — diff-only adjudication packet.

### 2.3 Full-suite pre-commit gate (code-touch scope)

Rule 3 forbids global test runs inside the inner TDD loop, but **before
committing any change that touches code, tests, tooling, or build config**, run
`bin/tw-suite` once and confirm zero regressions against the baseline in
`workspace/planner/STATE.md` §7.

**Code-touch scope:** Pure documentation or `workspace/` channel commits do not
require re-running `bin/tw-suite`, except at release/round boundaries or when a
documentation edit asserts test behavior.

### 2.4 Generic hazard register

The register grows by real project incidents. Never delete an entry; correct
entries only with dated annotations. Always grep for a parameter across the
tree rather than trusting any table.

- **Hazard 1 — Duplicated constants/defaults:** Any default duplicated across
  modules will drift. Single-source constants and grep before and after edits.
- **Hazard 2 — Result staleness and provenance:** Numbers are valid only for
  the revision that produced them. Verify commit time vs. artifact mtime and
  re-derive headline numbers from committed artifacts.
- **Hazard 2b — Inertness must be measured, not argued:** Call-graph reasoning
  is not proof that a change is non-binding. Re-run a matched subset and diff.
- **Hazard 2c — Reproduce with the recorded configuration:** Read the config
  recorded in the artifact, not code defaults. Account for non-deterministic
  components with explicit tolerances and pre-change baselines.
- **Hazard 3 — Silent numeric floors and clamps:** Every floor, clip, and
  tolerance is a binding constraint until measured otherwise; paired thresholds
  (e.g., variance floor and stopping tolerance) must move together.
- **Hazard 4 — Misdiagnosed ceilings:** Distinguish true fixed points,
  Hazard-3 numeric floors, and geometric/algorithmic bottlenecks before editing.
- **Hazard 5 — Execution-blocking configurations:** Constructor-valid configs
  that crash at runtime (stale kwargs, singular matrices needing `pinv`,
  mismatched rank clamps) hide in zero-coverage classes.
- **Hazard 6 — Direction-dependent logic:** Comparisons, sorts, and penalties
  defaulting to minimization silently invert under maximization. Always test
  both directions.
- **Hazard 7 — Mirrored vector/scalar implementations:** Vectorized paths
  diverge from scalar references at boundary clamps. Test parity at boundaries.
- **Hazard 8 — Silently dead parameters:** Clamps or fallbacks that make a
  documented argument a no-op are bugs. Verify the parameter reaches outputs.
- **Hazard 9 — Telemetry dropped at return sites:** Added result fields are
  easily omitted at secondary return statements, and per-run counters initialized
  in `__init__` accumulate across calls. Grep every return site.
- **Hazard 10 — Single-element checks:** Indexing `[0]` checks only the first
  element of a multi-item constraint or collection. Verify full-collection scope.
- **Hazard 11 — Documented flags that are never read:** A stored option with no
  behavioral effect is dead code. Grep every reader and pin reachability.
- **Hazard 12 — Output truncation:** Hard completion limits silently truncate
  large file writes, edits, and channel appends (§2.11).
- **Hazard 13 — Non-isometric frame / manifold transport:** Moving a vector,
  covariance, or whitened state across changing local coordinate frames without
  an isometric/orthogonal transport (e.g., polar factor) injects spurious
  distortion that breaks calibration of downstream statistics or gates.
- **Hazard 14 — A gate that pins syntax cannot pin behaviour:** A control that
  checks an import or a call proves structure; an implementation can call the
  code, discard the result, and satisfy every node while being wrong. Make the
  **data discriminate** — arrange the fixture so an implementation that ignores
  the result prints a different verdict, pin both, and prove it with a mutation
  that discards the result and turns the gate red.
- **Hazard 15 — A predicate keyed on a token the seated rubric cannot emit:** A
  rule that tests for a tag, field, or marker is **dead** when the seat's rubric
  never emits it, and a dead rule makes its gate decorative. Check the predicate
  against the **seat's own rubric**, not against what the predicate's author
  assumed the output looks like.
- **Hazard 16 — A transport change that carries a model or pin change:** Moving a
  seat to a different route must move **only** the route. Quietly re-pointing a
  moving alias to a dated snapshot is a reproducibility decision with its own
  consequences (it stops tracking upstream) and is invisible in a diff that
  claims to be about transport. Land it as its own ruling, or not at all.
- **Hazard 17 — A verdict whose findings are all "the packet does not show X" is
  void, not a judgement:** When every finding concerns the packet's completeness
  rather than the artifact, the artifact was never reviewed. Record the verdict
  as **`VOID`**, distinct from `FAIL`, or the record implies the artifact was
  worse than it was. A gate packet carries the **artifact**, not a description of
  it. **Correction ({{DATE}}):** `VOID` is a verdict token in the closed
  vocabulary (§2.17); a `VOID` gate records no judgement and is re-dispatched
  with a complete packet.

<!-- Append project-specific hazards below (file:line, failure, fix, lesson). -->

### 2.5 Git identity, trailers, and shared-index commits

Always commit through `bin/tw-commit`:

```bash
TW_COMMIT_PATHS=/tmp/my_paths.txt bin/tw-commit "<message>" "<role>(<model>)"
```

- The second argument (`<role>(<model>)`) is **required**; roleless calls fail
  closed before git runs.
- `<role>` is a registered role name — an unregistered label is refused rather
  than ranked at zero (§2.10 rule 1a). `<model>` is the **tier symbol** for that
  role (`fast`, `mid`, `strong`, `frontier`; the id lives only in `tiers.toml`)
  or a dated tag. A human owner committing under their own authority writes
  `owner(human)` — the owner is a registered seat, so the same two trailers
  apply and nothing special-cases it.
- Every commit carries both a `Role: <role>(<model>)` body line and a matching
  `Co-authored-by: <host> <role>(<model>)` trailer, cross-checked by
  `guard_commit_trailer`. The trailer is a **provenance record**: it names who
  authored the change on which host, and it is not expected to be parsed by a
  host as a co-authorship claim (the key is validated end to end and is not
  changed to match one host's parser).
- Whenever multiple sessions may share the working tree, set `TW_COMMIT_PATHS`
  to a file listing the exact repo-relative paths owned by this commit.
  `bin/tw-commit` validates the claim via `guard_staged_scope` and commits with
  `git commit --only -- <paths>`, leaving other sessions' staged index entries
  untouched.
- The other environment knobs — `TW_OWNERSHIP`, `TW_COMPACTION`,
  `TW_GUARDS_BYPASS`, `TW_LOCK_FILE`, `TW_PACKET_MANIFEST` — are documented with
  their required companions and exit behaviour in §2.15; none of them is
  discovered from the source at commit time.

### 2.6 Required `SPEC.md` format and decomposition norm

Every milestone in `workspace/planner/SPEC.md` must specify:

```markdown
## Milestone N — <Title>

**Files:** `<repo-relative paths>`
**Gate:** `gates/R<NN>/m<NNN>/test_gate.py` (`RED-first` | `GREEN-baseline`)
**Test:** `bin/tw-test <target>`
**Done when:** <observable, testable completion condition>

**Status transitions** (append one line per change, oldest first; a written line
is never edited):
YYYY-MM-DD — pending
```

`SPEC.md` is an append-only channel, so a milestone's status is a **log, not a
field**: each change appends one transition line and nothing already written is
modified. The commit guard enforces this as an unchanged byte prefix, so an
in-place edit of the status — or an insertion between two existing lines — is
refused. The same holds for a situation report: a re-dated `STATE.md` is an
appended dated line, never a rewritten header.

The `<...>` forms in that template are **entry-format examples**, not adoption
parameters: you fill them by writing a milestone, never by configuring the tree.
The adoption parameters are the slots your tree fills once at adoption (the
template's adoption guide tabulates them), and
`bin/tw-sweep --check placeholders` checks both directions while the tree is
still a template (a dead row and an undocumented slot are both failures).

For implementation, wiring, or measurement milestones, the planner must include
an ordered task decomposition (`Task N.1`, `Task N.2`, ...) specifying where
applicable: **Controls** (bit-identity and reachability pins), **Tests**,
**Markers / veto floors**, **Hazard callouts**, and **Provenance requirements**.

### 2.7 Empirical research workflow (non-TDD mode)

Use Part 1 only for spec-driven fixes and implementations. For exploratory
empirical research (running comparisons, diagnosing mechanisms, testing
hypotheses):

- Broad reading is permitted and required to verify provenance (Hazard 2).
- The deliverable is an artifact/report with explicit caveats, not a green test.
- Negative results are recorded with the same rigor as positive results.

### 2.8 Role routing, capability tiers, and single-owner channels

Assign models by **capability tier**, never by hardcoding vendor/model IDs into
protocol prose. Replace these four tier placeholders once at adoption time:

| Tier Placeholder | Intended Capability | Roles Using This Tier |
|---|---|---|
| `{{TIER_FAST}}` | Fast, low-latency execution | `worker` |
| `{{TIER_MID}}` | Reliable structured control / coordination | `orchestrator`, `test-validator` |
| `{{TIER_STRONG}}` | Strong code & test synthesis / adjudication | `test-creator`, `diff-adjudicator`, `plan-reviewer` |
| `{{TIER_FRONTIER}}` | Frontier mathematical & architectural reasoning | `planner`, `math-reviewer`, `theorist` |

Rules for all agents:

1. **Use the wrappers (`bin/tw-*`).** Never bypass the environment prefix or
   runtime guards.
2. **Single-owner, append-only channels under `workspace/<role>/`.** Every
   channel lives in its owning role's workspace and grows by append so prompt
   prefixes remain cacheable (`tools/ownership_map.py` enforces ownership and
   append-only protection automatically by convention):

   | Workspace path | Owner | Purpose | Guard |
   |---|---|---|---|
   | `workspace/owner/INVARIANTS.md` | `owner` | Contract register with executable witnesses (rank 9) | append-only, never compacted |
   | `workspace/planner/SPEC.md` | `planner` | Active milestones and closed-round summaries | append-only |
   | `workspace/planner/STATE.md` | `planner` | Situation report and current baseline | append-only |
   | `workspace/planner/BACKLOG.md` | `planner` | Deferred items and evidenced write-offs | append-only |
   | `workspace/orchestrator/LOG.md` | `orchestrator` | Round execution ledger and gate dispatch record | append-only |
   | `workspace/orchestrator/REVIEW_LOG.md` | `orchestrator` | Mechanical index of direct-call adjudication verdicts | append-only |
   | `workspace/orchestrator/REGISTRY.md` | `orchestrator` | Process findings about the loop itself (§2.19, optional) | append-only, never compacted |
   | `gates/GATE_MANIFEST.md` | `test-creator` | Frozen gate record: the hash of every gate file | append-only, never compacted |
   | `gates/` | `test-creator` | Frozen acceptance gate trees | write-once artifacts, ownership-guarded, not byte-guarded |
   | `workspace/test-creator/IDEAS.md` | `test-creator` | Untested ideas and falsifiers spotted during gate design | append-only |
   | `workspace/worker/LOG.md` | `worker` | Milestone handoffs, test logs, and reservations | append-only |
   | `workspace/math-reviewer/MATH-REVIEW.md` | `orchestrator` | Formal math gate verdicts (optional): authored by the gate seat, landed verbatim by the orchestrator | append-only |
   | `workspace/orchestrator/payload/` | `orchestrator` | Write-once delegation-payload archive (§2.15a), one file per generation | append-only, never compacted |
   | `workspace/_archive/` | `owner` | Dated archival records of retired seats | append-only, never compacted |
   | `workspace/theorist/` | `theorist` | Derivations, drafts, cross-model reviews (optional) | append by convention, not guarded |
   | `workspace/_shared/` | `SHARED` | Dated cross-role reports (`reports/`); a verdict lives in its seat directory, never here (§2.17) | append by convention, not guarded |

   The **Guard** column is the whole of the append-only claim: a row marked
   `append-only` is enforced as an unchanged byte prefix at the commit boundary
   (`is_append_only_channel` in `tools/ownership_map.py`), and a row marked
   `not guarded` is a convention between sessions that nothing checks. A change
   to a channel is recorded as an **appended entry**; a status change is an
   appended transition line (§2.6), never an in-place edit of a field. Every
   guarded path is an exact path in that map — adding a channel means adding a
   row here and a path there, and a name that appears in neither is a stray.

   A **retired** seat's channels are not live rows: they stay as the dated
   record under `workspace/<role>/`, never appended to (§2.0).

3. **Test creator (`roles/test-creator.md`):** Authors standalone acceptance
   gates under `gates/` from the approved `SPEC.md`
   BEFORE the worker starts. Never edits production code.
4. **Planner (`roles/planner.md`):** Offline compiler. Ingests concise
   summaries, compiles `workspace/planner/SPEC.md` (which must pass
   `plan-reviewer`), updates `STATE.md`/`BACKLOG.md`, and terminates.
5. **Worker (`roles/worker.md`):** Executes the Part 1 TDD loop against frozen
   gates. Cannot modify `gates/` (`guard_ownership`
   refuses).
6. **Theorist (`roles/theorist.md`, optional):** Derivations, paper-ready
   analysis, and the Mode 1 interpretation gate. Never compiles specs, executes
   milestones, or issues diff verdicts. The optional three-instance shape is
   specified below.
7. **Prefix stability:** Keep static context (`AGENTS.md` → `roles/<role>.md` →
   `workspace/planner/STATE.md` → `workspace/planner/SPEC.md`) ahead of
   volatile content for KV-cache reuse.
8. **Explicit reasoning-effort pinning:** Pin reasoning effort per role in your
   host configuration (`low`/`medium` for routine execution and coordination,
   `high` for planning, gate authorship, adjudication, and mathematical review),
   and record the pinned value in `tiers.toml`'s `[effort]` table. If your host
   exposes no effort control, record the equivalent setting it applied — the
   default you got — in the same table. The pin is an instruction you follow and
   a value you record; no mechanism here can enforce a host's control, and
   nothing claims to.
9. **Diff-scoped escalation:** Route core numerical/mathematical diffs (edits
   to update rules, numeric floors/tolerances, comparison branches, or default
   constants) to the `math-reviewer` direct-call gate. Do not escalate pure
   documentation or formatting diffs.

**Theorist seats — the optional shape.** The `theorist` seat may be staffed as
up to **three independent interactive instances**; the count, their tiers, and
whether they exist at all are adoption choices (`{{TIER_FRONTIER}}`, or whatever
the adopter assigns). The shape is governed by four rules:

- **Independence, stated as a discipline and not as a safeguard.** The instances
  run independently and **no instance reviews another's derivations or probes**.
  This is a protocol rule only — it is not mechanically enforced, and no seat
  should claim that it is. Never sweep or overwrite another instance's branch or
  uncommitted files.
- **Author-side retraction duty, separate from review.** When an instance's
  **own** claim is falsified — by the interpretation gate, by a probe, or by data
  — that instance must issue an explicit **retraction or a numbered revision**
  rather than quietly dropping the claim. This is the author's duty, not a
  reviewer's finding, and it is what keeps a retained claim honest after the
  fact.
- **Two distinct modes, two distinct output schemas.** **Mode 1** is the
  single-shot interpretation gate (§2.17): packaged input, strict verdict, no
  tools, no session, no loop. **Mode 2** is interactive research (derivations,
  probes, drafts): broad reading is permitted, and the deliverable is an artifact
  with caveats, not a verdict. A Mode 2 session is never a gate; a Mode 1 call
  never becomes a conversation.
- **Default is paper-only.** An interactive instance writes derivations and
  reports by default; running probes or writing to a branch is an
  **owner-authorized exception**, kept on its **own** branch.

### 2.9 Line-by-line itemization protocol

When a deep codebase audit is requested:
1. `planner` defines the audit checklist, verification probes, and output schema
   without reading the full tree.
2. `worker` executes the deep read and emits the evidenced itemization report.
3. `diff-adjudicator` gates the report and committed pins against the checklist.

### 2.10 Commit ownership, rank precedence, and handoff discipline

1. **One deliverable, one commit, one owner.** Each role commits its own work.
   `tools/ownership_map.py` resolves ownership by convention (`workspace/<role>/**`
   → `<role>`, `workspace/_archive/**` → `owner`, `workspace/_shared/**` →
   `SHARED`). Outside `workspace/` the owned set is **exactly** five entries —
   `AGENTS.md`, `roles/`, `tools/`, `bin/` (each `planner`) and `gates/`
   (`test-creator`) — and they are owned as prefixes, so a new file under
   `tools/` or `bin/` is covered without editing the map. **Everything else at
   root is unmapped and writable by any registered role**: that is the adopter's
   own source tree, which no template can know, and it is a stated limit rather
   than a hole to be discovered later.
1a. **Rank-graded ownership (`guard_ownership`):** A role may commit another
   role's `OWNED` path only from a **strictly higher rank** (logged to
   `.tw_guards.log`; the lower-ranked owner notes disagreements on its own
   channel and escalates to the owner). Equal-or-lower crossings refuse
   (exit 2) unless authorized via `TW_OWNERSHIP=1` + non-empty
   `TW_OWNERSHIP_REASON`. An **unregistered role label is refused** — the guard
   does not rank an unknown name at 0, because 0 is a gate seat's precedence and
   a typo must not inherit it.
2. **Handoff is an explicit state:** End every turn either with deliverables
   committed and a channel handoff entry, or with an explicit path reservation.
3. **Shared-index isolation:** In multi-session trees, always pass
   `TW_COMMIT_PATHS` so `bin/tw-commit` validates the claim and commits with
   `--only`, never sweeping another session's staged files.
4. **Role attribution:** Both `Role:` and `Co-authored-by:` trailers are
   mandatory (§2.5).

### 2.11 Output truncation containment

Completion caps can silently truncate large writes or tool payloads:
- Chunk file writes over ~150 lines into smaller edits.
- Verify the tail of any newly written file or channel append before testing
  or committing.
- If a response ends early, state so explicitly and re-emit the remainder.

### 2.12 Verify the *before* distribution

Whenever a containment rule, filter, or optimization appears to improve a
metric, inspect the **pre-change** distribution to confirm the change actually
constrained the intended mechanism rather than an unrelated artifact.

### 2.13 Channel compaction schedule

- **Cadence:** Daily during active rounds; weekly minimum otherwise; compact
  any channel exceeding ~50k tokens.
- **Process:** The owning role collapses closed rounds/entries into one-line
  summary rows citing verified commit hashes; active rounds and open decisions
  stay verbatim.
- **Witnessing & guard exemption:** A second role witnesses the compacted block
  against git history (no open item lost, every hash exists). Commit with
  `TW_COMPACTION=1` and non-empty `TW_COMPACTION_REASON` (logged to
  `.tw_guards.log`).
- **Eligibility is a closed list, not "whatever the predicate covers."** The
  hatch reaches only the channels `tools/ownership_map.py` lists as compactable.
  A frozen gate record (`gates/GATE_MANIFEST.md`), the process registry
  (§2.19), the owner's contract register, a dated archival record under
  `workspace/_archive/` and the write-once payload archive (§2.15a) are **never
  compaction-eligible**: the guard refuses, and a genuine exception is a
  protocol change by the planner, never a runtime override.
- **A status change is not a compaction.** Appending a status-transition line
  (§2.6) is an ordinary append and needs no hatch; needing the hatch to record
  a routine status change would itself be a design defect.

### 2.14 Extended-work scheduling

For unattended multi-milestone runs, compile milestones **quickest-first** so
every intermediate stop is independently gated and committable. Each milestone
completes its full gate-before-commit cycle before the next starts, and the
loop halts cleanly at the owner's stop signal.

### 2.15 Executable protocol guards

`tools/protocol_guards.py` enforces high-frequency invariants at the `bin/tw-*`
boundary, pinned by the hermetic suite `tests/test_protocol_guards.py`:

| Guard | Wire Site | Enforces |
|---|---|---|
| `ping` | CLI / tests | Module import and CLI wiring smoke test |
| `commit-trailer` | `bin/tw-commit` | Matching single `Role:` body line, `Co-authored-by:` trailer, and `--role` arg |
| `append-only` | `bin/tw-commit` | Unchanged byte prefix in every guarded channel — a deletion, an edit, or an insertion between two existing lines is refused (unless `TW_COMPACTION=1` + reason on a compaction-eligible channel, §2.13) |
| `ownership` | `bin/tw-commit` | Convention-based rank-graded ownership (`tools/ownership_map.py`) and optional `TW_LOCK_FILE` |
| `staged-scope` | `bin/tw-commit` | Validated `TW_COMMIT_PATHS` claim for shared-index `--only` commits (no phantoms or half-renames) |
| `packet-hash` | `bin/tw-commit` | Staged blob SHA-256 verification against `TW_PACKET_MANIFEST` (inert if unset) |
| `review-diff` | `bin/tw-review-diff` | Packaging-time diff + criteria boundary for adjudication packets |
| `lf` | `bin/tw-test` | `--lf` gated on recorded `.tw_last_failure` marker (inert without `--lf`) |

**Every environment knob the guards read, in one place.** None of these is
discovered from the source at commit time, and none is a permission grant:

| Variable | Form | Effect | Fails closed when |
|---|---|---|---|
| `TW_COMMIT_PATHS` | a file: one repo-relative path per line, blank lines and `#` comments ignored, last line may omit the newline | `bin/tw-commit` validates the claim and commits `--only -- <paths>` | the claim is empty, names a phantom or a half-rename, or cannot be parsed (§2.10 rule 3) |
| `TW_OWNERSHIP=1` | with non-empty `TW_OWNERSHIP_REASON` | authorises an equal-or-lower-rank crossing; append logged | the reason is empty |
| `TW_COMPACTION=1` | with non-empty `TW_COMPACTION_REASON` | §2.13 rewrite of a compaction-eligible channel; append logged | the channel is not on the eligible list (§2.13) |
| `TW_GUARDS_BYPASS` | comma-separated guard names | skips the named guards; append logged | a name that is not a guard |
| `TW_LOCK_FILE` | a path (adoption default `.tw_lock.tsv`), host-local and uncommitted; each non-empty line is `<role><TAB><repo-relative path>` | `guard_ownership` refuses a **SHARED** path claimed there by another role | the file is unreadable or malformed — an unreadable lock is never read as "no claim" |
| `TW_PACKET_MANIFEST` | a JSON object `{repo-relative path: sha256}` | `guard_packet_hash` verifies the staged blobs; inert when unset | the manifest is unreadable or a hash drifts |
| `TW_AGENT_HOST` | a short host label (default `agent`) | the host field of the `Co-authored-by:` trailer | — |

**Scope:** Guards provide wrapper-level **accident detection**, not security
authorization. Exit `0` = pass or inert; exit `2` = violation or unknown guard
name (fail-closed). Escape hatches (`TW_GUARDS_BYPASS`, `TW_COMPACTION`,
`TW_OWNERSHIP`) reject malformed or reasonless invocations and log every use to
`.tw_guards.log`.

### 2.15a Delegation payload contract

When one session delegates a task to another session (a *delegated subagent*),
the delegated scope travels as a **payload with two copies**. Neither copy
carries a model id or vendor path: scope is expressed as rules, tiers and
placeholders (§2.8).

- **Live copy** — `.agents/payloads/<agent-id>.md`, disposable host state,
  managed exclusively by `tools/payload_helper.py` (`write`, `verify`,
  `consume`). **One live file per role** (one-active-payload semantics); the live
  copy stays gitignored and regenerable.
- **Canonical archive copy** —
  `workspace/<orchestrator-role>/payload/<role>/gen-NN-<session>.md`,
  **tracked** state under the orchestrator's workspace, and the **authoritative
  scope-authorization record**. The archive is tracked deliberately: an untracked
  archive would not survive a clone, leaving the disposable copy as the only
  survivor on a new host. A generation exists as a record **only when its
  archive file exists**.
- **Direction.** Generate → the helper writes the live copy → the archive writer
  copies the live **bytes** into the archive. The archive is **write-once**: one
  file per generated payload, never overwritten — including superseded, failed,
  and never-launched delegations, because the payload *is* the
  scope-authorization record. `<agent-id>` is the delegate's `<role>` directory
  name; the generation renders `gen-NN`, zero-padded to two digits.
- **Step 0 (fail-closed).** A delegated session's first action is to read and
  verify its live copy. Absent, expired, mismatched session or generation, or
  already `consumed` ⇒ **STOP and report — never improvise scope.**
- **Two hooks, both mandatory.** The live helper alone is never sufficient: it is
  a root tool, and a root tool may not read `workspace/` (§2.0), so only the
  layer-side check can compare the live copy with its archive.
  - **Before dispatch — the dispatcher.**
    `python3 workspace/orchestrator/check_archive_payload.py check --agent-id <id> --session <session> --generation <N> --repo .`
    must exit `0`, and the exact command and its exit status are recorded in
    `workspace/orchestrator/LOG.md` before the delegation is issued. A missing
    record or a non-zero exit ⇒ **no dispatch**.
  - **At step 0 — the delegate.** Both
    `python3 tools/payload_helper.py verify --agent-id <id> --session <session> --generation <N>`
    and
    `python3 workspace/orchestrator/check_archive_payload.py check --agent-id <id> --session <session> --generation <N> --repo .`
    must exit `0` before any task work. Either one non-zero ⇒ **STOP and
    report**.
  The dispatch hook catches a live copy that was never archived; the step-0 hook
  catches a live copy edited after archiving. Neither is optional.
- **Disagreement (fail-closed).** If the live copy and its archived counterpart
  differ at all, the delegation is **parked** and a **new generation** is
  required. There is **no repair mode**: an archive is never edited to match a
  live file.
- **The one permitted difference.** Once `consume` has run, the live copy's only
  legitimate mutation is its `status` field's `active` → `consumed` transition —
  `consume` is the only writer of `status`. The archive keeps the generated state
  unchanged, and agreement from then on means envelope equality with `status`
  excluded.
- **The one-way law constrains where the writer lives.** The archive writer is
  `workspace/orchestrator/archive_payload.py` with its `check_*`-named
  `check_archive_payload.py` beside it. The path is a **constant**, not a
  parameter: both scripts hardcode that directory because the orchestrator is
  the seat that holds the archive, and a "configure the orchestrator's
  directory" slot would be a knob no code reads (Hazard 8). A root file
  (`tools/`, `bin/`, `tests/`) **may not** import or open anything under
  `workspace/` (§2.0), so putting the writer in `tools/` breaks the deletion
  invariant: deleting `workspace/` would leave a root script that cannot run.
  The permitted direction is the reverse — a
  `workspace/` script reads root state and writes **only inside its own owner's
  subtree** — and a `check_*`-named self-check is never collected by a
  `tests/`-scoped suite.
- **Read-open (Clause A, §2.0).** The archive is readable by every role. Reading
  it grants **no scope**: authorization binds at the delegate's step-0 verify,
  never at read time.
- **Not a gate.** Direct-call gates are single HTTP requests with verbatim
  verdict captures (§2.17); they generate no payloads and get no archive entry —
  nobody invents artifacts for them.

### 2.16 Gate-before-commit execution chain

Every implementation milestone follows a strict pre-commit gating pipeline so
unreviewed or weak-tested work never lands on the branch. **Four artifacts**
pass through it, and each has exactly one author, one review, one committer and
one landing point. The review always precedes the landing: a verdict is an input
to the commit, never a follow-up to it.

| Artifact | Author | Review (precedes the landing) | Committer | Landing point |
|---|---|---|---|---|
| `plan` | `planner` | plan-reviewer `PASS` on the compiled round and its digest | `planner` | `workspace/planner/SPEC.md`, one commit per round |
| `candidate record` | `test-creator` | test-validator `PASS` on the gate, its class and its run command | `test-creator` | lands only as the appended row of the frozen gate below, never on its own |
| `frozen gate` | `test-creator` | the same test-validator `PASS`, over exactly the bytes that are hashed | `test-creator` | `gates/R<NN>/m<NNN>/` plus the completed row in `gates/GATE_MANIFEST.md`, one commit per milestone |
| `implementation` | `worker` | frozen gate green at its declared class, `bin/tw-suite` green, diff-adjudicator `PASS` on the packet digest | `worker` | the milestone commit on the working branch, one commit per milestone |

Each artifact is landed by the role that authored it (§2.10 rule 1). There is no
second committer and no "either role may commit" fallback: the worker hands the
change set over **uncommitted** for adjudication and lands it itself once the
`PASS` is recorded. The orchestrator invokes the direct-call gates and lands
their verdict captures (§2.17); it commits none of the four artifacts.

```text
Planner compiles the round                   → plan-reviewer PASS  → planner commits the plan
Test Creator authors the gate + draft row    → test-validator PASS → test-creator appends the completed row, then commits gate + record
Worker implements against the frozen gate    → bin/tw-gates (declared class) + bin/tw-suite → diff-adjudicator PASS → worker commits the milestone
```

**Canonical packet per gate.** Each gate receives the minimal set below and
nothing else — a packet is never padded with a description of the artifact,
because the artifact travels in the packet (§2.17 rule 1). An input that is
absent — history, a prior verdict, a prior claim — is written as the explicit
representation in the third column, never as a blank or an omission.

| Gate | Canonical packet (minimal) | Absent history, stated explicitly |
|---|---|---|
| plan-reviewer | the compiled round, the baseline excerpt, the contract register, the prior blocking findings | `none (first round)` as the findings entry; the packet is complete without them |
| test-validator | the milestone's criteria, the candidate gate files, the draft record row (class, run command, base revision) | the row carries no verdict until this call returns, which is the first-round representation |
| diff-adjudicator | the packet `bin/tw-review-diff` composes: the patch with its digest, the untracked content, the criteria, the gate evidence and the test log | the first round passes the empty tree (`git hash-object -t tree /dev/null`) as the revision, so a single-commit repository still has a base |
| math-reviewer (math diffs only) | the same diff-adjudicator packet, plus the contract or numeric floor it changes | same as above |
| theorist interpretation (optional) | the claim report and its pre-registered predictions | `none (first claim)` where no prior claim exists |

**The record is written after the verdict, not before.** The Test Validator
returns `PASS` on the gate files; only then is each gate's SHA-256 computed over
exactly those validated bytes and its row appended to
`gates/GATE_MANIFEST.md`. So the hash is pinned to what was validated, and a
landed row is never rewritten — that order is what keeps the record append-only
and authoritative. No second index exists: the frozen-packet guard consumes the
conversion of that record, which is one documented command in
`gates/GATE_MANIFEST.md`.

The worker implements against the frozen gate and cannot edit it: `gates/` is
the test creator's tree, and `guard_ownership` refuses a worker commit that
touches it.

**No gate, no worker dispatch; no adjudicator `PASS`, no commit.**

### 2.17 Direct-call stateless gate protocol

Stateless verification gates (`plan-reviewer`, `test-validator`,
`diff-adjudicator`, `math-reviewer`, and `theorist` interpretation mode) are
invoked by the orchestrator as **single-shot, tool-less API calls** (zero
conversation history, zero file/shell tools):

1. **Packaged input only:** The orchestrator assembles a self-contained payload
   (e.g., spec excerpt, frozen gate source, candidate unified diff via
   `bin/tw-review-diff`, or derivation text + empirical table). The artifact
   travels in the packet; a description of it never substitutes for it.
2. **Structured verdict output:** The call returns exactly one token from the
   closed verdict vocabulary below, with line-referenced findings and zero prose
   filler.
3. **Zero direct writes:** Direct-call seats never touch the repository. The
   orchestrator is the single writer: it lands each verbatim verdict artifact
   under `workspace/<seat>/` — `workspace/plan-reviewer/`,
   `workspace/test-validator/`, `workspace/diff-adjudicator/`,
   `workspace/math-reviewer/`, `workspace/theorist/` — which is a gate mode's
   **only** destination, and appends the index entry to
   `workspace/orchestrator/REVIEW_LOG.md`.
4. **Fail-closed ingestion:** A packet that is missing provenance, truncated, or
   otherwise incomplete is never judged: the call returns `VOID` (§2.4,
   Hazard 17). Unverifiable claims by a reviewed artifact return `FAIL`. Neither
   is ever an optimistic `PASS`.

**The closed verdict vocabulary.** One token set, single-sourced here and
emitted identically by every rubric, every transition and every log format. The
`emitted by` column is the whole of the rule: a `rubric` token is a verdict a
gate call may return; an `orchestrator` token is a gate state the transition
table produces and **no rubric may emit**.

| token | emitted by | meaning | transition |
|---|---|---|---|
| `PASS` | rubric | the artifact was reviewed and satisfies the rubric | success — the gate passes |
| `FAIL` | rubric | the artifact was reviewed and does not satisfy the rubric | block — the gate fails, findings returned to the author |
| `VOID` | rubric | the artifact was **never reviewed**: the packet is incomplete (§2.4, Hazard 17) | no judgement — the gate is `VOID` and a complete packet is dispatched |
| `ESCALATE` | orchestrator | the legs agree on neither `PASS` nor `FAIL` (quorum rule 3) | the gate parks, escalated to `{{ESCALATION_ADDRESSEE}}` with every verdict |
| `PARK` | orchestrator | a leg failed to return a valid capture (quorum rule 4) | the gate parks; only the failed legs re-run under a new owner word (rule 5) |

Every rubric emits exactly `PASS | FAIL | VOID`. No rubric emits a gate state,
and no other word is a verdict: a response carrying one is out-of-schema and
its leg is failed (invariant 8). The gate outcome is one of these five tokens
and nothing else.

**The eight provenance invariants.** Every direct call — and, for a multi-leg
seat, every leg — satisfies all eight. They are numbered because other rules
reference them by number.

1. **Single shot.** One request per triggering artifact: no retry loop, no
   stream, no tools, no session, and no second request for the same artifact
   without a new owner word.
2. **Pinned input digest.** The SHA-256 of the exact bytes sent is recorded
   before the call, and the verdict is bound to it.
3. **Write-once capture.** The raw response is saved verbatim to a new file
   created exclusively; no earlier capture is overwritten or appended to.
4. **Capture naming and metadata.** Each capture is named
   `<date>-<slug>-<leg>.<ext>` and records the provider, the model id as echoed
   by the response (a mismatch is a failed call), the request parameters, the
   input digest, and the capture path.
5. **Usage record.** The response's input/output token usage is recorded; a
   response with no usage record is a failed call.
6. **Verbatim verdict.** The full returned content is landed; an index line
   points at it and never paraphrases it.
7. **No reuse across digests.** A verdict is bound to one input digest; a
   changed artifact requires a new call, never a reused verdict.
8. **Fail-closed ingestion.** A missing, non-JSON, truncated, or out-of-schema
   response — or a finding with no witness — fails the leg and parks the gate.

**Multi-leg gate discipline.** A host may let a gate seat be served by more than
one model. A seat configured that way has **N legs**; **nothing in this protocol
fixes N** — the adopter chooses it at adoption, exactly as it chooses each leg's
model and the escalation addressee below. A single-leg seat (`N = 1`) is the
default shape, and its quorum degenerates to that leg's verdict. The rules:

1. **Identical jobs.** Every leg receives the **identical job** — the same pinned
   input digest, the same rubric, and the same acceptance criteria. No leg gets a
   narrower scope, a lighter rubric, an artifact subset, or a different question.
2. **Independent single-shot legs.** Each leg is its **own** single-shot call, so
   the eight provenance invariants apply **per leg**: its own capture file, its
   own metadata record, its own usage record, and invariant 1 kept per leg — each
   leg receives exactly one request for the artifact, and the legs are not
   retries of one another.
3. **Quorum — unanimous to pass, majority to block.**
   - **Every leg `PASS` → `PASS`.**
   - **Every leg `FAIL` → `FAIL`.**
   - **Any leg `VOID` → `VOID`.** Every leg received the identical packet
     (rule 1), so a packet defect is common to every leg: the artifact was
     **never reviewed**, and nothing is judged. `VOID` takes precedence over
     every vote.
   - **Any `FAIL` majority → `FAIL`**, where a majority is strictly more than
     half of the configured legs, with each dissenting `PASS` verdict recorded
     verbatim. No escalation.
   - **Otherwise** — a `PASS` majority that is not unanimous, or no majority at
     all — **escalate to `{{ESCALATION_ADDRESSEE}}`** with every leg's
     verdict, and **park the gate until that ruling**. Nothing is auto-resolved,
     and **no extra leg and no extra model is added.**
   The asymmetry is one fact: **a `PASS` requires every leg; a `FAIL`
   requires a majority.** It is stated as a rule — no cost, effort, token or
   budget rationale belongs in it.
4. **A failed leg parks the gate.** The quorum is evaluated only on a **complete
   set** of valid captures, one per configured leg. A missing capture, a
   transport failure, a truncation, a missing usage record, a model-echo
   mismatch, or an out-of-schema verdict **parks** the gate: no partial quorum is
   applied to the legs that did survive, and a failed leg is never counted as
   either verdict.
5. **Recovery re-runs only the failed legs.** A failed leg is re-run only under a
   **new owner word**, on the **same pinned digest**: surviving legs' verdicts
   are reused, because a verdict binds to its input digest (invariant 7) and not
   to the call that produced it. If the digest has changed, **every** leg
   re-runs. A re-run goes to the **same** model the leg it replaces used — never
   a different one. Each re-run is a new call: its capture name gains a
   `-rerun<N>` suffix before the extension, where N counts **per leg**, starting
   at 1 for that leg's first re-run and ascending; no name is reused and no
   earlier capture is overwritten or appended to. If that model has been
   withdrawn and the same-model re-run is impossible, the seat is **re-pinned**:
   every leg re-runs on the new model set against the same pinned digest, and
   only the `owner` authorises a re-pin. A re-pin is a roster decision, never an
   orchestrator workaround.

### 2.18 Optional Plug-In Research Modules (R1–R4)

Scientific and algorithmic projects may activate any subset of these four
orthogonal modules:

- **Module R1 — Frozen Reference Pin:** Maintain a minimal, standalone
  reference implementation or frozen baseline package at repo root and mark it
  `owner`-owned in `tools/ownership_map.py` (`"reference_pkg/": "owner"`).
  Every optimization or refactor must pass bit-for-bit or bounded-tolerance
  parity checks against the frozen oracle.
- **Module R2 — Claim Status Tags, Pre-Registration, and Embargo:** Tag every
  experimental variant explicitly as `[DEFAULT]` or `[NOT DEFAULT]` in reports
  and specs. Freeze benchmark protocols and acceptance thresholds under
  `workspace/owner/` *before* tuning; mark held-out evaluation logs under an
  explicit **embargo** that development agents must never read.
- **Module R3 — Cross-Model Adversarial Review:** Pair two distinct model
  families for theoretical or empirical claims — one authors derivations and
  hypotheses, the second audits every theorem, boundary condition, and
  prediction with per-claim `PROVEN / FALSIFIED / APPROXIMATE` labels and
  numerical falsification scripts. (The labels describe each claim's evidential
  status; a gate verdict is `PASS | FAIL | VOID`, §2.17.)
- **Module R4 — Machine-Checked Formal Proof Gate:** For core algebraic
  identities, bounds, or invariances, require a machine-checked proof under
  `workspace/planner/formal/` (or project proof tree) verified to compile with
  zero unproven placeholders (`sorry`/`admit`) before promoting the claim.

### 2.19 Process registry (optional)

An optional, **orchestrator-owned, append-only** channel,
`workspace/orchestrator/REGISTRY.md`, recording what the loop has learned about
**itself** — defect classes in the machinery, independent of which artifact was
under review. Entries are never edited after landing; a correction is a new entry
that supersedes by id. Enable it in projects that run enough rounds for process
defects to recur; skip it otherwise. It is a register, not a gate. It is a
guarded channel in the §2.8 table (an unchanged byte prefix at the commit
boundary) and it is **not** compaction-eligible (§2.13): a register whose closed
entries could be collapsed would lose exactly the record it exists to keep.

**What belongs here** — and what must be pointed to, never copied:

| belongs here | belongs elsewhere (point, never copy) |
|---|---|
| a defect class in the loop itself | an artifact defect → the planner's backlog |
| a gate's *lesson*, not its verdict | the verdict → the orchestrator's review-log index |
| an owner ruling that changed the machinery | the ruling text → `AGENTS.md` |
| a recurring blind spot across seats | a code hazard → `AGENTS.md` §2.4 |

**Entry schema:**

```text
### R-NNN — <one-line title>
- **class:** rule-cannot-fail | claim-exceeds-evidence | packet-defect | identity-drift | scope-smuggle | convergence | evidence-gap
- **date:** YYYY-MM-DD
- **symptom:** what was observed
- **rule it implies:** the sentence a future session should follow
- **incident:** the concrete case, with the artifact path
- **status:** open | settled | proposed-to-planner
```

The `class` vocabulary is closed at adoption time; extend it by editing this
list, not by inventing one value per entry. A `rule it implies` is a sentence a
future session should follow — it is not a rule until it lands in `AGENTS.md`.

**What this register does not do — its stated limits:**

- **It grants no authority.** An entry changes no protocol text, widens no seat's
  scope, and authorizes no action. A rule it implies lands in `AGENTS.md` by the
  normal planner path, and only then binds.
- **It does not duplicate the backlog.** Artifact defects stay in
  `workspace/planner/BACKLOG.md`; this channel holds process defects and points
  at the artifact record.
- **It does not adjudicate.** It records; the gate seats judge.
- **It does not claim its entries are the important ones.** They are the ones
  observed, which is a small and biased sample of one workflow's lifetime.
- **The rule the channel exists to enforce:** a finding that names the
  registering seat's **own** error is recorded as plainly as one that names
  another's. A register that collects only other seats' mistakes is a defence
  exhibit, not a record.

---

## Part 3 — Standing Rules

1. **Never quote a number without provenance** (file, commit, config — Hazard 2).
2. **Report negative results** with the same rigor as positive results.
3. **State benchmark limits explicitly** (seeds, dimensions, problem classes);
   never overclaim external validity.
4. **Change one thing at a time** so attribution stays clean.
5. **Verify before committing** (`bin/tw-suite` + measured behavioral check).
6. **Clean up temporary files** at the end of every task.
7. **Monitor long runs via log files**, never relying on live interactive reads.
8. **Bounded invariant sweep at every milestone boundary.** Before a milestone
   hands off, run `bin/tw-sweep` and require **exit `0`**. Scope: the whole
   tracked tree, because the contract it checks is cross-cutting — links and
   `§` references resolve, the folder map equals the inventory, no adoption
   parameter is dead or undocumented, every invoked binary is declared, the
   tier map has one home, the usage strings agree, and this procedure itself is
   present. `--repo` and `--pending` are the only scope arguments. The sweep is
   killable, not ceremonial: inject a broken link, an undeclared binary, an
   undocumented slot or a stale map row and it exits `2` with a named cause. A
   sweep whose checks can be turned off is not a sweep, and a prose ritual that
   no command runs is what this rule replaced.

---

## Part 4 — Quick Reference

```bash
bin/tw-suite                                    # full-suite pre-commit gate
bin/tw-test <target>                            # targeted test (env + --lf guard)
bin/tw-gates [--expect-class]                   # frozen corpus, at its declared class
bin/tw-sweep                                    # bounded invariant sweep (Part 3 rule 8)
TW_COMMIT_PATHS=/tmp/p.txt bin/tw-commit "<message>" "<role(model)>"
bin/tw-review-diff <rev-range> [criteria-file]  # diff-only adjudication packet
python3 tools/protocol_guards.py --guard ping   # guard wiring smoke check

# Cold-start read order:
#   1. AGENTS.md
#   2. roles/<your-role>.md   (for session roles)
#   3. workspace/planner/STATE.md
#   4. workspace/planner/SPEC.md (active round)
```

| Document | Purpose |
|---|---|
| [STATE.md](workspace/planner/STATE.md) | Situation report and current baseline |
| [SPEC.md](workspace/planner/SPEC.md) | Active milestones and closed-round summary |
| [GATE_MANIFEST.md](gates/GATE_MANIFEST.md) | Frozen acceptance gates and SHA-256 hashes |
| [INVARIANTS.md](workspace/owner/INVARIANTS.md) | Owner-approved contract register |
| [BACKLOG.md](workspace/planner/BACKLOG.md) | Deferred items and evidenced write-offs |
| [orchestrator/LOG.md](workspace/orchestrator/LOG.md) | Round dispatch and gate execution log |
| [orchestrator/REVIEW_LOG.md](workspace/orchestrator/REVIEW_LOG.md) | Mechanical index of direct-call verdicts |
| [worker/LOG.md](workspace/worker/LOG.md) | Worker handoffs and reservations |
| [orchestrator/REGISTRY.md](workspace/orchestrator/REGISTRY.md) | Append-only process findings (§2.19, optional) |
| [test-creator/IDEAS.md](workspace/test-creator/IDEAS.md) | Untested ideas and cheap falsifiers |
| [advisor/](workspace/advisor/) | *(archival — retired seat's preserved record, §2.0)* |
