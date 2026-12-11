"""Round-trip pins for the §2.15a delegation-payload contract.

The live-copy helper (`tools/payload_helper.py`) is a root file. The archive
writer the contract places inside the coordination layer is invoked here as a
SUBPROCESS and never imported — that is the one-way dependency law applied, not a
stylistic choice: a root test may not import or open anything under the layer, so
the writer is driven exactly as a shell would drive it.

The layer root is taken from the ownership map's single source
(`tools/ownership_map.py::WORKSPACE_ROOT`) rather than written as a path literal,
so this root test itself names no layer path. If the layer is absent (its deletion
invariant), the writer/checker pins skip rather than error, leaving the permanent
suite intact.

Every test is tmp-dir isolated; the real live-copy directory and the real archive
are never touched. The round trip walks the whole lifecycle:

    write -> verify -> archive -> check -> second archive refused
          -> consume -> check tolerates the status transition -> verify refuses
"""
from __future__ import annotations

import ast
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
HELPER = ROOT / "tools" / "payload_helper.py"
AGENTS = ROOT / "AGENTS.md"

sys.path.insert(0, str(ROOT / "tools"))
import ownership_map as om  # noqa: E402  (root tool: single source of the layer root)

# Derived, not literal — this file must not contain a layer path.
LAYER = ROOT / om.WORKSPACE_ROOT
WRITER = LAYER / "orchestrator" / "archive_payload.py"
CHECK = LAYER / "orchestrator" / "check_archive_payload.py"
# Derived from the single source, never a literal — a root test may not name the
# layer path, which the one-way pin scans for.
LAYER_TOKEN = om.WORKSPACE_ROOT.rstrip("/")


