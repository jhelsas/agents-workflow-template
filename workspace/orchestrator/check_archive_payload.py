#!/usr/bin/env python3
"""Archive/payload agreement checker + self-check (§2.15a, the archive half).

Two verbs:

    check     --agent-id ID --session S --generation N [--repo .]
    selfcheck [--repo .]

``check`` compares the live copy (`.agents/payloads/<ID>.md`) with its canonical
archive entry (`workspace/orchestrator/payload/<ID>/gen-NN-<session>.md`) and
exits 0 only on agreement; any difference or absence is a parked delegation with a
named cause. Two agreement levels, because a payload is immutable in content but
not in lifecycle:

  * at delegation time, the live copy is ``status: active`` and must be
    BYTE-IDENTICAL to the archive (sha256 live == sha256 archived);
  * after ``consume`` the live copy legitimately carries ``status: consumed``.
    That status transition is the ONLY permitted difference: every other
    envelope field (agent_id, session, generation, written_at, task, acceptance,
    owned_files, deliverable) must still match the archive exactly.

The identity fields are also checked against the request, and the archived copy
must itself hold ``status: active``: the earlier check accepted ANY non-active
live status, including an absent one, so a corrupt or truncated live envelope
could agree with a corrupt archive and pass.

The two validators this file uses are NOT defined here: they are imported from the
writer (``session_ok``, ``generation_ok``), so a checker and a writer can never
disagree about what a safe session id or a real generation is.

``selfcheck`` is the execution pin. It runs in a throwaway temp repo and NEVER
touches the real archive: byte identity, path shape, write-once refusal,
edited-live parking, consume-transition tolerance, and four adversarial pins — an
unsafe session id is refused with no write outside the subtree, an
already-consumed live copy is not archived, an unknown live status parks the
delegation, and a symlinked owner directory is refused with no cross-owner write.

Exit codes: 0 = agreement / self-check pass; 2 = fail-closed (the code the rest
of the contract uses).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
WRITER = os.path.join(HERE, "archive_payload.py")
HELPER = os.path.join(ROOT, "tools", "payload_helper.py")
sys.path.insert(0, HERE)  # the writer lives beside this file; its validators are shared
import archive_payload as A  # noqa: E402

OK, VIOLATION = 0, 2


def _sha(path: str) -> str:
    """Hex sha256 of a file's raw bytes."""
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def _envelope(path: str):
    """The ``---``-fenced JSON envelope of a payload file, or None."""
    text = open(path, encoding="utf-8", errors="replace").read()
    match = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not match:
        return None
    try:
        return json.loads(match.group(1))
    except json.JSONDecodeError:
        return None


def _paths(repo: str, agent_id: str, session: str, generation: int):
    """(live path, archive path) for the declared generation."""
    live = os.path.join(repo, ".agents", "payloads", f"{agent_id}.md")
    arch = os.path.join(
        repo, "workspace", "orchestrator", "payload", agent_id,
        f"gen-{int(generation):02d}-{session}.md",
    )
    return live, arch


def _park(cause: str) -> int:
    """Fail-closed with the contract's named cause; a new generation is required."""
    print(
        f"[archive-check] DELEGATION PARKED: {cause} — a new payload generation "
        f"is required (§2.15a; no repair mode exists)",
        file=sys.stderr,
    )
    return VIOLATION


