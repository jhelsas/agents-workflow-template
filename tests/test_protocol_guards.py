"""Hermetic tests for tools/protocol_guards.py and tools/ownership_map.py.

Every guard is exercised with RED (violation -> exit 2) and GREEN (legitimate
workflow -> exit 0) cases, plus INERT cases where applicable. Guards are
invoked as subprocesses, matching bin/tw-* production execution. Every git test
creates an isolated throwaway repository under pytest tmp_path so no test ever
touches the real checkout, index, or channel files.
"""
from __future__ import annotations

import ast
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import warnings
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
GUARD = REPO / "tools" / "protocol_guards.py"
AGENTS = REPO / "AGENTS.md"
PAYLOAD_HELPER = REPO / "tools" / "payload_helper.py"


def _om():
    """The ownership map — the single source for the layer root and the roster."""
    if str(REPO / "tools") not in sys.path:
        sys.path.insert(0, str(REPO / "tools"))
    import ownership_map
    return ownership_map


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
    """The wrapper is driven against a HERMETIC two-commit fixture (R14/P1).

    Before this change it ran with `HEAD~1` against THIS checkout, so the pin
    needed the adopting repository to carry history: a `git archive` export
    (no `.git` at all) and a fresh clone with one commit both failed it. The
    fixture roots the shipped wrapper via symlinked `bin/`+`tools/`, so the
    real wrapper composes a real packet over a repository this test owns.
    Kill test: pass `HEAD~1` to the wrapper from a fixture with one commit ->
    the wrapper exits 128 and this pin goes red.
    """
    fix = _mk_wrapper_fixture(tmp_path / "repo")
    _commit(fix, "README.md", "one\n", "seed")
    _commit(fix, "README.md", "two\n", "second")
    p = subprocess.run([str(fix / "bin" / "tw-review-diff"), "HEAD~1"],
                       capture_output=True, text=True, cwd=str(fix))
    assert p.returncode == 0, p.stderr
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


# Seats the protocol calls optional: the theorist ("optional" in §2.8 rule 6) and
# the optional formal math gate (§2.15's channel table). An adopter may decline to
# staff either, so neither may redden the suite by its absence (R13). The set is
# declared HERE, not inferred from the manual's prose at run time: a check that
# parsed "optional" out of a table would silently change meaning when the wording
# did. A seat that is neither listed below nor present is a plain defect.
OPTIONAL_SEATS = frozenset({"theorist", "math-reviewer"})


def _registry_problems(root: Path, *, layer_present: bool,
                       ranks=None, optional=OPTIONAL_SEATS):
    """Every registered seat needs a workspace (when the layer is shipped) and a
    charter, EXCEPT an optional seat that is absent altogether — that is a
    staffing decision, not a defect. Returns (problems, absent-optional names)."""
    ranks = list(ranks if ranks is not None else _om().RANKS)
    layer_root = root / _om().WORKSPACE_ROOT
    problems: list[str] = []
    absent_optional: list[str] = []
    for role in ranks:
        workspace = layer_root / role
        charter = root / "roles" / f"{role}.md"
        workspace_present = workspace.is_dir()
        charter_present = charter.is_file() or role == "owner"
        if role in optional and not charter_present and not (
            layer_present and workspace_present
        ):
            # Absent altogether (no charter, and no workspace where the layer is
            # shipped) is a staffing decision, not a defect. A seat that is only
            # half-shipped is not "absent" and is reported below.
            absent_optional.append(role)
            continue
        if layer_present and not workspace_present:
            problems.append(f"missing {_om().WORKSPACE_ROOT}{role}/ for seat {role!r}")
        if not charter_present:
            problems.append(f"missing roles/{role}.md for seat {role!r}")
    return problems, sorted(absent_optional)


def test_all_registered_roles_have_workspace_and_charter():
    """Every staffed seat is complete; an absent optional seat is named, not fatal.

    Two defects are pinned here (R12, R13):
    - the workspace half is skipped when the layer is absent, so the permanent
      suite survives the deletion experiment it promises (§2.0);
    - an optional seat that is absent altogether does not redden the suite, and
      is named in the output so the omission is visible rather than silent.
    Kill tests: assert the workspace unconditionally -> red with the layer
    deleted (B4.1); treat every seat as required -> red once an optional seat is
    removed (B4.4).
    """
    problems, absent = _registry_problems(REPO, layer_present=LAYER.is_dir())
    assert problems == [], "\n".join(problems)
    if absent:
        warnings.warn(
            "optional seats not staffed in this tree: " + ", ".join(absent)
            + " — no workspace and no charter; an absent optional seat is a "
            "staffing choice, not a defect",
            stacklevel=1,
        )


def test_registry_tolerates_a_missing_optional_seat_and_names_it(tmp_path):
    """B4.4 / R13: an unstaffed optional seat is a staffing choice, not a defect.

    Kill test: pass `optional=frozenset()` (every seat required) -> the absent
    optional seat below is reported as a missing workspace and charter.
    """
    ranks = ["orchestrator", "worker", "theorist"]
    for role, charter in (("orchestrator", True), ("worker", True), ("theorist", False)):
        (tmp_path / _om().WORKSPACE_ROOT / role).mkdir(parents=True)
        if charter:
            (tmp_path / "roles").mkdir(parents=True, exist_ok=True)
            (tmp_path / "roles" / f"{role}.md").write_text(f"# {role}\n")
    shutil.rmtree(tmp_path / _om().WORKSPACE_ROOT / "theorist")

    problems, absent = _registry_problems(tmp_path, layer_present=True, ranks=ranks)
    assert problems == [], problems
    assert absent == ["theorist"]

    strict, strict_absent = _registry_problems(
        tmp_path, layer_present=True, ranks=ranks, optional=frozenset()
    )
    assert len(strict) == 2 and strict_absent == [], (strict, strict_absent)

    # A required seat is still complete: dropping it IS a defect.
    shutil.rmtree(tmp_path / _om().WORKSPACE_ROOT / "worker")
    problems, _ = _registry_problems(tmp_path, layer_present=True, ranks=ranks)
    assert any("worker" in problem for problem in problems), problems

    # A half-staffed optional seat (workspace present, charter missing) is a
    # defect too: "optional" means absent altogether, never half-shipped.
    (tmp_path / _om().WORKSPACE_ROOT / "theorist").mkdir()
    problems, absent = _registry_problems(tmp_path, layer_present=True, ranks=ranks)
    assert any("theorist" in problem for problem in problems), problems


# --- the one-way dependency law (R19, B4.6) --------------------------------
#
# The law (§2.0): production code, permanent `tests/`, frozen `gates/` and project
# docs must never reference the live coordination layer; the reverse is fine.
#
# What the scan reports: a layer-naming path SEGMENT applied to a
# REPOSITORY-ROOT base. String constants are folded first, so a path assembled
# out of pieces (`_A = "work" + "space"`, `f"{_SEG}/x"`) is reported exactly like
# a literal one — the constant route is the gap the earlier version had. A
# segment reached through the map's single source (`om.WORKSPACE_ROOT`) is NOT
# reported: deriving from the single source is what the law asks for.
#
# Stated limits, so no reader mistakes this for a proof: a bare relative string
# whose base is a throwaway fixture's working directory is indistinguishable from
# a fixture path and is not reported, and neither is a path assembled inside a
# call the scan cannot fold. What it does catch is the shape that actually
# occurred in this tree — `REPO / "<layer>" / ...` in a root test or root tool.
#
# There is no self-exemption. This file is scanned like every other: it names no
# layer literal, because it derives the token from the single source below.

