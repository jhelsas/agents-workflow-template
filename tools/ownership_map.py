#!/usr/bin/env python3
"""Convention-based rank-graded ownership map (AGENTS.md §2.10 rule 1).

SINGLE SOURCE OF TRUTH for:
  1. RANKS — each role's commit-precedence integer (higher = higher precedence).
  2. Directory convention under `workspace/`:
        - `workspace/<role>/**` -> OWNED by `<role>` (for any role in RANKS,
          including `workspace/owner/**` at rank 9).
        - `workspace/_archive/**` -> OWNED by `owner` (read-only archive).
        - `workspace/_shared/**` -> SHARED (any role; optional `TW_LOCK_FILE`).
  3. Protocol prefixes outside `workspace/` (`OWNED`): EXACTLY `AGENTS.md`,
     `roles/`, `tools/`, `bin/` (all `planner`) and `gates/` (`test-creator`).
     That list is closed and is what the manual states: nothing else at root is
     owned, and an adopter's own source tree stays unmapped and writable. The
     prefixes are owned as prefixes — a new file under `tools/` or `bin/` is
     covered without editing this map — because a list presented as a prefix
     policy is how a policy comes to be wider than its mechanism.
  4. Append-only channel predicate (`is_append_only_channel`), consumed by
     `tools/protocol_guards.py` so channels never drift across two files. The
     guarded set is an exact path list mirroring the manual's channel table
     (§2.8 rule 2) plus two declared subtrees: the write-once payload archive
     and dated archival records.
  5. Compaction-hatch eligibility (`is_compactable`): the *only* channels a
     §2.13 compaction may rewrite. Frozen gate records, the process registry,
     dated archival records and the write-once archive are excluded, so the
     hatch is not a blanket key.
  6. Retired seats (`RETIRED_SEATS`): a seat whose rank entry is RETAINED for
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

# Explicit OWNED paths outside `workspace/<role>/`. This is the whole list; no
# other root path is owned. Adopting projects: pin frozen reference trees here
# as `"reference_pkg/": "owner"`.
OWNED: dict[str, str] = {
    "AGENTS.md": "planner",
    "roles/": "planner",
    "tools/": "planner",
    "bin/": "planner",
    "gates/": "test-creator",
}

# SHARED prefixes: writable by any role unless gated by TW_LOCK_FILE.
SHARED: tuple[str, ...] = ("workspace/_shared/", ".agents/")

# Reserved workspace subdirectories with special ownership semantics.
WORKSPACE_ROOT = "workspace/"
ARCHIVE_PREFIX = "workspace/_archive/"
SHARED_PREFIX = "workspace/_shared/"
#: The write-once payload archive (§2.15a). Every generation is a new file;
#: an existing one is byte-frozen, so the subtree is judged by the
#: append-only predicate (unchanged byte prefix) rather than by ownership
#: alone — a committed generation could otherwise be edited and recommitted.
PAYLOAD_ARCHIVE_PREFIX = "workspace/orchestrator/payload/"
#: Dated archival records: a seat's preserved record directory under the
#: archive root. Its markdown files are never edited (§2.0), so they are
#: guarded and are NOT compaction-eligible.
ARCHIVAL_RECORD_PREFIX = ARCHIVE_PREFIX

#: The subtrees the predicate covers beyond the exact channel paths — each one
#: is a row of the manual's channel table, so the two lists stay comparable.
GUARDED_SUBTREES: tuple[str, ...] = (
    PAYLOAD_ARCHIVE_PREFIX,
    ARCHIVAL_RECORD_PREFIX,
)

# Stateless direct-call gates return verdicts only and never commit directly;
# their workspace verdict directories are owned by `orchestrator` (rank 7) so
# authoring roles (ranks 1-5) cannot tamper with recorded verdicts while the
# orchestrator lands verbatim captures as same-owner. A direct-call seat
# therefore does NOT own the directory its verdicts are filed in.
DIRECT_CALL_SEATS: frozenset[str] = frozenset({
    "plan-reviewer",
    "test-validator",
    "diff-adjudicator",
    "math-reviewer",
})

# Guarded append-only channels — EXACT repo-relative paths, one per row of the
# manual's channel table (§2.8 rule 2). Adding a channel means adding a row
# THERE and a path HERE; a name that appears in no row is a stray, and a row
# that appears here is guarded.
GUARDED_CHANNELS: tuple[str, ...] = (
    "gates/GATE_MANIFEST.md",
    "workspace/math-reviewer/MATH-REVIEW.md",
    "workspace/orchestrator/LOG.md",
    "workspace/orchestrator/REGISTRY.md",
    "workspace/orchestrator/REVIEW_LOG.md",
    "workspace/owner/INVARIANTS.md",
    "workspace/planner/BACKLOG.md",
    "workspace/planner/SPEC.md",
    "workspace/planner/STATE.md",
    "workspace/test-creator/IDEAS.md",
    "workspace/worker/LOG.md",
)

# Rows of the same table that are deliberately NOT byte-guarded, and must be
# labelled as such in the manual rather than called immutable. A guarded
# declaration in prose that no mechanism backs is the defect this map exists
# to prevent.
UNGUARDED_CHANNELS: frozenset[str] = frozenset({
    "workspace/theorist/",   # freeform research area: append by convention
    "workspace/_shared/",    # shared reports: append by convention, not guarded
    "gates/",                # frozen gate trees: write-once artifacts, guarded
                             # by ownership (rank) rather than by bytes
})

# Channels a §2.13 compaction may collapse in place. Everything in
# GUARDED_CHANNELS that is absent here is never compaction-eligible: frozen
# gates, the process registry ("never edited after landing", §2.19), the
# owner's contract register, dated archival records and the write-once archive.
COMPACTABLE_CHANNELS: frozenset[str] = frozenset({
    "workspace/math-reviewer/MATH-REVIEW.md",
    "workspace/orchestrator/LOG.md",
    "workspace/orchestrator/REVIEW_LOG.md",
    "workspace/planner/BACKLOG.md",
    "workspace/planner/SPEC.md",
    "workspace/planner/STATE.md",
    "workspace/test-creator/IDEAS.md",
    "workspace/worker/LOG.md",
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


def is_registered(role: str) -> bool:
    """True iff `role` is a registered seat — an IDENTITY, not merely rank 0.

    A guard must refuse an unregistered role label outright. Ranking an unknown
    label at 0 would make it indistinguishable from a direct-call gate seat and
    let a typo, a stale name, or an invented role commit under an authority
    nobody granted.
    """
    return role in RANKS


def rank_of(role: str) -> int:
    """Return a role's commit-precedence rank; unknown roles fail closed (0).

    Callers that accept a role label from the command line MUST gate on
    `is_registered` first (an unknown label is refused, not ranked 0).
    """
    return RANKS.get(role, 0)


def channel_names() -> frozenset[str]:
    """Basenames of the guarded channels — the manual's table must name each.

    The instrument for the table/predicate equality check: a basename that
    appears in the predicate and nowhere in the manual is a stray, and a
    guarded row whose basename is missing here is an unguarded claim.
    """
    return frozenset(p.rsplit("/", 1)[-1] for p in GUARDED_CHANNELS)


def is_append_only_channel(path: str) -> bool:
    """True if `path` is guarded as append-only (unchanged byte prefix).

    Three sources, all declared above: the exact channel paths of the manual's
    table, every file of the write-once payload archive, and every dated
    archival record (a markdown file inside a preserved record directory), plus
    a retired seat's own preserved record files, which stay guarded by the
    archival pattern (§2.0).
    """
    p = _norm(path)
    if p in GUARDED_CHANNELS:
        return True
    if p.startswith(PAYLOAD_ARCHIVE_PREFIX):
        return len(p) > len(PAYLOAD_ARCHIVE_PREFIX)
    if p.startswith(ARCHIVAL_RECORD_PREFIX):
        parts = p[len(ARCHIVAL_RECORD_PREFIX):].split("/")
        return len(parts) == 2 and parts[1].endswith(".md")
    if p.startswith(WORKSPACE_ROOT):
        parts = p.split("/")
        if len(parts) == 3 and parts[1] in RETIRED_SEATS and parts[2].endswith(".md"):
            return True
    return False


def is_compactable(path: str) -> bool:
    """True if a §2.13 compaction hatch may rewrite `path` in place.

    Eligibility is an explicit list, not "anything the predicate covers": the
    hatch must not reach a frozen gate record, the process registry, the
    owner's contract register, a dated archival record, or the write-once
    archive.
    """
    return _norm(path) in COMPACTABLE_CHANNELS
