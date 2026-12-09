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
>    execution is forbidden — but **bounded invariant sweeps are required** at
>    milestone boundaries (§2.8 rule 9) over the milestone's module set.
> 2. **JIT File Reading:** Read only files explicitly assigned to the active
>    milestone in `workspace/planner/SPEC.md`, the milestone's frozen gate
>    under `workspace/test-creator/gates/`, or files named in a stack trace.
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
>    `workspace/test-creator/gates/GATE_MANIFEST.md`.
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
- **Permanent tests live outside `workspace/`:** Any test that becomes part of
  the permanent codebase belongs under `tests/` (never inside `workspace/`).
  Temporary acceptance gates and harness-governance checks live inside
  `workspace/`.
- **One-way dependency law (`root ⇸ workspace/`):** Production code, permanent
  `tests/`, and project docs at root MUST NEVER import, open, or depend on
  files inside `workspace/`. The reverse (`workspace/` gates, reports, and
  notes referencing root code or `tests/`) is allowed and expected.

- **Project tree (root):** Source code, permanent `tests/`, project `README.md`
  and user-facing docs, plus optional owner-frozen reference baselines.
- **Protocol & charters (root, `planner`-owned):** `AGENTS.md` (at root for
  automatic host discovery), `roles/*.md` (kept *outside* `workspace/<role>/`
  so no role can edit its own charter to widen permissions), `bin/tw-*`, and
  `tools/{protocol_guards,ownership_map}.py`.
- **Role workspaces (`workspace/<role>/`):** Every registered seat has a 1-to-1
  directory under `workspace/<role>/` governed by convention
  (`tools/ownership_map.py`). Session workspaces are owned by `<role>`;
  stateless direct-call gate verdict workspaces (`plan-reviewer`,
  `test-validator`, `diff-adjudicator`, `math-reviewer`) are owned by
  `orchestrator` (rank 7) so authoring roles (ranks 1–5) cannot tamper with
  recorded verdicts while the orchestrator lands verbatim captures as
  same-owner.

This workflow separates **6 stateful session roles** from **5 stateless
direct-call gates** (§2.17):

| Canonical File | Seat | Mode | Workspace |
|---|---|---|---|
| `roles/orchestrator.md` | `orchestrator` | Session | `workspace/orchestrator/` |
| `roles/planner.md` | `planner` | Session | `workspace/planner/` |
| `roles/test-creator.md` | `test-creator` | Session | `workspace/test-creator/` |
| `roles/worker.md` | `worker` | Session | `workspace/worker/` |
| `roles/advisor.md` | `advisor` | Session | `workspace/advisor/` |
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
- `workspace/_archive/` — retired role workspaces (`owner`-owned, read-only).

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
in `bin/` (adapted once at project adoption):

- `bin/tw-test <target>` — targeted tests with pinned environment + `--lf` guard.
- `bin/tw-suite` — full test suite for the pre-commit gate (§2.3).
- `bin/tw-commit "<message>" "<role(model)>"` — guarded commit wrapper (§2.5, §2.15).
- `bin/tw-review-diff <rev-range> [criteria.md]` — diff-only adjudication packet.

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

<!-- Append project-specific hazards below (file:line, failure, fix, lesson). -->

### 2.5 Git identity, trailers, and shared-index commits

Always commit through `bin/tw-commit`:

```bash
TW_COMMIT_PATHS=/tmp/my_paths.txt bin/tw-commit "<message>" "<role>(<model>)"
```

- The second argument (`<role>(<model>)`) is **required**; roleless calls fail
  closed before git runs.
- Every commit carries both a `Role: <role>(<model>)` body line and a matching
  `Co-authored-by: <host> <role>(<model>)` trailer, cross-checked by
  `guard_commit_trailer`.
- Whenever multiple sessions may share the working tree, set `TW_COMMIT_PATHS`
  to a file listing the exact repo-relative paths owned by this commit.
  `bin/tw-commit` validates the claim via `guard_staged_scope` and commits with
  `git commit --only -- <paths>`, leaving other sessions' staged index entries
  untouched.

### 2.6 Required `SPEC.md` format and decomposition norm

Every milestone in `workspace/planner/SPEC.md` must specify:

