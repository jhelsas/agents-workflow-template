# AGENTS.md — Operating Manual

**Project:** {{PROJECT}} — {{ONE_LINER}}
**Owner:** {{OWNER_NAME}} (rank 9 — the only seat that can authorize a rank crossing)
**Adopted / last updated:** {{DATE}}
**Default branch:** {{branch}}
**Status of this file:** operating manual. Static tier assignments live only in
`tiers.toml`, which ships unstaffed with every tier value set to `unset`; this file
names capability tiers by symbol only, while per-call audit records carry the
requested and echoed model identifiers as required provenance (Part 2.2).
Angle-bracket forms such as `<your-test-command>` and `<example-seat>` are
illustrative project-created forms, not shipped files.

This file is the operating manual — the rules. The situation report is
`workspace/planner/STATE.md, "1. Identity and priority order"`; read it for identity,
priority order, standing, layout, active work, commands, and housekeeping.

---

## Part 0 — Read order

A session reads, in this order:

1. This manual (`AGENTS.md`).
2. Its seat charter: `roles/orchestrator.md`, `roles/planner.md`,
   `roles/test-creator.md`, `roles/worker.md`, `roles/theorist.md`,
   `roles/plan-reviewer.md`, `roles/test-validator.md`,
   `roles/diff-adjudicator.md`, `roles/math-reviewer.md`, or the optional advisory
   pattern document `roles/advisor.md`.
3. The situation report: `workspace/planner/STATE.md, "1. Identity and priority order"`,
   and the other numbered sections as needed.
4. The active round verbatim in `workspace/planner/SPEC.md`; deferred and written-off
   items are in `workspace/planner/BACKLOG.md`.
5. Only the files the active milestone names as yours, plus any file named in a
   failure trace. Bounded sweeps required at a milestone boundary are named by the
   active milestone itself.

`workspace/planner/STATE.md` is an orientation report: it points at this manual and
the active round, and it is never a substitute for the manual. **Round-1 bootstrap
exception:** before an active round exists, the orchestrator dispatches the planner
from the shipped SPEC schema plus the owner's first directive, so the read order
starts from that schema and that directive.

**Active-round selection.** The active round is the last round heading in
`workspace/planner/SPEC.md` whose round has no appended closed-round row or
status transition. A later heading for the same round supersedes an earlier
one, and a later round supersedes an earlier `(ACTIVE)` marker.
workspace/planner/STATE.md, "5. Active work", names the current round and is
the tie-breaker; mid-round landing status is read from
`workspace/orchestrator/LOG.md`.

Never improvise scope. If a payload, round, charter, or named file is absent,
expired, or unreadable, stop and report it up the chain. A charter restates a seat's
scope and never widens this manual; on any conflict, this file wins.

## Part 1 — The execution loop

You execute in a test-driven loop. Your only goal is the active milestone's definition
of done.

**Rules.**

1. **No unscoped reading.** Reading the repository broadly to execute a task is
   forbidden. Bounded invariant sweeps are required at milestone boundaries over the
   modules the milestone names.
2. **Just-in-time reading.** Read only the files the milestone assigns you, files
   named in a failure trace, and the channels Part 4 declares readable.
3. **Targeted checks only.** Inside a milestone run the milestone's exact command,
   `{{TEST_CMD}} <target>`. Never substitute a whole-suite command inside the loop.
   Gate and suite discovery is manifest-scoped: only the manifest's frozen
   generation paths are collected, and rejected generations are records, never live
   checks.
4. **The last-failure loop.** On a failure, switch to the recorded last failure and
   repeat only that until the named check passes: re-run the recorded failing target
   with `{{TEST_CMD}} --lf <target>` where a selector exists, otherwise re-issue the
   explicit recorded target. `--lf` is the runner idiom to map to the project runner's
   own last-failure selection — the mapped idiom, not a mandatory switch; where the
   runner has none, record the failing target explicitly. Without a recorded marker
   bound to the canonical checkout and target selection, `--lf` refuses rather than
   guessing.
5. **No scope expansion.** When the target passes, the milestone is complete: hand
   off. Do not reshape passing code, improve a neighbouring file, or widen the change
   set.
6. **Boundary sweep.** At a milestone boundary, run the project's wiring or invariant
   check over the milestone's module set before declaring done; one sweep per
   milestone. The sweep is bounded: it names the modules it covers and its live
   negative control proves it can fail. Where the named check is not applicable, a
   recorded inapplicability statement replaces the run — never a silent skip.
7. **One change at a time.** Isolate before attributing any result.
8. **GREEN-baseline branch.** For a GREEN-baseline target, a passing baseline is
   only the start, never done work: make the requested change and require a
   post-change pass of the same command before handoff.

**Workflow.**

1. Read the active round and identify the first unfinished milestone.
2. Run the milestone's exact command to establish a baseline: red-first for a new
   obligation, green-baseline for preserved behaviour.
3. Parse the baseline branch: a RED-first baseline parses the failure and reads only
   the trace-named location; a GREEN-baseline baseline records the pass and reads the
   milestone-named files, never a trace.
4. Change one thing.
5. Rerun on the baseline's branch: after a GREEN baseline, rerun the exact
   milestone command; on a recorded failure, rerun the recorded failing target
   with `{{TEST_CMD}} --lf <target>` where a selector exists, otherwise re-issue
   the explicit recorded target.
6. Repeat until the milestone passes.
7. Hand the change set over uncommitted (Part 3): the gate, not the author,
   authorizes the commit.

## Part 2 — Seats and roster

### 2.1 Ten role documents, nine seat charters

The `roles/` directory holds ten role documents: nine seat charters plus the advisor
pattern document.

