#!/usr/bin/env python3
"""Canonical archive writer for delegation payloads (§2.15a, the archive half).

WHY THIS LIVES INSIDE THE COORDINATION LAYER. The live-copy helper
(`tools/payload_helper.py`) is a root file, and §2.0 forbids anything outside the
coordination layer from importing, opening, or depending on anything inside it.
A root helper that wrote this archive would break the deletion invariant (delete
the layer and the tool breaks). So the archive writer is a layer-internal script:
it READS the root live copy and WRITES only inside its owner's subtree. That
direction is the permitted one, and no root file gains a dependency on the layer.

USAGE
    python3 workspace/orchestrator/archive_payload.py archive \\
        --agent-id ID [--session S] [--generation N] [--repo .]

Reads `.agents/payloads/<ID>.md` (the live copy), refuses a session/generation
mismatch exactly as the helper's `consume` refuses one, and exclusive-creates
`workspace/orchestrator/payload/<ID>/gen-NN-<session>.md`.

EXIT CODES: 0 = archived; 2 = fail-closed (absent live copy, malformed
frontmatter, conditioned mismatch, invalid id, or the generation already exists —
the archived bytes are never touched).

The archive is write-once by construction, and the create is performed RELATIVE
TO AN OPEN DIRECTORY DESCRIPTOR (`O_CREAT|O_EXCL`, `dir_fd=`) so that no path is
re-resolved between validation and the write. A path that is validated and then
re-resolved is a race an attacker can win; opening the owner directory once, with
`O_NOFOLLOW|O_DIRECTORY` and a checked capability set, closes it. There is no
repair, overwrite, or delete mode: an archived payload is history. `<agent-id>` is
the delegate's role directory name and the generation renders `gen-NN`,
zero-padded to two digits.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys

OK, VIOLATION = 0, 2
ARCHIVE_ROOT = os.path.join("workspace", "orchestrator", "payload")
LIVE_DIR = os.path.join(".agents", "payloads")
#: An agent id becomes a DIRECTORY name under the archive root, so it is one
#: ordinary segment: letters, digits, `_`, `-` and single interior dots. `.` and
#: `..` are refused explicitly, and so is any `..` anywhere in the id — the
#: permissive `^[A-Za-z0-9_.-]+$` accepted both, and a containment check
#: measured against a root that already included the id then called the escape
#: safe (R11). `tools/payload_helper.py` states the same rule; the writer, the
#: checker and the helper must agree, or a payload is created that can never be
#: archived (or is archived outside its owner's subtree).
AGENT_ID_RE = re.compile(r"^(?!\.\.?$)(?!.*\.\.)[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*$")
#: A session id becomes a PATH COMPONENT in the archive filename, so it is
#: validated as strictly as the agent id. Single-sourced here and imported by
#: check_archive_payload.py: two validators with two different rules is how a
#: checker and a writer come to disagree. `fullmatch` is used deliberately: `$`
#: would accept a trailing newline.
SESSION_RE = re.compile(r"[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*")
FENCE_RE = re.compile(r"^---\n(.*?)\n---\n", re.S)


def agent_id_ok(agent_id) -> bool:
    """A safe agent id: one segment, no `.`, no `..`, no leading/trailing dot."""
    if not isinstance(agent_id, str) or len(agent_id) > 64:
        return False
    return bool(AGENT_ID_RE.fullmatch(agent_id))


def session_ok(session) -> bool:
    """A safe session id: a string of alnum/`_`/`-` groups joined by single dots.

    Rejects empty strings, leading or trailing dots, any `..`, and — because it is
    a path component — everything a separator could smuggle.
    """
    if not isinstance(session, str) or len(session) > 128:
        return False
    if session in (".", ".."):
        return False
    return bool(SESSION_RE.fullmatch(session))


def generation_ok(generation) -> bool:
    """A generation is a real `int` >= 1 — not a bool, not a float, not a string.

    `True == 1` and `1.0 == 1` in Python, so an equality check would accept both
    and let a writer archive a value the checker then refuses.
    """
    return type(generation) is int and generation >= 1


def _is_link_free(path: str, stop: str) -> bool:
    """True iff no component from ``stop`` down to ``path`` is a symlink (inclusive).

    A regex-validated component can still be a symlink planted on disk: containing
    the destination within the archive ROOT would pass while the write lands in
    another owner's directory, so every component — **including the owner
    directory itself** — is tested, and the walk stops only after the owner root
    has been examined.
    """
    stop_abs = os.path.abspath(stop)
    probe = os.path.abspath(path)
    while True:
        if os.path.islink(probe):
            return False
        if probe == stop_abs:
            return True
        parent = os.path.dirname(probe)
        if parent == probe:
            return True
        probe = parent


def safe_dest(dest: str, owner_root: str) -> bool:
    """True iff ``dest`` resolves inside the OWNER's subtree and crosses no symlink."""
    real_owner = os.path.realpath(owner_root)
    real_dest = os.path.realpath(dest)
    literal_ok = (os.path.normpath(os.path.abspath(dest))
                  .startswith(os.path.normpath(os.path.abspath(owner_root)) + os.sep))
    inside = real_dest == real_owner or real_dest.startswith(real_owner + os.sep)
    return literal_ok and inside and _is_link_free(dest, owner_root)


