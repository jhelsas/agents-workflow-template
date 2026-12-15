> **Non-normative and script-free.**

This document is a non-normative guide for a person adopting the skeleton into an
empty project directory. It defines the twelve canonical placeholders, the entry
grammar, a pointer to the single wrapper and guard contract, the manual adoption
procedure, the live known-issues register, and the acceptance summary. No script
ships, and no command in this document is an executable recipe.

## 1. Placeholders

The table below is the only placeholder definition table in the distribution. Its
`must be used in` cells are semicolon-separated literal file paths only: they are
machine-readable licenses, not citations. A non-table occurrence means an
occurrence outside every Markdown pipe table in that file. Each canonical
parameter is used in every file listed on its row, with at least one occurrence
outside every Markdown pipe table in that file. The four tier parameters take the
fixed symbols fast, mid, strong, and frontier respectively; no other symbol is
licensed. No other file may use a parameter, and no parameter may be added or
renamed. The tier slots take a capability symbol, never a model identifier; only
`tiers.toml` holds the eventual identifiers, whose `[tiers]` values ship as
`unset` while its `[effort]` values are the declared levels.

| parameter | meaning | example | must be used in |
|---|---|---|---|
| `{{PROJECT}}` | project name | `my-project` | `AGENTS.md`; `workspace/planner/STATE.md`; `tests/README.md`; `docs/README.md` |
| `{{ONE_LINER}}` | one-line purpose | `a static site generator` | `AGENTS.md`; `workspace/planner/STATE.md` |
| `{{DATE}}` | adoption / last-updated date | `YYYY-MM-DD` | `AGENTS.md`; `workspace/planner/STATE.md` |
| `{{OWNER_NAME}}` | human owner / commit author | `Your Name` | `AGENTS.md`; `roles/orchestrator.md` |
| `{{branch}}` | default branch | `main` | `AGENTS.md`; `workspace/planner/STATE.md` |
| `{{TIER_FAST}}` | fast-tier **symbol** | `fast` | `AGENTS.md`; `roles/worker.md`; `workspace/worker/LOG.md` |
| `{{TIER_MID}}` | mid-tier **symbol** | `mid` | `AGENTS.md`; `roles/orchestrator.md`; `roles/test-validator.md`; `workspace/orchestrator/LOG.md`; `workspace/orchestrator/REVIEW_LOG.md` |
| `{{TIER_STRONG}}` | strong-tier **symbol** | `strong` | `AGENTS.md`; `roles/test-creator.md`; `roles/plan-reviewer.md`; `roles/diff-adjudicator.md`; `workspace/test-creator/IDEAS.md` |
| `{{TIER_FRONTIER}}` | frontier-tier **symbol** | `frontier` | `AGENTS.md`; `roles/planner.md`; `roles/theorist.md`; `roles/math-reviewer.md` |
| `{{ESCALATION_ADDRESSEE}}` | escalation recipient/relayer of an unresolved multi-leg split; protocol, scope, rank, and retirement decisions stay with the owner unless delegated in writing | `the owner` | `AGENTS.md`; `roles/orchestrator.md`; `roles/planner.md`; `roles/test-creator.md`; `roles/worker.md`; `roles/theorist.md`; `roles/plan-reviewer.md`; `roles/test-validator.md`; `roles/diff-adjudicator.md`; `roles/math-reviewer.md` |
| `{{TEST_CMD}}` | targeted check command | `bin/test` | `AGENTS.md`; `roles/worker.md`; `workspace/planner/SPEC.md`; `workspace/planner/STATE.md`; `gates/GATE_MANIFEST.md` |
| `{{SUITE_CMD}}` | whole-suite pre-commit command | `bin/suite` | `AGENTS.md`; `roles/worker.md`; `workspace/planner/STATE.md` |

Prose about the grammar uses angle-bracket forms such as `<PARAMETER>`; a tier slot is
filled with a symbol such as `fast`, never with a model identifier. The used set of
double-brace tokens equals the documented set above, in both directions: every token
in the tree is documented here and licensed by its row, and every row is used.

