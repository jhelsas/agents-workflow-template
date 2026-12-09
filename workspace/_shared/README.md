# Shared Harness Artifacts (`workspace/_shared/`)

Classified `SHARED` by `tools/ownership_map.py` (writable by any role unless
locked via `TW_LOCK_FILE`). Store immutable cross-role reports under `reports/`.
Stateless gate verdicts live in their own orchestrator-owned role directories
(`workspace/{plan-reviewer,test-validator,diff-adjudicator,math-reviewer}/`).
