#!/usr/bin/env python3
"""Runtime protocol guards for agent-workflow (AGENTS.md §2.8, §2.10, §2.13).

CLI:  python3 tools/protocol_guards.py --guard <name> [options]

Exit codes:
  0 = pass (including not-applicable / inert contexts)
  2 = detected protocol violation (prints a concrete remediation message)

SCOPE — READ THIS FIRST. These guards are WRAPPER-LEVEL ACCIDENT DETECTION.
They catch honest mistakes (a forgotten trailer, a rewritten channel, an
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
    items are REJECTED (exit 2); every accepted use appends one line to
    .tw_guards.log, and a log that cannot be written refuses the bypass
    (exit 2).
  - TW_COMPACTION=1 + TW_COMPACTION_REASON=<text>: exempts `append-only` for a
    witnessed §2.13 compaction of an ELIGIBLE channel only (the list lives in
    `tools/ownership_map.py`); empty reason exits 2; logged to .tw_guards.log.
  - TW_OWNERSHIP=1 + TW_OWNERSHIP_REASON=<text>: exempts an equal-or-lower-rank
    ownership crossing; empty reason exits 2; logged to .tw_guards.log.

Audit log scope: .tw_guards.log is HOST-LOCAL and uncommitted (it is in the
shipped .gitignore). "Logged" therefore means logged on this machine, not
recorded in history — the log survives a session, not a clone.

Shared-path lock file: TW_LOCK_FILE names a host-local, uncommitted claim table
(adoption default: `.tw_lock.tsv` at the repo root) whose lines are
`<role><TAB><repo-relative path>`; a SHARED path listed against another role is
refused. The roles that hold a claim maintain the file (typically the landing
role, reading the other sessions' claims before it commits). A lock file that
cannot be read is a NAMED violation, never "no claim" — an unreadable lock
cannot be shown to be clear.

Snapshot rule (what a guard may judge): the guard must inspect the bytes the
commit will actually record. A plain `git commit` records the index, so guards
read `git diff --cached`. A scoped `git commit --only -- <paths>` records the
WORKING-TREE bytes of those paths, so `--paths-file` puts both `append-only`
and `packet-hash` on the working-tree snapshot of the claimed paths.

Claim file: one path per line, blank lines and `#` comments ignored.
`read_claim` is the ONE parser — every guard uses it, and
`--guard staged-scope --emit-claim` prints its result NUL-separated so
`bin/tw-commit` builds `--only` from that exact list instead of re-reading the
file in another language.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys

OK, VIOLATION = 0, 2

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


def _load_ownership_map():
    """Import tools/ownership_map.py lazily where map rules are consulted."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import ownership_map  # noqa: E402
    return ownership_map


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


def read_claim(paths_file: str) -> tuple[list[str], str | None]:
    """THE single claim-file parser (R02) — used by every guard and by the
    wrapper's `--emit-claim`.

    Returns (paths, error). One non-comment trimmed line per path; blank lines
    and `#` comments are ignored; a final line without a trailing newline is a
    path like any other; an empty parse is an error naming the file, because an
    empty claim in scoped mode would otherwise widen into a whole-index commit.
    """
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
        return [], (
            f"paths file {paths_file!r} parsed to 0 path(s) "
            "(empty, or comments only) -- refusing a scoped commit with an "
            "empty claim (fail-closed)"
        )
    return claimed, None


def guard_ping(args) -> int:
    """Wiring smoke test: proves the module is reachable from bin/*."""
    return _pass("ping", "wiring smoke")