## 2. Entry Examples

Entry grammar uses `<angle-brackets>` only for project-created or per-entry values.
Shipped files are cited by literal paths and are never parameterized: a skeleton path
such as `workspace/planner/SPEC.md` stays literal, while a project-created path uses
an angle-bracket form such as `<your-test-command>` or `<your-gate-runner>` and is
not claimed to be a skeleton file.

Example shapes for entries, all illustrative and subject-neutral:

```text
Round <N> — <TITLE> (ACTIVE)
Milestone <milestone-id> — <TITLE>
**Files:** <repo-relative paths this milestone may write>
**Test:** <your-test-command> <target>
**Status:** <YYYY-MM-DD> — pending
```

A role trailer uses the authoring seat and an identifier on a `Role:` line, never a
capability-tier symbol and never a placeholder token. An entry example must not
invent a revision identifier, a concrete date, a hash, or a subject instance.

## 3. Wrapper and Guard Contract

No executable wrapper, guard, archive helper, or test ships with this skeleton. The
single owner of the optional wrapper and guard implementer contract is the shipped
seed `workspace/orchestrator/payload/README.md`, heading `Wrapper and Guard Contract`.
Its contract text is write-once; implementation and platform choices are appended in
dated entries in section 6 of that same seed, its implementation and platform record.
That seed states the nine implementer obligations, including the targeted and suite
runners, the gate runner, the commit wrapper, the ownership and boundary sweep, the
payload envelope and archive, and the archive self-check and platform record.

This document points to that seed and does not repeat its contract body. Before the
first gated delegation, a project either implements the mechanisms it needs or records
in section 6 of that seed which mechanism is unavailable; an unavailable mechanism is
not mechanically enforced. Project-created paths named in that contract use
angle-bracket forms and are not skeleton files.

## 4. Adoption

The 35 files fall into two adoption classes:

| class | paths | count | adoption action |
|---|---|---|---|
| **skeleton documentation** | `README.md`, `MIGRATION.md` | 2 | distribution documentation; never a project seed |
| **project-specific seed** | `AGENTS.md`, `tiers.toml`, `roles/**` (10), `workspace/**` (18), `gates/GATE_MANIFEST.md`, `tests/README.md`, `docs/README.md` | 33 | the project's seed files |

Staffing the theorist and math reviewer is optional. Optional seats may be left unstaffed; their shipped files are not removed during adoption.

- **Copy.** Copy the 33 seed paths manually into an empty destination directory. Keep README.md and MIGRATION.md in the distribution.
- **Fill.** Fill only the 12 canonical placeholders in those copied seed files, using section 1's license table, and leave the angle-bracket entry examples literal. Record actual project values — the project's own names, its project-created paths such as `<your-package>/`, and any host-default effort — in the implementation and platform record of `workspace/orchestrator/payload/README.md` section 6 and in the situation report. Tier staffing is part of Fill: the adopting project's owner sets `[tiers]` to a model identifier for each staffed tier and sets `[effort]`, where the host permits, in `tiers.toml` before dispatch, recording any host-default effort in a comment there. Seats that share a capability tier share its model; the four-key `[tiers]` table is the only licensed home for model identifiers, and no per-seat override is licensed. Where a wrapper, guard, archive helper, or check is not yet implemented, use manual mode: equivalent recorded byte and envelope checks replace the zero-exit commands until the mechanisms exist, and scope verification is never waived. Keep every shipped seat file in place during adoption.
- **Collisions.** no script ships; copy the seed files into an empty directory; if the target is not empty, stop and inspect every collision by hand.

Before the first dispatch, the owner writes the repository's ignore file and adds
`.agents/` and any host adapter directory to it: live payload copies are host
state and are never committed. The ignore file is a project-created root path,
not one of the 33 seeds; the owner's edit is committed, never local-only, and it
lands with the adoption import below, so every clone of the destination shares
the ignore rule.

