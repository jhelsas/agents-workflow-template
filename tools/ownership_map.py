#!/usr/bin/env python3
"""Rank-graded ownership map (AGENTS.md §2.10 rule 1a).

SINGLE SOURCE OF TRUTH for:
  1. RANKS — each role's commit-precedence integer (higher = higher precedence).
  2. OWNED — repo-relative paths and directory prefixes with a single owner.
  3. SHARED — non-critical shared directories (writable by any role unless
     locked via TW_LOCK_FILE).

Everything not listed in OWNED or SHARED is UNMAPPED (writable, fail-open).
`tools/protocol_guards.py` imports this module for the `ownership` guard; no
other file should maintain a duplicate copy (Hazard 1).

Rank rule (§2.10 rule 1a):
  - Same owner -> pass.
  - Strictly higher rank -> pass and log crossing to `.tw_guards.log` (the
    lower-ranked owner notes any disagreement on its channel and escalates to
    the project owner).
  - Equal or lower rank -> refuse (exit 2) unless `TW_OWNERSHIP=1` and a
    non-empty `TW_OWNERSHIP_REASON` are set (logged to `.tw_guards.log`).
  - Unknown committing roles default to rank 0 (fail-closed).
"""
from __future__ import annotations

# Commit-precedence ladder. Rank governs commit-time write precedence, not
# decision authority: direct-call gates (rank 0) return verdicts only and write
# nothing; the orchestrator (rank 7) lands mechanical status/log updates across
# lower-ranked channels without needing a hatch on routine commits, while still
# sitting strictly below owner-only paths (rank 9).
RANKS: dict[str, int] = {
    "plan-reviewer": 0,
    "test-validator": 0,
    "diff-adjudicator": 0,
    "worker": 1,
    "advisor": 2,
    "test-creator": 3,
    "math-reviewer": 4,
    "theorist": 4,
    "planner": 5,
    "orchestrator": 7,
    "owner": 9,
}

# OWNED paths and slash-anchored directory prefixes.
# Adopting projects: add frozen reference trees here as `"reference_pkg/": "owner"`
# so every non-owner commit touching them is refused by the ownership guard.
OWNED: dict[str, str] = {
    # Stable append-only channels (one owner per channel, §2.8 rule 2)
    "SPEC.md": "planner",
    "ADVISOR_NOTES.md": "advisor",
    "docs/REVIEW_LOG.md": "orchestrator",
    "docs/ORCHESTRATOR_LOG.md": "orchestrator",
    "docs/WORKER_LOG.md": "worker",
    "docs/STATE-OF-THE-PROJECT.md": "planner",
    "docs/IDEAS-REVIEWER.md": "test-creator",
    "docs/IDEAS-ADVISOR.md": "advisor",
    "docs/BACKLOG.md": "planner",
    "math/MATH-REVIEW.md": "math-reviewer",
    # Protocol and canonical role definition files
    "AGENTS.md": "planner",
    "roles/orchestrator.md": "orchestrator",
    "roles/planner.md": "planner",
    "roles/test-creator.md": "test-creator",
    "roles/diff-adjudicator.md": "diff-adjudicator",
    "roles/worker.md": "worker",
    "roles/advisor.md": "advisor",
    "roles/math-reviewer.md": "math-reviewer",
    "roles/theorist.md": "theorist",
    # Governed directories (trailing slash enforces prefix-only matching)
    "gates/": "test-creator",
    "docs/theorist/": "theorist",
    "formal/": "planner",
    # Guard tooling and command wrappers (single owner)
    "tools/protocol_guards.py": "planner",
    "tools/ownership_map.py": "planner",
    "bin/tw-commit": "planner",
    "bin/tw-test": "planner",
    "bin/tw-suite": "planner",
    "bin/tw-review-diff": "planner",
}

# SHARED prefixes: writable by any role unless gated by TW_LOCK_FILE.
SHARED: tuple[str, ...] = ("docs/reports/", "docs/specs/", ".agents/")


def classify(path: str) -> str:
    """Classify a repo-relative path: 'owned' | 'shared' | 'unmapped'."""
    p = path.rstrip("/") if path.endswith("/") and len(path) > 1 else path
    if p in OWNED:
        return "owned"
    for prefix in SHARED:
        if p.startswith(prefix) or (p + "/").startswith(prefix):
            return "shared"
    for owned in OWNED:
        if owned.endswith("/") and p.startswith(owned):
            return "owned"
    return "unmapped"


def owner_of(path: str) -> str | None:
    """Return the owning role for an OWNED path, or None for shared/unmapped."""
    p = path.rstrip("/") if path.endswith("/") and len(path) > 1 else path
    if p in OWNED:
        return OWNED[p]
    for owned, role in OWNED.items():
        if owned.endswith("/") and p.startswith(owned):
            return role
    return None


def rank_of(role: str) -> int:
    """Return a role's commit-precedence rank; unknown roles fail closed (0)."""
    return RANKS.get(role, 0)