LAYER_TOKEN = _om().WORKSPACE_ROOT.rstrip("/")
SCANNED_PREFIXES = ("tests", "gates", "tools")
ROOT_BASE_NAMES = frozenset(
    {"REPO", "ROOT", "HERE", "BASE", "BASE_DIR", "PROJECT_ROOT", "TOP"}
)


def _fold_string(node, consts):
    """Fold a string expression to a literal, or None when it needs the runtime."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.Name):
        return consts.get(node.id)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        left = _fold_string(node.left, consts)
        right = _fold_string(node.right, consts)
        return None if left is None or right is None else left + right
    if isinstance(node, ast.JoinedStr):
        parts: list[str] = []
        for value in node.values:
            folded = _fold_string(
                value.value if isinstance(value, ast.FormattedValue) else value, consts
            )
            if folded is None:
                return None
            parts.append(folded)
        return "".join(parts)
    return None


def _module_constants(tree):
    """String constants the module defines itself; two passes resolve chains."""
    consts: dict[str, str] = {}
    assignments = [
        node for node in ast.walk(tree)
        if isinstance(node, (ast.Assign, ast.AnnAssign))
    ]
    for _ in range(2):
        for node in assignments:
            values = node.targets if isinstance(node, ast.Assign) else [node.target]
            if node.value is None:
                continue
            folded = _fold_string(node.value, consts)
            if folded is None:
                continue
            for target in values:
                if isinstance(target, ast.Name):
                    consts[target.id] = folded
    return consts


def _root_names(tree):
    """Names that stand for the repository root: the conventions, plus every
    name bound to an expression derived from `__file__`."""
    names = set(ROOT_BASE_NAMES)
    for node in ast.walk(tree):
        if isinstance(node, (ast.Assign, ast.AnnAssign)) and node.value is not None:
            if "__file__" in ast.dump(node.value):
                values = node.targets if isinstance(node, ast.Assign) else [node.target]
                for target in values:
                    if isinstance(target, ast.Name):
                        names.add(target.id)
    return names


def _div_chain(node):
    """`A / b / c` -> [A, b, c]; anything else -> [node]."""
    chain = []
    while isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
        chain.append(node.right)
        node = node.left
    chain.append(node)
    chain.reverse()
    return chain


def _is_root_base(node, roots):
    if isinstance(node, ast.Name) and node.id in roots:
        return True
    return "__file__" in ast.dump(node)


def _one_way_offenders(paths, token=LAYER_TOKEN):
    """Report every layer-naming segment applied to a repository-root base."""
    offenders: list[str] = []
    for path in paths:
        tree = ast.parse(Path(path).read_text(encoding="utf-8"), filename=str(path))
        consts = _module_constants(tree)
        roots = _root_names(tree)
        for node in ast.walk(tree):
            if not (isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div)):
                continue
            chain = _div_chain(node)
            if not _is_root_base(chain[0], roots):
                continue
            for segment in chain[1:]:
                folded = _fold_string(segment, consts)
                if folded is not None and token in folded:
                    offenders.append(f"{path}:{node.lineno}: {folded!r}")
    return sorted(set(offenders))


def _scanned_sources(root: Path):
    """Every python file under the permanent prefixes — `tools/` included (R19)."""
    paths: list[Path] = []
    for base in SCANNED_PREFIXES:
        directory = root / base
        if not directory.exists():
            continue
        paths.extend(
            path for path in sorted(directory.rglob("*.py"))
            if "__pycache__" not in path.parts
        )
    return paths


def test_one_way_workspace_dependency():
    """No root file names the layer: tests/, gates/ AND tools/ are scanned.

    Kill test: restore a literal layer path on a repository-root base — the
    pre-fix shape in this very file was `ARCHIVE_WRITER = REPO / "<layer>" / ...`
    — and it is reported. The constant route is covered by the companion pin.
    """
    offenders = _one_way_offenders(_scanned_sources(REPO))
    assert offenders == [], (
        "Root files must not reference a coordination-layer path (one-way "
        "dependency law, §2.0):\n  " + "\n  ".join(offenders[:20])
    )


def test_one_way_scan_reports_a_constant_and_covers_tools(tmp_path):
    """B4.6: the scan folds constants and does not stop at `tests/`.

    Each injected offender below is a real source file under a throwaway tree
    shaped like this one. Kill tests: scan literal bytes only -> the
    concatenated and f-string offenders go unreported; drop `tools` from the
    prefixes -> the `tools/` offender goes unreported.
    """
    offender_literal = (
        "from pathlib import Path\n"
        "REPO = Path(__file__).resolve().parents[1]\n"
        "SPEC = REPO / 'workspace' / 'planner' / 'SPEC.md'\n"
    )
    offender_constant = (
        "from pathlib import Path\n"
        "_A = 'work'\n"
        "_B = 'space'\n"
        "_SEG = _A + _B\n"
        "ROOT = Path(__file__).parent\n"
        "SPEC = ROOT / _SEG / 'planner' / 'SPEC.md'\n"
    )
    offender_fstring = (
        "from pathlib import Path\n"
        "HERE = Path(__file__).resolve().parent\n"
        "_SEG = 'work' + 'space'\n"
        "LOG = HERE / f'{_SEG}/planner/STATE.md'\n"
    )
    allowed_fixture = (
        "from pathlib import Path\n"
        "def seed(tmp_path):\n"
        "    ch = tmp_path / 'workspace' / 'orchestrator' / 'LOG.md'\n"
        "    return ch\n"
    )
    allowed_single_source = (
        "from pathlib import Path\n"
        "import ownership_map as om\n"
        "REPO = Path(__file__).resolve().parents[1]\n"
        "LAYER = REPO / om.WORKSPACE_ROOT\n"
    )
    (tmp_path / "tools").mkdir()
    (tmp_path / "gates").mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "tools" / "offender_literal.py").write_text(offender_literal)
    (tmp_path / "gates" / "offender_constant.py").write_text(offender_constant)
    (tmp_path / "tests" / "offender_fstring.py").write_text(offender_fstring)
    (tmp_path / "tests" / "allowed_fixture.py").write_text(allowed_fixture)
    (tmp_path / "tests" / "allowed_single_source.py").write_text(allowed_single_source)

    sources = _scanned_sources(tmp_path)
    assert any(path.parts[-2] == "tools" for path in sources), sources
    offenders = _one_way_offenders(sources)
    joined = "\n".join(offenders)
    assert "offender_literal.py" in joined, joined
    assert "offender_constant.py" in joined, joined
    assert "offender_fstring.py" in joined, joined
    assert "allowed_fixture.py" not in joined, joined
    assert "allowed_single_source.py" not in joined, joined


def test_the_manual_states_the_layer_boundary_the_scan_enforces():
    """R19: the manual's sentence must match the law the scan actually applies.

    The pre-fix sentence said harness-only governance checks *live* inside the
    layer — unqualified, so it both contradicted this scan's coverage of `tools/`
    and invited the move that would delete a protocol pin exactly when the layer
    is removed (§8.1). Kill test: restore the unqualified sentence -> red.
    """
    section = (
        AGENTS.read_text(encoding="utf-8")
        .split("### 2.0", 1)[1]
        .split("### 2.1", 1)[0]
    )
    norm = " ".join(section.split()).replace("**", "")
    assert "may live inside `workspace/`" in norm, (
        "§2.0 must permit a harness-only check that guards no permanent behaviour"
    )
    assert "stays at root" in norm, (
        "§2.0 must require a protocol check at root, so it outlives the layer"
    )
    assert "Harness-only governance checks live inside" not in norm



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


# --- B2: ownership map, channel predicate, compaction scope, archive (I2) ---
#
# Each pin states the class it protects and the mutation that must turn it red.
# `om` is imported directly, exactly as `test_all_registered_roles...` does: the
# map is the single source both the manual's table and the guard are checked
# against, so a test that re-listed the channels itself would pin nothing.

AGENTS = REPO / "AGENTS.md"
PAYLOAD_HELPER = REPO / "tools" / "payload_helper.py"

# Derived from the map's single source, never written as a layer-path literal:
# a root test that spelled the layer out is exactly the offender the one-way scan
# (above) reports, and there is no self-exemption to hide behind.
LAYER = REPO / _om().WORKSPACE_ROOT
ARCHIVE_WRITER = LAYER / "orchestrator" / "archive_payload.py"


def _require_layer(script: Path = ARCHIVE_WRITER) -> None:
    """Skip (never error) when the coordination layer is absent.

    The deletion invariant is the point: with the layer deleted, the permanent
    suite must still run, and a pin for an in-layer script has nothing to pin.
    """
    if not script.is_file():
        pytest.skip(f"coordination layer absent — {script.name} is not shipped")


def _mk_channel_repo(tmp: Path, rel: str, text: str) -> Path:
    """Throwaway repo whose seed commit carries one (possibly guarded) file."""
    tmp.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-q"], cwd=tmp, check=True)
    f = tmp / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text)
    subprocess.run(["git", "add", "-A"], cwd=tmp, check=True)
    subprocess.run(
        ["git", "-c", "user.email=a@b", "-c", "user.name=a",
         "commit", "-q", "-m", "seed"],
        cwd=tmp, check=True,
    )
    return f


def _stage(repo: Path) -> None:
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True)


def test_registry_append_only(tmp_path):
    """B2.1 / R06: the documented process registry is a guarded channel.

    Kill test: remove `workspace/orchestrator/REGISTRY.md` from
    ownership_map.GUARDED_CHANNELS -> the deletion below exits 0 and this pin
    goes red.
    """
    ch = _mk_channel_repo(
        tmp_path, "workspace/orchestrator/REGISTRY.md",
        "### R-001 — first\n- class: claim-exceeds-evidence\n",
    )
    assert run_guard("--guard", "append-only", "--repo", str(tmp_path)).returncode == 0
    ch.write_text("### R-002 — supersedes R-001\n- class: identity-drift\n")
    _stage(tmp_path)
    p = run_guard("--guard", "append-only", "--repo", str(tmp_path))
    assert p.returncode == 2, p.stderr + p.stdout
    assert "REGISTRY.md" in p.stderr


def test_insertion_is_rewrite(tmp_path):
    """B2.2 / R06: an insertion between two existing lines is a rewrite.

    Kill test: judge deletions only (the pre-fix `--numstat` rule) -> the
    insertion below has zero deleted lines and exits 0, so this pin goes red.
    """
    ch = _mk_channel_repo(tmp_path, "workspace/worker/LOG.md", "line1\nline2\n")
    ch.write_text(ch.read_text() + "line3\n")          # the append still passes
    _stage(tmp_path)
    assert run_guard("--guard", "append-only", "--repo", str(tmp_path)).returncode == 0
    ch.write_text("line1\nINSERTED\nline2\nline3\n")   # no deleted line at all
    _stage(tmp_path)
    p = run_guard("--guard", "append-only", "--repo", str(tmp_path))
    assert p.returncode == 2, p.stderr + p.stdout
    assert "LOG.md" in p.stderr and "prefix" in p.stderr


def _channel_table() -> list[tuple[str, str]]:
    """Parse the manual's single-owner channel table into (path, guard) rows."""
    rows: list[tuple[str, str]] = []
    in_table = False
    for line in AGENTS.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if stripped.startswith("|") and "Workspace path" in stripped and "Guard" in stripped:
            in_table = True
            continue
        if in_table:
            if not stripped.startswith("|"):
                break
            cells = [c.strip() for c in stripped.strip("|").split("|")]
            if not cells or set(cells[0]) <= {"-"}:
                continue
            rows.append((cells[0].strip("`"), cells[-1]))
    return rows