def _sha(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _run(script, *args, repo):
    return subprocess.run(
        [sys.executable, str(script), *args, "--repo", str(repo)],
        capture_output=True,
        text=True,
    )


def _require_layer():
    """Skip (never error) when the coordination layer is absent."""
    if not (WRITER.is_file() and CHECK.is_file()):
        pytest.skip("coordination layer absent — archive writer/checker not present")


def write(repo, agent="a1", session="S1", generation=1, task="do the thing",
          force=False):
    args = ["write", "--agent-id", agent, "--session", session,
            "--generation", str(generation), "--task", task,
            "--owned-files", "src/module.py"]
    if force:
        args.append("--force")
    r = _run(HELPER, *args, repo=repo)
    assert r.returncode == 0, r.stderr
    return r


# --- write -----------------------------------------------------------------


def test_write_emits_the_full_schema(tmp_path):
    write(tmp_path)
    path = tmp_path / ".agents" / "payloads" / "a1.md"
    assert path.is_file()
    payload = json.loads(path.read_text().split("---\n")[1])
    assert payload["agent_id"] == "a1"
    assert payload["session"] == "S1"
    assert payload["generation"] == 1
    assert payload["status"] == "active"
    assert payload["task"] == "do the thing"
    assert payload["owned_files"] == ["src/module.py"]
    assert payload["written_at"]


def test_write_rejects_an_invalid_agent_id(tmp_path):
    r = _run(HELPER, "write", "--agent-id", "../escape", "--session", "S1",
             "--task", "x", repo=tmp_path)
    assert r.returncode == 2
    assert "invalid agent-id" in r.stderr


def test_write_refuses_to_clobber_an_active_payload(tmp_path):
    write(tmp_path)
    r = _run(HELPER, "write", "--agent-id", "a1", "--session", "S2",
             "--task", "second delegation", repo=tmp_path)
    assert r.returncode == 2
    assert "ACTIVE payload" in r.stderr
    assert "one payload per role" in r.stderr


def test_write_force_overwrites_and_bumps_the_generation(tmp_path):
    write(tmp_path, generation=1)
    r = _run(HELPER, "write", "--agent-id", "a1", "--session", "S2",
             "--task", "second delegation", "--force", repo=tmp_path)
    assert r.returncode == 0, r.stderr
    payload = json.loads(
        (tmp_path / ".agents" / "payloads" / "a1.md").read_text().split("---\n")[1]
    )
    assert payload["generation"] == 2
    assert payload["task"] == "second delegation"


# --- verify (GREEN + RED) --------------------------------------------------


def test_verify_fresh_payload_prints_the_task(tmp_path):
    write(tmp_path)
    r = _run(HELPER, "verify", "--agent-id", "a1", "--session", "S1", repo=tmp_path)
    assert r.returncode == 0
    assert "do the thing" in r.stdout


def test_verify_absent_payload_exits_2(tmp_path):
    r = _run(HELPER, "verify", "--agent-id", "ghost", "--session", "S1",
             repo=tmp_path)
    assert r.returncode == 2
    assert "absent" in r.stderr


def test_verify_stale_session_exits_2(tmp_path):
    write(tmp_path)
    r = _run(HELPER, "verify", "--agent-id", "a1", "--session", "OTHER",
             repo=tmp_path)
    assert r.returncode == 2
    assert "session mismatch" in r.stderr


def test_verify_stale_generation_exits_2(tmp_path):
    write(tmp_path, generation=1)
    r = _run(HELPER, "verify", "--agent-id", "a1", "--session", "S1",
             "--generation", "2", repo=tmp_path)
    assert r.returncode == 2
    assert "generation mismatch" in r.stderr


def test_verify_without_freshness_context_exits_2(tmp_path):
    write(tmp_path)
    r = _run(HELPER, "verify", "--agent-id", "a1", repo=tmp_path)
    assert r.returncode == 2
    assert "freshness context" in r.stderr


# --- consume (conditioned on session + generation) -------------------------


def test_consume_requires_session_and_generation(tmp_path):
    write(tmp_path)
    r = _run(HELPER, "consume", "--agent-id", "a1", repo=tmp_path)
    assert r.returncode == 2
    assert "requires --session and --generation" in r.stderr


def test_consume_exact_match_consumes_and_blocks_verify(tmp_path):
    write(tmp_path)
    assert _run(HELPER, "consume", "--agent-id", "a1", "--session", "S1",
                "--generation", "1", repo=tmp_path).returncode == 0
    r = _run(HELPER, "verify", "--agent-id", "a1", "--session", "S1", repo=tmp_path)
    assert r.returncode == 2
    assert "consumed" in r.stderr


def test_consume_is_idempotent(tmp_path):
    write(tmp_path)
    args = ("consume", "--agent-id", "a1", "--session", "S1", "--generation", "1")
    assert _run(HELPER, *args, repo=tmp_path).returncode == 0
    assert _run(HELPER, *args, repo=tmp_path).returncode == 0


def test_consume_refuses_a_newer_payload(tmp_path):
    """The delayed-return case: an old stamp must not consume a newer payload."""
    write(tmp_path, generation=1)
    _run(HELPER, "write", "--agent-id", "a1", "--session", "S2", "--task", "newer",
         "--force", repo=tmp_path)  # generation -> 2
    r = _run(HELPER, "consume", "--agent-id", "a1", "--session", "S1",
             "--generation", "1", repo=tmp_path)
    assert r.returncode == 2
    assert "refused" in r.stderr
    still = _run(HELPER, "verify", "--agent-id", "a1", "--session", "S2",
                 "--generation", "2", repo=tmp_path)
    assert still.returncode == 0  # the newer payload is untouched


# --- the full round trip (archive writer driven as a subprocess) ------------


def test_full_round_trip_write_verify_archive_consume(tmp_path):
    _require_layer()
    write(tmp_path, task="do the thing", generation=1)
    live = tmp_path / ".agents" / "payloads" / "a1.md"
    arch = (tmp_path / om.WORKSPACE_ROOT / "orchestrator" / "payload" / "a1"
            / "gen-01-S1.md")

    v = _run(HELPER, "verify", "--agent-id", "a1", "--session", "S1", repo=tmp_path)
    assert v.returncode == 0 and "do the thing" in v.stdout

    a = _run(WRITER, "archive", "--agent-id", "a1", "--session", "S1",
             "--generation", "1", repo=tmp_path)
    assert a.returncode == 0, a.stderr
    assert arch.is_file()
    assert _sha(live) == _sha(arch)  # byte identity at delegation time

    c = _run(CHECK, "check", "--agent-id", "a1", "--session", "S1",
             "--generation", "1", repo=tmp_path)
    assert c.returncode == 0, c.stderr

    before = _sha(arch)
    a2 = _run(WRITER, "archive", "--agent-id", "a1", "--session", "S1",
              "--generation", "1", repo=tmp_path)
    assert a2.returncode == 2
    assert "already archived" in a2.stderr
    assert _sha(arch) == before  # the archived bytes are immutable

    assert _run(HELPER, "consume", "--agent-id", "a1", "--session", "S1",
                "--generation", "1", repo=tmp_path).returncode == 0

    c2 = _run(CHECK, "check", "--agent-id", "a1", "--session", "S1",
              "--generation", "1", repo=tmp_path)
    assert c2.returncode == 0, c2.stderr
    assert _sha(live) != _sha(arch)  # status changed: the only tolerated delta

    v2 = _run(HELPER, "verify", "--agent-id", "a1", "--session", "S1", repo=tmp_path)
    assert v2.returncode == 2
    assert "consumed" in v2.stderr


# --- archive writer + checker RED cases ------------------------------------


def test_archive_refuses_a_conditioned_session_mismatch(tmp_path):
    _require_layer()
    write(tmp_path, session="S1", generation=1)
    r = _run(WRITER, "archive", "--agent-id", "a1", "--session", "OTHER",
             "--generation", "1", repo=tmp_path)
    assert r.returncode == 2
    assert "session mismatch" in r.stderr


def test_check_without_an_archive_parks(tmp_path):
    _require_layer()
    write(tmp_path)
    c = _run(CHECK, "check", "--agent-id", "a1", "--session", "S1",
             "--generation", "1", repo=tmp_path)
    assert c.returncode == 2
    assert "PARKED" in c.stderr and "did not run" in c.stderr


def test_edited_live_copy_parks_the_delegation(tmp_path):
    _require_layer()
    write(tmp_path)
    assert _run(WRITER, "archive", "--agent-id", "a1", repo=tmp_path).returncode == 0
    live = tmp_path / ".agents" / "payloads" / "a1.md"
    with open(live, "a", encoding="utf-8") as fh:
        fh.write("\nedited after archiving\n")
    c = _run(CHECK, "check", "--agent-id", "a1", "--session", "S1",
             "--generation", "1", repo=tmp_path)
    assert c.returncode == 2
    assert "PARKED" in c.stderr and "differs" in c.stderr


def test_workspace_selfcheck_passes(tmp_path):
    """The in-layer self-check runs its own pins in a throwaway temp repo.

    The refresh extended the pin set to nine, of which four are adversarial: an
    unsafe session id, an already-consumed live copy, an unknown live status, and
    a symlinked owner directory. Asserting the count alone would keep passing if a
    pin were deleted and another added, so the four adversarial markers are named.
    """
    _require_layer()
    r = subprocess.run(
        [sys.executable, str(CHECK), "selfcheck", "--repo", str(tmp_path)],
        capture_output=True, text=True,
    )
    assert r.returncode == 0, r.stderr
    assert "9/9 PASS" in r.stdout
    for marker in (
        "unsafe session id refused",
        "already-consumed live copy is not archived",
        "unknown live status parks the delegation",
        "symlinked owner directory refused",
    ):
        assert marker in r.stdout, f"adversarial pin missing: {marker}"


# --- structural / wiring pins ----------------------------------------------


def test_archive_writer_lives_in_the_layer_not_in_tools():
    """Trap pin: the writer is inside the coordination layer, not a root tool.

    A root `tools/` copy would break the deletion invariant (§2.0); the
    `check_*`-named companion is the self-check the contract declares.
    """
    assert WRITER.name == "archive_payload.py"
    assert WRITER.parent.name == "orchestrator"
    assert str(WRITER).startswith(str(ROOT / om.WORKSPACE_ROOT))
    assert not (ROOT / "tools" / "archive_payload.py").exists()
    assert CHECK.name.startswith("check_")


def test_helper_never_references_the_layer():
    """A3 (the one-way law, pinned): the root live-copy helper names no layer
    path and imports nothing from the layer. The archive is written by the
    in-layer writer; a helper that wrote it directly fails here."""
    for node in ast.walk(ast.parse(HELPER.read_text())):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            assert LAYER_TOKEN not in node.value.lower(), (
                f"line {node.lineno}: tools/payload_helper.py must not name a "
                "coordination-layer path (one-way dependency law, §2.0)"
            )
        if isinstance(node, ast.Import):
            for alias in node.names:
                assert LAYER_TOKEN not in alias.name.lower()
        if isinstance(node, ast.ImportFrom) and node.module:
            assert LAYER_TOKEN not in node.module.lower()


def test_agents_md_declares_the_payload_contract():
    """Wiring: §2.15a must name the landed helper and the in-layer writer."""
    text = AGENTS.read_text()
    assert "### 2.15a" in text
    section = text.split("### 2.15a", 1)[1].split("### 2.16", 1)[0]
    assert "payload_helper.py" in section
    assert "archive_payload.py" in section
    assert "check_*" in section
    assert "write-once" in section
