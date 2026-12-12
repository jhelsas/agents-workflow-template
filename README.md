# agent-workflow-template

A portable, host-neutral multi-agent workflow for **milestone-driven,
evidence-gated** software and scientific research projects.

The repository mirrors the **root of an adopting project**. Copy everything
(except this `README.md`) into your project root and replace the placeholders
listed in §4.

**Harness-detachability & one-way dependency law:** All harness coordination
state lives under `workspace/<role>/`. Production code, permanent `tests/`, and
user-facing project docs live at root, NEVER depend on `workspace/` files, and
stay completely intact if `workspace/` is deleted (`workspace/ → root` is fine;
`root → workspace/` is forbidden).

---

## 1. Architecture in One Page

The workflow separates **5 stateful session roles** (each owning its own
`workspace/<role>/` directory by convention) from **5 stateless direct-call
gates** (single-shot, tool-less verification calls invoked by the orchestrator).

**Pointer and payload discipline.** A delegated subagent receives its scope as a
**payload with two copies** — a disposable live copy and a write-once **canonical
archive** under the orchestrator's workspace. Step 0 is fail-closed (absent,
expired, consumed or mismatched ⇒ stop), the archive is never overwritten, and the
archive writer must live *inside* `workspace/` because no root file may depend on
it (`AGENTS.md §2.15a`).

**Multi-leg gate discipline.** A gate seat may have **N legs**; every leg receives
the **identical job**, and the quorum is **unanimous to pass, majority to block** —
an approve needs every leg, a fail needs a majority, and the mixed case escalates
with no auto-resolution and no extra model (`AGENTS.md §2.17`).

**Retired seats.** Retiring a seat keeps its `workspace/<role>/` directory as a
preserved record, turns its charter archival, and **retires its rank without
reusing it** — "preserved read-only" is a protocol rule, not a lock
(`AGENTS.md §2.0`).

### Session Roles

| Role | Tier | Workspace | Responsibility | Never Does |
|---|---|---|---|---|
| **owner** | Human | `workspace/owner/` | Sets goals, approves invariants (`INVARIANTS.md`) and scope, arbitrates | — |
| **orchestrator** | `{{TIER_MID}}` | `workspace/orchestrator/` | Runs the round loop, invokes direct-call gates, lands mechanical log/status updates | Invents scope, edits production code |
| **planner** | `{{TIER_FRONTIER}}` | `workspace/planner/` | Compiles `SPEC.md`, owns `STATE.md`/`BACKLOG.md`, terminates after compile | Executes milestones, chats |
| **test-creator** | `{{TIER_STRONG}}` | `workspace/test-creator/` | Authors frozen acceptance gates under `gates/` before worker runs | Edits production code |
| **worker** | `{{TIER_FAST}}` | `workspace/worker/` | Executes the Part 1 TDD loop against frozen gates, runs experiments | Compiles specs, edits `gates/` (the frozen tree) |
| **theorist** *(opt.)* | `{{TIER_FRONTIER}}` | `workspace/theorist/` | Derivations, paper-ready analysis, Mode 1 interpretation gate; up to three independent instances | Bypasses frozen gates or specs |

### Stateless Direct-Call Gates (`AGENTS.md §2.17`)

| Gate | Tier | Input Packet | Output |
|---|---|---|---|
| **plan-reviewer** | `{{TIER_STRONG}}` | Compiled `SPEC.md` round + `STATE.md` + prior findings | `PASS` / `FAIL` / `VOID` on completeness, controls, hazards |
| **test-validator** | `{{TIER_MID}}` | Spec criteria + new gate under `gates/` | `PASS` / `FAIL` / `VOID` on killability & baseline behavior |
| **diff-adjudicator** | `{{TIER_STRONG}}` | The `bin/tw-review-diff` packet: patch + criteria + gate evidence + test log | `PASS` / `FAIL` / `VOID` before commit |
| **math-reviewer** *(opt.)* | `{{TIER_FRONTIER}}` | Formulas, tolerances, or core-math diff | `PASS` / `FAIL` / `VOID` on mathematical validity |
| **theorist** *(gate mode, opt.)* | `{{TIER_FRONTIER}}` | Empirical tables + hypothesis predictions | `PASS` / `FAIL` / `VOID` interpretation check |

### Gate-Before-Commit Loop

```text
Owner goals
  → Planner compiles workspace/planner/SPEC.md
  → Plan Reviewer [direct-call PASS]
  → Planner commits the plan
  → Test Creator authors the gate + a draft record row
  → Test Validator [direct-call PASS]
  → Test Creator appends the completed row (hash of the validated bytes) and commits gates/
  → Worker implements against the frozen gate; bin/tw-gates (declared class) + bin/tw-suite
  → Diff Adjudicator (+ Math Reviewer if math diff) [direct-call PASS]
  → Worker commits the milestone via bin/tw-commit (TW_COMMIT_PATHS + --only)
```

