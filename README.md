# agent-workflow-template

A portable, host-neutral multi-agent workflow for **milestone-driven,
evidence-gated** software and scientific research projects.

The repository mirrors the **root of an adopting project**. Copy the **tracked**
skeleton — every tracked path except this `README.md` and `template_only/` —
and fill the placeholders listed in §4. `template_only/` asserts properties of
the *un-adopted* template and must never be copied into a consumer's tree (§3
step 1 has the recipe).

**Harness-detachability & one-way dependency law:** All harness coordination
state lives under `workspace/<role>/`. Production code, permanent `tests/`, and
user-facing project docs live at root, NEVER depend on `workspace/` files, and
stay completely intact if `workspace/` is deleted (`workspace/ → root` is fine;
`root → workspace/` is forbidden).

---

## 0. Requirements

Declared once, here. The wrappers, the guards and the tools may invoke nothing
that is not on this list; `bin/tw-sweep --check prereqs` fails when one is
undeclared (`AGENTS.md` Part 3 rule 8). Replace the runner in step 4 if your
project uses a different one — and change this table in the same commit.

| Requirement | Minimum | Used by |
|---|---|---|
| `python3` | 3.9, standard library only | every wrapper and tool |
| `pytest` | 7 (substitute your project's runner in step 4) | `bin/tw-test`, `bin/tw-suite` |
| `bash` | 4 | `bin/tw-*` |
| `git` | 2.32 (`git commit --only` takes pathspecs) | `bin/tw-commit`, `bin/tw-review-diff`, `bin/tw-sweep` |
| POSIX utilities `grep`, `sed`, `mktemp`, `hostname`, `tar` | any | `bin/tw-*` |
| Linux or macOS directory file descriptors (`O_DIRECTORY`, `O_NOFOLLOW`, `dir_fd`) | — | `workspace/*/archive_payload.py` refuses to run without them (§2.15a) |

One interpreter name, `python3`, is used in every wrapper: never invoke the
bare `python`, which on many hosts is a different interpreter.

Optional and therefore **not** requirements: the process registry channel
(§2.19), the theorist seats (§2.18), the math-reviewer gate.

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

<!-- BEGIN FOLDER MAP (generated by tools/check_docs.py --emit-map) -->
```text
.agents/
  agents/
    advisor.md
    orchestrator.md
    planner.md
    test-creator.md
    theorist.md
    worker.md
.gitignore
AGENTS.md
bin/
  tw-commit
  tw-gates
  tw-review-diff
  tw-suite
  tw-sweep
  tw-test
gates/
  GATE_MANIFEST.md
README.md
roles/
  advisor.md
  diff-adjudicator.md
  math-reviewer.md
  orchestrator.md
  plan-reviewer.md
  planner.md
  test-creator.md
  test-validator.md
  theorist.md
  worker.md
template_only/
  check_template_contract.py
tests/
  .fixtures/
    test_lf_fixture.py
  test_docs_contract.py
  test_payload_helper.py
  test_protocol_guards.py
  test_quorum_policy.py
tiers.toml
tools/
  check_docs.py
  ownership_map.py
  payload_helper.py
  protocol_guards.py
workspace/
  _archive/
    README.md
  _shared/
    README.md
  advisor/
    IDEAS.md
    NOTES.md
  diff-adjudicator/
    README.md
  math-reviewer/
    MATH-REVIEW.md
  orchestrator/
    archive_payload.py
    check_archive_payload.py
    LOG.md
    REGISTRY.md
    REVIEW_LOG.md
  owner/
    INVARIANTS.md
  plan-reviewer/
    README.md
  planner/
    BACKLOG.md
    SPEC.md
    STATE.md
  test-creator/
    IDEAS.md
  test-validator/
    README.md
  theorist/
    README.md
  worker/
    LOG.md

  (generated at run time — never committed)
  .agents/payloads/
  .pytest_cache/
  .tw_guards.log
  .tw_last_failure
  workspace/orchestrator/payload/<role>/gen-NN-<session>.md
```
<!-- END FOLDER MAP -->

The block above is **generated** by `tools/check_docs.py --emit-map` from the
tracked inventory; entries under *generated at run time* are produced by the
workflow and never committed. `bin/tw-sweep --check map` fails when the drawing
drifts from the inventory — the map is a checked block, not a drawing that goes
stale between releases.


---

## 3. Adoption Checklist

1. **Copy the tracked skeleton** — every tracked path except `README.md` and
   `template_only/` — into your repository root, preserving executable modes:

   ```bash
   git -C <template> ls-files -z \
     | grep -zvE '^(README\.md|template_only/)' \
     | tar -C <template> --null -T - -cf - | tar -x -C <your-repo>
   ```

   `template_only/` checks a property of the *un-adopted* template and would be
   meaningless (and reddening) in a consumer's tree; this `README.md` is the
   guide. `tar` preserves the mode, so `bin/tw-*` stays executable.

   **Merging into a repository that already has these paths — never overwrite:**
   - **an existing manual (`AGENTS.md`)** — keep your text. Section numbers are
     referenced from the charters and the channels, so if you merge rather than
     adopt the manual, renumber both sides and run `bin/tw-sweep --check refs`;
   - **an existing ignore file** — *append* this template's rules; replacing it
     loses your project's. A missing ignore file is how `.tw_last_failure`
     starts getting committed;
   - **an existing `tests/`** — merge directories; the shipped modules are
     additive and collect independently;
   - **an existing `bin/`, `tools/`, `roles/`, `gates/`** — these are owned
     prefixes (`AGENTS.md §2.10`); copy the template's files in beside yours,
     reconcile names by hand, then run step 6 before you schedule any round.

   Keep your project's own code, `tests/`, and user-facing `docs/` at root —
   never mix harness logs into project `docs/`.
2. **Configure host adapters (optional):** `roles/*.md` is host-neutral and
   committed. If your host auto-discovers agents from `.agents/agents/`, keep
   the thin pointer files for session roles only (never duplicate content).
   Otherwise delete `.agents/`.
3. **Fill the adoption parameters (§4)** in `AGENTS.md`, `tiers.toml`,
   `workspace/planner/SPEC.md`, `workspace/planner/STATE.md`, `roles/*.md`, and
   `bin/tw-commit`. `tiers.toml` is the only file a model id is written to: the
   manual and the charters keep the tier symbolic (`fast`, `mid`, `strong`,
   `frontier`), so following this checklist cannot write an identifier into
   protocol prose (`AGENTS.md` §2.8, Hazard 1).
4. **Adapt `bin/tw-test` and `bin/tw-suite`** to your project's test runner and
   deterministic environment variables.
5. **Customize `tools/ownership_map.py`** only if you add custom roles (one
   rank line in `RANKS` automatically owns `workspace/<role>/`) or pin frozen
   reference trees (`"reference_pkg/": "owner"`).
6. **Run the suite through the wrapper, the frozen corpus separately, and the
   doc-contract sweep:**
   ```bash
   bin/tw-suite                  # the green gate over `tests/` — keep it green
   bin/tw-gates --expect-class   # the frozen corpus — NOT required to be green
   bin/tw-sweep                  # the bounded invariant sweep — exit 0 required
   ```
   `bin/tw-suite` collects `tests/` only. The frozen gates under `gates/` are
   re-run by `bin/tw-gates`, which reads each gate's declared class from
   `gates/GATE_MANIFEST.md`: a `RED-first` gate that is still red is reported as
   a fix that has not landed, and a `GREEN-baseline` gate that fails as a
   regression. A `RED-first` gate is red by construction, so the corpus is a
   separate command and is not part of the suite that must stay green.

   `bin/tw-sweep` is the bounded invariant sweep `AGENTS.md` Part 1 rule 1
   requires at milestone boundaries: links and `§` references resolve, the
   folder map equals the inventory, no adoption parameter is dead or
   undocumented, every invoked binary is declared (§0), the tier map has one
   home, and the usage strings agree. It is a pass/fail command with a kill
   test — inject one broken link and it exits `2`.
7. **Pin reasoning effort** per role in your host config (`low`/`medium` for
   fast execution/coordination, `high` for judgment/math roles), and record it
   in `tiers.toml`. If your host exposes no effort control, record the
   equivalent setting it applied — the default you got — in the same file. The
   pin is an instruction you follow, not a control this workflow can enforce.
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

## 4. Adoption Parameters

Three kinds of brace-delimited token appear in the shipped text. Only the first
is a slot you fill once.

- **Adoption parameters** — filled once at adoption and checked in both
  directions: every row below must be used somewhere in the tree, and every
  slot used in the tree must have a row here. `bin/tw-sweep --check
  placeholders` fails on either (`AGENTS.md` Part 3 rule 8).
- **Entry-format examples** — `{{N}}`, `{{TITLE}}`, `{{X}}`, `{{item}}` sit
  inside an entry template (`workspace/planner/SPEC.md`,
  `workspace/worker/LOG.md`, the channel formats). You fill them by writing an
  entry, never by configuring the tree.
- **Runtime fields** — paths, hashes and counts a tool renders when it runs.
  They are not slots and nothing fills them by hand.

| Parameter | Meaning | Example |
|---|---|---|
| `{{PROJECT}}` | Project name | `my-project` |
| `{{ONE_LINER}}` | One-line project summary | `a numerical simulation library` |
| `{{DATE}}` | Last-updated date | `YYYY-MM-DD` |
| `{{OWNER_NAME}}` | Git commit author name | `Your Name` |
| `{{OWNER_EMAIL}}` | Git commit author email | `you@example.org` |
| `{{branch}}` | Branch the situation report records | `main` |
| `{{package}}` | Your source package directory | `my_package` |
| `{{TIER_FAST}}` | Fast-tier **symbol** — the id lives in `tiers.toml` | `fast` |
| `{{TIER_MID}}` | Mid-tier symbol — id in `tiers.toml` | `mid` |
| `{{TIER_STRONG}}` | Strong-tier symbol — id in `tiers.toml` | `strong` |
| `{{TIER_FRONTIER}}` | Frontier-tier symbol — id in `tiers.toml` | `frontier` |
| `{{ESCALATION_ADDRESSEE}}` | Who a mixed multi-leg gate verdict escalates to (§2.17) | `the owner` |

A tier slot is filled with a **symbol**, not an identifier: `tiers.toml` maps
the symbol to the model your host serves, and the parenthetical in a
`Role: <role>(<model>)` trailer records the same symbol (§2.5).

The `tw-` wrapper prefix is arbitrary. Rename it in one pass over the **whole**
tree, and let the tree produce the file list — a hand-written list goes stale
(it missed the ignore file, after which previously-ignored markers become
untracked):

```bash
git grep -l 'tw-' | xargs sed -i 's/tw-/your-prefix-/g'
```

`bin/tw-sweep --check rename` fails if this paragraph regains a fixed list of
paths, or if its command stops covering the whole tree.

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
