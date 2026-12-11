#!/usr/bin/env python3
"""Convention-based rank-graded ownership map (AGENTS.md §2.10 rule 1a).

SINGLE SOURCE OF TRUTH for:
  1. RANKS — each role's commit-precedence integer (higher = higher precedence).
  2. Directory convention under `workspace/`:
       - `workspace/<role>/**` -> OWNED by `<role>` (for any role in RANKS,
         including `workspace/owner/**` at rank 9).
       - `workspace/_archive/**` -> OWNED by `owner` (read-only archive).
       - `workspace/_shared/**` -> SHARED (any role; optional `TW_LOCK_FILE`).
  3. Protocol & charter paths (`OWNED`) outside `workspace/`:
       - `AGENTS.md`, `roles/`, `tools/`, `bin/` are `planner`-owned so no
         lower-rank role can edit its own charter or weaken protocol tooling.
  4. Append-only channel predicate (`is_append_only_channel`), consumed by
     `tools/protocol_guards.py` so channels never drift across two files.
  5. Retired seats (`RETIRED_SEATS`): a seat whose rank entry is RETAINED for
     ownership and append-only-guard reasons, but which is never staffed
     (§2.0 archival pattern).

Harness-detachability invariant:
  Deleting `workspace/` must leave all production code, permanent `tests/`,
  and user-facing project documentation intact; only harness coordination
  state lives under `workspace/`.
"""
from __future__ import annotations

# Commit-precedence ladder (commit write precedence, not decision authority).
# Direct-call gates (rank 0) return verdicts only; orchestrator (rank 7) lands
# mechanical status/log updates across lower-ranked roles while sitting below
# owner-only paths (rank 9).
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

# Retired seats: rank RETAINED, seat NOT staffed (§2.0 archival pattern).
# Retiring a seat never removes its rank entry. Removal would re-home the
# seat's `workspace/<role>/` directory to the convention fallback (unknown
# subdirectories resolve to `planner`) and would drop the directory's
# append-only guard, which is keyed on the registered owner. The retired rank
# is never reused, and the seat's channels stay a dated record — cited, never
# appended to.
RETIRED_SEATS: frozenset[str] = frozenset({
    "advisor",
})

# Explicit OWNED paths outside `workspace/<role>/` (protocol, charters,
# permanent frozen gates, wrappers, and optional owner-frozen baselines).
# Adopting projects: pin frozen reference trees here as `"reference_pkg/": "owner"`.
OWNED: dict[str, str] = {
    "AGENTS.md": "planner",
    "roles/": "planner",
    "gates/": "test-creator",
    "tools/protocol_guards.py": "planner",
    "tools/ownership_map.py": "planner",
    "bin/tw-commit": "planner",
    "bin/tw-test": "planner",
    "bin/tw-suite": "planner",
    "bin/tw-review-diff": "planner",
}

# SHARED prefixes: writable by any role unless gated by TW_LOCK_FILE.
SHARED: tuple[str, ...] = ("workspace/_shared/", ".agents/")

# Reserved workspace subdirectories with special ownership semantics.
WORKSPACE_ROOT = "workspace/"
ARCHIVE_PREFIX = "workspace/_archive/"
SHARED_PREFIX = "workspace/_shared/"

# Stateless direct-call gates return verdicts only and never commit directly;
# their workspace verdict directories are owned by `orchestrator` (rank 7) so
# authoring roles (ranks 1-5) cannot tamper with recorded verdicts while the
# orchestrator lands verbatim captures as same-owner.
DIRECT_CALL_SEATS: frozenset[str] = frozenset({
    "plan-reviewer",
    "test-validator",
    "diff-adjudicator",
    "math-reviewer",
})

# Top-level append-only channel filenames under `workspace/<role>/`, plus
# specific nested append-only manifests. Single-sourced here for guard_append_only.
APPEND_ONLY_NAMES: frozenset[str] = frozenset({
    "SPEC.md",
    "STATE.md",
    "BACKLOG.md",
    "INVARIANTS.md",
    "LOG.md",
    "REVIEW_LOG.md",
    "REGISTRAR.md",
    "NOTES.md",
    "IDEAS.md",
    "MATH-REVIEW.md",
})
APPEND_ONLY_EXACT: frozenset[str] = frozenset({
    "gates/GATE_MANIFEST.md",
})


def _norm(path: str) -> str:
    return path.rstrip("/") if path.endswith("/") and len(path) > 1 else path


def _workspace_owner(p: str) -> str | None:
    """Resolve `workspace/<segment>/...` ownership by directory convention."""
    if not p.startswith(WORKSPACE_ROOT):
        return None
    if p == "workspace":
        return "planner"
    rest = p[len(WORKSPACE_ROOT):]
    segment = rest.split("/", 1)[0]
    if segment == "_shared":
        return None
    if segment == "_archive":
        return "owner"
    if segment in DIRECT_CALL_SEATS:
        return "orchestrator"
    if segment in RETIRED_SEATS:
        # A retired seat resolves to its retired owner exactly as a live seat
        # does: the registered owner keeps the directory's append-only guard and
        # prevents re-homing to the convention fallback (§2.0).
        return segment
    if segment in RANKS:
        return segment
    # Unknown subdirectory under workspace/ fails closed to planner-owned.
    return "planner"


def classify(path: str) -> str:
    """Classify a repo-relative path: 'owned' | 'shared' | 'unmapped'."""
    p = _norm(path)
    if p in OWNED:
        return "owned"
    for prefix in SHARED:
        if p.startswith(prefix) or (p + "/").startswith(prefix):
            return "shared"
    if p.startswith(WORKSPACE_ROOT) or p == "workspace":
        return "owned"
    for owned in OWNED:
        if owned.endswith("/") and p.startswith(owned):
            return "owned"
    return "unmapped"


def owner_of(path: str) -> str | None:
    """Return the owning role for an OWNED path, or None for shared/unmapped."""
    p = _norm(path)
    if p in OWNED:
        return OWNED[p]
    for prefix in SHARED:
        if p.startswith(prefix) or (p + "/").startswith(prefix):
            return None
    if p.startswith(WORKSPACE_ROOT) or p == "workspace":
        return _workspace_owner(p)
    for owned, role in OWNED.items():
        if owned.endswith("/") and p.startswith(owned):
            return role
    return None


def rank_of(role: str) -> int:
    """Return a role's commit-precedence rank; unknown roles fail closed (0)."""
    return RANKS.get(role, 0)


def is_append_only_channel(path: str) -> bool:
    """True if `path` is a governed append-only channel under `workspace/`."""
    p = _norm(path)
    if p in APPEND_ONLY_EXACT:
        return True
    if not p.startswith(WORKSPACE_ROOT):
        return False
    parts = p.split("/")
    # Direct child of `workspace/<role>/<filename>` for any live role.
    if len(parts) == 3 and parts[1] in RANKS and parts[2] in APPEND_ONLY_NAMES:
        return True
    return False