def guard_commit_trailer(args) -> int:
    """Trailer parser (AGENTS.md §2.5, §2.10 rule 4).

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
            "missing 'Role: <role>(<model>)' line -- add it (§2.10 rule 4)",
        )
    if len(role_lines) > 1:
        return _fail(
            "commit-trailer",
            "ambiguous: multiple Role lines found ("
            + "; ".join(repr(ln) for ln in role_lines)
            + ") -- keep exactly one (§2.10 rule 4)",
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


def _base_rev(repo: str) -> str | None:
    """The revision a scoped commit diffs against: HEAD, or the empty tree.

    An unborn branch has no HEAD; the empty tree makes `git diff <base>` legal
    without touching the index, so a first commit is still judged on the bytes
    it will record.
    """
    head = subprocess.run(
        ["git", "rev-parse", "--verify", "-q", "HEAD"],
        cwd=repo, capture_output=True, text=True,
    )
    if head.returncode == 0:
        return "HEAD"
    empty = subprocess.run(
        ["git", "hash-object", "-t", "tree", "--stdin"],
        cwd=repo, input="", capture_output=True, text=True,
    )
    return empty.stdout.strip() if empty.returncode == 0 else None


def _blob_at(repo: str, rev: str, path: str) -> bytes | None:
    """Return the bytes of `path` at `rev`, or None when it does not exist there.

    `rev=""` addresses the INDEX (`git show :<path>`).
    """
    proc = subprocess.run(
        ["git", "show", f"{rev}:{path}"], cwd=repo, capture_output=True,
    )
    return proc.stdout if proc.returncode == 0 else None


def _channel_rewrites(
    repo: str, targets: list[str] | None = None
) -> tuple[list[tuple[str, str]], str | None]:
    """Return `(path, cause)` for every channel this commit would not extend.

    A channel is append-only in the strict sense: the bytes recorded by the
    commit must have the OLD bytes as an unchanged byte prefix. Counting
    deleted lines is not enough — an insertion between two existing lines has
    no deleted line and is still a rewrite (R06).

    Snapshot rule (module docstring): without `targets` a plain commit records
    the index, so the index bytes are judged. With `targets` the wrapper runs
    `git commit --only -- <paths>`, which records the WORKING-TREE bytes of
    those paths, so the working tree is judged against the base revision (R01)
    — the index is not consulted and is not mutated.

    Rename detection is disabled so that moving a channel away shows both the
    deleted old path and the new one; otherwise `--name-only` reports only the
    destination and the deletion would go unseen.

    Channel membership is single-sourced from `ownership_map.is_append_only_channel`
    (Hazard 1 — no duplicate path list in this file).
    """
    om = _load_ownership_map()
    base = _base_rev(repo)
    if base is None:
        return [], (
            "cannot resolve a base revision (HEAD nor the empty tree) to "
            "judge the snapshot this commit would record"
        )
    cmd = ["git", "diff", "--name-only", "-z", "--no-renames"]
    if targets is None:
        cmd += ["--cached", base]
    else:
        cmd += [base, "--", *targets]
    proc = subprocess.run(cmd, cwd=repo, capture_output=True, text=True)
    if proc.returncode != 0:
        return [], (
            "cannot read the snapshot this commit would record: "
            + (proc.stderr.strip() or f"{' '.join(cmd)} failed")
        )
    out: list[tuple[str, str]] = []
    for path in [p for p in proc.stdout.split("\x00") if p]:
        if not om.is_append_only_channel(path):
            continue
        old = _blob_at(repo, base, path)
        if old is None:
            continue  # a new channel file: there is no prefix to preserve
        if targets is None:
            new = _blob_at(repo, "", path)
        else:
            try:
                with open(os.path.join(repo, path), "rb") as fh:
                    new = fh.read()
            except OSError:
                new = None
        if new is None:
            out.append((path, "deleted"))
        elif not new.startswith(old):
            out.append((path, "bytes are not an unchanged prefix of the old file"))
    return out, None


def guard_append_only(args) -> int:
    """Channels are append-only (§2.8 rule 2); §2.13 compaction is exempt.

    Append-only is judged strictly: the new bytes must have the old bytes as an
    unchanged prefix. An insertion between two existing lines is a rewrite and
    is refused exactly as a deletion is (R06).

    TW_COMPACTION=1 is a CALLER ASSERTION, not a permission grant. When set,
    TW_COMPACTION_REASON must be non-empty (Hazard 8) and the exemption plus
    touched paths are recorded to .tw_guards.log. The hatch reaches ONLY the
    channels `ownership_map.is_compactable` lists: a frozen gate record, the
    process registry, the owner's contract register, a dated archival record
    and the write-once archive stay append-only even under the hatch (R07).
    """
    om = _load_ownership_map()
    targets: list[str] | None = None
    paths_file = getattr(args, "paths_file", None)
    if paths_file:
        targets, err = read_claim(paths_file)
        if err is not None:
            return _fail("append-only", err)

    rewrites, snap_err = _channel_rewrites(args.repo, targets)
    if snap_err is not None:
        return _fail("append-only", snap_err)
    snapshot = ("the working-tree snapshot of the claimed paths" if targets
                else "the staged channels")

    if os.environ.get("TW_COMPACTION") == "1":
        reason = os.environ.get("TW_COMPACTION_REASON", "").strip()
        if not reason:
            return _fail(
                "append-only",
                "TW_COMPACTION=1 set but TW_COMPACTION_REASON is empty -- "
                "a §2.13 exemption must record its reason (Hazard 8)",
            )
        ineligible = [(p, c) for p, c in rewrites if not om.is_compactable(p)]
        if ineligible:
            listing = ", ".join(p for p, _ in ineligible)
            return _fail(
                "append-only",
                f"{listing}: not eligible for the §2.13 compaction hatch in "
                f"{snapshot} -- the hatch reaches only the channels listed in "
                "ownership_map.COMPACTABLE_CHANNELS; frozen gate records, the "
                "process registry, the owner's contract register, dated "
                "archival records and the write-once archive are append-only "
                "without exception, and a corner case here is a protocol "
                "change (planner), never a runtime override",
            )
        touched = ",".join(p for p, _ in rewrites) or "(no rewrites)"
        _log_line(args.repo, f"TW_COMPACTION=1 | {touched} | {reason}")
        return _pass("append-only", "exempt (TW_COMPACTION=1, §2.13; logged)")

    if rewrites:
        listing = ", ".join(f"{p} ({cause})" for p, cause in rewrites)
        return _fail(
            "append-only",
            f"{listing}: channel bytes rewritten in {snapshot} -- channels "
            "grow by append only, so the new file must start with the old "
            "bytes (deleting a line, editing one, or inserting between two "
            "existing lines are all rewrites; §2.8 rule 2). Record a change as "
            "an appended entry, or use TW_COMPACTION=1 with "
            "TW_COMPACTION_REASON for a witnessed §2.13 compaction of an "
            "eligible channel",
        )
    return _pass("append-only", f"no rewrites in {snapshot}")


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
    only when a run reached a test verdict and at least one test failed) must
    exist. The refusal names BOTH reasons the marker can be absent, because
    "the marker is missing" does not by itself mean "no test failed": a usage
    error, a collection error, or an interruption records no failure (pytest
    exits 4/2/3/5 and they are not test failures).
    """
    invocation = args.invocation or ""
    tokens = invocation.split()
    if "--lf" not in tokens and "--last-failed" not in tokens:
        return _pass("lf", "inert (no --lf in invocation)")
    repo = args.repo
    if not os.path.exists(os.path.join(repo, LF_MARKER)):
        return _fail(
            "lf",
            f"'--lf' requested but no recorded failure ({LF_MARKER} absent) -- "
            "either no run has failed yet, or the last run was a usage error, "
            "a collection error, or an interruption (those record no failure). "
            "Establish a baseline failure first (Part 1 step 2), or set "
            f"{BYPASS_ENV}=lf to override",
        )
    return _pass("lf", "recorded failure present")