def cmd_check(args) -> int:
    """Exit 0 only when the live copy agrees with its archived generation.

    The permitted difference is exactly one lifecycle transition: the archive holds
    ``active`` and the live copy holds ``active`` or ``consumed``. Anything else —
    a missing status, an unknown status, an archive that is not ``active``, or an
    envelope whose identity fields do not match the request — parks the delegation
    (the earlier check accepted ANY non-active status, including absence).
    """
    if not A.session_ok(args.session):
        return _park(f"unsafe session id {args.session!r}")
    if not A.generation_ok(args.generation):
        return _park(f"invalid generation {args.generation!r} — a real int >= 1")
    live, arch = _paths(args.repo, args.agent_id, args.session, args.generation)
    if not os.path.isfile(arch):
        return _park(f"no archived gen-{args.generation:02d} session-{args.session} "
                     f"at {arch} (the archive step did not run)")
    if not os.path.isfile(live):
        return _park(f"absent live copy — {live}")
    live_env, arch_env = _envelope(live), _envelope(arch)
    if live_env is None or arch_env is None:
        return _park("malformed frontmatter in the live copy or the archive")
    for label, env in (("live copy", live_env), ("archive", arch_env)):
        if env.get("agent_id") != args.agent_id:
            return _park(f"{label} agent-id {env.get('agent_id')!r} does not match "
                         f"the requested {args.agent_id!r}")
        if env.get("session") != args.session:
            return _park(f"{label} session {env.get('session')!r} does not match "
                         f"the requested {args.session!r}")
        if not A.generation_ok(env.get("generation")) or env.get("generation") != args.generation:
            return _park(f"{label} generation {env.get('generation')!r} does not "
                         f"match the requested {args.generation!r}")
    if arch_env.get("status") != "active":
        return _park(
            f"archived status is {arch_env.get('status')!r}, not 'active' — the "
            f"archive must hold the generated state"
        )
    live_status = live_env.get("status")
    if live_status not in ("active", "consumed"):
        return _park(
            f"live status is {live_status!r}; the only permitted values are "
            f"'active' and 'consumed'"
        )
    if live_status == "active":
        if _sha(live) != _sha(arch):
            return _park(
                f"live copy differs from archived gen-{args.generation:02d} "
                f"session-{args.session}"
            )
        print(f"[archive-check] ok: byte-identical (active) — {arch}")
        return OK
    stripped_live = {k: v for k, v in live_env.items() if k != "status"}
    stripped_arch = {k: v for k, v in arch_env.items() if k != "status"}
    if stripped_live != stripped_arch:
        return _park(
            f"live envelope differs from archived gen-{args.generation:02d} "
            f"session-{args.session} beyond the status transition"
        )
    print(
        f"[archive-check] ok: envelope identical; status "
        f"{arch_env.get('status')!r} -> {live_env.get('status')!r} is the "
        f"permitted lifecycle transition"
    )
    return OK


def _run(*argv) -> subprocess.CompletedProcess:
    """Run a python script and capture its result."""
    return subprocess.run(
        [sys.executable, *argv], capture_output=True, text=True
    )


