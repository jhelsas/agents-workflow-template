# SPEC.md — Milestone Register

> **Owner:** `planner` (`tools/ownership_map.py`). Compiled from the owner's
> goals, `workspace/orchestrator/REVIEW_LOG.md` findings, `workspace/advisor/NOTES.md`, and `workspace/planner/BACKLOG.md`
> graduations. Every compiled round must pass the `plan-reviewer` direct-call
> gate before `test-creator` authors frozen gates under `workspace/test-creator/gates/`
> (`AGENTS.md §2.16`).
>
> **Compaction (`AGENTS.md §2.13`):** Closed rounds collapse into the summary
> table below (one line per round/milestone with verified commit hashes).
> **Open milestones, pending decisions, and the active round stay verbatim.**
> Full history remains in `git log SPEC.md`.

---

## Closed-Round Summary

| Round | Milestones | Commits | Outcome (one line) |
|---|---|---|---|
| 1 | `m001`–`m004` | `abc1234..def5678` | initial baseline & correctness pins; negative finding recorded |

Open items carried forward (no-open-item-lost check): none.

---

## Round {{N}} — {{TITLE}} (ACTIVE)

**Source:** Owner directive (`{{DATE}}`), prior gate verdicts (`workspace/orchestrator/REVIEW_LOG.md`).

**State at compile (`{{DATE}}`):** One concise paragraph citing current test
baseline and committed artifacts (Hazard 2).

**Design thesis:** One concise paragraph naming the exact axis this round
changes and the falsifier for each hypothesis.

### Round Global Rules

1. Follow the gate-before-commit chain (`AGENTS.md §2.16`): `plan-reviewer`
   `PASS` → `test-creator` frozen gate → `test-validator` `PASS` → `worker`
   implementation → `diff-adjudicator` (+ `math-reviewer` if math diff) `PASS`
   → `TW_COMMIT_PATHS` + `bin/tw-commit`.
2. New flags default off with bit-identity and reachability controls
   (Hazards 8, 11); direction-sensitive changes test both directions (Hazard 6).
3. Record negative results with full provenance (Hazard 2).

### Milestone `m001` — {{TITLE}}

**Files:** `{{package}}/{{module}}.py`
**Gate:** `workspace/test-creator/gates/R{{N}}/m001/test_gate.py` (`RED-first`)
**Test:** `bin/tw-test tests/test_{{module}}.py -q`
**Done when:** Frozen gate turns green, controls pass, and `bin/tw-suite` has zero regressions.
**Status:** pending

#### Task 1.1 — {{TITLE}}

**Files:** `{{package}}/{{module}}.py`
**Test:** `bin/tw-test workspace/test-creator/gates/R{{N}}/m001/test_gate.py -q`
**Done when:** Frozen gate passes and existing suite stays green.
**Controls:** Default-off bit-identity pin + reachability probe.
**Markers / veto floors:** {{observable quantity and falsification threshold}}.
**Hazards:** Hazard 1 (single-sourced constant), Hazard 8 (parameter reachability).
**Provenance:** Record script, revision, CLI, config, and output artifact.
**Status:** pending
