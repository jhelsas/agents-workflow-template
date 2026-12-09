# agent-workflow-template

A portable, host-neutral multi-agent workflow for **milestone-driven,
evidence-gated** software and scientific research projects.

The repository mirrors the **root of an adopting project**. Copy everything
(except this `README.md`) into your project root and replace the placeholders
listed in §4.

---

## 1. Architecture in One Page

The workflow separates **6 stateful session roles** (which own channels and
execute bounded turns) from **5 stateless direct-call gates** (single-shot,
tool-less verification calls invoked by the orchestrator).

### Session Roles

| Role | Tier | Responsibility | Never Does |
|---|---|---|---|
| **owner** | Human | Sets goals, approves invariants and scope, arbitrates escalations | — |
| **orchestrator** | `{{TIER_MID}}` | Runs the round loop, dispatches sessions & direct-call gates, lands mechanical log/status updates | Invents scope, edits production code |
| **planner** | `{{TIER_FRONTIER}}` | Compiles `SPEC.md` rounds, owns `STATE` and `BACKLOG`, terminates after compile | Executes milestones, chats |
| **test-creator** | `{{TIER_STRONG}}` | Authors frozen acceptance gates under `gates/` before worker runs | Edits production code |
| **worker** | `{{TIER_FAST}}` | Executes the Part 1 TDD loop against frozen gates, runs experiments | Compiles specs, edits `gates/` |
| **advisor** | `{{TIER_FAST}}` | On-demand Q&A, sanity checks, empirical spot verification | Compiles specs, executes milestones, gates |
| **theorist** *(opt.)* | `{{TIER_FRONTIER}}` | Mathematical derivations, paper-ready analysis, cross-model review | Bypasses frozen gates or specs |

### Stateless Direct-Call Gates (`AGENTS.md §2.17`)

| Gate | Tier | Input Packet | Output |
|---|---|---|---|
| **plan-reviewer** | `{{TIER_STRONG}}` | Compiled `SPEC.md` round + `STATE` | `PASS` / `FAIL` on completeness, controls, hazards |
| **test-validator** | `{{TIER_MID}}` | Spec criteria + new gate under `gates/` | `PASS` / `FAIL` on killability & baseline behavior |
| **diff-adjudicator** | `{{TIER_STRONG}}` | Candidate diff (`bin/tw-review-diff`) + criteria + test log | `PASS` / `FAIL` before commit |
| **math-reviewer** *(opt.)* | `{{TIER_FRONTIER}}` | Formulas, tolerances, or core-math diff | `PASS` / `FAIL` on mathematical validity |
| **theorist** *(gate mode, opt.)* | `{{TIER_FRONTIER}}` | Empirical tables + hypothesis predictions | `PASS` / `FAIL` / `HEURISTIC` interpretation check |

### Gate-Before-Commit Loop

```text
Owner goals
  → Planner compiles SPEC.md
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
├── AGENTS.md                    ← authoritative operating manual
├── SPEC.md                      ← active milestone register (planner-owned)
├── ADVISOR_NOTES.md             ← advisor findings channel
├── .gitignore                   ← ignores guard/test state (.tw_last_failure, .tw_guards.log)
├── bin/
│   ├── tw-test                  ← targeted test wrapper (env prefix + --lf guard)
│   ├── tw-suite                 ← full-suite pre-commit gate
│   ├── tw-commit                ← guarded commit wrapper (trailers, ownership, --only scope)
│   └── tw-review-diff           ← diff-only adjudication packet packager
├── tools/
│   ├── protocol_guards.py       ← 8 executable runtime guards (AGENTS.md §2.15)
│   └── ownership_map.py         ← single-source rank ladder & path ownership map
├── gates/
│   └── GATE_MANIFEST.md         ← append-only SHA-256 index of frozen acceptance gates
├── tests/
│   └── test_protocol_guards.py  ← hermetic guard & wiring test suite (keep green)
├── roles/                       ← canonical host-neutral role definitions & rubrics
│   ├── orchestrator.md          ├── planner.md
│   ├── test-creator.md          ├── worker.md
│   ├── advisor.md               ├── theorist.md
│   ├── diff-adjudicator.md      └── math-reviewer.md  (direct-call rubrics)
├── .agents/agents/              ← example thin host adapters (session roles only)
├── docs/
│   ├── STATE-OF-THE-PROJECT.md  ← situation report (read first)
│   ├── ORCHESTRATOR_LOG.md      ← round dispatch & gate ledger
│   ├── REVIEW_LOG.md            ← mechanical index of direct-call verdicts
│   ├── WORKER_LOG.md            ← worker handoffs & reservations
│   ├── IDEAS-REVIEWER.md        ← test-creator untested ideas
│   ├── IDEAS-ADVISOR.md         ← advisor untested ideas
│   ├── BACKLOG.md               ← deferred items & evidenced write-offs
│   └── INVARIANTS.md            ← executable contract register
└── math/
    └── MATH-REVIEW.md           ← optional formal math gate ledger
```

---

## 3. Adoption Checklist

1. **Copy the skeleton** (everything except `README.md`) into your repository root.
2. **Configure host adapters (optional):** `roles/*.md` is host-neutral and
   committed. If your agent host discovers custom agents under `.agents/agents/`,
   keep those thin pointer files pointing to `roles/` (never duplicate content).
   Otherwise delete `.agents/` and point your host directly at `AGENTS.md` and
   `roles/<role>.md`.
3. **Fill placeholders (§4)** in `AGENTS.md`, `SPEC.md`,
   `docs/STATE-OF-THE-PROJECT.md`, `roles/*.md`, and `bin/tw-commit`.
4. **Adapt `bin/tw-test` and `bin/tw-suite`** to your project's test runner and
   deterministic environment variables so no agent ever types prefixes manually.
5. **Customize `tools/ownership_map.py`** if you add frozen reference trees
   (`"reference_pkg/": "owner"`) or project-specific channels.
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

1. **Append-only, single-owner channels:** Stable file paths that grow only at
   the tail preserve KV-cache prompt prefixes across cycles and prevent
   concurrent-writer corruption.
2. **Pre-commit gating with test/code separation:** Authoring and validating
   frozen acceptance gates *before* implementation prevents tautological tests
   that merely codify buggy code; `guard_ownership` blocks the worker from
   weakening `gates/`.
3. **Stateless direct-call verification:** Running plan reviews, gate checks,
   diff adjudication, and math verification as single-shot, tool-less API calls
   eliminates codebase-dump read bloat and conversational anchoring bias.
4. **Structural shared-index safety:** Using `TW_COMMIT_PATHS` with
   `git commit --only` prevents concurrent agent sessions in a shared working
   tree from sweeping each other's staged changes.
5. **Executable wrapper guards:** High-frequency rules (trailers, append-only
   channels, rank-graded ownership, `--lf` baseline enforcement, packet hashes,
   and staged scope) run automatically at `bin/tw-*` and are verified by a
   hermetic test suite.
6. **Scheduled, witnessed compaction:** Channels compact closed rounds into
   verified one-line summaries before context growth degrades cache efficiency
   or focus.