def _tree_is_gated(repo: str) -> bool:
    """True when `gates/` holds at least one gate file -- the phase expects a packet.

    This is the documented conversion step's OWN predicate (the `bash
    gate-record-to-packet-manifest` block in `gates/GATE_MANIFEST.md` treats a
    tree as gated when `gates/` yields at least one `test_*.py`). It is
    restated here because `guard_packet_hash` must agree with the conversion
    about which outcome an empty packet is; the pin
    `-k packet_hash_empty_refused` holds the two equal, and a rule stated in
    one place cannot drift from itself.
    """
    gates = pathlib.Path(repo) / "gates"
    if not gates.is_dir():
        return False
    return any(gates.rglob("test_*.py"))


def guard_packet_hash(args) -> int:
    """Verify a frozen packet's recorded hashes; INERT when no manifest set.

    Manifest contract: path from TW_PACKET_MANIFEST (repo-relative or absolute;
    unset = inert); schema = JSON array of {path, hash}; hash = sha256 hex
    digest over the bytes the commit will record. Without `--paths-file` that
    is the STAGED/INDEX content (`git show :<path>`); with `--paths-file` the
    wrapper will commit with `--only`, which records the WORKING TREE, so the
    working-tree bytes are hashed (R01 — one snapshot for guard, review and
    landing). Missing path, hash mismatch, or malformed manifest exits 2.
    """
    manifest = os.environ.get("TW_PACKET_MANIFEST")
    if not manifest:
        return _pass("packet-hash", "inert (no TW_PACKET_MANIFEST)")
    targets: list[str] | None = None
    paths_file = getattr(args, "paths_file", None)
    if paths_file:
        targets, err = read_claim(paths_file)
        if err is not None:
            return _fail("packet-hash", err)
    path = manifest if os.path.isabs(manifest) else os.path.join(args.repo, manifest)
    try:
        with open(path, encoding="utf-8") as fh:
            entries = json.load(fh)
    except (OSError, json.JSONDecodeError) as exc:
        return _fail("packet-hash", f"manifest not parseable: {exc}")
    if not isinstance(entries, list):
        return _fail("packet-hash", "manifest must be a JSON array of {path, hash}")
    if not entries:
        # R31's unclosed half (B6a): a hand-written `[]` is not a packet.
        # The conversion refuses an empty record over a gated tree; a manifest
        # written by hand bypasses the conversion, so the guard must refuse the
        # same shape on the same predicate -- otherwise `0 entry(s) verified`
        # reports the empty packet and the inert state as one outcome.
        if _tree_is_gated(args.repo):
            return _fail(
                "packet-hash",
                "packet manifest parsed to 0 entries in a gated phase -- "
                "'inert' is a distinct outcome: gates/ holds at least one "
                "frozen gate, so an empty packet authorises nothing; "
                "regenerate the manifest with the documented conversion in "
                "gates/GATE_MANIFEST.md, or unset TW_PACKET_MANIFEST when no "
                "packet is being authorised",
            )
        return _pass(
            "packet-hash",
            "inert (the manifest is empty and this tree holds no gates -- "
            "nothing to authorise)",
        )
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
        if targets is not None:
            try:
                with open(os.path.join(args.repo, rel), "rb") as fh:
                    blob = fh.read()
            except OSError:
                bad.append(f"{rel} (not in the working tree)")
                continue
        else:
            proc = subprocess.run(
                ["git", "show", f":{rel}"], cwd=args.repo,
                capture_output=True,
            )
            if proc.returncode != 0:
                bad.append(f"{rel} (not in index)")
                continue
            blob = proc.stdout
        got = hashlib.sha256(blob).hexdigest()
        if got != want:
            bad.append(f"{rel} (hash mismatch)")
    if bad:
        return _fail("packet-hash", "frozen-packet check failed: " + "; ".join(bad))
    snapshot = "working tree" if targets is not None else "index"
    return _pass(
        "packet-hash",
        f"{len(entries)} entry(s) verified against the {snapshot}",
    )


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


