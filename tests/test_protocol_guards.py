"""Hermetic tests for tools/protocol_guards.py and tools/ownership_map.py.

Every guard is exercised with RED (violation -> exit 2) and GREEN (legitimate
workflow -> exit 0) cases, plus INERT cases where applicable. Guards are
invoked as subprocesses, matching bin/tw-* production execution. Every git test
creates an isolated throwaway repository under pytest tmp_path so no test ever
touches the real checkout, index, or channel files.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
GUARD = REPO / "tools" / "protocol_guards.py"

CLEAR = (
    "TW_GUARDS_BYPASS",
    "TW_COMPACTION",
    "TW_COMPACTION_REASON",
    "TW_PACKET_MANIFEST",
    "TW_OWNERSHIP",
    "TW_OWNERSHIP_REASON",
    "TW_LOCK_FILE",
    "TW_COMMIT_PATHS",
)


def run_guard(*args, env=None, cwd=None):
    e = dict(os.environ)
    for k in CLEAR:
        e.pop(k, None)
    if env:
        e.update(env)
    return subprocess.run(
        [sys.executable, str(GUARD), *args],
        capture_output=True, text=True, env=e, cwd=str(cwd or REPO),
    )


def _mk_repo(tmp: Path) -> Path:
    tmp.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-q"], cwd=tmp, check=True)
    ident = ["-c", "user.email=a@b", "-c", "user.name=a"]
    ch = tmp / "workspace" / "orchestrator" / "REVIEW_LOG.md"
    ch.parent.mkdir(parents=True, exist_ok=True)
    ch.write_text("line1\nline2\n")
    subprocess.run(["git", "add", "-A"], cwd=tmp, check=True)
    subprocess.run(["git", *ident, "commit", "-q", "-m", "seed"], cwd=tmp, check=True)
    return ch


# --- ping / wiring ---------------------------------------------------------

def test_ping_passes():
    assert run_guard("--guard", "ping").returncode == 0


def test_unknown_guard_name_exits_2():
    assert run_guard("--guard", "typo-guard").returncode == 2


def test_guards_wired_into_bin_commit():
    commit = (REPO / "bin" / "tw-commit").read_text()
    assert "protocol_guards.py" in commit
    assert "--guard commit-trailer" in commit
    assert "--guard append-only" in commit
    assert "--guard ownership" in commit
    assert "--guard packet-hash" in commit
    assert "--guard staged-scope" in commit
    assert "--only" in commit


def test_lf_guard_wired_into_bin_test():
    src = (REPO / "bin" / "tw-test").read_text()
    assert "--guard lf" in src
    assert "tw_last_failure" in src


def test_review_diff_helper_exists():
    assert (REPO / "bin" / "tw-review-diff").exists()


def test_review_diff_guard_is_wired_into_helper():
    src = (REPO / "bin" / "tw-review-diff").read_text()
    assert "--guard review-diff" in src


def test_planner_no_execute_is_dropped():
    src = GUARD.read_text()
    assert '"planner_no_execute": ' not in src  # documented, never wired
    assert "DROPPED" in src


# --- commit-trailer (trailer-keyed provenance, accident detection) ---------

def test_commit_trailer_green_normal():
    msg = ("fix: thing\n\nRole: worker(model-fast)\n\n"
           "Co-authored-by: agent worker(model-fast)\n")
    p = run_guard("--guard", "commit-trailer", "--role",
                  "worker(model-fast)", "--message", msg)
    assert p.returncode == 0


def test_commit_trailer_green_with_host_tag():
    msg = ("fix: thing\n\nRole: worker(model-fast)\n\n"
           "Co-authored-by: agent worker(model-fast) @ workstation\n")
    p = run_guard("--guard", "commit-trailer", "--role",
                  "worker(model-fast)", "--message", msg)
    assert p.returncode == 0


def test_commit_trailer_red_missing_role_line():
    assert run_guard("--guard", "commit-trailer",
                     "--message", "fix: thing\n").returncode == 2


def test_commit_trailer_red_missing_trailer():
    msg = "fix: thing\n\nRole: worker(m)\n"
    assert run_guard("--guard", "commit-trailer", "--message", msg).returncode == 2


def test_commit_trailer_red_role_mismatch():
    msg = "fix\n\nRole: worker(m)\n\nCo-authored-by: agent worker(m)\n"
    p = run_guard("--guard", "commit-trailer", "--role", "planner(m)",
                  "--message", msg)
    assert p.returncode == 2


def test_commit_trailer_red_duplicate_role_lines():
    msg = ("fix\n\nRole: worker(m)\nRole: planner(m)\n\n"
           "Co-authored-by: agent worker(m)\n")
    p = run_guard("--guard", "commit-trailer", "--message", msg)
    assert p.returncode == 2
    assert "multiple Role" in p.stderr


def test_commit_trailer_red_trailer_disagrees_with_role_line():
    msg = "fix\n\nRole: worker(m)\n\nCo-authored-by: agent planner(m)\n"
    assert run_guard("--guard", "commit-trailer", "--message", msg).returncode == 2


def test_commit_trailer_red_model_mismatch_vs_role_arg():
    msg = "fix\n\nRole: worker(v2)\n\nCo-authored-by: agent worker(v2)\n"
    p = run_guard("--guard", "commit-trailer", "--role", "worker(v1)",
                  "--message", msg)
    assert p.returncode == 2


# --- bypass hatch (fail-closed) --------------------------------------------

def test_bypass_hatch_valid_is_logged():
    p = run_guard("--guard", "commit-trailer", "--message", "x\n",
                  env={"TW_GUARDS_BYPASS": "commit-trailer"})
    assert p.returncode == 0 and "BYPASS" in p.stderr


def test_bypass_hatch_unknown_name_rejected():
    p = run_guard("--guard", "ping", env={"TW_GUARDS_BYPASS": "nope"})
    assert p.returncode == 2


def test_bypass_hatch_malformed_rejected():
    p = run_guard("--guard", "ping", env={"TW_GUARDS_BYPASS": "ping,,lf"})
    assert p.returncode == 2


# --- append-only channels (convention under workspace/<role>/) -------------

def test_append_only_green_pure_append(tmp_path):
    ch = _mk_repo(tmp_path)
    ch.write_text(ch.read_text() + "line3\n")
    subprocess.run(["git", "add", "-A"], cwd=tmp_path, check=True)
    assert run_guard("--guard", "append-only", "--repo", str(tmp_path)).returncode == 0


def test_append_only_red_deletion(tmp_path):
    ch = _mk_repo(tmp_path)
    ch.write_text("line1\n")  # deleted line2
    subprocess.run(["git", "add", "-A"], cwd=tmp_path, check=True)
    assert run_guard("--guard", "append-only", "--repo", str(tmp_path)).returncode == 2


def test_append_only_ignores_non_channels_and_freeform_notes(tmp_path):
    _mk_repo(tmp_path)
    ident = ["-c", "user.email=a@b", "-c", "user.name=a"]
    src = tmp_path / "src.py"
    note = tmp_path / "workspace" / "theorist" / "draft.md"
    note.parent.mkdir(parents=True, exist_ok=True)
    src.write_text("a\nb\n")
    note.write_text("p1\np2\n")
    subprocess.run(["git", "add", "-A"], cwd=tmp_path, check=True)
    subprocess.run(["git", *ident, "commit", "-q", "-m", "add"], cwd=tmp_path, check=True)
    src.write_text("a\n")
    note.write_text("p1\n")
    subprocess.run(["git", "add", "-A"], cwd=tmp_path, check=True)
    assert run_guard("--guard", "append-only", "--repo", str(tmp_path)).returncode == 0


def test_append_only_protects_gate_manifest(tmp_path):
    _mk_repo(tmp_path)
    ident = ["-c", "user.email=a@b", "-c", "user.name=a"]
    man = tmp_path / "gates" / "GATE_MANIFEST.md"
    man.parent.mkdir(parents=True, exist_ok=True)
    man.write_text("row1\nrow2\n")
    subprocess.run(["git", "add", "-A"], cwd=tmp_path, check=True)
    subprocess.run(["git", *ident, "commit", "-q", "-m", "man"], cwd=tmp_path, check=True)
    man.write_text("row1\n")
    subprocess.run(["git", "add", "-A"], cwd=tmp_path, check=True)
    assert run_guard("--guard", "append-only", "--repo", str(tmp_path)).returncode == 2


def test_append_only_newline_boundary_is_blocked(tmp_path):
    """Removing only the EOF newline is treated as a deletion -> exit 2."""
    ch = _mk_repo(tmp_path)
    ch.write_text("line1\nline2")
    subprocess.run(["git", "add", "-A"], cwd=tmp_path, check=True)
    assert run_guard("--guard", "append-only", "--repo", str(tmp_path)).returncode == 2


def test_append_only_compaction_exempt_and_logged(tmp_path):
    ch = _mk_repo(tmp_path)
    ch.write_text("compacted summary\n")
    subprocess.run(["git", "add", "-A"], cwd=tmp_path, check=True)
    p = run_guard("--guard", "append-only", "--repo", str(tmp_path),
                  env={"TW_COMPACTION": "1",
                       "TW_COMPACTION_REASON": "scheduled compaction, witnessed"})
    assert p.returncode == 0
    log = (tmp_path / ".tw_guards.log").read_text()
    assert "TW_COMPACTION=1" in log and "scheduled compaction, witnessed" in log
    assert "workspace/orchestrator/REVIEW_LOG.md" in log


def test_append_only_compaction_without_reason_rejected(tmp_path):
    ch = _mk_repo(tmp_path)
    ch.write_text("compacted\n")
    subprocess.run(["git", "add", "-A"], cwd=tmp_path, check=True)
    p = run_guard("--guard", "append-only", "--repo", str(tmp_path),
                  env={"TW_COMPACTION": "1"})
    assert p.returncode == 2


# --- review-diff packaging boundary ----------------------------------------

def test_review_diff_green_real_packet(tmp_path):
    pkt = tmp_path / "packet.md"
    pkt.write_text("# review-diff packaging (diff adjudicator input)\n\n"
                   "## git diff HEAD~1\n- x\n")
    assert run_guard("--guard", "review-diff",
                     "--review-input", str(pkt)).returncode == 0


def test_review_diff_red_codebase_dump(tmp_path):
    dump = tmp_path / "dump.md"
    dump.write_text("src/pkg/module.py\n<< the whole codebase >>\n")
    assert run_guard("--guard", "review-diff",
                     "--review-input", str(dump)).returncode == 2


def test_review_diff_helper_refuses_extra_args():
    p = subprocess.run([str(REPO / "bin" / "tw-review-diff"), "HEAD~1",
                        "crit.md", "extra.md"],
                       capture_output=True, text=True, cwd=str(REPO))
    assert p.returncode == 2


def test_review_diff_output_passes_guard(tmp_path):
    p = subprocess.run([str(REPO / "bin" / "tw-review-diff"), "HEAD~1"],
                       capture_output=True, text=True, cwd=str(REPO))
    assert p.returncode == 0
    pkt = tmp_path / "pkt.md"
    pkt.write_text(p.stdout)
    assert run_guard("--guard", "review-diff",
                     "--review-input", str(pkt)).returncode == 0


# --- lf conditional guard ---------------------------------------------------

def test_lf_inert_without_flag(tmp_path):
    _mk_repo(tmp_path)
    p = run_guard("--guard", "lf", "--repo", str(tmp_path),
                  "--invocation", "tests/test_x.py -q")
    assert p.returncode == 0


def test_lf_red_without_recorded_failure(tmp_path):
    _mk_repo(tmp_path)
    p = run_guard("--guard", "lf", "--repo", str(tmp_path),
                  "--invocation", "--lf --tb=short")
    assert p.returncode == 2


def test_lf_green_with_recorded_failure(tmp_path):
    _mk_repo(tmp_path)
    (tmp_path / ".tw_last_failure").write_text("")
    p = run_guard("--guard", "lf", "--repo", str(tmp_path),
                  "--invocation", "--lf --tb=short")
    assert p.returncode == 0


# --- packet-hash frozen-packet guard ---------------------------------------

def test_packet_hash_inert_by_default():
    assert run_guard("--guard", "packet-hash").returncode == 0


def _repo_with_staged(tmp: Path, rel: str, content: bytes):
    _mk_repo(tmp)
    f = tmp / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_bytes(content)
    subprocess.run(["git", "add", "-A"], cwd=tmp, check=True)
    return f


def test_packet_hash_green(tmp_path):
    _repo_with_staged(tmp_path, "packet/a.txt", b"hello")
    man = tmp_path / "m.json"
    man.write_text(json.dumps(
        [{"path": "packet/a.txt", "hash": hashlib.sha256(b"hello").hexdigest()}]))
    p = run_guard("--guard", "packet-hash", "--repo", str(tmp_path),
                  env={"TW_PACKET_MANIFEST": str(man)})
    assert p.returncode == 0


def test_packet_hash_red_mismatch(tmp_path):
    _repo_with_staged(tmp_path, "packet/a.txt", b"hello")
    man = tmp_path / "m.json"
    man.write_text(json.dumps(
        [{"path": "packet/a.txt", "hash": "0" * 64}]))
    p = run_guard("--guard", "packet-hash", "--repo", str(tmp_path),
                  env={"TW_PACKET_MANIFEST": str(man)})
    assert p.returncode == 2


def test_packet_hash_red_missing_path(tmp_path):
    _mk_repo(tmp_path)
    man = tmp_path / "m.json"
    man.write_text(json.dumps(
        [{"path": "packet/absent.txt", "hash": "0" * 64}]))
    p = run_guard("--guard", "packet-hash", "--repo", str(tmp_path),
                  env={"TW_PACKET_MANIFEST": str(man)})
    assert p.returncode == 2


def test_packet_hash_red_malformed_manifest(tmp_path):
    _mk_repo(tmp_path)
    man = tmp_path / "m.json"
    man.write_text("{not json")
    p = run_guard("--guard", "packet-hash", "--repo", str(tmp_path),
                  env={"TW_PACKET_MANIFEST": str(man)})
    assert p.returncode == 2


# --- ownership guard (convention-based workspace/<role>/ ownership) --------

def test_ownership_red_missing_role(tmp_path):
    _mk_repo(tmp_path)
    p = run_guard("--guard", "ownership", "--repo", str(tmp_path))
    assert p.returncode == 2


def test_ownership_green_same_owner_under_gates(tmp_path):
    _repo_with_staged(
        tmp_path,
        "gates/R01/m001/test_gate.py",
        b"def test_x(): pass\n",
    )
    p = run_guard("--guard", "ownership", "--role", "test-creator(model-strong)",
                  "--repo", str(tmp_path))
    assert p.returncode == 0


def test_ownership_red_worker_touching_test_creator_gates(tmp_path):
    _repo_with_staged(
        tmp_path,
        "gates/R01/m001/test_gate.py",
        b"def test_x(): pass\n",
    )
    p = run_guard("--guard", "ownership", "--role", "worker(model-fast)",
                  "--repo", str(tmp_path))
    assert p.returncode == 2
    assert "gates/R01/m001/test_gate.py" in p.stderr


def test_ownership_red_worker_cannot_edit_own_charter(tmp_path):
    _repo_with_staged(tmp_path, "roles/worker.md", b"# widened\n")
    p = run_guard("--guard", "ownership", "--role", "worker(model-fast)",
                  "--repo", str(tmp_path))
    assert p.returncode == 2
    assert "owner planner" in p.stderr


def test_ownership_red_orchestrator_blocked_from_owner_and_archive(tmp_path):
    _repo_with_staged(tmp_path, "workspace/owner/INVARIANTS.md", b"# Inv\n")
    p1 = run_guard("--guard", "ownership", "--role", "orchestrator(model-mid)",
                   "--repo", str(tmp_path))
    assert p1.returncode == 2
    assert "owner owner" in p1.stderr

    _repo_with_staged(tmp_path, "workspace/_archive/old/LOG.md", b"# Old\n")
    p2 = run_guard("--guard", "ownership", "--role", "orchestrator(model-mid)",
                   "--repo", str(tmp_path))
    assert p2.returncode == 2
    assert "owner owner" in p2.stderr


def test_ownership_direct_call_verdict_workspaces_protected_by_orchestrator(tmp_path):
    """Direct-call verdict directories refuse worker/planner and pass orchestrator as same-owner."""
    for seat in ("plan-reviewer", "test-validator", "diff-adjudicator", "math-reviewer"):
        rel = f"workspace/{seat}/verdict.md"
        _repo_with_staged(tmp_path, rel, b"## Verdict: PASS\n")
        for low_role in ("worker(model-fast)", "planner(model-frontier)"):
            p_bad = run_guard("--guard", "ownership", "--role", low_role,
                              "--repo", str(tmp_path))
            assert p_bad.returncode == 2, f"{low_role} must not write {rel}"
            assert "owner orchestrator" in p_bad.stderr
        p_ok = run_guard("--guard", "ownership", "--role", "orchestrator(model-mid)",
                         "--repo", str(tmp_path))
        assert p_ok.returncode == 0
        assert "rank-above" not in p_ok.stdout


def test_all_registered_roles_have_workspace_and_charter():
    """Every active role has a workspace/<role>/ directory and non-owner seats have roles/<role>.md."""
    sys.path.insert(0, str(REPO / "tools"))
    import ownership_map as om
    for role in om.RANKS:
        assert (REPO / "workspace" / role).is_dir(), f"missing workspace/{role}/"
        if role != "owner":
            assert (REPO / "roles" / f"{role}.md").is_file(), f"missing roles/{role}.md"


def test_one_way_workspace_dependency():
    """One-way dependency law: permanent tests and frozen gates outside workspace/ never reference live workspace/ files."""
    import ast
    exempt = {(REPO / "tests" / "test_protocol_guards.py").resolve()}
    offenders: list[str] = []
    for root_dir in (REPO / "tests", REPO / "gates"):
        if not root_dir.exists():
            continue
        for py in sorted(root_dir.rglob("*.py")):
            if py.resolve() in exempt or "__pycache__" in py.parts:
                continue
            tree = ast.parse(py.read_text(encoding="utf-8"), filename=str(py))
            doc_nodes = set()
            for node in ast.walk(tree):
                if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                    if node.body and isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value, ast.Constant):
                        doc_nodes.add(node.body[0].value)
            for node in ast.walk(tree):
                if isinstance(node, ast.Constant) and isinstance(node.value, str) and node not in doc_nodes:
                    if node.value == "workspace" or "workspace/" in node.value:
                        offenders.append(f"{py.relative_to(REPO)}:{node.lineno}: {node.value!r}")
    assert not offenders, (
        "Permanent tests/gates must not reference workspace/ (one-way dependency law):\n  "
        + "\n  ".join(offenders[:20])
    )


def test_ownership_red_lower_rank_touching_theorist_workspace(tmp_path):
    _repo_with_staged(tmp_path, "workspace/theorist/note.md", b"# Note\n")
    p = run_guard("--guard", "ownership", "--role", "worker(model-fast)",
                  "--repo", str(tmp_path))
    assert p.returncode == 2
    assert "owner theorist" in p.stderr


def test_ownership_green_higher_rank_crossing_is_logged(tmp_path):
    _repo_with_staged(tmp_path, "workspace/planner/SPEC.md", b"# Spec\n")
    p = run_guard("--guard", "ownership", "--role", "orchestrator(model-mid)",
                  "--repo", str(tmp_path))
    assert p.returncode == 0
    log = (tmp_path / ".tw_guards.log").read_text()
    assert "TW_OWNERSHIP rank-above" in log and "workspace/planner/SPEC.md" in log


def test_ownership_hatch_requires_reason_and_logs(tmp_path):
    _repo_with_staged(tmp_path, "AGENTS.md", b"# Protocol\n")
    p_bad = run_guard("--guard", "ownership", "--role", "theorist(model-frontier)",
                      "--repo", str(tmp_path), env={"TW_OWNERSHIP": "1"})
    assert p_bad.returncode == 2
    p_ok = run_guard(
        "--guard", "ownership", "--role", "theorist(model-frontier)",
        "--repo", str(tmp_path),
        env={"TW_OWNERSHIP": "1", "TW_OWNERSHIP_REASON": "owner-directed sync"},
    )
    assert p_ok.returncode == 0
    log = (tmp_path / ".tw_guards.log").read_text()
    assert "TW_OWNERSHIP=1" in log and "owner-directed sync" in log


def test_ownership_shared_lock_blocks_other_role(tmp_path):
    _repo_with_staged(tmp_path, "workspace/_shared/reports/out.md", b"report\n")
    lock = tmp_path / "locks.tsv"
    lock.write_text("advisor\tworkspace/_shared/reports/out.md\n")
    p_blocked = run_guard(
        "--guard", "ownership", "--role", "worker(model-fast)",
        "--repo", str(tmp_path), env={"TW_LOCK_FILE": str(lock)},
    )
    assert p_blocked.returncode == 2
    p_holder = run_guard(
        "--guard", "ownership", "--role", "advisor(model-mid)",
        "--repo", str(tmp_path), env={"TW_LOCK_FILE": str(lock)},
    )
    assert p_holder.returncode == 0


def test_ownership_with_paths_file_ignores_other_session_staged(tmp_path):
    _mk_repo(tmp_path)
    spec = tmp_path / "workspace" / "planner" / "SPEC.md"
    spec.parent.mkdir(parents=True, exist_ok=True)
    spec.write_text("# Spec\n")
    (tmp_path / "src.py").write_text("x = 1\n")
    subprocess.run(
        ["git", "add", "workspace/planner/SPEC.md", "src.py"],
        cwd=tmp_path, check=True,
    )
    pf = tmp_path / "claim.txt"
    pf.write_text("src.py\n")
    p = run_guard("--guard", "ownership", "--role", "worker(model-fast)",
                  "--repo", str(tmp_path), "--paths-file", str(pf))
    assert p.returncode == 0


# --- staged-scope guard (shared-index --only commits) ----------------------

def test_staged_scope_red_missing_paths_file(tmp_path):
    _mk_repo(tmp_path)
    p = run_guard("--guard", "staged-scope", "--repo", str(tmp_path))
    assert p.returncode == 2


def test_staged_scope_red_empty_paths_file(tmp_path):
    _mk_repo(tmp_path)
    pf = tmp_path / "empty.txt"
    pf.write_text("# comment only\n\n")
    p = run_guard("--guard", "staged-scope", "--repo", str(tmp_path),
                  "--paths-file", str(pf))
    assert p.returncode == 2


def test_staged_scope_red_phantom_path(tmp_path):
    _mk_repo(tmp_path)
    pf = tmp_path / "claim.txt"
    pf.write_text("nonexistent.py\n")
    p = run_guard("--guard", "staged-scope", "--repo", str(tmp_path),
                  "--paths-file", str(pf))
    assert p.returncode == 2
    assert "no change against HEAD" in p.stderr


def test_staged_scope_green_subset_leaves_colleague_staged_intact(tmp_path):
    _mk_repo(tmp_path)
    (tmp_path / "mine.py").write_text("a = 1\n")
    (tmp_path / "theirs.py").write_text("b = 2\n")
    subprocess.run(["git", "add", "mine.py", "theirs.py"], cwd=tmp_path, check=True)
    pf = tmp_path / "claim.txt"
    pf.write_text("mine.py\n")
    p = run_guard("--guard", "staged-scope", "--repo", str(tmp_path),
                  "--paths-file", str(pf))
    assert p.returncode == 0
    assert "theirs.py" in p.stderr


def test_staged_scope_red_half_rename(tmp_path):
    _mk_repo(tmp_path)
    subprocess.run(
        [
            "git", "mv",
            "workspace/orchestrator/REVIEW_LOG.md",
            "workspace/orchestrator/REVIEW_LOG_MOVED.md",
        ],
        cwd=tmp_path, check=True,
    )
    pf = tmp_path / "claim.txt"
    pf.write_text("workspace/orchestrator/REVIEW_LOG_MOVED.md\n")
    p = run_guard("--guard", "staged-scope", "--repo", str(tmp_path),
                  "--paths-file", str(pf))
    assert p.returncode == 2
    assert "ONE side only" in p.stderr


# --- commit-trailer CLI contract (--message vs --message-file) -------------

_OK_MSG = "subject line\n\nbody\n\nRole: worker(model-fast)\n"
_OK_FILE = _OK_MSG + "\nCo-authored-by: agent worker(model-fast)\n"


def test_commit_trailer_green_via_message_file(tmp_path):
    """GREEN: matches bin/tw-commit invocation (--message-file only)."""
    mf = tmp_path / "msg.txt"
    mf.write_text(_OK_FILE)
    p = run_guard("--guard", "commit-trailer", "--role",
                  "worker(model-fast)", "--message-file", str(mf))
    assert p.returncode == 0, p.stderr + p.stdout


def test_commit_trailer_red_both_message_args(tmp_path):
    """RED: passing both --message and --message-file must not guess precedence."""
    mf = tmp_path / "msg.txt"
    mf.write_text(_OK_FILE)
    p = run_guard("--guard", "commit-trailer", "--role",
                  "worker(model-fast)", "--message", _OK_MSG,
                  "--message-file", str(mf))
    assert p.returncode == 2
    assert "both set" in (p.stderr + p.stdout)


def test_commit_trailer_red_unreadable_message_file(tmp_path):
    """RED: an unreadable --message-file is a named violation, not a traceback."""
    p = run_guard("--guard", "commit-trailer", "--role",
                  "worker(model-fast)", "--message-file",
                  str(tmp_path / "absent.txt"))
    assert p.returncode == 2
    assert "cannot read" in (p.stderr + p.stdout)


def test_commit_trailer_green_message_only():
    """GREEN: --message alone."""
    p = run_guard("--guard", "commit-trailer", "--role",
                  "worker(model-fast)", "--message", _OK_FILE)
    assert p.returncode == 0, p.stderr + p.stdout


def test_tw_commit_requires_role_arg_before_guards():
    """RED: roleless bin/tw-commit exits 2 before any guard runs."""
    wrapper = REPO / "bin" / "tw-commit"
    p = subprocess.run(
        [str(wrapper), "some message"], capture_output=True, text=True,
        cwd=str(REPO),
    )
    assert p.returncode == 2
    assert "role argument" in (p.stderr + p.stdout)
    assert "missing 'Role:" not in (p.stderr + p.stdout)


# --- scoped-commit byte fidelity, claim parsing, hatch audit (I1) ----------
#
# `git commit --only -- <paths>` records the WORKING-TREE bytes of the claimed
# paths, not the index. A guard that inspects the index therefore checks a
# snapshot the commit does not land (R01). The claim file is likewise parsed by
# the guard (Python) and by the wrapper (bash `read`), and the two disagree on a
# final line without a trailing newline (R02). These tests drive the shipped
# wrapper itself, because the disagreement is between the two languages.

def _mk_commit_repo(tmp: Path) -> Path:
    """Throwaway repo carrying byte copies of the wrapper and the guard modules.

    `bin/tw-commit` cd's to its own parent, so the fixture must own the wrapper;
    the copy is taken from the checkout under test, so RED/GREEN reflects those
    bytes and nothing touches the real index or tree.
    """
    repo = tmp / "repo"
    repo.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    for rel in ("tools/protocol_guards.py", "tools/ownership_map.py",
                "bin/tw-commit"):
        dst = repo / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO / rel, dst)
        dst.chmod(0o755)
    ch = repo / "workspace" / "worker" / "LOG.md"
    ch.parent.mkdir(parents=True, exist_ok=True)
    ch.write_text("line1\nline2\n")
    (repo / "other.txt").write_text("other\n")
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
    subprocess.run(
        ["git", "-c", "user.email=a@b", "-c", "user.name=a",
         "commit", "-q", "-m", "seed"],
        cwd=repo, check=True,
    )
    return repo


def _commit_env(claim: Path | None = None, **extra) -> dict:
    e = dict(os.environ)
    for k in CLEAR:
        e.pop(k, None)
    if claim is not None:
        e["TW_COMMIT_PATHS"] = str(claim)
    e.update(extra)
    return e


_COMMIT_MSG = "test: scoped commit\n\nRole: worker(model-fast)"


def _tw_commit(repo: Path, env: dict):
    return subprocess.run(
        [str(repo / "bin" / "tw-commit"), _COMMIT_MSG, "worker(model-fast)"],
        capture_output=True, text=True, cwd=str(repo), env=env,
    )


def _commit_count(repo: Path) -> int:
    out = subprocess.run(["git", "rev-list", "--count", "HEAD"], cwd=repo,
                         capture_output=True, text=True, check=True).stdout
    return int(out.strip())


def _head_paths(repo: Path) -> list[str]:
    out = subprocess.run(["git", "show", "--pretty=format:", "--name-only",
                          "HEAD"], cwd=repo, capture_output=True, text=True,
                         check=True).stdout
    return [ln for ln in out.splitlines() if ln]


def test_scoped_bytes_working_tree_rewrite_is_refused(tmp_path):
    """RED-first (R01): the guard must judge the bytes `--only` will land."""
    repo = _mk_commit_repo(tmp_path)
    ch = repo / "workspace" / "worker" / "LOG.md"
    claim = tmp_path / "claim.txt"
    claim.write_text("workspace/worker/LOG.md\n")
    ch.write_text("line1\nline2\nline3\n")           # append ...
    subprocess.run(["git", "add", "workspace/worker/LOG.md"], cwd=repo,
                   check=True)                       # ... and stage it
    ch.write_text("line1\nline3\n")                  # then rewrite: line2 gone
    p = _tw_commit(repo, _commit_env(claim))
    assert p.returncode == 2, p.stderr + p.stdout
    assert "LOG.md" in p.stderr
    assert _commit_count(repo) == 1


def test_claim_file_without_final_newline_never_commits_unclaimed(tmp_path):
    """RED-first (R02): one claim parser; a missing EOF newline claims nothing less."""
    repo = _mk_commit_repo(tmp_path)
    ch = repo / "workspace" / "worker" / "LOG.md"
    ch.write_text(ch.read_text() + "line3\n")
    (repo / "unclaimed.txt").write_text("not claimed\n")
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
    claim = tmp_path / "claim.txt"
    claim.write_text("workspace/worker/LOG.md")      # NO trailing newline
    p = _tw_commit(repo, _commit_env(claim))
    assert p.returncode == 0, p.stderr + p.stdout
    assert _head_paths(repo) == ["workspace/worker/LOG.md"]
    still_staged = subprocess.run(
        ["git", "diff", "--cached", "--name-only"], cwd=repo,
        capture_output=True, text=True, check=True).stdout.split()
    assert "unclaimed.txt" in still_staged


def test_claim_empty_in_scoped_mode_refused_with_named_cause(tmp_path):
    """RED-first (R04b): an empty parsed claim is refused, and says which file."""
    repo = _mk_commit_repo(tmp_path)
    (repo / "unclaimed.txt").write_text("not claimed\n")
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
    claim = tmp_path / "claim.txt"
    claim.write_text("# no paths claimed here\n\n")
    p = _tw_commit(repo, _commit_env(claim))
    assert p.returncode == 2, p.stderr + p.stdout
    assert str(claim) in (p.stderr + p.stdout)
    assert _commit_count(repo) == 1


def test_bypass_logged_one_audit_line_per_use(tmp_path):
    """RED-first (R03): every bypass use lands one line in the audit log."""
    repo = _mk_commit_repo(tmp_path)
    (repo / "workspace" / "worker" / "LOG.md").write_text("line1\n")  # deletion
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
    log = repo / ".tw_guards.log"
    assert not log.exists()
    p = run_guard("--guard", "append-only", "--repo", str(repo),
                  env={"TW_GUARDS_BYPASS": "append-only"})
    assert p.returncode == 0, p.stderr
    assert "BYPASS" in p.stderr
    lines = [ln for ln in log.read_text().splitlines() if ln.strip()]
    assert len(lines) == 1, lines
    assert "append-only" in lines[0] and "TW_GUARDS_BYPASS" in lines[0]


def test_lock_unreadable_fails_closed(tmp_path):
    """RED-first (R04a): a lock that cannot be read is not a lock that is clear."""
    repo = _mk_commit_repo(tmp_path)
    shared = repo / "workspace" / "_shared" / "reports" / "out.md"
    shared.parent.mkdir(parents=True, exist_ok=True)
    shared.write_text("report\n")
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
    lock = tmp_path / "locks.tsv"
    lock.mkdir()  # opening a directory fails for every uid, root included
    p = run_guard("--guard", "ownership", "--role", "worker(model-fast)",
                  "--repo", str(repo), env={"TW_LOCK_FILE": str(lock)})
    assert p.returncode == 2, p.stderr + p.stdout
    assert "TW_LOCK_FILE" in p.stderr


def test_packet_hash_scoped_bytes_use_working_tree(tmp_path):
    """RED-first (R01, packet-hash half): judge the bytes `--only` will land."""
    repo = _mk_commit_repo(tmp_path)
    pkt = repo / "packet.txt"
    pkt.write_text("staged\n")
    subprocess.run(["git", "add", "packet.txt"], cwd=repo, check=True)
    pkt.write_text("rewritten\n")            # working tree differs from the index
    claim = tmp_path / "claim.txt"
    claim.write_text("packet.txt\n")
    man = tmp_path / "m.json"
    man.write_text(json.dumps(
        [{"path": "packet.txt",
          "hash": hashlib.sha256(b"rewritten\n").hexdigest()}]))
    env = {"TW_PACKET_MANIFEST": str(man)}
    p_ok = run_guard("--guard", "packet-hash", "--repo", str(repo),
                     "--paths-file", str(claim), env=env)
    assert p_ok.returncode == 0, p_ok.stderr + p_ok.stdout
    man.write_text(json.dumps(
        [{"path": "packet.txt",
          "hash": hashlib.sha256(b"staged\n").hexdigest()}]))
    p_red = run_guard("--guard", "packet-hash", "--repo", str(repo),
                      "--paths-file", str(claim), env=env)
    assert p_red.returncode == 2, p_red.stderr + p_red.stdout