Each of those four artifacts has one author, one committer and one landing point
(`AGENTS.md §2.16`). The review always precedes the landing; a commit is never
made ahead of its verdict.

---

## 2. Folder Map

```text
agent-workflow-template/
├── README.md                    ← adoption guide (do not copy into target repo)
├── AGENTS.md                    ← authoritative operating manual (host auto-discovery)
├── .gitignore                   ← ignores guard/test state (.tw_last_failure, .tw_guards.log)
├── bin/
│   ├── tw-test                  ← targeted test wrapper (env prefix + --lf guard)
│   ├── tw-suite                 ← full-suite pre-commit gate
│   ├── tw-commit                ← guarded commit wrapper (trailers, ownership, --only scope)
│   └── tw-review-diff           ← diff-only adjudication packet packager
├── tools/
│   ├── protocol_guards.py       ← 8 executable runtime guards (AGENTS.md §2.15)
│   └── ownership_map.py         ← convention-based workspace/<role>/ ownership + rank ladder
├── tests/
│   └── test_protocol_guards.py  ← hermetic guard & wiring test suite (keep green)
├── gates/                       ← permanent frozen acceptance gates (test-creator-owned; survives rm -rf workspace/)
│   └── GATE_MANIFEST.md         ← append-only SHA-256 index of frozen gates
├── roles/                       ← canonical role charters & rubrics (planner-owned, outside workspace/)
│   ├── orchestrator.md          ├── planner.md
│   ├── test-creator.md          ├── worker.md
│   ├── advisor.md               ├── theorist.md   (advisor.md = archival; retired seat)
│   ├── plan-reviewer.md         ├── test-validator.md
│   ├── diff-adjudicator.md      └── math-reviewer.md  (direct-call rubrics)
├── .agents/agents/              ← example thin host adapters (session roles only)
│   └── payloads/                ← disposable live payload copies (canonical archive is under workspace/)
└── workspace/                   ← pure harness coordination layer (detachable from project code)
    ├── owner/
    │   └── INVARIANTS.md        ← owner-approved executable contract register (rank 9)
    ├── planner/
    │   ├── SPEC.md              ← active milestone register + closed summaries
    │   ├── STATE.md             ← situation report (read first)
    │   └── BACKLOG.md           ← deferred items & evidenced write-offs
    ├── orchestrator/
    │   ├── LOG.md               ← round dispatch & gate ledger
    │   ├── REVIEW_LOG.md        ← mechanical index of direct-call verdicts
    │   ├── REGISTRY.md          ← append-only process findings (optional, AGENTS.md §2.19)
    │   └── payload/<role>/gen-NN-<session>.md  ← write-once canonical payload archive (§2.15a)
    ├── test-creator/
    │   └── IDEAS.md             ← untested ideas from gate design (gates/ itself lives at root)
    ├── worker/
    │   └── LOG.md               ← worker handoffs & reservations
    ├── advisor/                 ← ARCHIVAL: retired seat's preserved record, never appended to
    │   ├── NOTES.md
    │   └── IDEAS.md
    ├── theorist/
    │   └── README.md            ← optional mathematical derivations & reviews
    ├── plan-reviewer/
    │   └── README.md            ← direct-call plan-review verdicts (orchestrator-owned)
    ├── test-validator/
    │   └── README.md            ← direct-call gate-validation verdicts (orchestrator-owned)
    ├── diff-adjudicator/
    │   └── README.md            ← direct-call diff verdicts (orchestrator-owned)
    ├── math-reviewer/
    │   └── MATH-REVIEW.md       ← optional formal math gate ledger (orchestrator-owned)
    ├── _shared/                 ← SHARED cross-role reports (`reports/`)
    └── _archive/                ← retired role workspaces (owner-owned, read-only)
```

---

## 3. Adoption Checklist

1. **Copy the skeleton** (everything except `README.md`) into your repository
   root. Keep your project's own code, `tests/`, and user-facing `docs/` at
   root—never mix harness logs into project `docs/`.
2. **Configure host adapters (optional):** `roles/*.md` is host-neutral and
   committed. If your host auto-discovers agents from `.agents/agents/`, keep
   the thin pointer files for session roles only (never duplicate content).
   Otherwise delete `.agents/`.
3. **Fill placeholders (§4)** in `AGENTS.md`, `workspace/planner/SPEC.md`,
   `workspace/planner/STATE.md`, `roles/*.md`, and `bin/tw-commit`.
4. **Adapt `bin/tw-test` and `bin/tw-suite`** to your project's test runner and
   deterministic environment variables.
5. **Customize `tools/ownership_map.py`** only if you add custom roles (one
   rank line in `RANKS` automatically owns `workspace/<role>/`) or pin frozen
   reference trees (`"reference_pkg/": "owner"`).