- Core session seats: `roles/orchestrator.md`, `roles/planner.md`,
  `roles/test-creator.md`, `roles/worker.md`.
- Core direct-call gates: `roles/plan-reviewer.md`, `roles/test-validator.md`,
  `roles/diff-adjudicator.md`.
- Optional seats: `roles/theorist.md` (one session seat and one interpretation
  direct-call transport) and `roles/math-reviewer.md` (one direct-call gate).
- Advisor pattern: `roles/advisor.md` is a document, not a live seat. It has no rank,
  workspace, adapter, roster row, channel, escalation token, or verdict authority.
  If an adopter later retires the pattern, its literal path mentions in this manual
  are corrected in the same editorial change; the 33-seed adoption itself keeps the
  document in place.

The seven core seats plus the two optional seats make nine seat charters. Optional
seats are not live unless staffed. An optional seat that is silently staffed without
its charter, workspace, and rank is a defect, not a default.

### 2.2 Roster arithmetic and capability tiers

4 core session seats + optional theorist session; 3 core direct-call gates + optional math reviewer + optional theorist interpretation; 7 core seats, 9 when both optional seats are staffed; the advisor pattern is not a seat.

Optional seats are not live unless staffed.

| seat | transport | capability tier |
|---|---|---|
| orchestrator | session | `{{TIER_MID}}` |
| planner | session | `{{TIER_FRONTIER}}` |
| test creator | session | `{{TIER_STRONG}}` |
| worker | session | `{{TIER_FAST}}` |
| theorist | session + interpretation direct call | `{{TIER_FRONTIER}}` |
| plan reviewer | direct call | `{{TIER_STRONG}}` |
| test validator | direct call | `{{TIER_MID}}` |
| diff adjudicator | direct call | `{{TIER_STRONG}}` |
| math reviewer | direct call | `{{TIER_FRONTIER}}` |

The roster uses the four capability symbols {{TIER_FAST}}, {{TIER_MID}},
{{TIER_STRONG}}, and {{TIER_FRONTIER}}.

The four tier symbols are fixed as `fast`, `mid`, `strong`, and `frontier`; no
other symbol is licensed. In `tiers.toml`, `unset` means no seat on that tier is
staffed. Optional-seat staffing is recorded in `workspace/planner/STATE.md`
section 2, not inferred from a tier value. The roster assigns each seat one tier;
a multi-leg seat is declared in the active round with each leg naming its own
tier in leg order, every leg must be staffed, a leg on an unset tier is invalid,
and every leg resolves through `tiers.toml`. Seats that share a capability tier
share its model; no per-seat override is licensed.

A declaration may repeat a tier: repeated legs resolve to the same model and are
replication, not independent models, so independent review requires distinct
tiers and is bounded by the four symbols. A candidate declaration takes effect
only after its PASS; until then the last approved declaration reviews the
candidate, and with no prior declaration the single-seat roster applies.

The roster has nine rows and no advisor row. A tier cell is a capability symbol; the
matching model identifier and reasoning-effort default live only in `tiers.toml`.
Static tier assignments in prose, rosters, charters, and code carry only the
capability-tier symbol and never a model identifier. Per-call audit records are
distinct: a direct-call capture's metadata (Part 6, invariant 4) and the
`workspace/orchestrator/REVIEW_LOG.md` echo field record the requested and echoed
model identifiers as required provenance. Reasoning effort is pinned by the tier map
and recorded in each gate call's metadata. An unpinned call is a deviation to record,
not a default to inherit.

The theorist's session workspace is `workspace/theorist/`; its interpretation gate
captures are written by the orchestrator in `workspace/interpretation/`. The two
directories are separate optional locations and neither is silently required. The
two theorist transports are staffed separately: `Theorist session workspace` and
`Theorist interpretation gate` are their own fields in the situation report's
Current standing.

### 2.3 Retirement pattern and host adapters

Retirement is a dated, recorded move, never a silent deletion.

1. The seat leaves the live roster; its charter and its workspace directory stay in
   place as the dated record.
2. The charter is preserved read-only by protocol rule, not by a lock; a higher
   ranked recorded amendment can still append to the record.
3. The seat's rank assignment retires with the seat and is never reused, so an old
   record keeps its owner and its append-only guard keeps applying; retirement
   retires the assignment, not a rank number another live seat legitimately holds,
   and no successor reuses the retired assignment.
4. The roster keeps the row marked retired with the date and reason; a retired row is
   a record, not a vacancy. The live roster lists only live seats, while the dated
   history keeps every retired row.
5. Any successor is named, or the roster states none.

Synthetic example: seat `<example-seat>` at rank 2 is retired on `<YYYY-MM-DD>`; its
charter and workspace stay in place as the dated record, rank 2 is marked retired and
never reused, and the roster keeps the row marked retired rather than removing it.

If a host uses a private agent directory, such as `.agents/agents/<role>.md`, keep a
thin pointer to `roles/<role>.md` there and never a copy; adapter directories are
gitignored host state, not a second charter.

## Part 3 — The gate-before-commit chain

```text
planner -> [plan reviewer · direct call · PASS] -> commit the compiled plan
        -> test creator -> [test validator · direct call · PASS] -> commit the frozen gate tree
        -> worker -> [orchestrator runs the frozen gates]
                  -> [diff adjudicator · direct call · PASS] -> commit the milestone
```

**Phases.** P0 compile; P0.5 plan review; P1 gate authoring; P1.5 gate validation;
P2 implementation; P3 gate run, diff adjudication, and landing. The prompt carrier
for each phase is named in the phase-carrier map of `workspace/planner/SPEC.md`.

