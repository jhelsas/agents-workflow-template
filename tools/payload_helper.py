#!/usr/bin/env python3
"""Delegation payload helper — the live-copy half of the §2.15a contract.

A delegated subagent receives its task through a payload file, never through the
role charter alone. This tool is the mechanical step 0:

    python3 tools/payload_helper.py write   --agent-id ID --session S --task TEXT [--force]
    python3 tools/payload_helper.py verify  --agent-id ID --session S [--generation N]
    python3 tools/payload_helper.py consume --agent-id ID --session S --generation N

``write`` refuses to clobber an ACTIVE payload (one payload per role); ``--force``
overwrites and bumps the generation so the previous one is refused as stale.
``verify`` exits 0 and prints the task ONLY for a fresh payload; absent, consumed,
or expired (session/generation mismatch) -> exit 2 with "no task payload" and the
concrete cause. ``consume`` is conditioned on the expected session + generation
(a mismatch is refused, never silently consumed). Fail-closed throughout: no
payload means no work, never a default to the role charter (§2.15a).

Payload file: ``.agents/payloads/<agent-id>.md`` — the LIVE copy: markdown with
``---``-fenced JSON frontmatter (stdlib only, no YAML). It stays disposable host
state; the canonical, tracked archive copy is written by the archive writer the
contract places inside the coordination layer, and this helper never touches that
tree (the one-way dependency law, §2.0).

Exit codes: 0 = ok; 2 = no usable payload / violation (the fail-closed code).
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import re
import sys

OK, VIOLATION = 0, 2
PAYLOAD_DIR = os.path.join(".agents", "payloads")
#: An agent id becomes a PATH COMPONENT (`<agent-id>.md` here, a directory name
#: in the archive), so it is one ordinary segment: letters, digits, `_`, `-`
#: and single interior dots. `.` and `..` are refused explicitly, and so is any
#: `..` anywhere in the id — `^[A-Za-z0-9_.-]+$` alone accepts both, which is
#: how `--agent-id ..` came to resolve outside the archive subtree (R11). The
#: archive writer states the same rule; two validators with two different rules
#: is how a writer and a checker come to disagree.
AGENT_ID_RE = re.compile(r"^(?!\.\.?$)(?!.*\.\.)[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*$")
FENCE_RE = re.compile(r"^---\n(.*?)\n---\n", re.S)


def agent_id_ok(agent_id) -> bool:
    """A safe agent id: one segment, no `.`, no `..`, no leading/trailing dot."""
    if not isinstance(agent_id, str) or len(agent_id) > 64:
        return False
    return bool(AGENT_ID_RE.fullmatch(agent_id))


def _fail(cause: str) -> int:
    """Fail-closed: name the concrete cause, never fall back to the charter."""
    print(
        f"[payload] no task payload: {cause} "
        f"(§2.15a: fail-closed, do not improvise)",
        file=sys.stderr,
    )
    return VIOLATION


def _path(repo: str, agent_id: str) -> str:
    return os.path.join(repo, PAYLOAD_DIR, f"{agent_id}.md")


def _load(repo: str, agent_id: str):
    path = _path(repo, agent_id)
    if not os.path.isfile(path):
        return None
    match = FENCE_RE.match(open(path, encoding="utf-8").read())
    if not match:
        return None
    try:
        return json.loads(match.group(1))
    except json.JSONDecodeError:
        return None


def _render(payload: dict) -> str:
    owned = payload.get("owned_files") or []
    owned_md = "\n".join(f"- {f}" for f in owned) if owned else "(none)"
    front = json.dumps(payload, indent=2, sort_keys=True)
    body = (
        f"# Delegation payload — {payload['agent_id']}\n\n"
        f"- **session:** {payload['session']}\n"
        f"- **generation:** {payload['generation']}\n"
        f"- **written_at:** {payload['written_at']}\n"
        f"- **status:** {payload['status']}\n\n"
        f"## Task\n\n{payload['task']}\n\n"
        f"## Acceptance\n\n{payload.get('acceptance') or '(none)'}\n\n"
        f"## Owned files\n\n{owned_md}\n\n"
        f"## Deliverable\n\n{payload.get('deliverable') or '(none)'}\n"
    )
    return f"---\n{front}\n---\n\n{body}"


def _valid_id(agent_id: str) -> bool:
    return agent_id_ok(agent_id)


def cmd_write(args) -> int:
    if not _valid_id(args.agent_id):
        return _fail(
            f"invalid agent-id {args.agent_id!r} — one path segment of "
            f"letters, digits, '_', '-' and single interior dots; '.' and '..' "
            f"are refused because the id names a file here and a directory in "
            f"the archive"
        )
    path = _path(args.repo, args.agent_id)
    existing = _load(args.repo, args.agent_id)
    generation = args.generation
    if existing is not None:
        # One payload per role at a time: an ACTIVE payload is never silently
        # clobbered; --force overwrites AND bumps the generation so the previous
        # generation is refused as stale (§2.15a, one-active-payload semantics).
        if existing.get("status") != "consumed" and not args.force:
            return _fail(
                f"role {args.agent_id!r} already has an ACTIVE payload "
                f"(generation {existing.get('generation')}); one payload per "
                f"role — pass --force to overwrite (bumps the generation)"
            )
        generation = max(int(existing.get("generation", 0)) + 1, args.generation)
    payload = {
        "agent_id": args.agent_id,
        "session": args.session,
        "generation": generation,
        "written_at": _dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "status": "active",
        "task": args.task,
        "acceptance": args.acceptance or "",
        "owned_files": [s for s in (args.owned_files or "").split(",") if s],
        "deliverable": args.deliverable or "",
    }
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(_render(payload))
    print(path)
    return OK


def cmd_verify(args) -> int:
    if not _valid_id(args.agent_id):
        return _fail(
            f"invalid agent-id {args.agent_id!r} — one path segment of "
            f"letters, digits, '_', '-' and single interior dots; '.' and '..' "
            f"are refused because the id names a file here and a directory in "
            f"the archive"
        )
    if args.session is None and args.generation is None:
        return _fail("no freshness context (pass --session and/or --generation)")
    payload = _load(args.repo, args.agent_id)
    if payload is None:
        return _fail(f"absent — {_path(args.repo, args.agent_id)}")
    if payload.get("status") == "consumed":
        return _fail("consumed")
    if args.session is not None and payload.get("session") != args.session:
        return _fail(
            f"expired — session mismatch "
            f"(payload {payload.get('session')!r} != {args.session!r})"
        )
    if args.generation is not None and payload.get("generation") != args.generation:
        return _fail(
            f"expired — generation mismatch "
            f"(payload {payload.get('generation')!r} != {args.generation!r})"
        )
    print(payload["task"])
    return OK


def cmd_consume(args) -> int:
    if not _valid_id(args.agent_id):
        return _fail(
            f"invalid agent-id {args.agent_id!r} — one path segment of "
            f"letters, digits, '_', '-' and single interior dots; '.' and '..' "
            f"are refused because the id names a file here and a directory in "
            f"the archive"
        )
    if args.session is None or args.generation is None:
        return _fail(
            "consume requires --session and --generation "
            "(conditioned consume-on-return)"
        )
    payload = _load(args.repo, args.agent_id)
    if payload is None:
        return _fail(f"absent — {_path(args.repo, args.agent_id)}")
    if payload.get("session") != args.session:
        return _fail(
            f"refused — session mismatch on consume "
            f"(payload {payload.get('session')!r} != {args.session!r}); a newer "
            f"payload under this role is never silently consumed"
        )
    if payload.get("generation") != args.generation:
        return _fail(
            f"refused — generation mismatch on consume "
            f"(payload {payload.get('generation')!r} != {args.generation!r}); a "
            f"newer payload under this role is never silently consumed"
        )
    payload["status"] = "consumed"
    with open(_path(args.repo, args.agent_id), "w", encoding="utf-8") as fh:
        fh.write(_render(payload))
    print(f"consumed {args.agent_id}")
    return OK


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description="Delegation payload helper (§2.15a; the live-copy half)."
    )
    sub = ap.add_subparsers(dest="verb", required=True)

    w = sub.add_parser("write", help="record the task payload (invoking session)")
    w.add_argument("--agent-id", required=True)
    w.add_argument("--session", required=True)
    w.add_argument("--generation", type=int, default=1)
    w.add_argument("--task", required=True)
    w.add_argument("--acceptance", default="")
    w.add_argument("--owned-files", default="")
    w.add_argument("--deliverable", default="")
    w.add_argument("--force", action="store_true",
                   help="overwrite an ACTIVE payload, bumping the generation")
    w.add_argument("--repo", default=".")
    w.set_defaults(func=cmd_write)

    v = sub.add_parser("verify", help="the subagent's step 0 (fail-closed)")
    v.add_argument("--agent-id", required=True)
    v.add_argument("--session", default=None)
    v.add_argument("--generation", type=int, default=None)
    v.add_argument("--repo", default=".")
    v.set_defaults(func=cmd_verify)

    c = sub.add_parser(
        "consume",
        help="mark consumed on the agent's return (conditioned; idempotent)",
    )
    c.add_argument("--agent-id", required=True)
    c.add_argument("--session", default=None)
    c.add_argument("--generation", type=int, default=None)
    c.add_argument("--repo", default=".")
    c.set_defaults(func=cmd_consume)

    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