In manual mode the payload contract runs over two turns: the orchestrator or the
human committer writes the live copy and exclusive-creates the archive copy before
dispatch; the orchestrator then performs and records its own byte and envelope
equivalence check between those two copies before the first dispatch, records
that check with its evidence in `workspace/orchestrator/LOG.md` — distinct from
the delegate's Step 0 and never replaced by it — and a missing or non-zero
record means no dispatch; the delegate's first turn performs only the recorded
Step 0 check and stops; and the orchestrator records that result, marks the live
copy consumed, and re-dispatches the delegate for task work under the recorded
Step 0. Only a recorded Step 0 check that exited zero is consumed and
re-dispatched: a reported
live/archive mismatch — at the orchestrator's pre-dispatch check or at the
delegate's Step 0 — or any other non-zero result leaves the live copy
unconsumed, starts no task work, and parks the delegation for a new generation.

Before the first round, the adopter initializes the destination as a Git
repository, commits the filled 33 seed files together with the ignore entry as
the initial adoption commit, and records that commit as the first base revision.
This import is pre-chain and is
not a gated milestone. On the first round, the shipped SPEC schema plus the
owner's first directive is the planner's round-1 input (the bootstrap exception),
and STATE is orientation rather than a substitute for the operating manual.

After those three steps and the import, run one manual-mode smoke milestone
through the chain before automating anything: have the planner compile one small
milestone, have the plan reviewer pass it, have the test creator author one frozen
gate, have the test validator pass it, implement it as the worker, run the frozen
gate, have the diff adjudicator pass the change set, and have the orchestrator
commit it under the authoring seat's trailer. In that clean-room smoke, the check
also confirms the ignore choice holds: the committed ignore entry is present at
the destination root, and no live payload copy or host adapter file is tracked by
the smoke's commits. The advisor pattern is a document,
not a seat, and the adoption itself keeps every shipped file in place.

## 5. Known Issues

This register records live instruction-layer hazards only. It is not a history of
removed machinery.

- **Rule and path drift.** A rule or literal path named in `AGENTS.md` can drift from
  the role and channel files; keep the literal paths aligned at each edit.
- **Single-signal placeholder check.** A check that only asks whether a token occurs
  somewhere can miss a token used in an unlicensed file or a documented row with no
  use; check both directions and check file-level licenses.
- **Optional-seat dependency.** A gate or plan can silently require the theorist or
  math reviewer while that optional seat is unstaffed; state the unstaffed fallback
  or record explicit no-review instead.
- **Retirement-move contradiction.** A retirement note can claim a workspace moved
  while the archive says retired workspaces stay in place; treat the in-place record
  as the rule and fix the contradiction by a dated correction.
- **VOID versus FAIL.** `VOID` means never reviewed and `FAIL` means reviewed and
  defective; an incomplete packet must not be recorded as a reviewed failure.
- **Capture metadata.** A write-once capture missing transport, requested model,
  echoed model, token limit, temperature, effort, input digest, capture path, or
  input/output usage is a failed call, not a partial pass.
- **Last-failure target binding.** A last-failure marker bound to a different target
  selection can replay the wrong failure; `--lf` must refuse without a matching
  marker and clear only when that same selection passes.
- **Live/archive validation parity.** The live-copy verifier cannot see the archive,
  so it alone cannot detect disagreement; the archive check must exit zero before
  dispatch and that command and exit status are recorded in the orchestrator log,
  and at delegate step zero both the verifier and the archive check must exit zero.
- **Consumed-body drift.** The live copy may differ from its archived generation only
  in the status field moving from `active` to `consumed`; the body and every other
  envelope field must remain identical, with no repair mode.
- **Dependency declaration.** Production code, tests, and gates outside the
  coordination layer must not import, open, or depend on workspace files; an
  unrecorded interpreter, shell, filesystem, or external dependency assumption is
  not a verified requirement.
- **Gate-free path.** A milestone dispatched without an approved plan and a frozen
  gate has no authorization; the chain requires approval before a gate and a gate
  before worker dispatch.