```markdown
## Milestone N — <Title>

**Files:** `<repo-relative paths>`
**Gate:** `workspace/test-creator/gates/R<NN>/m<NNN>/test_gate.py` (`RED-first` | `GREEN-baseline`)
**Test:** `bin/tw-test <target>`
**Done when:** <observable, testable completion condition>
**Status:** pending
```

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
| `{{TIER_FAST}}` | Fast, low-latency execution | `worker`, `advisor` |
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

   | Workspace Path | Owner | Purpose |
   |---|---|---|
   | `workspace/owner/INVARIANTS.md` | `owner` | Contract register with executable witnesses (rank 9) |
   | `workspace/planner/SPEC.md` | `planner` | Active milestones and closed-round summaries |
   | `workspace/planner/STATE.md` | `planner` | Situation report and current baseline |
   | `workspace/planner/BACKLOG.md` | `planner` | Deferred items and evidenced write-offs |
   | `workspace/orchestrator/LOG.md` | `orchestrator` | Round execution ledger and gate dispatch record |
   | `workspace/orchestrator/REVIEW_LOG.md` | `orchestrator` | Mechanical index of direct-call adjudication verdicts |
   | `workspace/test-creator/gates/` | `test-creator` | Frozen acceptance gates + `GATE_MANIFEST.md` |
   | `workspace/test-creator/IDEAS.md` | `test-creator` | Untested ideas and falsifiers spotted during gate design |
   | `workspace/worker/LOG.md` | `worker` | Milestone handoffs, test logs, and reservations |
   | `workspace/advisor/NOTES.md` | `advisor` | Interactive Q&A findings and empirical spot checks |
   | `workspace/advisor/IDEAS.md` | `advisor` | Untested ideas and falsifiers from Q&A |
   | `workspace/theorist/` | `theorist` | Derivations, LaTeX drafts, cross-model reviews (optional) |
   | `workspace/math-reviewer/MATH-REVIEW.md` | `math-reviewer` | Formal math gate verdicts (optional) |
   | `workspace/_shared/` | `SHARED` | Immutable dated reports (`reports/`) & verbatim verdicts (`verdicts/`) |

3. **Test creator (`roles/test-creator.md`):** Authors standalone acceptance
   gates under `workspace/test-creator/gates/` from the approved `SPEC.md`
   BEFORE the worker starts. Never edits production code.
4. **Planner (`roles/planner.md`):** Offline compiler. Ingests concise
   summaries, compiles `workspace/planner/SPEC.md` (which must pass
   `plan-reviewer`), updates `STATE.md`/`BACKLOG.md`, and terminates.
5. **Worker (`roles/worker.md`):** Executes the Part 1 TDD loop against frozen
   gates. Cannot modify `workspace/test-creator/gates/` (`guard_ownership`
   refuses).
6. **Advisor (`roles/advisor.md`):** On-demand Q&A and empirical verification.
   Never compiles specs, executes milestones, or issues formal gate verdicts.
7. **Prefix stability:** Keep static context (`AGENTS.md` → `roles/<role>.md` →
   `workspace/planner/STATE.md` → `workspace/planner/SPEC.md`) ahead of
   volatile content for KV-cache reuse.
8. **Explicit reasoning-effort pinning:** Pin reasoning effort per role in your
   host configuration (`low`/`medium` for routine execution and coordination,
   `high` for planning, gate authorship, adjudication, and mathematical review)
   instead of relying on unbounded provider defaults.
9. **Diff-scoped escalation:** Route core numerical/mathematical diffs (edits
   to update rules, numeric floors/tolerances, comparison branches, or default
   constants) to the `math-reviewer` direct-call gate. Do not escalate pure
   documentation or formatting diffs.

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
   `SHARED`, `roles/` & `AGENTS.md` & tooling → `planner`).
1a. **Rank-graded ownership (`guard_ownership`):** A role may commit another
   role's `OWNED` path only from a **strictly higher rank** (logged to
   `.tw_guards.log`; the lower-ranked owner notes disagreements on its own
   channel and escalates to the owner). Equal-or-lower crossings refuse
   (exit 2) unless authorized via `TW_OWNERSHIP=1` + non-empty
   `TW_OWNERSHIP_REASON`. Unknown roles fail closed (rank 0).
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
| `append-only` | `bin/tw-commit` | Zero deletions in staged `workspace/` append-only channels (unless `TW_COMPACTION=1` + reason) |
| `ownership` | `bin/tw-commit` | Convention-based rank-graded ownership (`tools/ownership_map.py`) and optional `TW_LOCK_FILE` |
| `staged-scope` | `bin/tw-commit` | Validated `TW_COMMIT_PATHS` claim for shared-index `--only` commits (no phantoms or half-renames) |
| `packet-hash` | `bin/tw-commit` | Staged blob SHA-256 verification against `TW_PACKET_MANIFEST` (inert if unset) |
| `review-diff` | `bin/tw-review-diff` | Packaging-time diff + criteria boundary for adjudication packets |
| `lf` | `bin/tw-test` | `--lf` gated on recorded `.tw_last_failure` marker (inert without `--lf`) |