def _fail(cause: str) -> int:
    """Fail-closed: name the concrete cause; never fall back to a guess."""
    print(
        f"[archive] refused: {cause} (§2.15a: fail-closed, write-once, never "
        f"repaired)",
        file=sys.stderr,
    )
    return VIOLATION


def _live_path(repo: str, agent_id: str) -> str:
    """The live copy path — `.agents/payloads/<agent-id>.md`."""
    return os.path.join(repo, LIVE_DIR, f"{agent_id}.md")


def read_envelope(path: str):
    """Parse a payload file into (raw_bytes, envelope).

    The envelope is the ``---``-fenced JSON object; a malformed, absent or
    non-object fence returns ``(raw, None)`` so callers can name the concrete
    cause rather than raising on a missing key later.
    """
    with open(path, "rb") as fh:
        raw = fh.read()
    match = FENCE_RE.match(raw.decode("utf-8", errors="replace"))
    if not match:
        return raw, None
    try:
        parsed = json.loads(match.group(1))
    except json.JSONDecodeError:
        return raw, None
    if not isinstance(parsed, dict):
        return raw, None
    return raw, parsed


def archive_path(repo: str, envelope: dict) -> str:
    """The canonical archive path for a payload envelope.

    Shape: ``<ARCHIVE_ROOT>/<agent-id>/gen-<NN>-<session>.md`` with the
    generation zero-padded to two digits.
    """
    return os.path.join(
        repo,
        ARCHIVE_ROOT,
        str(envelope["agent_id"]),
        f"gen-{int(envelope['generation']):02d}-{envelope['session']}.md",
    )


class OwnerDirUnusable(Exception):
    """The owner directory cannot be used safely (distinct from a write-once hit)."""


def _open_owner_dir(owner_root: str) -> int:
    """Open ``owner_root`` as a directory descriptor, refusing every degradation.

    Platform support is **checked, not assumed**: without ``O_NOFOLLOW``,
    ``O_DIRECTORY`` or directory-relative ``os.open``, the writer refuses rather
    than falling back to a symlink-following path. A caller that receives
    ``OwnerDirUnusable`` reports an unusable archive path — never a duplicate.
    """
    if not (hasattr(os, "O_NOFOLLOW") and hasattr(os, "O_DIRECTORY")):
        raise OwnerDirUnusable(
            "this platform lacks O_NOFOLLOW and/or O_DIRECTORY; refusing rather "
            "than degrading to a symlink-following open"
        )
    if os.open not in getattr(os, "supports_dir_fd", set()):
        raise OwnerDirUnusable(
            "this platform has no directory-relative os.open; refusing rather "
            "than re-resolving a path after validation"
        )
    try:
        os.makedirs(owner_root, exist_ok=True)
    except OSError as exc:
        raise OwnerDirUnusable(f"{owner_root}: {exc}") from exc
    try:
        return os.open(owner_root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    except OSError as exc:
        raise OwnerDirUnusable(f"{owner_root}: {exc}") from exc


def _create_in_dir(dir_fd: int, name: str) -> int:
    """Exclusive-create ``name`` relative to an open directory descriptor."""
    return os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644, dir_fd=dir_fd)


