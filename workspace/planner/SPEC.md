# SPEC.md — Milestone Register

> **Owner:** `planner` only. **Append-only:** a written line is never edited; a
> status change appends a transition line.
> **Upstream:** the plan reviewer's write-once verdict under
> `workspace/plan-reviewer/`, indexed in `workspace/orchestrator/REVIEW_LOG.md`.
> **Downstream:** the test creator authors frozen gates from an approved round.
> No approval, no gate; no gate, no worker dispatch.
>
> **This is a schema, not a plan.** The tables ship empty. A project fills them
> when it compiles its first round. Every `<angle-bracket>` form is an entry
> example: it stays exactly as written until a real entry replaces it. A
> double-brace form is a licensed adoption parameter; after adoption no
> double-brace token remains in a live project file.

---

## 1. Closed-Round Summary

One row per closed round, appended when the round closes; this close-row append
is a normal append, not compaction, and the row is never rewritten afterwards.
Compaction of closed material into one-line summaries is a separate, later step:
it is the sole compaction exception to append-only, is witnessed by a non-owner
seat, the owner performs the archive write, and the diff adjudicator gates the
compaction commit before the full history moves to the dated archive. The
orchestrator's `workspace/orchestrator/LOG.md` is the mechanical landing record.
When a round closes, a close-dispatched planner appends the milestone status
transitions and the closed-round row; a status transition is appended, never
rewritten. **Active-round selection and close declaration.** The active round is
the last round heading whose round has no appended closed-round row or status
transition; a later heading for the same round supersedes an earlier one. The
orchestrator declares the close in its LOG and close-dispatches the planner; the
close declaration is a normal append, not compaction.

| Round | Milestones | Commits | Outcome (one line) |
|---|---|---|---|

**Open items carried forward** — the no-open-item-lost check: `<none>`, or
`<item — the round it moved to, or the BACKLOG row that took it>`.

---

## 2. Round <N> — <TITLE> (ACTIVE)

**Source:** `<owner directive | a gate finding in workspace/orchestrator/REVIEW_LOG.md | a BACKLOG graduation>`, dated `<YYYY-MM-DD>`.

**Round-1 bootstrap:** on the first round, this shipped schema plus the owner's first directive is the planner's round-1 input; `workspace/planner/STATE.md` is orientation, never a substitute for the manual.

**State at compile:** `<what the repository does today, the command that establishes the baseline, and the revision the baseline was measured at>`.

**Design thesis:** `<the one axis this round changes, and the falsifier for each hypothesis it states>`.

### 2.1 Round rules

**Multi-leg seats:** `<seat — tier symbols in leg order, or none>`; the roster
assigns each seat one tier, and each leg names its own tier in the declaration.
Every leg's tier must be staffed, and a leg on an unset tier is invalid. Legs
resolve through `tiers.toml`; seats sharing a tier share its model; no per-seat
override is licensed.

A declaration may repeat a tier: repeated legs resolve to the same model and are
replication, not independent models, so independent review requires distinct
tiers. A candidate declaration takes effect only after its PASS; until then the
last approved declaration reviews the candidate.

1. **One gate order.** Plan review, then the frozen gate, then the gate's
   validation, then implementation, then diff adjudication (plus the optional
   protected review on a protected-contract change), then the commit. The phases
   are P0 compile, P0.5 plan review, P1 gate authoring, P1.5 gate validation, P2
   implementation, and P3 gate run, diff adjudication, and landing. A step is
   never skipped and never reordered. An optional reviewer that is unstaffed
   takes the recorded fallback rather than a silent skip: the plan records the
   fallback (owner review or explicit no-review) only when a triggered optional
   seat is unstaffed, never a silent requirement.
2. **Experimental default-off.** Experimental or user-switchable behavior lands
   off by default unless the owner approves otherwise, with a reach check that
   fails when the switch never reaches the output.
3. **Negative results are recorded** with the same care as positive ones, with
   the revision and the command that produced them.

**Protected-contract routing.** A protected contract is an owner-approved
obligation recorded in `workspace/owner/INVARIANTS.md`; a change to it is a
protected-contract change. The plan routes the protected contract through its
protected review before landing, and the diff packet carries the entry and its
capture or the declared unstaffed fallback. The protected review is never assumed
from a diff that merely mentions a related term.

### 2.2 Gate matrix

| criterion | milestone | gate class | expected baseline |
|---|---|---|---|