- **Unmarked synthetic rows.** A synthetic example row in a schema file can be read
  as a real record; keep schema tables empty and use angle-bracket examples only in
  explanatory prose.
- **Tier-file parse.** The tier file is parsed as TOML and must keep exactly the four
  fixed tier keys `fast`, `mid`, `strong`, and `frontier` and the four effort keys
  with valid values; the shipped tier values stay `unset`, no per-seat override key
  is licensed, and a host-default effort note belongs in a comment without changing
  shipped values. A parse error stops before baseline.
- Known issue: no non-empty-target disposition procedure ships; the stop sentence in section 4 is the entire procedure.
- **Recovery routes.** A rejected plan opens a fresh planner generation. A
  rejected gate tree opens a fresh test-creator generation; the rejected bytes
  are test-creator-authored candidate-tree bytes with one home at the prior
  generation's path, landed by a record-only commit under the test-creator
  trailer, and the verdict is orchestrator-written capture content with one
  home in its canonical capture directory, landed by a separate record-only
  commit under the orchestrator trailer, never under `gates/`. A failed call or
  PARK records the attempt, leg, failure, and a capture whenever a response
  exists; `capture: none` is used only when no response bytes exist. A valid
  VOID records the missing inputs, and a new call on the same artifact needs a
  new owner word. A triggered optional seat that is unstaffed takes the recorded
  fallback: owner review or explicit no-review. After a passing verdict, the
  orchestrator re-hashes the reviewed bytes, compares the staged path set against
  the per-path base blobs and any prior-untracked baseline for a new path, and
  stops on any change to a reviewed base blob or that baseline; a path-disjoint
  record-only commit does not block landing.
- **Post-PASS base precedence.** The post-PASS base check is uniform across the
  carriers: a path-disjoint record-only commit does not block landing, because it
  changes no reviewed path's base blob and no prior-untracked baseline, while a
  changed reviewed base blob or a changed prior-untracked baseline does block the
  landing.
- **Rejected-plan storage.** A rejected plan opens a fresh planner generation,
  and its candidate files are preserved in a dated shared report authored by the
  planner and landed as a record-only commit under the planner trailer; the live
  specification channel stays append-only.
- **Manifest-scoped discovery.** A gate runner collects only the frozen
  generation paths the manifest lists; non-manifest generation paths are
  records, never live checks.
- **Manual handshake.** In manual mode the live copy and the exclusive-created
  archive copy are written before dispatch; the orchestrator then performs and
  records its own byte and envelope equivalence check between them before the
  first dispatch — distinct from the delegate's Step 0 and never replaced by it —
  and the delegate's first turn performs only the recorded Step 0 check and
  stops, and the orchestrator records the result and marks the live copy consumed
  before re-dispatching the delegate for task work. Only a recorded Step 0 check
  that exited zero is consumed and re-dispatched; a reported live/archive
  mismatch — at the orchestrator's pre-dispatch check or at the delegate's
  Step 0 — or any other non-zero result leaves the live copy unconsumed, starts
  no task work, and parks the delegation for a new generation.

## 6. Acceptance Summary

The artifact is exactly 35 files: 4 top-level documents (`AGENTS.md`, `README.md`,
`MIGRATION.md`, `tiers.toml`), 10 role documents, 18 workspace files, 1 gate
manifest, 1 tests page, and 1 docs page. No executable directory or file, gate tree
beyond the empty manifest, or symlink ships. The two skeleton documents cover
the classification and adoption pointer; a 33-seed adoption copies the 33 project
seeds, which carry the complete working layer; the twelve canonical placeholders
are defined once and licensed by literal path in section 1.

Acceptance is limited to instruction-layer contracts: the exact tree, placeholder
licensing in both directions, domain neutrality, literal role and channel coverage,
reference independence of the seeds from non-shipped root documents, optional-seat
and advisor honesty, and the content contracts for the manual, schemas, and
verdict-capture sentence. A project's own roster supplies its tests, gates, and
documentation after adoption.

This skeleton ships no executable machinery: it states the obligations, and your project supplies the implementations.