- **Compiled plan.** The compiled plan is the candidate SPEC plus the STATE delta
  and the BACKLOG delta; the plan reviewer receives all three, and the planner
  records fallback only when a triggered optional seat is unstaffed.
- **Gate-tree landing.** A gate-tree landing lands the gate files, the manifest
  row, and the exact evidence report together. A gate tree lives at
  `gates/R<NN>/<milestone-id>/gen-<NN>/`; the generation path carries the gate
  generation, and rejected generations stay at their prior path as dated records.
  The PASS manifest row is the generation authority for the worker. Gate and suite
  discovery is manifest-scoped: only the manifest's frozen generation paths are
  collected, and rejected generations are records, never live checks.
- **Test-creator evidence and the post-implementation pass.** The test creator's
  evidence report, landed with the frozen gate tree before the worker sees the
  milestone, carries only the baseline recorded at its declared class and the
  mutation controls proving each assertion can fail, recorded before handoff; a
  new generation's pre-worker evidence record carries the same. The test creator
  stops at handoff and never records the implementation's post-implementation
  pass. The post-implementation gate pass is the orchestrator's P3 record in the
  frozen gate run transcript.
- **One milestone, one gate packet.** Never bundle two milestones into one
  adjudicator input.
- **One committer, one landing model.** The orchestrator is the sole committer of
  gated artifacts, under the authoring seat's trailer. Authors hand off uncommitted.
  The `<model>` slot is a model identifier, never a capability-tier symbol.
- **A passing verdict authorizes exactly one commit.** A failing verdict authorizes
  nothing: the author reworks the change set and the gate is called again on a new
  digest. A second pass on the same digest is a defect.
- **The author never commits its own gated work.** The worker hands over uncommitted;
  the orchestrator lands the milestone under the worker's trailer once the diff
  adjudicator passes. Committing first inverts the gate.
- **Recovery routes.** A rejected plan opens a fresh planner generation. A rejected gate tree opens a fresh test-creator generation; the rejected bytes are preserved by a record-only commit at the prior generation's path, and the earlier entry is frozen and never edited in place; the two-commit rejected-generation landing below is the operative route. A failed call or PARK uses the failed-call record and never invents a verdict; a response that exists is captured write-once, and `capture: none` is reserved for a transport failure that produced no response bytes at all. A valid VOID records the missing inputs, and a new call on the same artifact needs a new owner word recorded in the orchestrator's LOG with its date, text, and artifact digest.
- **Record-only commits.** Logs, captures, rejected-generation bytes, and FAIL/PARK evidence land as record-only commits; gated artifacts and record-only commits never mix in one commit. The orchestrator's `workspace/orchestrator/LOG.md` is the mechanical landing record, and a close-dispatched planner appends SPEC status transitions and closed-round rows.

**Rejected-generation landing.** A rejected gate tree opens a fresh test-creator
generation. The rejected bytes are test-creator-authored candidate-tree bytes
with one home at the prior generation's path, landed by the orchestrator as a
record-only commit under the test-creator trailer. The verdict is
orchestrator-written capture content with one home in its canonical capture
directory, landed by the orchestrator as a separate record-only commit under
the orchestrator trailer, never under `gates/`. The two record-only commits are
path-disjoint and never mix with each other or with a gated artifact.

**Record-only base rule.** Record-only commits never mix with a gated artifact
and are path-disjoint from the pending change set. The base check is per-path
blob equality: every reviewed path's blob at HEAD must equal its blob at the
reviewed base, and a new path must match the reviewed prior-untracked baseline.
The proposal digest is the Part 6 invariant-2 digest. Path-disjoint record-only
commits may land at any time. The post-PASS base check reads those same per-path
references: a path-disjoint record-only commit does not block landing, because it
changes no reviewed path's base blob and no prior-untracked baseline, while a
changed reviewed base blob or a changed prior-untracked baseline does block the
landing until a new call binds to the new digest. A record-only commit's
revision is cited by the next record; the round's final record is cited by the
next round's opening entry, and the branch tip is the durable reference until
that append.

**Record-only landing actors.** Record-only classes are logs, captures,
rejected-generation bytes, and FAIL/PARK evidence. Each follows its artifact's
authoring trailer: orchestrator for captures and logs, test-creator for rejected
gate bytes, planner for close appends and rejected plans, theorist for session
reports, test-creator for IDEAS, and owner for owner records. The orchestrator
lands record-only commits except owner-written paths, which the owner may land
directly; the human committer acts as the orchestrator's hands. In manual mode
`<wrapper-name>` is the literal `manual`. A close append is a record-only
planner-trailer commit landed by the orchestrator.

**Rejected-plan storage.** Candidate SPEC, STATE, and BACKLOG bytes are preserved
in a dated shared report authored by the planner and landed by the orchestrator
as a record-only commit under the planner trailer; the live SPEC stays
append-only.

**P3 transcript sources.** The worker runs the whole-suite command and the
boundary sweep at P2 and produces the suite/sweep transcripts that the
orchestrator forwards at P3; the orchestrator's manifest-scoped gate run is the
second source; one sweep per milestone. The whole-suite run is required only on a
code touch: for a documentation-only milestone the worker does not run the whole
suite, the whole-suite transcript is recorded in the packet as inapplicable and
replaced by the targeted checks (the milestone's exact targeted command and the
boundary sweep), and the diff packet carries those targeted transcripts instead.
- **The orchestrator's pre-flight is mechanical:** verify the base revision, re-hash
  the gate files, confirm the gate tree is untouched, run the exact manifest command,
  and send the patch digest plus the transcript to the adjudicator.