def cmd_selfcheck(args) -> int:
    """The execution pin: nine obligations in a throwaway repo."""
    failures = []
    with tempfile.TemporaryDirectory() as repo:
        w = _run(HELPER, "write", "--agent-id", "synthetic", "--session", "S9",
                 "--generation", "1", "--task", "synthetic task", "--repo", repo)
        if w.returncode != 0:
            print(w.stderr, file=sys.stderr)
            return _park("selfcheck setup: payload_helper write failed")
        live, arch = _paths(repo, "synthetic", "S9", 1)

        a1 = _run(WRITER, "archive", "--agent-id", "synthetic", "--repo", repo)
        ok = a1.returncode == 0 and os.path.isfile(arch) and _sha(live) == _sha(arch)
        print(("PASS" if ok else "FAIL") + "  A2a byte identity (archive == live)")
        if not ok:
            failures.append("A2a")

        ok = os.path.normpath(arch) == os.path.normpath(os.path.join(
            repo, "workspace", "orchestrator", "payload", "synthetic",
            "gen-01-S9.md"))
        print(("PASS" if ok else "FAIL") + "  A2b path shape gen-<NN>-<session>.md")
        if not ok:
            failures.append("A2b")

        before = _sha(arch)
        a2 = _run(WRITER, "archive", "--agent-id", "synthetic", "--repo", repo)
        ok = a2.returncode == 2 and _sha(arch) == before
        print(("PASS" if ok else "FAIL")
              + "  A2c write-once (second archive refused, bytes unchanged)")
        if not ok:
            failures.append("A2c")

        with open(live, "a", encoding="utf-8") as fh:
            fh.write("\nedited after archiving\n")
        c1 = _run(os.path.abspath(__file__), "check", "--agent-id", "synthetic",
                  "--session", "S9", "--generation", "1", "--repo", repo)
        ok = c1.returncode == 2 and "PARKED" in c1.stderr and "differs" in c1.stderr
        print(("PASS" if ok else "FAIL")
              + "  A4 edited live copy parks with a named cause")
        if not ok:
            failures.append("A4")

        # The live copy is disposable by design: restore it from the archive
        # (NOT `write --force`, which would bump the generation to 2 and make
        # the subsequent gen-1 check a legitimate mismatch).
        with open(live, "wb") as fh:
            fh.write(open(arch, "rb").read())
        cons = _run(HELPER, "consume", "--agent-id", "synthetic", "--session", "S9",
                    "--generation", "1", "--repo", repo)
        c2 = _run(os.path.abspath(__file__), "check", "--agent-id", "synthetic",
                  "--session", "S9", "--generation", "1", "--repo", repo)
        ok = cons.returncode == 0 and c2.returncode == 0 and "status" in c2.stdout
        print(("PASS" if ok else "FAIL")
              + "  A4b consume transition tolerated (status is the only delta)")
        if not ok:
            failures.append("A4b")

        # --- adversarial pins: hostile input must be refused, not written ---
        def _write_payload(session, status):
            """(Re)write the synthetic live copy with a chosen session/status."""
            with open(live, "w", encoding="utf-8") as fh:
                fh.write(
                    "---\n" + json.dumps({
                        "agent_id": "synthetic", "session": session, "generation": 1,
                        "status": status, "task": "synthetic task",
                    }) + "\n---\n\n# payload\n"
                )

        _write_payload("../../ESCAPED", "active")
        r = _run(WRITER, "archive", "--agent-id", "synthetic", "--repo", repo)
        escaped = os.path.exists(os.path.join(repo, "ESCAPED.md")) or any(
            "ESCAPED" in n for _, _, fs in os.walk(repo) for n in fs
        )
        ok = r.returncode == 2 and not escaped
        print(("PASS" if ok else "FAIL")
              + "  A5 unsafe session id refused (no write outside the subtree)")
        if not ok:
            failures.append("A5")

        _write_payload("S9", "consumed")
        r = _run(WRITER, "archive", "--agent-id", "synthetic", "--repo", repo)
        ok = r.returncode == 2 and "consumed" in r.stderr
        print(("PASS" if ok else "FAIL")
              + "  A6 already-consumed live copy is not archived")
        if not ok:
            failures.append("A6")

        with open(live, "w", encoding="utf-8") as fh:  # restore, then corrupt status
            fh.write(open(arch, "rb").read().decode("utf-8"))
        _write_payload("S9", "banana")
        c = _run(os.path.abspath(__file__), "check", "--agent-id", "synthetic",
                 "--session", "S9", "--generation", "1", "--repo", repo)
        ok = c.returncode == 2 and "banana" in c.stderr
        print(("PASS" if ok else "FAIL")
              + "  A7 an unknown live status parks the delegation")
        if not ok:
            failures.append("A7")

        # A8 — a symlinked owner directory must not redirect the write into
        # another owner's subtree.
        other = os.path.join(repo, "workspace", "orchestrator", "payload", "other")
        os.makedirs(other, exist_ok=True)
        owner_dir = os.path.join(repo, "workspace", "orchestrator", "payload",
                                 "synthetic")
        if os.path.isdir(owner_dir) and not os.path.islink(owner_dir):
            import shutil as _shutil
            _shutil.rmtree(owner_dir)
        if not os.path.lexists(owner_dir):
            os.symlink(other, owner_dir)
        _write_payload("S9", "active")
        r = _run(WRITER, "archive", "--agent-id", "synthetic", "--repo", repo)
        leaked = [n for n in os.listdir(other)] if os.path.isdir(other) else []
        ok = r.returncode == 2 and not leaked
        print(("PASS" if ok else "FAIL")
              + "  A8 symlinked owner directory refused (no cross-owner write)")
        if not ok:
            failures.append("A8")

    if failures:
        return _park("selfcheck failures: " + ", ".join(failures))
    print("[archive-check] selfcheck: 9/9 PASS")
    return OK


def main(argv=None) -> int:
    """CLI entry point (``check`` and ``selfcheck``)."""
    ap = argparse.ArgumentParser(
        description="Archive/live agreement checker (§2.15a, the archive half)."
    )
    sub = ap.add_subparsers(dest="verb", required=True)
    c = sub.add_parser("check", help="exit 0 only on live/archive agreement")
    c.add_argument("--agent-id", required=True)
    c.add_argument("--session", required=True)
    c.add_argument("--generation", type=int, required=True)
    c.add_argument("--repo", default=".")
    c.set_defaults(func=cmd_check)
    s = sub.add_parser("selfcheck", help="the execution pin, in a temp repo")
    s.add_argument("--repo", default=".")
    s.set_defaults(func=cmd_selfcheck)
    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
