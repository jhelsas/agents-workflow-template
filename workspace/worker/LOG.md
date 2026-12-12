# WORKER_LOG — Worker Handoffs and Reservations

> **Append-only contract.** Owned by `worker` (`tools/ownership_map.py`).
> Records milestone execution summaries, test results, negative findings, math
> doubts (as one-line pointers for the orchestrator), and explicit in-progress
> path reservations. Earlier entries are never edited or deleted.

---

## Entry Format

```markdown
## YYYY-MM-DD — Worker: {{round / milestone}} — {{one-line outcome}}

- **Files changed:** {{repo-relative paths}}
- **Frozen gate:** `gates/R{{N}}/m{{m}}/test_gate.py` — {{PASS | FAIL}}
- **Tests run:** `bin/tw-test ...` + `bin/tw-suite` ({{count}} passed)
- **Measured numbers:** {{values with artifact & commit provenance (Hazard 2)}}
- **Negative results:** {{what did not work, recorded honestly}}
- **Reservations:** {{paths still in progress, or none}}
- **Handoff:** {{ready for diff-adjudicator | blocked on {{X}}}}

Role: worker({{TIER_FAST}})
```

<!-- Compaction (AGENTS.md §2.13): worker collapses closed entries past ~50k
     tokens, witnessed by a second role, committed with TW_COMPACTION=1. -->

## 2026-12-11 — Worker: B7 (the adoption path: prerequisites, placeholders, maps,
## links, sweep) — implemented, uncommitted handoff

- **Files changed:** `README.md` (+210/−76), `AGENTS.md` (+77/−16),
  `bin/tw-test` (+1/−1), `bin/tw-suite` (+1/−1),
  `workspace/planner/STATE.md` (+20/−2), `workspace/planner/BACKLOG.md` (+1/−1);
  new: `tools/check_docs.py` (904), `tests/test_docs_contract.py` (407),
  `bin/tw-sweep` (24), `tiers.toml` (25),
  `workspace/orchestrator/REGISTRY.md` (23).
- **Frozen gate:** none — B7 is a plan batch, not a `gates/` milestone. Every
  criterion is pinned by a test in `tests/test_docs_contract.py`.
- **Tests run:** `bin/tw-test tests/test_docs_contract.py -q` → 15 passed;
  `bin/tw-suite` → **178 passed, 1 skipped, exit 0** in both shapes (worktree and
  a no-`.git` export of the worktree; baseline before this batch was 163/1).
  Detach harness (export with `workspace/` deleted): **167 passed, 12 skipped**.
  `python3 template_only/check_template_contract.py` → exit 0.
- **Instruments:** `tools/check_docs.py` (one linter, nine checks, exit 0/2 with a
  named cause) driven by `bin/tw-sweep`, the bounded invariant sweep now defined
  as Part 3 rule 8 and required by Part 1 rule 1.