- **Post-PASS byte/path/base recheck.** After a passing verdict and before landing, the orchestrator re-hashes the reviewed bytes and compares the staged path set, the per-path base blobs, and the prior-untracked baseline for a new path, and stops on any change to those per-path references. A path-disjoint record-only commit does not block landing, because it changes no reviewed path's base blob and no prior-untracked baseline; a changed reviewed base blob or a changed prior-untracked baseline does. A whole-suite transcript is required only on a code touch; a documentation-only change carries the targeted checks instead, and the packet records that whole-suite transcript as inapplicable with those targeted checks as the substitute evidence.

**Protected contract.** An approved entry in `workspace/owner/INVARIANTS.md` is
the sole trigger for protected review. The protected contract is the
owner-approved obligation; a change to it is a protected-contract change. The
plan routes it pre-landing through the protected review, and the diff packet
carries the entry and its capture or the declared unstaffed fallback record.

**Claim packet.** Every milestone carries a `**Claim packet:**` field, required
even when its value is `none`. The value is the balanced form
`<claim path> -> <dependent artifact> | none>`, and the dependent artifact is the
compiled-plan commit for a plan claim, the milestone change-set commit for an
implementation claim, or the report's record-only commit for a standalone theorist
report. A standalone theorist report with a claim and no milestone carries its own
Claim packet — the report's claim/report packet, stated in the report itself — and
that packet, not a milestone field, triggers the interpretation gate once before
the report's record-only commit, exactly as a milestone packet triggers the gate
once before its dependent landing. A non-`none` task claim is consolidated into the
milestone packet and triggers once at milestone level; the interpretation gate is
triggered only when the field is present and its value is not `none`, and `none`
never triggers the gate. The orchestrator calls that gate before the dependent
landing, and a FAIL or VOID blocks the landing.

**Standalone report with an unstaffed interpretation transport.** A triggered
optional seat that is unstaffed takes a recorded fallback, never a silent skip,
and the standalone route has no compiled plan to carry that record. When the
interpretation transport is unstaffed, a standalone theorist report's
claim/report packet cannot be gated, so the fallback decision is authorized at
the owner level — owner review, recorded as a dated owner record, or explicit
no-review — and, because no plan exists to carry it, the orchestrator records
that decision in `workspace/orchestrator/LOG.md` with its date, its text or
reason, and the packet digest; the owner is the decision's author and the
orchestrator is its recorded writer. The report's record-only commit is
permitted only when the called gate returned `PASS` or, the gate being
unstaffed, that recorded fallback decision exists; a `FAIL` or `VOID`, or an
unstaffed gate with no recorded fallback decision, blocks the commit.

**Citations.** Cross-file citations name the target file and the bare heading title;
a numbered heading is cited by its title without the numeric prefix. Three
structural or exceptional forms are licensed alongside the bare title, and every
citation in every form must resolve. First, the closed numbered-exact-title
allowlist holds exactly three citations of STATE headings in the manual: the
two existing citations of `1. Identity and priority order` and the
active-round citation of `5. Active work`; no other numbered heading may be cited by its
numbered exact title, and a numbered exact-title citation outside those three
instances is a defect even when it resolves. Each allowlisted heading is a
frozen citation key: renumbering it is a contract change that re-opens the
gate, never an editorial renumbering. Second, the `AGENTS.md, Part <N>` locator,
including a subsection suffix such as `Part <N>.<M>`, is structural and
licensed only for the manual's own Parts and subsections. Third, a
`section <N>` locator is structural and licensed when its target document is
named or unambiguously identified and the numbered heading exists in that
target; this covers cross-file references and references within one document,
including plural section lists and ranges. A `section <N>` locator whose target
has no such numbered heading is a defect. Each numbered section used as a
locator target is a frozen citation key: renumbering it is a contract change
that re-opens the gate, never an editorial renumbering. New prose prefers the
bare title;
the structural locator is licensed because the shipped seed set uses it and
three of those uses are frozen gate fragments.

| artifact | author | gate verdict | committer | commit trailer |
|---|---|---|---|---|
| compiled plan | planner | plan-reviewer `PASS` | orchestrator | `Role: planner(<model>)` |
| frozen gate tree | test-creator | test-validator `PASS` | orchestrator | `Role: test-creator(<model>)` |
| milestone change set | worker | diff-adjudicator `PASS` | orchestrator | `Role: worker(<model>)` |

## Part 4 — Ownership, ranks, channels, and conventions

### 4.1 Ranks

| rank | holder |
|---|---|
| 9 | owner |
| 7 | orchestrator |
| 5 | planner |
| 4 | test creator and theorist (theorist only if staffed) |
| 1 | worker |

Direct-call gates hold no commit rank. A retired rank assignment is never reused; no advisor row
appears in the rank table. The project's machine-readable ownership map is the
single-source rank ladder once implemented; the shipped ladder above is the default.

- A write is permitted to a registered owner at its own rank or above.
- An equal-or-lower-rank crossing is refused and recorded unless the owner opens the
  hatch: an explicit flag plus a mandatory non-empty reason, both logged. Delegation
  never opens the hatch; convenience never opens it.
- **Authoring vs committing identity.** The `Role:` trailer names the authoring seat
  and its model identifier; rank follows the authoring seat on the Role line, not the
  wrapper identity that executed the commit.
- **Record-only landing of another seat's bytes.** A record-only landing of
  another seat's authored bytes is a commit, not a write: the writer is the
  authoring seat named on the Role line, and the commit does not widen the
  committer's write scope.