def guard_ownership(args) -> int:
    """Rank-graded ownership of commit paths (AGENTS.md §2.10 rule 1).

    Checks either the claimed paths (`--paths-file`, when committing with
    `git commit --only`) or all staged paths (`git diff --cached`).
      - The role label must be a REGISTERED seat. An unregistered label is
        refused outright: ranking it 0 would make a typo or an invented role
        indistinguishable from a direct-call gate seat (R05).
      - OWNED paths (`workspace/<role>/**`, `workspace/_archive/**`, and the
        closed protocol list `AGENTS.md`, `roles/`, `tools/`, `bin/`,
        `gates/`): same owner passes; strictly higher rank passes and logs to
        `.tw_guards.log`; equal or lower rank refuses (exit 2) unless
        `TW_OWNERSHIP=1` + non-empty `TW_OWNERSHIP_REASON`.
      - SHARED paths (`workspace/_shared/**`, `.agents/`): writable unless
        claimed by another role in `TW_LOCK_FILE` (one `<role>\\t<path>` per
        line; host-local and uncommitted; an unreadable or unparseable lock
        refuses the path with a named cause rather than reading as "no claim").
      - UNMAPPED paths — everything outside that closed list, which is the
        adopter's own project source — are writable by any registered role.
        That is a stated limit of the map, not an oversight: no template knows
        an adopter's source layout.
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
    if not om.is_registered(role):
        return _fail(
            "ownership",
            f"{role!r} is not a registered role -- the ownership guard "
            "refuses an unknown role label rather than ranking it 0 (an "
            "unregistered label must not inherit a gate seat's precedence); "
            f"registered roles: {', '.join(sorted(om.RANKS))}",
        )
    my_rank = om.rank_of(role)

    paths_file = getattr(args, "paths_file", None)
    if paths_file:
        targets, err = read_claim(paths_file)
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
            except OSError as exc:
                return _fail(
                    "ownership",
                    f"TW_LOCK_FILE {lock!r} cannot be read ({exc}) -- a lock "
                    "that cannot be read cannot be shown to be clear, so the "
                    "SHARED path is refused (fail-closed); fix the path or its "
                    "permissions, or unset TW_LOCK_FILE if there is no claim "
                    "table on this host",
                )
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
    """Validate an explicit path claim for shared-index `--only` commits."""
    paths_file = getattr(args, "paths_file", None)
    if not paths_file:
        return _fail(
            "staged-scope",
            "no --paths-file given (fail-closed: nothing claimed)",
        )
    claimed, err = read_claim(paths_file)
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

    # An unborn branch has no parent revision at all: `git diff HEAD` fails and
    # returns nothing, so every claimed path used to fall through to the phantom
    # list and be reported as a "typo or missing edit". Compare against the empty
    # tree instead, and say which base was used.
    base = "HEAD"
    unborn = subprocess.run(
        ["git", "-C", repo, "rev-parse", "--verify", "--quiet", "HEAD"],
        capture_output=True, text=True,
    ).returncode != 0
    if unborn:
        empty = subprocess.run(
            ["git", "-C", repo, "hash-object", "-t", "tree", os.devnull],
            capture_output=True, text=True,
        )
        if empty.returncode != 0 or not empty.stdout.strip():
            return _fail(
                "staged-scope",
                "no parent commit (unborn branch) and the empty tree cannot be "
                "resolved -- refusing a scoped commit against an unknown base",
            )
        base = empty.stdout.strip()
        print(
            "[guards] note 'staged-scope': no parent commit (unborn branch) -- "
            "the claim is compared against the empty tree",
            file=sys.stderr,
        )

    changed = _changed(base) | _changed("--cached", base)

    half_renames: list[str] = []
    for line in _changed_lines("--cached", base) + _changed_lines(base):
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
        if unborn:
            return _fail(
                "staged-scope",
                "claimed paths with no change against the empty tree (no parent "
                "commit: this branch has no baseline yet): "
                + ", ".join(phantom[:8])
                + (f" (+{len(phantom) - 8} more)" if len(phantom) > 8 else ""),
            )
        return _fail(
            "staged-scope",
            "claimed paths with no change against HEAD (typo or missing edit): "
            + ", ".join(phantom[:8])
            + (f" (+{len(phantom) - 8} more)" if len(phantom) > 8 else ""),
        )

    others = sorted(_changed("--cached", base) - set(claimed))
    if others:
        print(
            f"[guards] note 'staged-scope': {len(others)} path(s) staged by "
            f"another session are NOT part of this commit "
            f"({', '.join(others[:3])}"
            + (" ..." if len(others) > 3 else "")
            + ") -- --only leaves them intact",
            file=sys.stderr,
        )
    note = f"{len(claimed)} claimed path(s), all changed"
    if getattr(args, "emit_claim", False):
        # The wrapper takes its `--only` list from THIS parse and no other, so
        # guard and landing cannot disagree about a final line or a comment
        # (R02). NUL-separated: a path may contain spaces.
        sys.stdout.buffer.write(b"".join(p.encode() + b"\0" for p in claimed))
        sys.stdout.buffer.flush()
        print(
            f"[guards] ok 'staged-scope': {note} (claim emitted)",
            file=sys.stderr,
        )
        return OK
    return _pass("staged-scope", note)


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
    ap.add_argument("--emit-claim", action="store_true",
                    help="staged-scope: print the parsed claim NUL-separated on "
                         "stdout so the wrapper passes that exact list to "
                         "`git commit --only` (R02 — one parser)")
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
        # R03: a bypass is a caller act and must leave a trace. The log is
        # host-local and uncommitted (module docstring), so the claim it
        # supports is "logged locally", not "recorded in history". If it cannot
        # be written, the bypass is refused rather than used unlogged.
        try:
            _log_line(
                args.repo or ".",
                f"BYPASS {BYPASS_ENV}={args.guard} | guard skipped by caller",
            )
        except OSError as exc:
            return _fail(
                args.guard,
                f"{BYPASS_ENV}={args.guard} used but the audit log could not "
                f"be written ({exc}) -- the bypass is refused rather than "
                "used unlogged",
            )
        return OK

    return GUARDS[args.guard](args)


if __name__ == "__main__":
    sys.exit(main())
