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

The workflow separates **6 stateful session roles** (each owning its own
`workspace/<role>/` directory by convention) from **5 stateless direct-call
gates** (single-shot, tool-less verification calls invoked by the orchestrator).

### Session Roles

| Role | Tier | Workspace | Responsibility | Never Does |
|---|---|---|---|---|
| **owner** | Human | `workspace/owner/` | Sets goals, approves invariants (`INVARIANTS.md`) and scope, arbitrates | — |
| **orchestrator** | `{{TIER_MID}}` | `workspace/orchestrator/` | Runs the round loop, invokes direct-call gates, lands mechanical log/status updates | Invents scope, edits production code |
| **planner** | `{{TIER_FRONTIER}}` | `workspace/planner/` | Compiles `SPEC.md`, owns `STATE.md`/`BACKLOG.md`, terminates after compile | Executes milestones, chats |
| **test-creator** | `{{TIER_STRONG}}` | `workspace/test-creator/` | Authors frozen acceptance gates under `gates/` before worker runs | Edits production code |
| **worker** | `{{TIER_FAST}}` | `workspace/worker/` | Executes the Part 1 TDD loop against frozen gates, runs experiments | Compiles specs, edits `workspace/test-creator/` |
| **advisor** | `{{TIER_FAST}}` | `workspace/advisor/` | On-demand Q&A, sanity checks, empirical spot verification | Compiles specs, executes milestones, gates |
| **theorist** *(opt.)* | `{{TIER_FRONTIER}}` | `workspace/theorist/` | Mathematical derivations, paper-ready analysis, cross-model review | Bypasses frozen gates or specs |

### Stateless Direct-Call Gates (`AGENTS.md §2.17`)

| Gate | Tier | Input Packet | Output |
|---|---|---|---|
| **plan-reviewer** | `{{TIER_STRONG}}` | Compiled `SPEC.md` round + `STATE.md` | `PASS` / `FAIL` on completeness, controls, hazards |
| **test-validator** | `{{TIER_MID}}` | Spec criteria + new gate under `gates/` | `PASS` / `FAIL` on killability & baseline behavior |
| **diff-adjudicator** | `{{TIER_STRONG}}` | Candidate diff (`bin/tw-review-diff`) + criteria + test log | `PASS` / `FAIL` before commit |
| **math-reviewer** *(opt.)* | `{{TIER_FRONTIER}}` | Formulas, tolerances, or core-math diff | `PASS` / `FAIL` on mathematical validity |
| **theorist** *(gate mode, opt.)* | `{{TIER_FRONTIER}}` | Empirical tables + hypothesis predictions | `PASS` / `FAIL` / `HEURISTIC` interpretation check |

### Gate-Before-Commit Loop

```text
Owner goals
  → Planner compiles workspace/planner/SPEC.md
  → Plan Reviewer [direct-call PASS]
  → Test Creator writes frozen gate in gates/ + GATE_MANIFEST.md
  → Test Validator [direct-call PASS]
  → Worker implements against frozen gate + passes bin/tw-suite
  → Diff Adjudicator (+ Math Reviewer if math diff) [direct-call PASS]
  → Guarded commit via bin/tw-commit (TW_COMMIT_PATHS + --only)
```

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
│   ├── advisor.md               ├── theorist.md
│   ├── plan-reviewer.md         ├── test-validator.md
│   ├── diff-adjudicator.md      └── math-reviewer.md  (direct-call rubrics)
├── .agents/agents/              ← example thin host adapters (session roles only)
└── workspace/                   ← pure harness coordination layer (detachable from project code)
    ├── owner/
    │   └── INVARIANTS.md        ← owner-approved executable contract register (rank 9)
    ├── planner/
    │   ├── SPEC.md              ← active milestone register + closed summaries
    │   ├── STATE.md             ← situation report (read first)
    │   └── BACKLOG.md           ← deferred items & evidenced write-offs
    ├── orchestrator/
    │   ├── LOG.md               ← round dispatch & gate ledger
    │   └── REVIEW_LOG.md        ← mechanical index of direct-call verdicts
    ├── test-creator/
    │   └── IDEAS.md             ← untested ideas from gate design (gates/ itself lives at root)
    ├── worker/
    │   └── LOG.md               ← worker handoffs & reservations
    ├── advisor/
    │   ├── NOTES.md             ← interactive Q&A findings
    │   └── IDEAS.md             ← advisor untested ideas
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
6. **Run the hermetic guard suite and keep it green:**
   ```bash
   python -B -m pytest tests/test_protocol_guards.py -q
   ```
7. **Pin reasoning effort** per role in your host config (`low`/`medium` for
   fast execution/coordination, `high` for judgment/math roles).
8. **Enable optional research modules (`AGENTS.md §2.18` R1–R4)** if your
   project involves empirical benchmarks, mathematical derivations, or formal
   proofs.
9. **Run one small end-to-end smoke milestone** through the full
   gate-before-commit loop before scheduling larger rounds.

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
