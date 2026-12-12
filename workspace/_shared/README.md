# Shared Harness Artifacts (`workspace/_shared/`)

Classified `SHARED` by `tools/ownership_map.py` (writable by any role unless
locked via `TW_LOCK_FILE`). Store immutable cross-role reports under `reports/`.
No verdict is filed here: a stateless gate's verdict lives in exactly one place,
its own orchestrator-owned seat directory
(`workspace/{plan-reviewer,test-validator,diff-adjudicator,math-reviewer,theorist}/`),
and `workspace/orchestrator/REVIEW_LOG.md` is its mechanical index (§2.17).