def test_channel_table_matches_predicate(tmp_path):
    """B2.3 / R06: the manual's table and the predicate are the same set.

    Two directions, two kill tests: delete a row from the manual (or add a
    channel path the table does not name) -> red; add a stray name to the
    predicate -> the name-set comparison goes red.
    """
    om = _om()
    rows = _channel_table()
    assert len(rows) >= 12, rows
    table_text = AGENTS.read_text(encoding="utf-8")
    subtrees = {p.rstrip("/") for p in om.GUARDED_SUBTREES}
    unguarded_declared = {p.rstrip("/") for p in om.UNGUARDED_CHANNELS}
    guarded_rows = set()
    unguarded_rows = set()
    for path, guard in rows:
        p = path.rstrip("/")
        if "append-only" in guard.lower():
            if p in subtrees:
                guarded_rows.add(p)
                continue
            guarded_rows.add(p)
            assert p in om.GUARDED_CHANNELS, f"{p} is labelled append-only but unguarded"
            assert om.is_append_only_channel(p), p
        else:
            assert "not guarded" in guard or "not byte-guarded" in guard, (p, guard)
            unguarded_rows.add(p)
            assert p in unguarded_declared, f"{p} is declared unguarded in the map"
    assert guarded_rows == set(om.GUARDED_CHANNELS) | subtrees, (
        sorted(guarded_rows ^ (set(om.GUARDED_CHANNELS) | subtrees))
    )
    assert unguarded_rows == unguarded_declared, sorted(
        unguarded_rows ^ unguarded_declared
    )
    # Stray-name check: every guarded channel NAME is named by the table.
    for name in om.channel_names():
        assert name in table_text, f"{name} is guarded but no row names it"


def test_compaction_scope(tmp_path):
    """B2.4 / R07: the hatch cannot touch a frozen gate record or an archival record.

    Kill test: make the hatch a blanket key (exempt every covered path) -> both
    refusals below exit 0 and this pin goes red.
    """
    env = {"TW_COMPACTION": "1", "TW_COMPACTION_REASON": "scheduled, witnessed"}
    frozen = _mk_channel_repo(tmp_path / "gate", "gates/GATE_MANIFEST.md",
                              "| gate | sha256 |\n| m001 | abc |\n")
    frozen.write_text("| gate | sha256 |\n")
    _stage(tmp_path / "gate")
    p_frozen = run_guard("--guard", "append-only", "--repo", str(tmp_path / "gate"),
                         env=env)
    assert p_frozen.returncode == 2, p_frozen.stderr + p_frozen.stdout
    assert "GATE_MANIFEST.md" in p_frozen.stderr

    record = _mk_channel_repo(tmp_path / "rec", "workspace/_archive/advisor/NOTES.md",
                              "dated note one\ndated note two\n")
    record.write_text("collapsed\n")
    _stage(tmp_path / "rec")
    p_rec = run_guard("--guard", "append-only", "--repo", str(tmp_path / "rec"),
                      env=env)
    assert p_rec.returncode == 2, p_rec.stderr + p_rec.stdout

    # GREEN control: an eligible channel still compacts, and the use is logged.
    ok = _mk_channel_repo(tmp_path / "ok", "workspace/orchestrator/LOG.md",
                          "round 1\nround 2\n")
    ok.write_text("rounds 1-2 collapsed\n")
    _stage(tmp_path / "ok")
    p_ok = run_guard("--guard", "append-only", "--repo", str(tmp_path / "ok"), env=env)
    assert p_ok.returncode == 0, p_ok.stderr + p_ok.stdout
    assert "TW_COMPACTION=1" in (tmp_path / "ok" / ".tw_guards.log").read_text()