- Channel ownership is absolute: rank never widens a write scope, and the hatch
  applies only to owner-ranked or frozen paths. A written delegation decides a
  crossing only when it expressly includes hatch authorization; otherwise the
  relayer prepares the owner's request.
- Owner-only frozen subtrees are not writable by any seat other than the owner
  except the named mechanical landings.
- **Read-open, write-closed.** Every workspace subtree is readable by every role,
  without permission and without a payload. Reading grants nothing: a reader may
  quote what it reads, must not present another role's work as its own, and inherits
  no write authority. Read-open is an advisory convention, not a read gate; no
  mechanical read gate ships.
- Any declared read exception belongs in the single named exception register below
  (path, who may read, who may write, why) and is never improvised by a session.

**Exception register.**

| path | who may read | who may write | why |
|---|---|---|---|
| (none declared) | — | — | — |

These coordination rules are convention until this project implements guards: no append-only, read-open, or ownership rule is mechanically enforced.

**Root-path ownership.**

| root path | writer |
|---|---|
| AGENTS.md, roles/**, tiers.toml | owner; the planner may propose, never write, protocol changes |
| <your-package>/**, tests/**, docs/** | worker, only when the milestone names the path |
| gates/** | test-creator for candidate trees; orchestrator only for the post-PASS manifest append |
| workspace/** | the per-channel owners in Part 4.2 |
| the project incident register | the owner named for it in STATE.md section 4 |

**Remaining root and project-created path coverage.** Every distribution path
outside the 33-seed set is written by the owner as distribution documentation and
is never a project seed. The project-created wrapper and guard paths named in
`workspace/orchestrator/payload/README.md`, heading `Wrapper and Guard Contract`
(`<your-test-command>`, `<your-suite-command>`, `<your-gate-runner>`,
`<your-commit-command>`, `<your-ownership-map>`, `<your-invariant-sweep>`,
`<your-payload-helper>`, `<your-archive-writer>`, and `<your-archive-check>`), are
written by the owner, or by a worker only when a milestone names the path; the
orchestrator then records the chosen path in the implementation and platform record
of that file. The repository ignore file is a project-created root path outside
the 33-seed set: the owner writes the pre-dispatch ignore entry and lands it as a
committed pre-chain owner record, never local-only, so the host-state payload
adapter directory stays out of every clone's tracked tree. With the five rows
above and the channel tables, every path in the distribution and every
project-created wrapper or guard path has a writer; a 33-seed adoption copies
only the 33 project seeds.

The owner writes its own paths; any other writer of an owner-ranked or frozen path
needs the hatch except the named mechanical landings (the orchestrator's post-PASS
manifest append, write-once capture landings in orchestrator-owned capture
directories, and mechanical status lines). Every hatch opening and owner word is
recorded in `workspace/orchestrator/LOG.md` with its reason or text, artifact digest,
and date.

### 4.2 Channels

| channel | owner | content |
|---|---|---|
| `workspace/planner/SPEC.md` | planner | active round verbatim; one-line summaries of closed rounds |
| `workspace/planner/STATE.md` | planner | situation report and current baseline |
| `workspace/planner/BACKLOG.md` | planner | deferred items and write-offs |
| `workspace/orchestrator/LOG.md` | orchestrator | dispatch log, archive-check command and exit before dispatch, mechanical status, owner words, hatch records, record-only commit entries |
| `workspace/orchestrator/REVIEW_LOG.md` | orchestrator | mechanical review index: input digest, capture path, model echo, usage, findings count, disposition |
| `workspace/orchestrator/REGISTRY.md` | orchestrator | optional process-finding schema; grants no authority and is not compaction-eligible |
| `workspace/orchestrator/payload/README.md` | orchestrator | canonical payload archive contract and the single wrapper and guard implementer contract |
| `workspace/worker/LOG.md` | worker | handoff notes, reservations, runaway counts, and serial lane lines |
| `workspace/test-creator/IDEAS.md` | test creator | gate ideas, not yet frozen |
| `workspace/theorist/README.md` | theorist (optional) | optional theorist session workspace; interpretation captures are separate |
| `workspace/interpretation/README.md` | orchestrator (optional) | write-once interpretation gate verdict captures |
| `workspace/plan-reviewer/README.md` | orchestrator | write-once plan-reviewer captures; authoring roles cannot write there |
| `workspace/test-validator/README.md` | orchestrator | write-once test-validator captures |
| `workspace/diff-adjudicator/README.md` | orchestrator | write-once diff-adjudicator captures |
| `workspace/math-reviewer/README.md` | orchestrator (optional) | write-once math-reviewer captures |
| `workspace/owner/INVARIANTS.md` | owner | owner-approved contract register; append-only, never compacted |
| `workspace/_shared/reports/README.md` | shared | dated shared reports; no verdicts; read-open |
| `workspace/_archive/README.md` | owner | dated read-only archive; no live channel |
| `gates/GATE_MANIFEST.md` | orchestrator for the post-PASS manifest append; test-creator drafts the row | frozen gate manifest; only PASS rows are appended, and the orchestrator is the sole post-PASS appender |

Every channel has one owner; append-only means an entry is added, never rewritten or
deleted, and a correction is a new dated entry, except the narrow
`workspace/planner/STATE.md` refresh and closed-material compaction exceptions
stated in Part 7. Cross-role doubts are one-line
pointers in the writer's own channel, never an edit to another role's. Mechanical
status lines are the orchestrator's and carry status only. The project incident
register is named with its owner in `workspace/planner/STATE.md` section 4; until it
is named, dated shared reports are the interim register.

### 4.3 One-way dependency law

Production code, permanent tests, and frozen gates outside `workspace/` must never
import, open, or depend on files inside `workspace/`. The dependency runs one way
only: deleting `workspace/` must leave the production tree, permanent tests, gates,
and project documentation intact and passing. Workspace scripts may read root files
and write only inside their owner's subtree, so no root file gains a workspace
dependency. Do not write to another role's channel, a frozen artifact, or a frozen
gate tree; candidate gate trees are writable by the test creator until frozen, and
once frozen a gate tree is never edited in place.

## Part 5 — Delegation payload contract

A delegated subagent receives its scope through a payload, never through its prompt
alone. Two copies implement one contract:

- **Live copy:** `.agents/payloads/<agent-id>.md`. Host state, disposable,
  regenerable, one live file per agent id (serial lanes may use distinct agent ids).
  Written, verified, and consumed only by the payload helper.
- **Canonical archive:** `workspace/orchestrator/payload/<agent-id>/gen-<NN>-<session>.md`.
  Tracked and authoritative: one file per generation, written once with exclusive
  create, never overwritten. The archive is the scope-authorization record.

The envelope is a JSON object between the opening and closing `---` fences,
identical in both copies except for the permitted status transition. Required
keys: agent_id, session, generation, status, expiry, charter. expiry is an
RFC 3339 UTC timestamp; an absent or past expiry fails verification. charter is
the role charter path; a <role>-<lane> agent id is a routing id only. The body
is Markdown with the required sections Task, Deliverable, Owned files, and
Acceptance. After a successful Step 0, the delegate invokes consume before any
task work; the live status becomes consumed and the archive keeps the generated
state.

**Routing id.** `<agent-id>` is the routing id used in both paths: the role
directory name or a `<role>-<lane>` id. The `charter` key names the role charter,
and charter, rank, and ownership follow it.

**Step 0 — fail closed.** A delegated session's first action is to verify its live
copy and run the archive check for its own envelope:

```text
<your-payload-helper> verify --agent-id <ID> --session <S> --generation <N>
<your-archive-check> check --agent-id <ID> --session <S> --generation <N>
```

Both commands must exit `0` before any task work. Absent, expired, mismatched,
already consumed, live/archive disagreement, or a missing archive means stop and
report; never improvise scope.

**Dispatch precondition.** No delegation is dispatched until the archive check exits
`0` for that generation and the orchestrator records that command and exit status in
`workspace/orchestrator/LOG.md`. A missing or non-zero record means no dispatch. The
live-copy verifier alone is not sufficient because it cannot see the archive. In
manual mode this precondition still binds with the equivalent check: before the first
dispatch the orchestrator performs the recorded byte and envelope equivalence check
between the live copy and the archive, and records it with its evidence in
`workspace/orchestrator/LOG.md`.

**Manual mode.** Where a payload helper, archive writer, archive check, or verify
command is not yet implemented, equivalent recorded byte and envelope checks replace
the zero-exit commands until the mechanisms exist; scope verification is never
waived, and the recorded checks stay with the dispatch record. The Dispatch
precondition still binds in manual mode: before the first dispatch the orchestrator
performs its own recorded byte and envelope equivalence check between the live copy
and the exclusive-created archive, and records that check with its evidence in
`workspace/orchestrator/LOG.md` — this orchestrator-side pre-dispatch check is
distinct from the delegate's Step 0 and is never replaced by it, and a missing or
non-zero record means no dispatch. In manual mode the orchestrator (or the human
committer acting for it) also writes both copies — the live copy and the
exclusive-created archive — before dispatch. The delegate's first turn performs only
the equivalent Step 0 check, reports the result, and stops, and the delegate performs
no helper command, including no `consume` call. Only when that recorded equivalent
Step 0 check exited zero — a successful Step 0 — does the orchestrator record the
result in `workspace/orchestrator/LOG.md`, mark the live copy's `status` field
`active` to `consumed`, and re-dispatch the delegate for task work under the recorded
Step 0; this is not a second verification. A reported live/archive mismatch — at the
orchestrator's pre-dispatch check or at the delegate's Step 0 — or any other non-zero
Step 0 result leaves the live copy `active`, consumes nothing, starts no task work,
and parks the delegation for a new generation. The archive copy stays unchanged at
its generated state. The two-copy contract is otherwise unchanged, and in manual mode
that recorded orchestrator transition is the only writer of the live copy's `status`
field.

**Agreement rule.** The live and archived envelopes are compared with only the
single `status` field excluded; the body and every other envelope field must match.
The only permitted difference is the live copy's `active` to `consumed` transition,
and the consume step is that field's only writer. Any other difference, any other
status value, or a missing archive parks the delegation and requires a new generation.
A non-zero Step 0 check parks the delegation the same way: the live copy stays
`active`, nothing is consumed, and no task work starts.
There is no repair mode; an archive is never edited to match a live file. The
generation number derives from the archive, not from a caller's assertion.

**Scope and readability.** Session-delegated subagents only; direct-call gates are
single requests with verbatim captures, generate no payloads, and get no archive
entry. The archive is readable by every role under read-open, and reading grants no
scope: authorization binds at the delegate's step 0 verify. The implementer contract
for the helper, archive writer, check, and self-check is owned by
`workspace/orchestrator/payload/README.md`, heading `Wrapper and Guard Contract`, and
is not duplicated here.

## Part 6 — Direct-call provenance and verdicts

A direct call is one request, one user message, no tools, no stream, no session, no
loop, and no retry. Eight numbered invariants bind every call:

1. **Single-shot:** One request per triggering artifact. A second attempt requires a new owner word; the retry is not the gate's decision to invent.
2. **Pinned digest:** Hash the input before sending and record that hash with the call. The proposal digest is SHA-256 over the recorded changed-file list in order, then for each path its literal path, a newline, and its full bytes. The input digest is SHA-256 over the exact one-user-message concatenation defined below. Before the commit exists, pin the proposal digest and the changed-file list, never an identifier that does not exist yet.
3. **Write-once capture:** Save the raw verdict verbatim under the seat's write-once capture directory with exclusive create; nothing is ever appended to a verdict file.
4. **Metadata & model-echo check:** Record provider/transport, the requested model identifier, the echoed response `model` (a mismatch stops the gate), `max_tokens`, temperature, reasoning effort, input digest, and capture path.
5. **Usage logged:** Record input and output token usage; missing usage is a failed call.
6. **Verbatim verdict:** Land the full verdict text; channel index lines point at the artifact and never paraphrase it.
7. **No reuse:** A verdict binds to one input digest; a changed input requires a new call.
8. **Fail-closed ingestion:** Missing, non-JSON, truncated, invalid-verdict, or unwitnessed output parks the gate; a truncated verdict is a failed call, never a partial pass.

**Closed verdict vocabulary.** The generic gate rubric returns only `PASS`, `FAIL`,
or `VOID`. The orchestrator applies only two disposition words, `ESCALATE` and
`PARK`, and they are orchestrator-only. `VOID` means never reviewed; `FAIL` means
reviewed and defective; `PARK` means fail-closed ingestion left an unusable packet.
No other verdict value is valid.

**Metadata ownership.** The write-once capture carries the request metadata
(provider, requested model, max_tokens, temperature, reasoning_effort) and the echoed
model; the index carries the input digest, requested model, echo-match result, usage,
and a pointer to the capture, never a paraphrase of the verdict.

**Capture contract.** The capture filename and JSON-key contract is stated in the
payload README (`workspace/orchestrator/payload/README.md`); this manual does not
duplicate it. Each leg is captured in its own write-once JSON file, carried with its
own metadata and its own usage.

**Witness.** A finding witness is a concrete artifact reference — a file and line,
quoted bytes, a digest, or a transcript line. A finding without a witness is
unwitnessed and fails the leg.

**Prompt assembly and extraction.** The one user message is the rubric file bytes,
then for each packet item in the rubric's listed order the literal separator
`--- PACKET ITEM <n> ---` and the item's full bytes, and the input digest covers that
exact concatenation. The verdict is Markdown inside the JSON response body; exactly
one heading line matching `## Verdict: PASS`, `## Verdict: FAIL`, or
`## Verdict: VOID` is required, and every section the rubric declares is required.
An empty Findings section means zero findings; zero or multiple verdict headings, a
missing required section, or any other verdict token fails the leg.

**Total multi-leg rule.** When a seat is staffed by more than one model leg, every
leg receives the identical job: the same pinned input, rubric, and acceptance
criteria, with no narrower scope, lighter rubric, or different question. Each leg is
captured separately in its own write-once capture with its own metadata and its own
usage. The panel decision procedure is total:

1. **Failed leg first.** If any leg has no valid capture (transport failure, truncation, missing usage, model-echo mismatch, invalid schema, a PASS carrying a `[BLOCKING]`/contradicted finding, or a diff-adjudicator PASS with a `FAIL` Checks row), the gate is **PARK**. A response that exists is captured write-once before indexing — including a truncated, schema-invalid, unwitnessed, or PASS+blocking response; `capture: none` is reserved for a transport failure that produced no response bytes at all. Re-run only the failed leg, only under a new owner word, on the same digest and model.
2. **No failed leg, at least one FAIL.** Count only PASS and FAIL. `FAIL > PASS` → **FAIL**; `PASS > FAIL` → **ESCALATE**; equal → **ESCALATE**. Thus 2 PASS + 1 FAIL escalates, 1 PASS + 2 FAIL fails, and 2- or 4-leg panels are covered.
3. **No failed leg, no FAIL, at least one VOID.** The gate is **VOID**: the panel did not complete a review. Record the missing inputs; a new call requires a new owner word.
4. **All surviving legs PASS.** The gate is **PASS**.
5. **Nothing else is compared across legs.** `ESCALATE` goes to {{ESCALATION_ADDRESSEE}}; the orchestrator adds no judgment. A `PASS` with a `[BLOCKING]` finding is not a surviving PASS (step 1), and a diff-adjudicator `PASS` with a `FAIL` Checks row is treated the same way. `Protected-review escalation required: YES` is not a verdict: it blocks the commit until the protected-contract route records its PASS or the declared unstaffed fallback.

**Failed-call and PARK records.** A failed call or parked gate has its own record
form: attempt, leg, failure detail, and `capture: <path | none>`; the record never
invents a verdict, usage count, or capture. `capture: none` is used only when no
response bytes exist (a transport failure before any response); every returned
response is captured write-once at the canonical capture path and indexed. A valid
VOID records the missing inputs, and a new call on the same artifact requires a new
owner word recorded in the orchestrator's LOG with its date, text, and artifact
digest.

**Contradicted finding.** In this rule a `contradicted` finding is the
`[BLOCKING]`-tagged case: `[BLOCKING]` and `contradicted` are synonymous
mechanical markers in this rule, not a separate judgment call, and an ADVISORY
finding does not change the verdict.

**ESCALATE and landing.** An ESCALATE authorizes no landing: the addressee may
return the artifact for rework or relay a new owner word for a re-call, and only a
later gate PASS authorizes landing; the ruling is recorded verbatim.

**Post-PASS digest and base check.** After a passing verdict and before landing,
the orchestrator re-hashes the reviewed bytes and compares the staged path set,
the per-path base blobs and the prior-untracked baseline for a new path, and the
proposal digest, and stops on any change to those per-path references. A
path-disjoint record-only commit does not block landing; a changed reviewed base
blob or a changed prior-untracked baseline does.

## Part 7 — Context containment and compaction

- **Chunk large writes.** Write about 150 lines per chunk and verify the file's tail
  before running anything against it; a silently truncated file is a wasted session.
- **Compaction eligibility is a closed list.** Only closed material in
  `workspace/planner/SPEC.md` (closed rounds) and `workspace/orchestrator/REVIEW_LOG.md`
  (closed index entries) is eligible for compaction. No other file is eligible:
  active rounds, role charters, write-once verdict captures, payload archives,
  `workspace/owner/INVARIANTS.md`, `workspace/orchestrator/REGISTRY.md`, and all
  other channel files stay as written. The active round is never summarized away.
  Appending a closed-round row is a normal append, not compaction. Compaction of
  closed eligible material is the sole compaction exception to append-only; the
  narrow refresh exception for `workspace/planner/STATE.md` below is not
  compaction.
- **Narrow refresh exception.** The refreshable current-value sections of
  `workspace/planner/STATE.md` (sections 2, 5, 7, and 8) are the one narrow
  in-place refresh exception to append-only: a refresh replaces only that
  section's current value in place and appends a dated re-dating line in section 9
  naming the refreshed section and its new source, which is retained as the dated
  record. Every other section of that file and every other channel file remains
  append-only.
- **Compaction is witnessed and gated.** When an eligible channel nears about 50k
  tokens, closed material becomes one-line summaries: what was asked, what landed,
  what stayed open. The witness is a non-owner seat named in the compaction entry;
  the witness confirms the summaries match the record before commit. The owner
  performs the archive write (or opens the hatch), the diff adjudicator gates the
  compaction commit, and full history moves to the dated archive under
  `workspace/_archive/`, not out of the tree.
- **Long runs.** Redirect long output to a log file and monitor the log. Never poll
  a loop that produces nothing, and terminate an unproductive loop before it is cut
  off silently. **Runaway count:** the number of unproductive or runaway loops
  terminated before cutoff (the host cutoff) during the milestone; zero is a valid
  value. Record the runaway count in each handoff entry.

## Part 8 — Hazard classes

This section ships classes, not instances. Each project records its own instances
by incident — file, line, failure, fix — in its project incident register (named with
its owner in `workspace/planner/STATE.md` section 4), and an entry is never deleted.
The `your instance` column is intentionally blank in the skeleton.

| class | question it forces | your instance |
|---|---|---|
| Duplicated defaults | Is this value defined in more than one place? Which definition is real? |  |
| Result staleness | Was this result produced before or after the fix? Compare record time with file time. |  |
| Unverified inertness | Was a change called inert from a call graph instead of re-running a matched case? |  |
| Configuration mismatch | Did the run receive every recorded setting, or a similar-looking set? |  |
| Dead knobs | Does every documented setting change the output? An unread option is a defect. |  |
| Severed reach | Does a new setting reach the output, and does a check fail when that reach is cut? |  |
| Single-element checks | Does an index into a per-item list cover all items, or only the first? |  |
| Dropped evidence | On a new record field, did every producer and return path gain it, and is per-run state reset at the start of a run? |  |
| Symmetric conventions | Does every comparison, ordering, and sign-dependent rule hold under both declared directions of the operation? |  |
| Coupled limits | Are two coupled limits changed together, with both re-derived? |  |

## Part 9 — Standing rules

1. **No number without provenance.** Record the command, revision, configuration,
   and artifact a later reader needs before quoting a result.
2. **Negative results are results.** Report what failed; never quietly drop it.
3. **Scope every claim to what was run.** One case set is not a whole class; one
   configuration is not all of them.
4. **One change at a time.** Isolate before attributing.
5. **Verify before committing.** Run `{{SUITE_CMD}}` before committing any change
   that touches code; a documentation-only change carries the targeted checks
   instead of the whole-suite transcript, and targeted checks apply to documents
   that assert behaviour.
6. **Clean up what you create.** Temporary files are removed before the turn ends,
   and the tree is left in the state the handoff note describes.
7. **Bounded invariant sweeps.** At every milestone boundary, run the sweep over the
   milestone's module set where the named check is applicable; record
   inapplicability rather than skipping silently, it names the modules it covers,
   and when the project implements one it carries a live negative control showing
   that it can fail.

## Part 10 — Quick reference

```text
{{TEST_CMD}} <target>               targeted check for one milestone
{{TEST_CMD}} --lf <target>          repeat only the recorded last failure
{{SUITE_CMD}}                       whole-suite gate before a code-touch handoff
<your-commit-command> "<message>"   identity, trailers, and commit wrapper
```

`{{SUITE_CMD}}` is the whole-suite pre-commit command named by the project; in
prose about project-created commands the angle-bracket form `<your-suite-command>` is
used. Commit messages carry two exact lines: `Role: <seat>(<model>)` and
`Co-authored-by: <wrapper-name> <seat>(<model>) @ <host>`. `<wrapper-name>` is the
project's declared automation identity in the implementation record; `<host>` is the
machine or host identifier. Both lines name the authoring seat and its model
identifier, not the orchestrator and not a capability-tier symbol; the `<model>` slot
is an identifier, never a tier symbol. In manual mode the human committer appends
the same two lines by hand. When several sessions share one working tree, declare the exact
paths the commit owns and commit only those paths; a shared index must never sweep
another session's staged files. `{{TEST_CMD}} --lf` requires a recorded last-failure
marker and refuses without one.

---

*End of manual.*