- **Per criterion (test / RED / GREEN / kill):**
  - **B7.1 prereqs (I9)** — `test_b7_1…`; RED on the pre-fix tree: no
    requirements section, and `bin/tw-test`/`bin/tw-suite` invoked the bare
    `python`; GREEN after the requirements section + one interpreter name; kill: a wrapper
    calling undeclared `jq` → exit 2, and bare `python` → exit 2.
  - **B7.2 placeholders (I4)** — RED: the two documented test-invocation rows
    (`TEST_CMD`, `SUITE_CMD`) were dead — nothing used them;
    GREEN with the taxonomy (adoption parameter / entry-format example / runtime
    field); kill both directions: an undocumented `{{…}}` use → exit 2, a
    documented-but-unused row → exit 2.
  - **B7.3 agnosticism (I7)** — RED: `tiers.toml` absent, four tier rows
    documented as "model ID"; GREEN with one tier→model file and symbolic rows;
    kill: a model assignment outside `tiers.toml` → exit 2, a missing tier → exit 2.
  - **B7.4 refs (I5)** — RED: three dead relative links
    (`AGENTS.md`→REGISTRY.md, `BACKLOG.md`→`../SPEC.md`,
    `STATE.md`→`../gates/…`); GREEN with the three fixed and the R49 rule
    references now resolving; kill: a broken link, a section number that does
    not exist, and a rule number that does not exist each → exit 2.
  - **B7.5 map (I5)** — RED: the map was hand-drawn and omitted `bin/tw-gates`,
    `template_only/`, the payload helper, two of three test modules; GREEN with a
    generated, checked block; kill: add a file without regenerating → exit 2,
    delete a map line → exit 2.
  - **B7.6 rename (I5)** — RED: a five-path hand list that missed `.gitignore`;
    GREEN with one whole-tree `git grep -l` command; kill: restore an explicit
    path list → exit 2.
  - **B7.7 sweep (I5)** — RED: `AGENTS.md` required a "bounded invariant sweep"
    and pointed at §2.8 rule 9 (diff-scoped escalation) with no tool and no
    procedure; GREEN with Part 3 rule 8 + `bin/tw-sweep`; kill: one injected
    broken link turns the command red (exit 2).
  - **B7.8 adoption dry run (I8, preservation)** — executed: shipped set copied
    (tracked minus `README.md`/`template_only/`), placeholders filled in the 16
    files the checklist names, then `bin/tw-sweep` → **exit 0**. The suite in
    that adopted tree is **170 passed, 7 skipped, 2 failed** — both failures are
    in `tests/test_protocol_guards.py` and are **pre-existing at 637da4d**
    (verified by repeating the dry run on a clone of HEAD): B6's
    `test_chain_consistency_committers_and_landing_points` reads the template's
    `README.md`, which adoption does not copy. Recorded, not fixed (B6's file).
  - **B7.9 effort fallback (I5/I7)** — RED: no fallback anywhere; GREEN in §2.8
    rule 8 + checklist step 7; kill: delete the sentence → exit 2.
  - **B7.10 usage (I5)** — RED: `<node>` vs `<target>`, `<message>` vs `<msg>`,
    `[criteria.md]` vs `[criteria-file]`; GREEN: one spelling per command; kill:
    a second spelling → exit 2, an unbalanced bracket → exit 2.
- **The five carried defects:**
  1. The architecture table's theorist row `PASS/FAIL/HEURISTIC` — **already closed at 637da4d**
     (B6 reconciled it to `PASS/FAIL/VOID`; the payload was stale). A pin now
     holds it (`test_carried_theorist_row…`) — RED-first confirms it passes on
     the pre-fix tree, i.e. it was closed, not newly fixed.
  2. Folder map omits `bin/tw-gates` and `template_only/` — **closed** by the
     generated block (both present; every `bin/` wrapper asserted).
  3. Adoption step 1 must exclude `template_only/` — **closed** (tracked-file
     copy recipe, `grep -zvE '^(README\.md|template_only/)'`, modes preserved).
  4. `STATE.md` + `roles/math-reviewer.md` name the math-reviewer as
     `MATH-REVIEW.md` owner — **STATE half closed by an appended corrections
     section** (the owner row is left in place); the **charter half was already correct at
     HEAD** ("the `orchestrator` is the single writer"), so nothing was changed
     there. The payload's claim that the charter still named the math-reviewer
     is stale. `STATE.md` also carries the two R47 link repairs in place.
  5. `AGENTS.md` §2.2 wrapper list — **closed**: `bin/tw-gates` and
     `bin/tw-sweep` added (`bin/tw-review-diff` was already listed), and a pin
     asserts §2.2 names every file in `bin/`.
- **Prerequisites as declared (the requirements section):** `python3` ≥ 3.9, stdlib only;
  `pytest` ≥ 7 (substitutable in step 4); `bash` ≥ 4; `git` ≥ 2.32
  (`commit --only` takes pathspecs); POSIX `grep`, `sed`, `mktemp`, `hostname`,
  `tar`; Linux/macOS directory file descriptors (`O_DIRECTORY`, `O_NOFOLLOW`,
  `dir_fd`) for the archive writer. One interpreter name (`python3`) throughout;
  optional and therefore not required: the process registry, theorist seats, the
  math-reviewer gate.
- **Channel rewrites, flagged:** `workspace/planner/STATE.md` and
  `workspace/planner/BACKLOG.md` are append-only channels. STATE carries an
  **appended** corrections section (the carried item, as instructed) plus two
  in-place dead-link repairs (R47); BACKLOG carries one in-place dead-link
  repair. This is the pre-release exemplar-correction pattern B5 recorded, not an
  edit to a live record — but the landing commit must say so, because the guard
  cannot distinguish the two and will refuse a rewrite that claims to be an append.
- **Negative results / what I could not verify:** (a) the declared `python3`
  minimum of 3.9 is *not* exercised — only 3.12 ran here (the runner is a
  throwaway venv, `pytest` 9.2.0); (b) `pytest` 7 compatibility is asserted by
  the table, not measured; (c) the map check is meaningful only with a VCS
  inventory — in a no-`.git` tree it skips with a named cause rather than
  comparing the map with itself, and the placeholder/rename checks skip in an
  adopted tree (template-side); (d) R47's fourth failure (an unmarked synthetic
  `abc1234..def5678` row in `SPEC.md`) is **not** fixed — it is B8's R35/B8.3,
  and `SPEC.md` is an append-only channel; (e) the B7.8 dry run's two suite
  failures are B6's, pre-existing, and are recorded above rather than repaired.
- **Reservations:** none. The change set is complete and uncommitted.
- **Handoff:** ready for the diff adjudicator. **Nothing was committed and
  nothing was staged** (`git status` shows six modified paths — including this
  log — and six new paths; `harness.md` is another session's untracked file,
  untouched).

Role: worker(deepseek-v4.1-flash)