def test_identity_and_prefix(tmp_path):
    """B2.5 / R05: an unregistered role is refused, and claimed prefixes are owned.

    Kill tests: rank an unknown label at 0 -> the first exit 0; drop `tools/`
    from OWNED -> the second exits 0.
    """
    # An unmapped path the unknown label COULD commit if it were ranked 0.
    _repo_with_staged(tmp_path / "unknown", "src/project_module.py", b"VALUE = 1\n")
    p_unknown = run_guard("--guard", "ownership", "--role", "mystery(model-x)",
                          "--repo", str(tmp_path / "unknown"))
    assert p_unknown.returncode == 2, p_unknown.stderr + p_unknown.stdout
    assert "not a registered role" in p_unknown.stderr

    _repo_with_staged(tmp_path / "prefix", "tools/payload_helper.py", b"# rewritten\n")
    p_prefix = run_guard("--guard", "ownership", "--role", "worker(model-fast)",
                         "--repo", str(tmp_path / "prefix"))
    assert p_prefix.returncode == 2, p_prefix.stderr + p_prefix.stdout
    assert "tools/payload_helper.py" in p_prefix.stderr
    assert "owner planner" in p_prefix.stderr

    # GREEN control: the adopter's own source tree stays writable.
    _repo_with_staged(tmp_path / "green", "src/project_module.py", b"VALUE = 1\n")
    p_src = run_guard("--guard", "ownership", "--role", "worker(model-fast)",
                      "--repo", str(tmp_path / "green"))
    assert p_src.returncode == 0, p_src.stderr + p_src.stdout


def _run_tool(script: Path, *args: str, cwd: Path | None = None):
    return subprocess.run([sys.executable, str(script), *args],
                          capture_output=True, text=True, cwd=str(cwd or REPO))


def test_agent_id_traversal(tmp_path):
    """B2.6 / R11: `.` and `..` are refused by the helper AND the writer.

    Kill test: restore the permissive `^[A-Za-z0-9_.-]+$` pattern -> both tools
    accept the id, the writer resolves the archive path outside its subtree,
    and this pin goes red.
    """
    repo = tmp_path / "trav"
    repo.mkdir()
    p = _run_tool(PAYLOAD_HELPER, "write", "--agent-id", "..", "--session", "s1",
                  "--task", "x", "--repo", str(repo))
    assert p.returncode == 2, p.stderr + p.stdout
    assert "invalid agent-id" in p.stderr

    # The writer half needs the layer; with the layer deleted it is not shipped,
    # so it skips rather than erroring (the deletion invariant, §2.0 / R12).
    _require_layer()
    p = _run_tool(ARCHIVE_WRITER, "archive", "--agent-id", "..", "--repo", str(repo))
    assert p.returncode == 2, p.stderr + p.stdout
    assert "invalid agent-id" in p.stderr

    dotted = _run_tool(PAYLOAD_HELPER, "write", "--agent-id", "a..b", "--session",
                       "s1", "--task", "x", "--repo", str(repo))
    assert dotted.returncode == 2, dotted.stderr + dotted.stdout

    # Nothing was created anywhere outside the archive subtree.
    strays = [q for q in repo.rglob("gen-*.md") if "/payload/" not in str(q)]
    assert not strays, strays
    assert not list((repo / ".agents" / "payloads").glob("*.md"))


def test_status_transition(tmp_path):
    """B2.7 / R08: a status change is an appended line, never an in-place edit.

    The guard half is a CONTROL, not a new mechanism: the strict prefix rule
    already refuses an in-place edit and already permits an append (B1 landed
    the byte-snapshot rule). What is red before this pin is the manual: it told
    the writer to edit a `**Status:**` field in an append-only channel.
    Kill tests: restore the editable status field to the §2.6 format -> the
    prose assertion goes red; weaken the predicate to deletion-counting -> the
    in-place edit below (which deletes no line, it replaces one) stays green.
    """
    ch = _mk_channel_repo(tmp_path, "workspace/planner/SPEC.md",
                          "## Milestone 1\n**Status transitions**\n2026-01-01 — pending\n")
    ch.write_text(ch.read_text() + "2026-01-02 — in progress\n")   # appended form
    _stage(tmp_path)
    assert run_guard("--guard", "append-only", "--repo", str(tmp_path)).returncode == 0
    ch.write_text(ch.read_text().replace("2026-01-01 — pending", "2026-01-01 — done"))
    _stage(tmp_path)
    p = run_guard("--guard", "append-only", "--repo", str(tmp_path))
    assert p.returncode == 2, p.stderr + p.stdout

    manual = AGENTS.read_text(encoding="utf-8")
    section = manual.split("### 2.6 Required", 1)[1].split("### 2.7", 1)[0]
    assert "**Status:** pending" not in section
    assert "Status transitions" in section
    assert "never edited" in section


def test_archive_write_once(tmp_path):
    """B2.8 / R09: an archived generation cannot be rewritten once it is committed.

    The guard is the chosen option (R07 landed first, so the hatch no longer
    reaches the archive). Kill test: drop the archive subtree from
    `is_append_only_channel` -> the rewrite below exits 0 and this pin goes red.
    """
    repo = tmp_path / "arch"
    repo.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    _require_layer()  # the writer is an in-layer script: skip when the layer is gone
    w = _run_tool(PAYLOAD_HELPER, "write", "--agent-id", "worker", "--session", "s1",
                  "--task", "scope", "--repo", str(repo))
    assert w.returncode == 0, w.stderr + w.stdout
    a = _run_tool(ARCHIVE_WRITER, "archive", "--agent-id", "worker", "--repo", str(repo))
    assert a.returncode == 0, a.stderr + a.stdout
    gen = repo / "workspace" / "orchestrator" / "payload" / "worker" / "gen-01-s1.md"
    assert gen.is_file(), a.stdout
    _stage(repo)
    subprocess.run(["git", "-c", "user.email=a@b", "-c", "user.name=a",
                    "commit", "-q", "-m", "archive"], cwd=repo, check=True)

    gen.write_text(gen.read_text().replace("scope", "a different scope"))
    _stage(repo)
    p = run_guard("--guard", "append-only", "--repo", str(repo))
    assert p.returncode == 2, p.stderr + p.stdout
    assert "gen-01-s1.md" in p.stderr

    # GREEN control: a NEW generation is a new file, so it is not a rewrite.
    nxt = gen.parent / "gen-02-s1.md"
    nxt.write_text("---\n{\"agent_id\": \"worker\", \"session\": \"s1\", "
                   "\"generation\": 2, \"status\": \"active\"}\n---\n\nnew\n")
    _stage(repo)
    p_new = run_guard("--guard", "append-only", "--repo", str(repo))
    assert p_new.returncode == 2  # the rewritten gen-01 is still in the snapshot
    subprocess.run(["git", "checkout", "HEAD", "--", "workspace"], cwd=repo, check=True)
    nxt.write_text(nxt.read_text())
    _stage(repo)
    assert run_guard("--guard", "append-only", "--repo", str(repo)).returncode == 0