def cmd_archive(args) -> int:
    """Archive the live copy; refuse rather than overwrite an existing generation."""
    if not agent_id_ok(args.agent_id):
        return _fail(
            f"invalid agent-id {args.agent_id!r} — one path segment of "
            f"letters, digits, '_', '-' and single interior dots; '.' and '..' "
            f"are refused because the id names a directory under the archive "
            f"root"
        )
    live = _live_path(args.repo, args.agent_id)
    if not os.path.isfile(live):
        return _fail(f"absent live copy — {live}")
    raw, envelope = read_envelope(live)
    if envelope is None:
        return _fail(f"malformed frontmatter in {live}")
    if envelope.get("agent_id") != args.agent_id:
        return _fail(
            f"agent-id mismatch (payload {envelope.get('agent_id')!r} != "
            f"{args.agent_id!r})"
        )
    if not session_ok(envelope.get("session")):
        return _fail(
            f"unsafe session id {envelope.get('session')!r} — a session becomes a "
            f"path component, so it may not contain separators or '..'"
        )
    generation = envelope.get("generation")
    if not generation_ok(generation):
        return _fail(
            f"invalid generation {generation!r} — a real int >= 1 is required "
            f"(bools, floats and strings are refused)"
        )
    if envelope.get("status") != "active":
        return _fail(
            f"live copy status is {envelope.get('status')!r}, not 'active' — an "
            f"already-consumed copy is refused; the archive records the generated "
            f"state, never a post-consume one"
        )
    if args.session is not None and envelope.get("session") != args.session:
        return _fail(
            f"session mismatch on archive (payload {envelope.get('session')!r} "
            f"!= {args.session!r}); a newer payload is never silently archived"
        )
    if args.generation is not None and generation != args.generation:
        return _fail(
            f"generation mismatch on archive (payload {generation!r} "
            f"!= {args.generation!r}); a newer payload is never silently archived"
        )
    dest = archive_path(args.repo, envelope)
    owner_root = os.path.join(args.repo, ARCHIVE_ROOT, str(envelope["agent_id"]))
    # Two containment checks, because one is not enough: the owner directory is
    # DERIVED from the id, so a root that already includes the id cannot detect
    # an id that escaped it. The archive root is the real boundary (R11).
    archive_root = os.path.join(args.repo, ARCHIVE_ROOT)
    if not safe_dest(dest, archive_root):
        return _fail(
            f"refused: the archive path resolves outside the archive root "
            f"{ARCHIVE_ROOT}{os.sep} or crosses a symlink — {dest}"
        )
    if not safe_dest(dest, owner_root):
        return _fail(
            f"refused: the archive path escapes the owner's subtree or crosses a "
            f"symlink — {dest}"
        )
    try:
        dir_fd = _open_owner_dir(owner_root)
    except OwnerDirUnusable as exc:
        return _fail(f"the archive path is not usable — {exc}")
    try:
        try:
            fd = _create_in_dir(dir_fd, os.path.basename(dest))
        except FileExistsError:
            return _fail(
                f"generation already archived — {dest} exists and is immutable; "
                f"a correction requires a NEW payload generation"
            )
        except (OSError, NotImplementedError, TypeError) as exc:
            return _fail(f"cannot create the archive under {owner_root}: {exc}")
    finally:
        os.close(dir_fd)
    with os.fdopen(fd, "wb") as fh:  # exclusive-create, relative to the dir fd
        fh.write(raw)
    print(dest)
    return OK


def main(argv=None) -> int:
    """CLI entry point (single verb: ``archive``)."""
    ap = argparse.ArgumentParser(
        description="Archive a live delegation payload (§2.15a, the archive half)."
    )
    sub = ap.add_subparsers(dest="verb", required=True)
    a = sub.add_parser("archive", help="exclusive-create the canonical archive copy")
    a.add_argument("--agent-id", required=True)
    a.add_argument("--session", default=None)
    a.add_argument("--generation", type=int, default=None)
    a.add_argument("--repo", default=".")
    a.set_defaults(func=cmd_archive)
    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())


def sha256_of(path: str) -> str:
    """Hex sha256 of a file's raw bytes (the identity the archive pins)."""
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()