### 2.3 Phase prompt carriers

| phase | prompt carrier |
|---|---|
| P0 compile | planner session payload: Task, Deliverable, Owned files, Acceptance |
| P0.5 plan review | direct call: rubric bytes plus packet items under `AGENTS.md, Part 6` |
| P1 gate authoring | test-creator session payload: Task, Deliverable, Owned files, Acceptance |
| P1.5 gate validation | direct call: rubric bytes plus packet items under `AGENTS.md, Part 6` |
| P2 implementation | worker session payload: Task, Deliverable, Owned files, Acceptance |
| P3 gate run, diff adjudication, and landing | orchestrator gate run plus the direct-call assembly under `AGENTS.md, Part 6` |

The session carriers use the Task, Deliverable, Owned files, and Acceptance body;
the direct-call carriers use the Part 6 rubric and its packet assembly.

---

## 3. Milestone `<milestone-id>` — <TITLE>

Every milestone and task block carries a Claim packet field even when its value is
`none`; the interpretation gate is triggered only when the field is present and its
value is not `none`, and `none` never triggers it.

A milestone block is a definition list: the eleven labels below in this order. The
Gate line names the compiled generation, and the PASS manifest row is the generation
authority for the worker. Status is compile-time only; mid-round landed status is
read from the orchestrator LOG. The Claim packet names the dependent landing: the
compiled-plan commit for a plan claim, the milestone change-set commit for an
implementation claim, and the report record-only commit for a standalone theorist
report. A non-`none` task claim is consolidated into the milestone packet and
triggers once at milestone level, and task sweeps feed the single milestone sweep.

A standalone theorist report with a claim and no milestone triggers the
interpretation gate once via its claim/report packet before the report record-only
commit; the report carries that Claim packet itself, stated in the report, because
no milestone field exists to carry it.

When the interpretation transport is unstaffed, that standalone packet takes the
owner-authorized fallback rather than a silent skip: owner review, recorded as a
dated owner record, or explicit no-review, and, because no compiled plan exists to
carry it, the orchestrator records the fallback decision in
`workspace/orchestrator/LOG.md` with its date, its text or reason, and the packet
digest. The report's record-only commit is permitted only after the gate returns
`PASS` or that recorded fallback decision exists, and a `FAIL` or `VOID`, or an
unstaffed gate with no recorded fallback, blocks it.

**Files:** `<the repo-relative paths this milestone may write>`
**Gate:** `gates/R<NN>/<milestone-id>/gen-<NN>/` — class `RED-first` or `GREEN-baseline`
**Test:** `{{TEST_CMD}} <target>`
**Done when:** `<an observable condition a stranger can check>`
**Controls:** `<the control shipped with the change, and what it pins>`
**Hazards:** `<the hazard classes this milestone touches>`
**Provenance:** `<the command, revision, configuration and artifact a later reader needs>`
**Sweep:** `<modules> — <command> — <live negative control>`
**Claim packet:** `<claim path> -> <dependent artifact> | none>`
**Status:** `<YYYY-MM-DD> — pending`
**Protected contract:** `<INVARIANTS entry | none>`

### 3.1 Task `<k>` — <TITLE>

**Files:** `<the paths this task writes>`
**Test:** `{{TEST_CMD}} <task-target>`
**Done when:** `<an observable condition a stranger can check>`
**Controls:** `<what this task pins, and how the pin fails if the reach is cut>`
**Hazards:** `<the hazard classes this task touches>`
**Provenance:** `<what a later reader needs to reproduce this task's result>`
**Sweep:** `<modules> — <command> — <live negative control>`
**Claim packet:** `<claim path> -> <dependent artifact> | none>`
**Status:** `<YYYY-MM-DD> — pending`

## 4. Rejected Generations

A rejected plan opens a fresh planner generation; candidate SPEC, STATE, and
BACKLOG bytes are preserved in a dated shared report authored by the planner and
landed by the orchestrator as a record-only commit under the planner trailer,
while the live SPEC stays append-only.

A rejected gate tree opens a fresh test-creator generation. The rejected bytes
have one home at the prior generation's path, landed by the orchestrator as a
record-only commit under the test-creator trailer; the verdict has one home in its
canonical capture directory, landed by the orchestrator as a separate record-only
commit under the orchestrator trailer. The two record-only commits are
path-disjoint and never mix. A gate tree uses the
`gates/R<NN>/<milestone-id>/gen-<NN>/` path.