**Scope:** Guards provide wrapper-level **accident detection**, not security
authorization. Exit `0` = pass or inert; exit `2` = violation or unknown guard
name (fail-closed). Escape hatches (`TW_GUARDS_BYPASS`, `TW_COMPACTION`,
`TW_OWNERSHIP`) reject malformed or reasonless invocations and log every use to
`.tw_guards.log`.

### 2.16 Gate-before-commit execution chain

Every implementation milestone follows a strict pre-commit gating pipeline so
unreviewed or weak-test code never lands on the branch:

```text
Planner compiles workspace/planner/SPEC.md
  → [Direct-call] Plan Reviewer (PASS required; checks spec completeness,
      hazards, controls, and non-circular criteria)
  → Test Creator writes standalone gate under workspace/test-creator/gates/R<NN>/m<NNN>/
      and records SHA-256 in workspace/test-creator/gates/GATE_MANIFEST.md
  → [Direct-call] Test Validator (PASS required; checks gate matches spec,
      is killable/non-tautological, and shows expected RED-first or
      GREEN-baseline behavior)
  → Worker implements fix against frozen gate (cannot edit workspace/test-creator/)
      and passes targeted gate + bin/tw-suite
  → [Direct-call] Diff Adjudicator (PASS required on candidate patch digest +
      spec criteria + test output; optional Math Reviewer pass for math diffs)
  → Worker / Orchestrator commits via bin/tw-commit (TW_COMMIT_PATHS + --only)
      and appends verdict index to workspace/orchestrator/REVIEW_LOG.md
```

**No gate, no worker dispatch; no adjudicator `PASS`, no commit.**

### 2.17 Direct-call stateless gate protocol

Stateless verification gates (`plan-reviewer`, `test-validator`,
`diff-adjudicator`, `math-reviewer`, and `theorist` interpretation mode) are
invoked by the orchestrator as **single-shot, tool-less API calls** (zero
conversation history, zero file/shell tools):

1. **Packaged input only:** The orchestrator assembles a self-contained payload
   (e.g., spec excerpt, frozen gate source, candidate unified diff via
   `bin/tw-review-diff`, or derivation text + empirical table).
2. **Structured verdict output:** The call returns a strict verdict (`PASS`,
   `FAIL`, or `NEEDS_CLARIFICATION` / `HEURISTIC` where applicable) with
   line-referenced findings and zero prose filler.
3. **Zero direct writes:** Direct-call seats never touch the repository; the
   orchestrator lands verbatim verdict artifacts under `workspace/<seat>/`
   (`workspace/plan-reviewer/`, `workspace/test-validator/`,
   `workspace/diff-adjudicator/`, `workspace/math-reviewer/`) and appends index
   entries to `workspace/orchestrator/REVIEW_LOG.md`.
4. **Fail-closed on ambiguity:** Missing provenance, truncated diffs, or
   unverifiable claims return `FAIL` (never an optimistic `PASS`).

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
  prediction with per-claim `PASS / FAIL / HEURISTIC` verdicts and numerical
  falsification scripts.
- **Module R4 — Machine-Checked Formal Proof Gate:** For core algebraic
  identities, bounds, or invariances, require a machine-checked proof under
  `workspace/planner/formal/` (or project proof tree) verified to compile with
  zero unproven placeholders (`sorry`/`admit`) before promoting the claim.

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

---

## Part 4 — Quick Reference

```bash
bin/tw-suite                                    # full-suite pre-commit gate
bin/tw-test <target>                            # targeted test (env + --lf guard)
TW_COMMIT_PATHS=/tmp/p.txt bin/tw-commit "<msg>" "<role(model)>"
bin/tw-review-diff <rev-range> [criteria.md]    # diff-only adjudication packet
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
| [GATE_MANIFEST.md](workspace/test-creator/gates/GATE_MANIFEST.md) | Frozen acceptance gates and SHA-256 hashes |
| [INVARIANTS.md](workspace/owner/INVARIANTS.md) | Owner-approved contract register |
| [BACKLOG.md](workspace/planner/BACKLOG.md) | Deferred items and evidenced write-offs |
| [orchestrator/LOG.md](workspace/orchestrator/LOG.md) | Round dispatch and gate execution log |
| [orchestrator/REVIEW_LOG.md](workspace/orchestrator/REVIEW_LOG.md) | Mechanical index of direct-call verdicts |
| [worker/LOG.md](workspace/worker/LOG.md) | Worker handoffs and reservations |
| [advisor/NOTES.md](workspace/advisor/NOTES.md) | Interactive Q&A findings |
| [test-creator/IDEAS.md](workspace/test-creator/IDEAS.md) / [advisor/IDEAS.md](workspace/advisor/IDEAS.md) | Untested ideas and cheap falsifiers |
