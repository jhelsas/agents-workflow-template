#!/usr/bin/env python3
"""Runtime protocol guards for agent-workflow (AGENTS.md §2.8, §2.10, §2.13).

CLI:  python3 tools/protocol_guards.py --guard <name> [options]

Exit codes:
  0 = pass (including not-applicable / inert contexts)
  2 = detected protocol violation (prints a concrete remediation message)

SCOPE — READ THIS FIRST. These guards are WRAPPER-LEVEL ACCIDENT DETECTION.
They catch honest mistakes (a forgotten trailer, a deleted channel line, an
ownership crossing, an `--lf` with no recorded failure, or a shared-index
commit sweep) at the `bin/tw-*` boundary. They are NOT authorization, identity
verification, or model-access control: the caller self-declares its role, so a
guard cannot prove who typed a commit, and a deliberate bypass (editing a
wrapper, invoking git directly, setting an escape hatch) is out of scope
(Hazard 2 — no overclaiming).

Allowed guard names (CLOSED SET):
  ping, commit-trailer, append-only, review-diff, lf, packet-hash,
  ownership, staged-scope.

An unknown guard name exits 2 (Hazard 8 — a typo must not silently pass). A
guard invoked in a context it does not govern is INERT (exit 0).

Escape hatches (documented, validated, logged whenever used):
  - TW_GUARDS_BYPASS=<comma-separated guard names>: unknown/empty/malformed
    items are REJECTED (exit 2).
  - TW_COMPACTION=1 + TW_COMPACTION_REASON=<text>: exempts `append-only` for a
    witnessed §2.13 compaction; empty reason exits 2; logged to .tw_guards.log.
  - TW_OWNERSHIP=1 + TW_OWNERSHIP_REASON=<text>: exempts an equal-or-lower-rank
    ownership crossing; empty reason exits 2; logged to .tw_guards.log.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import os
import re
import subprocess
import sys

OK, VIOLATION = 0, 2

# Stable append-only channels (AGENTS.md §2.8 rule 2). One owner each.
CHANNELS = (
    "SPEC.md",
    "ADVISOR_NOTES.md",
    "docs/REVIEW_LOG.md",
    "docs/ORCHESTRATOR_LOG.md",
    "docs/WORKER_LOG.md",
    "docs/STATE-OF-THE-PROJECT.md",
    "docs/IDEAS-REVIEWER.md",
    "docs/IDEAS-ADVISOR.md",
    "docs/BACKLOG.md",
    "math/MATH-REVIEW.md",
)

ROLE_RE = re.compile(r"^Role:\s*([A-Za-z0-9_.\-]+)\(([^)]+)\)\s*$", re.M)
COAUTHOR_RE = re.compile(
    r"^Co-authored-by:\s*[A-Za-z0-9_.\-]+\s+([A-Za-z0-9_.\-]+)\(([^)]+)\)"
    r"(?:\s*@\s*\S+)?\s*$",
    re.M,
)
PACKET_MARKER = "# review-diff packaging (diff adjudicator input)"
PACKET_DIFF_HEADER = "## git diff"

BYPASS_ENV = "TW_GUARDS_BYPASS"
LF_MARKER = ".tw_last_failure"
GUARDS_LOG = ".tw_guards.log"


def _fail(guard: str, msg: str) -> int:
    print(f"[guards] VIOLATION '{guard}': {msg}", file=sys.stderr)
    return VIOLATION


def _pass(guard: str, msg: str = "") -> int:
    print(f"[guards] ok '{guard}'" + (f": {msg}" if msg else ""))
    return OK


def _log_line(repo: str, text: str) -> None:
    stamp = _dt.datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
    with open(os.path.join(repo, GUARDS_LOG), "a", encoding="utf-8") as fh:
        fh.write(f"{stamp} | {text}\n")


def _bypass_names() -> tuple[set[str], str | None]:
    """Parse TW_GUARDS_BYPASS. Returns (names, error_message_or_None).

    Fail-closed (Hazard 8): only names in the closed GUARDS set are accepted;
    unset -> inert; malformed (empty items or unknown names) -> error.
    """
    raw = os.environ.get(BYPASS_ENV, "")
    if raw == "":
        return set(), None
    names: set[str] = set()
    for item in raw.split(","):
        name = item.strip()
        if not name:
            return set(), (
                f"{BYPASS_ENV} has an empty/malformed item ({raw!r}); "
                "supply a comma-separated list of guard names, or unset it"
            )
        if name not in GUARDS:
            return set(), (
                f"{BYPASS_ENV} names unknown guard {name!r}; allowed: "
                f"{', '.join(sorted(GUARDS))}"
            )
        names.add(name)
    return names, None


def _read_paths_file(paths_file: str) -> tuple[list[str], str | None]:
    """Read non-empty, non-comment repo-relative paths from a claim file."""
    try:
        with open(paths_file, encoding="utf-8") as fh:
            claimed = [
                line.strip()
                for line in fh
                if line.strip() and not line.strip().startswith("#")
            ]
    except OSError as exc:
        return [], f"cannot read paths file {paths_file!r}: {exc}"
    if not claimed:
        return [], f"paths file {paths_file!r} is empty (fail-closed)"
    return claimed, None


def guard_ping(args) -> int:
    """Wiring smoke test: proves the module is reachable from bin/*."""
    return _pass("ping", "wiring smoke")


def guard_commit_trailer(args) -> int:
    """Trailer parser (AGENTS.md §2.5, §2.10 rule 5).

    Requires exactly ONE 'Role: <role>(<model>)' line in the message body and
    a matching 'Co-authored-by: <host> <role>(<model>)[ @ <machine>]' trailer.
    If --role is given, the declared role must match both. Passing both
    --message and --message-file is refused (no silent precedence).
    """
    if args.message and args.message_file:
        return _fail(
            "commit-trailer",
            "--message and --message-file are both set -- refusing to guess "
            "precedence (Hazard 11: a silent override is a documented flag "
            "that never takes effect); pass exactly one",
        )
    msg = args.message or ""
    if args.message_file:
        try:
            with open(args.message_file, encoding="utf-8") as fh:
                msg = fh.read()
        except OSError as exc:
            return _fail(
                "commit-trailer", f"cannot read --message-file: {exc}"
            )
    if not msg:
        return _fail("commit-trailer", "no commit message supplied")
    role_lines = [
        ln for ln in msg.splitlines()
        if ln.startswith("Role:") and ROLE_RE.match(ln)
    ]
    if not role_lines:
        return _fail(
            "commit-trailer",
            "missing 'Role: <role>(<model>)' line -- add it (§2.10 rule 5)",
        )
    if len(role_lines) > 1:
        return _fail(
            "commit-trailer",
            "ambiguous: multiple Role lines found ("
            + "; ".join(repr(ln) for ln in role_lines)
            + ") -- keep exactly one (§2.10 rule 5)",
        )
    roles = ROLE_RE.findall(msg)
    role, model = roles[0]
    coa = COAUTHOR_RE.findall(msg)
    if not coa:
        return _fail(
            "commit-trailer",
            "missing 'Co-authored-by: <host> <role>(<model>)' trailer -- "
            "commit via bin/tw-commit (§2.5)",
        )
    if coa[0] != (role, model):
        return _fail(
            "commit-trailer",
            f"Role line '{role}({model})' disagrees with trailer "
            f"'{coa[0][0]}({coa[0][1]})' -- both must name the same role(model)",
        )
    if args.role:
        declared = args.role.strip()
        if f"{role}({model})" != declared:
            return _fail(
                "commit-trailer",
                f"Role line says '{role}({model})' but bin/tw-commit role is "
                f"'{declared}'",
            )
    return _pass("commit-trailer", f"role={role}({model})")


def _staged_channel_deletions(repo: str) -> list[tuple[str, str]]:
    out = []
    for ch in CHANNELS:
        proc = subprocess.run(
            ["git", "diff", "--cached", "--numstat", "--", ch],
            cwd=repo, capture_output=True, text=True,
        )
        for line in proc.stdout.splitlines():
            parts = line.split("\t")
            if len(parts) < 3:
                continue
            _added, deleted, path = parts[0], parts[1], parts[2]
            if deleted not in ("0", "-"):
                out.append((path, deleted))
    return out


def guard_append_only(args) -> int:
    """Channels are append-only (§2.8 rule 2); §2.13 compaction is exempt.

    TW_COMPACTION=1 is a CALLER ASSERTION, not a permission grant. When set,
    TW_COMPACTION_REASON must be non-empty (Hazard 8) and the exemption plus
    touched paths are recorded to .tw_guards.log.
    """
    if os.environ.get("TW_COMPACTION") == "1":
        reason = os.environ.get("TW_COMPACTION_REASON", "").strip()
        if not reason:
            return _fail(
                "append-only",
                "TW_COMPACTION=1 set but TW_COMPACTION_REASON is empty -- "
                "a §2.13 exemption must record its reason (Hazard 8)",
            )
        touched = ",".join(
            p for p, _ in _staged_channel_deletions(args.repo)
        ) or "(no deletions)"
        _log_line(args.repo, f"TW_COMPACTION=1 | {touched} | {reason}")
        return _pass("append-only", "exempt (TW_COMPACTION=1, §2.13; logged)")
    bad = _staged_channel_deletions(args.repo)
    if bad:
        listing = ", ".join(f"{p} (-{d})" for p, d in bad)
        return _fail(
            "append-only",
            f"{listing}: channel lines deleted/rewritten -- channels are "
            "append-only (§2.8 rule 2); use TW_COMPACTION=1 with "
            "TW_COMPACTION_REASON for a witnessed §2.13 compaction",
        )
    return _pass("append-only", "no deletions in staged channels")


def guard_review_diff(args) -> int:
    """Enforce the diff-only boundary at PACKAGING time.

    Validates that the adjudication input is a packet produced by
    `bin/tw-review-diff` (diff + acceptance criteria only) by checking its
    packet header. No content sniffing is performed.
    """
    if not args.review_input:
        return _fail("review-diff", "--review-input <file> required")
    with open(args.review_input, encoding="utf-8") as fh:
        text = fh.read()
    if PACKET_MARKER not in text or PACKET_DIFF_HEADER not in text:
        return _fail(
            "review-diff",
            "input is not a packaged review (diff + criteria only) -- do not "
            "hand the diff adjudicator a codebase dump; produce it with "
            "bin/tw-review-diff",
        )
    return _pass("review-diff", "diff + criteria only")


def guard_lf(args) -> int:
    """Gate pytest --lf on a recorded failure (AGENTS.md Part 1 step 4).

    INERT (exit 0) when the invocation does not request --lf / --last-failed.
    When requested, a failure marker (.tw_last_failure, written by bin/tw-test
    on a failing run and cleared on a passing run) must exist.
    """
    invocation = args.invocation or ""
    tokens = invocation.split()
    if "--lf" not in tokens and "--last-failed" not in tokens:
        return _pass("lf", "inert (no --lf in invocation)")
    repo = args.repo
    if not os.path.exists(os.path.join(repo, LF_MARKER)):
        return _fail(
            "lf",
            f"'--lf' requested but no recorded failure ({LF_MARKER} absent) "
            "-- establish a baseline failure first (Part 1 step 2), or set "
            f"{BYPASS_ENV}=lf to override",
        )
    return _pass("lf", "recorded failure present")


def guard_packet_hash(args) -> int:
    """Verify a frozen packet's recorded hashes; INERT when no manifest set.

    Manifest contract: path from TW_PACKET_MANIFEST (repo-relative or absolute;
    unset = inert); schema = JSON array of {path, hash}; hash = sha256 hex
    digest over the STAGED/INDEX content (`git show :<path>`), not the working
    tree. Missing path, hash mismatch, or malformed manifest exits 2.
    """
    manifest = os.environ.get("TW_PACKET_MANIFEST")
    if not manifest:
        return _pass("packet-hash", "inert (no TW_PACKET_MANIFEST)")
    path = manifest if os.path.isabs(manifest) else os.path.join(args.repo, manifest)
    try:
        with open(path, encoding="utf-8") as fh:
            entries = json.load(fh)
    except (OSError, json.JSONDecodeError) as exc:
        return _fail("packet-hash", f"manifest not parseable: {exc}")
    if not isinstance(entries, list):
        return _fail("packet-hash", "manifest must be a JSON array of {path, hash}")
    bad = []
    for i, entry in enumerate(entries):
        if (not isinstance(entry, dict) or set(entry) != {"path", "hash"}
                or not isinstance(entry["path"], str)
                or not isinstance(entry["hash"], str)):
            return _fail(
                "packet-hash",
                f"entry {i} must be exactly {{path, hash}} with string values",
            )
        rel = entry["path"]
        want = entry["hash"]
        if not re.fullmatch(r"[0-9a-f]{64}", want):
            return _fail("packet-hash", f"entry {i} ({rel}) hash is not sha256 hex")
        proc = subprocess.run(
            ["git", "show", f":{rel}"], cwd=args.repo,
            capture_output=True,
        )
        if proc.returncode != 0:
            bad.append(f"{rel} (not in index)")
            continue
        got = hashlib.sha256(proc.stdout).hexdigest()
        if got != want:
            bad.append(f"{rel} (hash mismatch)")
    if bad:
        return _fail("packet-hash", "frozen-packet check failed: " + "; ".join(bad))
    return _pass("packet-hash", f"{len(entries)} entry(s) verified against the index")


def _staged_paths(repo: str) -> list[str]:
    """Return the staged (index) file set — what a plain commit would record."""
    proc = subprocess.run(
        ["git", "diff", "--cached", "--name-only", "-z"],
        cwd=repo, capture_output=True, text=True,
    )
    return [p for p in proc.stdout.split("\x00") if p]


def _role_name(role_arg: str) -> str:
    """Strip the '(model)' suffix: 'planner(model-a)' -> 'planner'."""
    return role_arg.split("(", 1)[0].strip()


def _own_listing(seq: list[tuple[str, str]]) -> str:
    return ", ".join(f"{p} (owner {o})" for p, o in seq)


def _load_ownership_map():
    """Import tools/ownership_map.py lazily from guard_ownership only.

    Deferred so standalone test copies of protocol_guards.py that exercise
    unrelated guards do not require ownership_map.py in their import path,
    while guard_ownership fails loudly if the map is missing.
    """
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import ownership_map  # noqa: E402
    return ownership_map


def guard_ownership(args) -> int:
    """Rank-graded ownership of commit paths (AGENTS.md §2.10 rule 1a).

    Checks either the claimed paths (`--paths-file`, when committing with
    `git commit --only`) or all staged paths (`git diff --cached`).
      - OWNED paths: same owner passes; strictly higher rank passes and logs
        to `.tw_guards.log`; equal or lower rank refuses (exit 2) unless
        `TW_OWNERSHIP=1` + non-empty `TW_OWNERSHIP_REASON` (logged).
      - SHARED paths: writable unless claimed by another role in `TW_LOCK_FILE`
        (tab-separated `<role>\\t<path>` lines).
      - UNMAPPED paths: writable (fail-open).
    """
    role_arg = (args.role or "").strip()
    if not role_arg:
        return _fail(
            "ownership",
            "--role is required for the ownership guard -- commit via "
            "bin/tw-commit, which passes its role argument through",
        )
    role = _role_name(role_arg)
    om = _load_ownership_map()
    my_rank = om.rank_of(role)

    paths_file = getattr(args, "paths_file", None)
    if paths_file:
        targets, err = _read_paths_file(paths_file)
        if err is not None:
            return _fail("ownership", err)
    else:
        targets = _staged_paths(args.repo)

    refused: list[tuple[str, str]] = []
    crossings: list[tuple[str, str]] = []
    lock_used = False
    for path in targets:
        cls = om.classify(path)
        if cls == "owned":
            owner = om.owner_of(path)
            if owner == role:
                continue
            if om.rank_of(owner) < my_rank:
                crossings.append((path, owner))
            else:
                refused.append((path, owner))
        elif cls == "shared":
            lock = os.environ.get("TW_LOCK_FILE", "").strip()
            if not lock:
                continue
            lock_used = True
            lp = lock if os.path.isabs(lock) else os.path.join(args.repo, lock)
            try:
                with open(lp, encoding="utf-8") as fh:
                    claims = [ln.rstrip("\n").split("\t") for ln in fh]
            except OSError:
                continue
            for parts in claims:
                if (len(parts) == 2 and parts[1] == path
                        and parts[0].strip() != role):
                    refused.append(
                        (path, f"{parts[0].strip()} (TW_LOCK_FILE claim)")
                    )

    if crossings:
        _log_line(
            args.repo,
            f"TW_OWNERSHIP rank-above | {role_arg} -> "
            f"{_own_listing(crossings)} | rank down accepts, notes any "
            "disagreement on its own channel, escalates to the owner",
        )
    if refused and os.environ.get("TW_OWNERSHIP") == "1":
        reason = os.environ.get("TW_OWNERSHIP_REASON", "").strip()
        if not reason:
            return _fail(
                "ownership",
                "TW_OWNERSHIP=1 set but TW_OWNERSHIP_REASON is empty -- "
                "an ownership crossing must record its reason (Hazard 8)",
            )
        _log_line(
            args.repo,
            f"TW_OWNERSHIP=1 | {role_arg} -> {_own_listing(refused)} | {reason}",
        )
        return _pass(
            "ownership",
            f"hatch (TW_OWNERSHIP=1, logged): {_own_listing(refused)}",
        )
    if refused:
        return _fail(
            "ownership",
            f"{_own_listing(refused)}: equal-or-lower-rank ownership "
            "crossing -- a role may commit another role's OWNED file only "
            "from a strictly higher rank (§2.10 rule 1a); the owner-authorized "
            "hatch is TW_OWNERSHIP=1 + TW_OWNERSHIP_REASON",
        )
    if crossings:
        return _pass(
            "ownership",
            f"rank-above crossing(s) logged: {_own_listing(crossings)}",
        )
    note = f"{len(targets)} path(s) checked"
    if lock_used:
        note += " (TW_LOCK_FILE consulted)"
    return _pass("ownership", note)


def guard_staged_scope(args) -> int:
    """Validate an explicit path claim for shared-index `--only` commits.

    In a tree shared by multiple concurrent sessions, a plain `git commit`
    sweeps every path staged in the shared index. Pairing this guard with
    `git commit --only -- <claimed paths>` makes sweeping structurally
    impossible without unstaging another session's work:
      - `--paths-file` must exist and list at least one path (fail-closed).
      - Every claimed path must have a real change against HEAD (prevents
        typos or phantom no-op claims).
      - If a rename/copy is touched, both source and destination must be
        claimed (otherwise `--only` turns a move into a copy).
      - Unclaimed staged paths are reported as an informational note and left
        untouched.
    """
    paths_file = getattr(args, "paths_file", None)
    if not paths_file:
        return _fail(
            "staged-scope",
            "no --paths-file given (fail-closed: nothing claimed)",
        )
    claimed, err = _read_paths_file(paths_file)
    if err is not None:
        return _fail("staged-scope", err)

    repo = getattr(args, "repo", ".")

    def _changed_lines(*extra: str) -> list[str]:
        proc = subprocess.run(
            ["git", "-C", repo, "diff", "--name-status", "--find-renames", *extra],
            capture_output=True, text=True,
        )
        return proc.stdout.splitlines() if proc.returncode == 0 else []

    def _changed(*extra: str) -> set[str]:
        out: set[str] = set()
        for line in _changed_lines(*extra):
            parts = line.split("\t")
            if len(parts) >= 2:
                out.update(parts[1:])
        return out

    changed = _changed("HEAD") | _changed("--cached", "HEAD")

    half_renames: list[str] = []
    for line in _changed_lines("--cached", "HEAD") + _changed_lines("HEAD"):
        parts = line.split("\t")
        if len(parts) >= 3 and parts[0][:1] in {"R", "C"}:
            src, dst = parts[1], parts[2]
            if (src in claimed) != (dst in claimed):
                half_renames.append(f"{src}->{dst}")
    if half_renames:
        return _fail(
            "staged-scope",
            "a rename/copy is claimed on ONE side only, which `--only` would "
            "commit as a copy instead of a move: "
            + ", ".join(sorted(set(half_renames))[:6]),
        )

    phantom = [path for path in claimed if path not in changed]
    if phantom:
        return _fail(
            "staged-scope",
            "claimed paths with no change against HEAD (typo or missing edit): "
            + ", ".join(phantom[:8])
            + (f" (+{len(phantom) - 8} more)" if len(phantom) > 8 else ""),
        )

    others = sorted(_changed("--cached", "HEAD") - set(claimed))
    if others:
        print(
            f"[guards] note 'staged-scope': {len(others)} path(s) staged by "
            f"another session are NOT part of this commit "
            f"({', '.join(others[:3])}"
            + (" ..." if len(others) > 3 else "")
            + ") -- --only leaves them intact",
            file=sys.stderr,
        )
    return _pass("staged-scope", f"{len(claimed)} claimed path(s), all changed")


# NOTE: a 'planner_no_execute' substring guard is intentionally DROPPED:
# asserting a substring of planner output proves nothing about execution and
# risks blocking legitimate output formats (Hazard 11).
GUARDS = {
    "ping": guard_ping,
    "commit-trailer": guard_commit_trailer,
    "append-only": guard_append_only,
    "review-diff": guard_review_diff,
    "lf": guard_lf,
    "packet-hash": guard_packet_hash,
    "ownership": guard_ownership,
    "staged-scope": guard_staged_scope,
}


def main(argv=None) -> int:
    """Dispatch one named guard; fail closed on an unknown name."""
    ap = argparse.ArgumentParser(description="agent-workflow runtime protocol guards")
    ap.add_argument("--guard", required=True)
    ap.add_argument("--repo", default=".")
    ap.add_argument("--role", default="")
    ap.add_argument("--message", default=None)
    ap.add_argument("--message-file", default=None)
    ap.add_argument("--review-input", default=None)
    ap.add_argument("--invocation", default=None)
    ap.add_argument("--paths-file", default=None)
    args, _ = ap.parse_known_args(argv)

    if args.guard not in GUARDS:
        return _fail(
            args.guard,
            f"unknown guard name {args.guard!r}; allowed: "
            f"{', '.join(sorted(GUARDS))}",
        )

    names, err = _bypass_names()
    if err is not None:
        return _fail(args.guard, err)
    if args.guard in names:
        print(
            f"[guards] BYPASS: guard '{args.guard}' skipped via {BYPASS_ENV}",
            file=sys.stderr,
        )
        return OK

    return GUARDS[args.guard](args)


if __name__ == "__main__":
    sys.exit(main())