6. **Run the suite through the wrapper, and the frozen corpus separately:**
   ```bash
   bin/tw-suite                  # the green gate over `tests/` — keep it green
   bin/tw-gates --expect-class   # the frozen corpus — NOT required to be green
   ```
   `bin/tw-suite` collects `tests/` only. The frozen gates under `gates/` are
   re-run by `bin/tw-gates`, which reads each gate's declared class from
   `gates/GATE_MANIFEST.md`: a `RED-first` gate that is still red is reported as
   a fix that has not landed, and a `GREEN-baseline` gate that fails as a
   regression. A `RED-first` gate is red by construction, so the corpus is a
   separate command and is not part of the suite that must stay green.
7. **Pin reasoning effort** per role in your host config (`low`/`medium` for
   fast execution/coordination, `high` for judgment/math roles).
8. **Enable optional research modules (`AGENTS.md §2.18` R1–R4)** if your
   project involves empirical benchmarks, mathematical derivations, or formal
   proofs.
9. **Run one small end-to-end smoke milestone** through the full
   gate-before-commit loop before scheduling larger rounds.
10. **Name the `{{ESCALATION_ADDRESSEE}}`** if you run any multi-leg gate, and
    decide then whether the optional process registry (`AGENTS.md §2.19`) is
    worth a channel in your project.
11. **If you retire a seat, use the archival pattern** (`AGENTS.md §2.0`): keep
    the workspace, turn the charter archival, and retire the rank without reusing
    it.

---

## 4. Placeholders

| Placeholder | Meaning | Example |
|---|---|---|
| `{{PROJECT}}` | Project name | `my-project` |
| `{{ONE_LINER}}` | One-line project summary | `a numerical simulation library` |
| `{{DATE}}` | Last-updated date | `YYYY-MM-DD` |
| `{{OWNER_NAME}}` | Git commit author name | `Your Name` |
| `{{OWNER_EMAIL}}` | Git commit author email | `you@example.org` |
| `{{TIER_FAST}}` | Fast execution model ID | `model-fast` |
| `{{TIER_MID}}` | Mid-tier coordination/validation model ID | `model-mid` |
| `{{TIER_STRONG}}` | Strong coding/adjudication model ID | `model-strong` |
| `{{TIER_FRONTIER}}` | Frontier planning/math model ID | `model-frontier` |
| `{{TEST_CMD}}` | Targeted test invocation | `bin/tw-test tests/test_mod.py -q` |
| `{{SUITE_CMD}}` | Full-suite pre-commit command | `bin/tw-suite` |
| `{{ESCALATION_ADDRESSEE}}` | Who a mixed multi-leg gate verdict escalates to (§2.17) | `the owner` |

The `tw-` wrapper prefix is arbitrary. If you rename it, update `bin/`,
`AGENTS.md`, `tools/protocol_guards.py`, `tools/ownership_map.py`,
`tests/test_protocol_guards.py`, and `roles/*.md` in one pass.

---

## 5. Design Principles

1. **Detachable `workspace/<role>/` coordination layer:** Every role's channels
   and artifacts live under `workspace/<role>/`, completely separated from
   production code, permanent `tests/`, and project `docs/`. Adding or retiring
   a role needs no scattered path edits, and deleting `workspace/` never breaks
   the project itself.
2. **Charters outside workspaces:** Role definitions (`roles/*.md`) stay
   `planner`-owned outside `workspace/<role>/`, so no role can edit its own
   charter to widen permissions.
3. **Pre-commit gating with test/code separation:** Authoring and validating
   frozen acceptance gates under `gates/` *before*
   implementation prevents tautological tests; `guard_ownership` blocks the
   worker from modifying gates automatically by directory convention.
4. **Stateless direct-call verification:** Running plan reviews, gate checks,
   diff adjudication, and math verification as single-shot, tool-less API calls
   eliminates codebase-dump read bloat and conversational anchoring bias.
5. **Structural shared-index safety:** Using `TW_COMMIT_PATHS` with
   `git commit --only` prevents concurrent agent sessions in a shared working
   tree from sweeping each other's staged changes.
6. **Executable wrapper guards & witnessed compaction:** High-frequency rules
   run automatically at `bin/tw-*` (pinned by hermetic tests), and append-only
   channels compact closed rounds on schedule so KV-cache prefixes stay clean.
7. **Two-copy delegation payloads with a canonical archive:** Delegated scope
   travels as a disposable live copy plus a write-once tracked archive under the
   orchestrator's workspace, so a generation's authorization survives a clone and
   a later disagreement parks rather than repairs (`AGENTS.md §2.15a`).
8. **Read-open, write-closed `workspace/`:** Every role may *read* every
   `workspace/<role>/` subtree without a payload, while writes stay owner-only by
   rank. The read side is advisory and is stated as such — no read gate is
   claimed (`AGENTS.md §2.0`, Clause A).