# --- runner, failure marker, and the frozen-corpus command (B3) --------------
#
# Every test below runs the SHIPPED wrapper from a throwaway fixture root (the
# real `bin/` and `tools/` reachable through symlinks), so a marker, a cache or
# a commit it writes never lands in this checkout.

def _mk_wrapper_fixture(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    (root / "tests").mkdir(exist_ok=True)
    for name in ("bin", "tools"):
        os.symlink(REPO / name, root / name)
    return root


def _commit(root: Path, rel: str, content: str, message: str) -> None:
    if not (root / ".git").exists():
        subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    f = root / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(content)
    subprocess.run(["git", "add", "--", rel], cwd=root, check=True)
    subprocess.run(["git", "-c", "user.email=a@b", "-c", "user.name=a",
                    "commit", "-q", "-m", message], cwd=root, check=True)


def _tw(fix: Path, *args: str):
    return subprocess.run([str(fix / "bin" / "tw-test"), *args],
                          capture_output=True, text=True, cwd=str(fix))


def test_lf_loop_works_after_a_failure(tmp_path):
    """B3.1 / R16: the documented last-failed rerun must collect (P3 gone).

    Kill test: restore `-p no:cacheprovider` in `bin/tw-test` -> the plugin
    that owns `--lf` is gone and the rerun exits 4 ("unrecognized
    arguments") instead of 1.
    """
    fix = _mk_wrapper_fixture(tmp_path / "repo")
    shutil.copy(REPO / "tests" / ".fixtures" / "test_lf_fixture.py",
                fix / "tests" / "test_lf_fixture.py")
    first = _tw(fix, "tests/test_lf_fixture.py", "-q")
    assert first.returncode == 1, first.stdout + first.stderr
    assert (fix / ".tw_last_failure").exists()

    second = _tw(fix, "--lf", "--tb=short", "tests/test_lf_fixture.py")
    out = second.stdout + second.stderr
    assert "unrecognized arguments" not in out, out
    assert second.returncode == 1, out
    # The rerun SELECTED the planted failure: the green case is not re-run.
    assert "1 failed" in out and "1 passed" not in out, out


def test_lf_guard_names_an_invocation_error_as_a_possible_cause(tmp_path):
    """R15: the refusal says what "no recorded failure" can also mean."""
    fix = _mk_wrapper_fixture(tmp_path / "repo")
    p = run_guard("--guard", "lf", "--repo", str(fix),
                  "--invocation", "--lf --tb=short")
    assert p.returncode == 2, p.stderr + p.stdout
    msg = p.stdout + p.stderr
    assert "no recorded failure" in msg, msg
    assert "usage" in msg.lower() or "invocation" in msg.lower(), msg


def test_usage_error_records_no_failure(tmp_path):
    """B3.3 / R15: a usage error is not "a test failed" (P3's marker defect).

    Kill test: write the marker on any non-zero return -> the `--not-a-flag`
    run below leaves `.tw_last_failure` behind and this pin goes red.
    """
    fix = _mk_wrapper_fixture(tmp_path / "repo")
    (fix / "tests" / "test_ok.py").write_text("def test_ok():\n    assert True\n")
    p = _tw(fix, "--not-a-flag", "tests/")
    assert p.returncode == 4, p.stdout + p.stderr
    assert not (fix / ".tw_last_failure").exists()

    ok = _tw(fix, "tests/test_ok.py", "-q")
    assert ok.returncode == 0, ok.stdout + ok.stderr
    assert not (fix / ".tw_last_failure").exists()


def test_staged_scope_names_a_missing_parent_on_an_unborn_branch(tmp_path):
    """B3.5 / R14 / P21: a missing parent is diagnosed as a missing parent.

    A valid claim on an unborn branch used to fall through to the phantom
    list and come back as "typo or missing edit" (exit 2). Kill test: compare
    against `HEAD` unconditionally -> the valid claim below exits 2 naming a
    typo again.
    """
    repo = tmp_path / "unborn"
    repo.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    (repo / "newfile.txt").write_text("x\n")
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
    claim = tmp_path / "claim.txt"
    claim.write_text("newfile.txt\n")

    ok = run_guard("--guard", "staged-scope", "--repo", str(repo),
                   "--paths-file", str(claim))
    out = ok.stdout + ok.stderr
    assert ok.returncode == 0, out
    assert "no parent commit" in out, out
    assert "typo" not in out, out

    # A genuinely absent path is still refused, still naming the real cause.
    claim.write_text("absent.txt\n")
    bad = run_guard("--guard", "staged-scope", "--repo", str(repo),
                    "--paths-file", str(claim))
    bad_out = bad.stdout + bad.stderr
    assert bad.returncode == 2, bad_out
    assert "no parent commit" in bad_out, bad_out
    assert "typo" not in bad_out, bad_out


# --- the frozen gate corpus (B3.6, B3.7) ------------------------------------
#
# A RED-first gate is red by construction, so it cannot live in a suite required
# to be green. `bin/tw-gates` is that separate command: it runs the frozen tree
# with the gate's declared class driving the diagnosis, and it is NOT reachable
# from `bin/tw-suite`.

GATE_RED = "def test_gate():\n    assert 1 == 2\n"
GATE_GREEN = "def test_gate():\n    assert True\n"
_SHA = "0" * 64


def _corpus_repo(root: Path, rows, gates) -> Path:
    """A throwaway gate tree: `(path, kind)` manifest rows plus their files."""
    (root / "gates").mkdir(parents=True, exist_ok=True)
    head = ["# Gate Manifest", "",
            "| Round / Milestone | Path | Kind | Killable | SHA-256 | Verdict |",
            "|---|---|---|---|---|---|"]
    for i, (path, kind) in enumerate(rows, start=1):
        head.append(f"| `R{i:02d} / m{i:03d}` | `{path}` | `{kind}` | "
                    f"mutant 1/1 | `{_SHA}` | `PASS` |")
    (root / "gates" / "GATE_MANIFEST.md").write_text("\n".join(head) + "\n")
    for rel, body in gates.items():
        f = root / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(body)
    return root


def _gates(repo: Path, *args: str):
    return subprocess.run([str(REPO / "bin" / "tw-gates"), *args,
                           "--repo", str(repo)],
                          capture_output=True, text=True)


def test_gates_corpus_is_red_for_a_red_first_gate(tmp_path):
    """B3.6 / R20 / I6: the corpus command is red where the suite stays green."""
    repo = _corpus_repo(tmp_path / "corpus",
                        [("gates/R01/m001/test_gate.py", "RED-first")],
                        {"gates/R01/m001/test_gate.py": GATE_RED})
    p = _gates(repo, "--expect-class")
    out = p.stdout + p.stderr
    assert p.returncode != 0, out
    assert "RED-first" in out, out

    # The separation is structural: the green suite collects `tests/` only.
    suite_src = (REPO / "bin" / "tw-suite").read_text()
    assert "gates" not in suite_src, suite_src
    assert "tests/" in suite_src, suite_src


def test_gates_green_baseline_gate_failing_is_a_regression(tmp_path):
    """I6's kill direction: a GREEN-baseline gate that fails reddens the corpus."""
    repo = _corpus_repo(tmp_path / "corpus",
                        [("gates/R01/m001/test_gate.py", "GREEN-baseline")],
                        {"gates/R01/m001/test_gate.py": GATE_RED})
    p = _gates(repo, "--expect-class")
    out = p.stdout + p.stderr
    assert p.returncode != 0, out
    assert "regression" in out.lower(), out


def test_gates_expect_class_refuses_an_undeclared_gate(tmp_path):
    """No declared class => no expectation => fail closed (R30)."""
    repo = _corpus_repo(tmp_path / "corpus",
                        [("gates/R01/m001/test_gate.py", "GREEN-baseline")],
                        {"gates/R01/m001/test_gate.py": GATE_GREEN,
                         "gates/R02/m002/test_gate.py": GATE_GREEN})
    p = _gates(repo, "--expect-class")
    out = p.stdout + p.stderr
    assert p.returncode == 2, out
    assert "undeclared" in out.lower(), out


def test_gates_same_basename_collect_together(tmp_path):
    """B3.7 / R20 / P17: identical gate basenames collect without an error.

    Kill test: drop `--import-mode=importlib` from `bin/tw-gates` ->
    pytest's default import mode raises "import file mismatch" and this pin
    goes red.
    """
    repo = _corpus_repo(tmp_path / "corpus",
                        [("gates/R01/m001/test_gate.py", "GREEN-baseline"),
                         ("gates/R02/m002/test_gate.py", "GREEN-baseline")],
                        {"gates/R01/m001/test_gate.py": GATE_GREEN,
                         "gates/R02/m002/test_gate.py": GATE_GREEN})
    p = _gates(repo, "-q")
    out = p.stdout + p.stderr
    assert "import file mismatch" not in out.lower(), out
    assert p.returncode == 0, out


def test_gates_missing_argument_fails_closed():
    """The wrapper's interface is fail-closed: a flag with no value exits 2."""
    p = subprocess.run([str(REPO / "bin" / "tw-gates"), "--repo"],
                       capture_output=True, text=True)
    assert p.returncode == 2, p.stdout + p.stderr
    assert "usage" in (p.stdout + p.stderr).lower(), p.stdout + p.stderr


# --- the detachability invariant (B4.1, I3) ---------------------------------
#
# §2.0 promises that deleting the coordination layer leaves the permanent suite
# intact. Until now nothing tested the promise against the shipped suite: a pin
# inside the layer asserted that every registered seat HAD a directory inside the
# layer, so the experiment failed on its own test. This harness performs the
# experiment the manual describes and requires it to pass.
#
# Inner recursion is bounded by an inherited environment marker: the exported copy
# runs the same file, so its detach pin skips (a named skip), giving exactly one
# real run at each level.

DETACH_MARKER = "TW_DETACH_HARNESS"


def test_permanent_suite_survives_deleting_the_coordination_layer(tmp_path):
    """B4.1 / R12: export the tree without the layer, run the permanent suite.

    The export is a working-tree copy, not `git archive HEAD`: a committed-state
    export would test the last commit instead of the change set under review. The
    layer is not copied at all and then deleted — it is never copied, so a large
    layer costs nothing and the pin holds whether or not this checkout has one.

    Kill test: assert a layer path unconditionally anywhere in `tests/` (the
    pre-fix form of `test_all_registered_roles_have_workspace_and_charter`) ->
    the exported run exits 1 and this pin goes red.
    """
    if os.environ.get(DETACH_MARKER):
        pytest.skip("inner run of the detach harness (layer already deleted)")

    layer_name = _om().WORKSPACE_ROOT.rstrip("/")

    def _ignore(directory, names):
        skip = {name for name in names if name in {".git", "__pycache__", ".pytest_cache"}}
        if Path(directory).resolve() == REPO and layer_name in names:
            skip.add(layer_name)
        return skip

    export = tmp_path / "export"
    shutil.copytree(REPO, export, ignore=_ignore)
    assert not (export / _om().WORKSPACE_ROOT).exists()

    env = dict(os.environ)
    env[DETACH_MARKER] = "1"
    run = subprocess.run(
        [str(export / "bin" / "tw-suite")],
        cwd=str(export), capture_output=True, text=True, env=env,
    )
    out = run.stdout + run.stderr
    assert run.returncode == 0, (
        "the permanent suite must pass with the coordination layer deleted "
        "(§2.0 detachability):\n" + out[-4000:]
    )
    assert " failed" not in out, out[-2000:]


# --- B6: the packet contract, the gate record, and who commits what --------
#
# Instruments: I13 (packets, gate records, contract hooks) and I5's
# chain-consistency rule. Every pin below names the mutation that must turn it
# red. The packet contract has ONE authoritative record — the Markdown gate
# record under `gates/` — and ONE documented conversion step, which these tests
# execute from that record's own bytes so the instruction an adopter follows and
# the thing the suite exercises cannot drift apart.

GATE_RECORD = REPO / "gates" / "GATE_MANIFEST.md"
CONVERTER_FENCE = "bash gate-record-to-packet-manifest"

GOOD_RUN = "bin/tw-gates --expect-class"
GOOD_BASE = "abc1234"


def _conversion_step() -> str:
    """The documented conversion step, read from its single home."""
    text = GATE_RECORD.read_text(encoding="utf-8")
    m = re.search(r"```" + re.escape(CONVERTER_FENCE) + r"\n(.*?)\n```", text,
                  re.S)
    assert m, f"no documented '{CONVERTER_FENCE}' block in {GATE_RECORD}"
    return m.group(1)


def _record_header() -> list:
    """The shipped record's header row and separator (one schema source)."""
    lines = GATE_RECORD.read_text(encoding="utf-8").splitlines()
    for i, ln in enumerate(lines):
        if ln.lstrip().startswith("|") and "Path" in ln and "SHA-256" in ln:
            return [ln, lines[i + 1]]
    raise AssertionError("the gate record declares no column header")


def _record_row(path: str, kind: str, run: str, base: str, sha: str,
                verdict: str = "PASS", round_: str = "R01 / m001") -> str:
    """One row in the SHIPPED column order, so a reorder cannot hide.

    The cells are placed by column *name*, exactly as an author fills them in:
    a fixture written positionally would keep passing after the record's columns
    were reordered, which is the drift this pin exists to catch.
    """
    values = {"Round / Milestone": round_, "Path": path, "Kind": kind,
              "Run command": run, "Base revision": base, "SHA-256": sha,
              "Validator verdict": verdict}
    header = [c.strip().strip("`")
              for c in _record_header()[0].strip().strip("|").split("|")]
    missing = [name for name in values if name not in header]
    assert not missing, f"the record is missing column(s): {missing}"
    return "| " + " | ".join(f"`{values[name]}`" for name in header) + " |"


def _record_repo(root: Path, rows: list, gates: dict) -> Path:
    """A throwaway tree carrying the SHIPPED record schema and given rows."""
    (root / "gates").mkdir(parents=True, exist_ok=True)
    (root / "gates" / "GATE_MANIFEST.md").write_text(
        "\n".join(["# Gate Manifest", ""] + _record_header() + rows) + "\n")
    for rel, body in gates.items():
        f = root / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(body)
    return root


def _convert(repo: Path):
    """Run the documented conversion step verbatim, in the given tree."""
    return subprocess.run(["bash", "-c", _conversion_step()],
                          capture_output=True, text=True, cwd=str(repo))


def _sha_of(repo: Path, rel: str) -> str:
    return hashlib.sha256((repo / rel).read_bytes()).hexdigest()


def _packet(fix: Path, *args: str):
    return subprocess.run([str(fix / "bin" / "tw-review-diff"), *args],
                          capture_output=True, text=True, cwd=str(fix))


def _two_commit_fixture(tmp_path: Path) -> Path:
    fix = _mk_wrapper_fixture(tmp_path / "repo")
    _commit(fix, "README.md", "one\n", "seed")
    _commit(fix, "README.md", "two\n", "second")
    return fix


def test_review_diff_packet_includes_untracked_content(tmp_path):
    """B6.1 / R33 / P15: a new untracked file appears in the packet.

    Kill test: drop the untracked section from `bin/tw-review-diff` -> the
    token is absent and this pin goes red (P15 reproduces: 0 hits).
    """
    fix = _two_commit_fixture(tmp_path)
    (fix / "new_mod.py").write_text("UNTRACKED_TOKEN_9f3 = 1\n")
    p = _packet(fix, "HEAD~1")
    assert p.returncode == 0, p.stderr
    assert "UNTRACKED_TOKEN_9f3" in p.stdout, p.stdout
    assert "## untracked" in p.stdout, p.stdout


def test_review_diff_packet_red_missing_criteria_source(tmp_path):
    """B6.1 / R33 / P15: a named criteria file that does not exist exits 2.

    Kill test: restore the silent `[ -f "$CRIT" ]` skip -> the packet is
    emitted without its criteria and this pin goes red.
    """
    fix = _two_commit_fixture(tmp_path)
    p = _packet(fix, "HEAD~1", "absent_criteria.md")
    assert p.returncode == 2, p.stdout + p.stderr
    assert "absent_criteria.md" in p.stderr, p.stderr


def test_review_diff_packet_states_what_the_validator_checks(tmp_path):
    """B6.1 / R33: the packet states the validator's scope, and the scope is exact.

    The claim is a limit, not a strength: the guard checks the two header
    markers and sniffs no content. A packet carrying the markers and no diff
    body therefore passes. That is the documented behaviour and it must not
    drift into an implied content review (Hazard 15: a claim the mechanism does
    not back is worse than a stated limit).
    """
    fix = _two_commit_fixture(tmp_path)
    p = _packet(fix, "HEAD~1")
    assert p.returncode == 0, p.stderr
    assert "validator" in p.stdout.lower(), p.stdout
    assert "sniff" in p.stdout.lower(), p.stdout
    header_only = tmp_path / "hdr.md"
    header_only.write_text("# review-diff packaging (diff adjudicator input)\n"
                           "\n## git diff HEAD~1\n")
    q = run_guard("--guard", "review-diff", "--review-input", str(header_only))
    assert q.returncode == 0, q.stderr


def test_review_diff_packet_carries_a_pinned_digest(tmp_path):
    """B6.3 / R32 / invariant 2: the packet pins the digest of what it carries.

    Kill test: print a constant digest, or none -> the second packet's digest
    stops differing from the first and this pin goes red.
    """
    fix = _two_commit_fixture(tmp_path)
    p1 = _packet(fix, "HEAD~1")
    assert p1.returncode == 0, p1.stderr
    m1 = re.search(r"pinned input digest sha256:([0-9a-f]{64})", p1.stdout)
    assert m1, p1.stdout
    _commit(fix, "README.md", "three\n", "third")
    p2 = _packet(fix, "HEAD~1")
    m2 = re.search(r"pinned input digest sha256:([0-9a-f]{64})", p2.stdout)
    assert m2, p2.stdout
    assert m1.group(1) != m2.group(1), "the digest does not discriminate"


def test_review_diff_packet_carries_gate_evidence_and_test_log(tmp_path):
    """B6.3 / R32: the canonical adjudicator packet is four parts, not two.

    Kill test: drop either option from `bin/tw-review-diff` -> that part is
    absent and this pin goes red (the rubric would receive a packet it cannot
    judge).
    """
    fix = _two_commit_fixture(tmp_path)
    crit = tmp_path / "criteria.md"
    crit.write_text("C1: the packet carries four parts\n")
    gate = tmp_path / "gate-evidence.txt"
    gate.write_text("GATE_EVIDENCE_TOKEN_42\n")
    log = tmp_path / "test-log.txt"
    log.write_text("1 passed, TESTLOG_TOKEN_77\n")
    p = _packet(fix, "HEAD~1", "--criteria", str(crit),
                "--gate-evidence", str(gate), "--test-log", str(log))
    assert p.returncode == 0, p.stderr
    for token in ("C1: the packet carries four parts", "GATE_EVIDENCE_TOKEN_42",
                  "TESTLOG_TOKEN_77"):
        assert token in p.stdout, p.stdout


def test_packet_hash_empty_gate_record_in_a_gated_tree_is_refused(tmp_path):
    """B6.2 / R31 / P16: an authorised-but-empty record is not a packet.

    Kill test: let the conversion step emit `[]` -> the empty record is
    reported as success again (P16 reproduces: `0 entry(s) verified`).
    """
    gate = "gates/R01/m001/test_gate.py"
    repo = _record_repo(tmp_path / "gated", [], {gate: GATE_GREEN})
    p = _convert(repo)
    out = (p.stdout + p.stderr).lower()
    assert p.returncode == 2, p.stdout + p.stderr
    assert "empty gate record" in out, p.stdout + p.stderr
    assert "inert" not in out, p.stdout + p.stderr


def test_packet_hash_inert_state_is_named_distinctly(tmp_path):
    """B6.2 / R31: "no gates yet" is inert, and it says so in its own words.

    Kill test: return the inert case as an emitted `[]` -> the empty and the
    inert states collapse into one outcome again.
    """
    inert = _record_repo(tmp_path / "empty", [], {})
    p = _convert(inert)
    assert p.returncode == 0, p.stdout + p.stderr
    assert "inert" in p.stdout.lower(), p.stdout
    assert p.stdout.strip() == "" or not p.stdout.strip().startswith("["), p.stdout
    gated = _record_repo(tmp_path / "gated", [],
                         {"gates/R01/m001/test_gate.py": GATE_GREEN})
    q = _convert(gated)
    assert q.returncode == 2, q.stdout + q.stderr
    assert "inert" not in (q.stdout + q.stderr).lower(), q.stdout + q.stderr


def test_packet_hash_consumes_the_record_the_creator_writes(tmp_path):
    """B6.3 / R29 / I13: one record, one conversion, one consumer.

    The test-creator writes the Markdown record; the documented step converts
    it; `guard_packet_hash` consumes the result. Nothing else declares a hash.

    Kill test: change a gate blob after the record was written -> the guard
    exits 2, so the record is genuinely bound to the bytes.
    """
    gate = "gates/R01/m001/test_gate.py"
    repo = _record_repo(tmp_path / "record", [], {gate: GATE_GREEN})
    sha = _sha_of(repo, gate)
    _record_repo(repo,
                 [_record_row(gate, "GREEN-baseline", GOOD_RUN, GOOD_BASE, sha)],
                 {gate: GATE_GREEN})
    p = _convert(repo)
    assert p.returncode == 0, p.stdout + p.stderr
    assert json.loads(p.stdout) == [{"path": gate, "hash": sha}], p.stdout

    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
    man = tmp_path / "packet-manifest.json"
    man.write_text(p.stdout)
    ok = run_guard("--guard", "packet-hash", "--repo", str(repo),
                   env={"TW_PACKET_MANIFEST": str(man)})
    assert ok.returncode == 0, ok.stdout + ok.stderr

    (repo / gate).write_text(GATE_GREEN + "\n# drifted\n")
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
    red = run_guard("--guard", "packet-hash", "--repo", str(repo),
                    env={"TW_PACKET_MANIFEST": str(man)})
    assert red.returncode == 2, red.stdout + red.stderr


def test_packet_hash_refuses_a_row_missing_run_command_or_base(tmp_path):
    """B6.3 / R29: the record carries the fields the consumer and reader need."""
    gate = "gates/R01/m001/test_gate.py"
    repo = _record_repo(tmp_path / "record", [], {gate: GATE_GREEN})
    sha = _sha_of(repo, gate)
    for run, base, want in (("", GOOD_BASE, "run command"),
                            (GOOD_RUN, "", "base revision")):
        _record_repo(repo,
                     [_record_row(gate, "GREEN-baseline", run, base, sha)],
                     {gate: GATE_GREEN})
        p = _convert(repo)
        assert p.returncode == 2, p.stdout + p.stderr
        assert want in p.stderr.lower(), p.stderr


def test_packet_hash_empty_refused(tmp_path):
    """B6a / R31's unclosed half / C-01: a hand-written `[]` is not a packet.

    The documented conversion already refuses an empty record over a gated
    tree (B6.2), but a manifest written BY HAND bypassed the conversion and
    reported `0 entry(s) verified` with exit 0 -- the empty packet and the
    inert state were indistinguishable to the guard itself.

    The predicate is the conversion's own "gated tree" condition, so the two
    readers of the record cannot drift: `gates/` holds at least one
    `test_*.py` => a packet is expected, and a parsed manifest with 0 entries
    in that phase is a packet defect, not an inert run.

    Kill tests, both directions:
      * delete the clause -> the gated `[]` case exits 0 and this pin is red;
      * make the clause catch the inert case too (fail on an unset manifest,
        or on an empty manifest in an ungated tree) -> the last two cases go
        red, because "inert" must stay a distinct, honest outcome.
    """
    gate = "gates/R01/m001/test_gate.py"
    man = tmp_path / "empty-packet.json"
    man.write_text("[]", encoding="utf-8")

    # 1. `[]` over a GATED tree: the phase expects a packet -> exit 2.
    gated = _record_repo(tmp_path / "gated", [], {gate: GATE_GREEN})
    p = run_guard("--guard", "packet-hash", "--repo", str(gated),
                  env={"TW_PACKET_MANIFEST": str(man)})
    out = (p.stdout + p.stderr).lower()
    assert p.returncode == 2, p.stdout + p.stderr
    assert "0 entries in a gated phase" in out, p.stdout + p.stderr
    assert "distinct outcome" in out, p.stdout + p.stderr
    assert "0 entry(s) verified" not in out, p.stdout + p.stderr

    # 2. No manifest at all in a GATED tree: still inert, still exit 0.
    q = run_guard("--guard", "packet-hash", "--repo", str(gated))
    assert q.returncode == 0, q.stdout + q.stderr
    assert "inert" in q.stdout.lower(), q.stdout + q.stderr

    # 3. `[]` over an UNGATED tree: nothing is expected, and the guard says
    #    so in the inert vocabulary instead of claiming 0 verified entries.
    ungated = tmp_path / "ungated"
    ungated.mkdir()
    r = run_guard("--guard", "packet-hash", "--repo", str(ungated),
                  env={"TW_PACKET_MANIFEST": str(man)})
    assert r.returncode == 0, r.stdout + r.stderr
    assert "inert" in r.stdout.lower(), r.stdout + r.stderr
    assert "0 entry(s) verified" not in (r.stdout + r.stderr), r.stdout + r.stderr


def test_gate_manifest_baseline_follows_the_declared_class(tmp_path):
    """B6.4 / R30: a GREEN-baseline gate is not demanded red, and the record says so.

    The fixture carries the SHIPPED record schema, so this pin also proves the
    corpus command still reads the record it is shipped beside.

    Kill test: reinstate "treat the frozen gate as a failing baseline and
    iterate until green" -> the prose half goes red; mis-order the record's
    columns -> the corpus half goes red.
    """
    gate = "gates/R01/m001/test_gate.py"
    repo = _record_repo(tmp_path / "preserve", [], {gate: GATE_GREEN})
    _record_repo(repo,
                 [_record_row(gate, "GREEN-baseline", GOOD_RUN, GOOD_BASE,
                              _sha_of(repo, gate))],
                 {gate: GATE_GREEN})
    p = _gates(repo, "--expect-class")
    assert p.returncode == 0, p.stdout + p.stderr
    assert "GREEN-baseline" in (p.stdout + p.stderr), p.stdout + p.stderr

    text = GATE_RECORD.read_text(encoding="utf-8")
    assert re.search(r"baseline step", text, re.I), text
    assert re.search(r"declared class", text, re.I), text
    assert "failing baseline" not in text.lower(), text
    assert re.search(r"iterate until green", text, re.I) is None, text


def test_chain_consistency_committers_and_landing_points():
    """B6.5 / R28 / I5: four artifacts, one committer each, review before landing.

    Kill test: delete a committer cell, or move the hash-pinning step ahead of
    the test-validator step -> this pin goes red.
    """
    text = AGENTS.read_text(encoding="utf-8")
    start = text.index("### 2.16")
    sect = text[start:text.index("### 2.17", start)]

    assert "Worker / Orchestrator" not in sect, "two committers for one artifact"

    rows = []
    for line in sect.splitlines():
        if not line.lstrip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) != 5:
            continue
        if not set("".join(cells)) - set("-: "):
            continue
        rows.append(cells)
    header, table = rows[0], rows[1:]
    assert header[0].lower().startswith("artifact"), header
    artifacts = [r[0].strip("`* ").lower() for r in table]
    assert artifacts == ["plan", "candidate record", "frozen gate",
                         "implementation"], artifacts
    roles = r"`(planner|test-creator|worker|orchestrator)`"
    for r in table:
        assert len(re.findall(roles, r[3])) == 1, r
        assert r[4].strip(), r
        assert "review" in header[2].lower(), header

    # The record's own sentence and the chain agree on the order.
    assert sect.index("Test Validator") < sect.index("pinned"), \
        "the chain pins the hash before validation"
    rec = GATE_RECORD.read_text(encoding="utf-8")
    assert re.search(r"after the .*PASS", rec, re.I), rec
    assert re.search(roles, rec), rec

    readme = (REPO / "README.md").read_text(encoding="utf-8")
    worker_row = next(ln for ln in readme.splitlines()
                      if ln.lstrip().startswith("|") and "**worker**" in ln)
    assert "`gates/`" in worker_row, worker_row
    assert "workspace/test-creator/" not in worker_row, worker_row


def test_readme_states_only_the_closed_verdict_vocabulary():
    """B5 interlock / I12: a file B6 touches may not re-introduce a retired token."""
    readme = (REPO / "README.md").read_text(encoding="utf-8")
    for retired in ("APPROVE", "NEEDS_CLARIFICATION", "INCONCLUSIVE", "HEURISTIC"):
        assert retired not in readme, f"retired verdict token in README: {retired}"
    for line in readme.splitlines():
        if line.lstrip().startswith("|") and "`PASS`" in line:
            assert "`VOID`" in line, line
