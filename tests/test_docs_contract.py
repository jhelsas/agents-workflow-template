"""B7 — the adoption path: prerequisites, placeholders, maps, links, sweep.

One pin per acceptance criterion of the plan's §9-B7, each naming the mutation
that must turn it red (the plan's §10 kill-test column). The instrument is
`tools/check_docs.py`, driven exactly as the checklist tells an adopter to run
it (`bin/tw-sweep`); the kill tests drive it over a copy of the tree with one
defect injected.

Every pin is layer-tolerant: the same file runs inside the detach harness
(§2.0), where `workspace/` is absent, and a check whose contract spans the
layer names that as a skip rather than failing.
"""
from __future__ import annotations

import importlib.util
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _om():
    """The ownership map, so no layer path is retyped here (one-way law)."""
    spec = importlib.util.spec_from_file_location(
        "ownership_map", ROOT / "tools" / "ownership_map.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


LAYER = ROOT / _om().WORKSPACE_ROOT.rstrip("/")
TEMPLATE = "{{PROJECT}}" in (ROOT / "AGENTS.md").read_text(encoding="utf-8")
template_only = pytest.mark.skipif(
    not TEMPLATE,
    reason="adopted tree: the check is template-side and names a named skip")
LAYER_PRESENT = LAYER.is_dir()
needs_layer = pytest.mark.skipif(
    not LAYER_PRESENT,
    reason="coordination layer absent: this contract spans the layer (detach harness)")
TOOL = ROOT / "tools" / "check_docs.py"

# Paths this handoff adds to the tracked set. `git ls-files` cannot see them
# before the commit, and a map that omitted them would be stale on purpose.
PENDING = (
    "tools/check_docs.py",
    "bin/tw-sweep",
    "tiers.toml",
    "tests/test_docs_contract.py",
    "workspace/orchestrator/REGISTRY.md",
)

# Runtime droppings and another session's untracked file: a copy of the tracked
# tree has none of them, so a fixture tree matches `git ls-files` exactly.
COPY_IGNORE = shutil.ignore_patterns(
    ".git", "__pycache__", ".pytest_cache", ".tw_guards.log",
    ".tw_last_failure", "harness.md")


def sweep(check: str, repo: Path = ROOT, pending=PENDING):
    cmd = [sys.executable, str(TOOL), "--check", check, "--repo", str(repo)]
    for path in pending:
        cmd += ["--pending", path]
    return subprocess.run(cmd, capture_output=True, text=True, cwd=str(repo))


def copy_tree(tmp_path: Path) -> Path:
    """A fixture tree with an exact inventory: the copy is its own git index.

    Without an index the linter would read the generated map instead, and a
    newly injected file would be invisible — the kill test would pass for the
    wrong reason.
    """
    dest = tmp_path / "tree"
    shutil.copytree(ROOT, dest, ignore=COPY_IGNORE, symlinks=True)
    for cmd in (["git", "init", "-q"], ["git", "add", "-A"]):
        subprocess.run(cmd, cwd=str(dest), check=True, capture_output=True)
    return dest


def stage(tree: Path) -> None:
    """Re-index after adding a file: the fixture's inventory is its own index."""
    subprocess.run(["git", "add", "-A"], cwd=str(tree), check=True, capture_output=True)


def mutate(tree: Path, rel: str, old: str, new: str) -> None:
    path = tree / rel
    text = path.read_text(encoding="utf-8")
    assert old in text, f"fixture mutation target absent from {rel}: {old!r}"
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def append(tree: Path, rel: str, extra: str) -> None:
    path = tree / rel
    path.write_text(path.read_text(encoding="utf-8") + extra, encoding="utf-8")


# --- B7.1 -----------------------------------------------------------------

@template_only
def test_b7_1_every_invoked_binary_is_declared(tmp_path):
    """B7.1 / I9: the checklist declares every prerequisite the tooling uses.

    Kill tests: call an undeclared binary (`jq`) from a wrapper -> red; invoke
    the bare `python` instead of `python3` -> red.
    """
    result = sweep("prereqs")
    assert result.returncode == 0, result.stderr + result.stdout

    tree = copy_tree(tmp_path)
    extra = tree / "bin" / "tw-extra"
    extra.write_text("#!/usr/bin/env bash\njq -r .version < /dev/null\n", encoding="utf-8")
    extra.chmod(0o755)
    stage(tree)
    result = sweep("prereqs", repo=tree, pending=())
    assert result.returncode == 2, result.stdout
    assert "jq" in result.stderr, result.stderr

    tree2 = copy_tree(tmp_path / "second")
    mutate(tree2, "bin/tw-suite", "python3 -B -m pytest", "python -B -m pytest")
    result = sweep("prereqs", repo=tree2, pending=())
    assert result.returncode == 2, result.stdout
    assert "bare name `python`" in result.stderr, result.stderr


# --- B7.2 -----------------------------------------------------------------

@needs_layer
@template_only
def test_b7_2_placeholder_audit_is_two_directional(tmp_path):
    """B7.2 / I4: no dead documented row, no undocumented parameter.

    Kill tests: add an undocumented upper-snake slot -> red; add a documented
    row nothing uses -> red.
    """
    result = sweep("placeholders")
    assert result.returncode == 0, result.stderr + result.stdout

    tree = copy_tree(tmp_path)
    append(tree, "AGENTS.md", "\nUndocumented: " + "{{" + "BRAND_NEW_SLOT" + "}}" + "\n")
    result = sweep("placeholders", repo=tree, pending=())
    assert result.returncode == 2, result.stdout
    assert "BRAND_NEW_SLOT" in result.stderr, result.stderr

    tree2 = copy_tree(tmp_path / "second")
    mutate(tree2, "README.md",
           "| `{{ESCALATION_ADDRESSEE}}`",
           "| `" + "{{" + "NOT_USED_ANYWHERE" + "}}" + "` | a dead row | `x` |\n| `{{ESCALATION_ADDRESSEE}}`")
    result = sweep("placeholders", repo=tree2, pending=())
    assert result.returncode == 2, result.stdout
    assert "NOT_USED_ANYWHERE" in result.stderr, result.stderr


# --- B7.3 -----------------------------------------------------------------

def test_b7_3_tier_map_has_exactly_one_home(tmp_path):
    """B7.3 / I7: the tier->model map lives in one file; a tier is a symbol.

    Kill tests: assign a model id in the manual -> red; drop a tier from
    `tiers.toml` -> red.
    """
    assert (ROOT / "tiers.toml").is_file()
    result = sweep("agnosticism")
    assert result.returncode == 0, result.stderr + result.stdout

    tree = copy_tree(tmp_path)
    assignment = '\nThe worker runs on model = "' + "vendor" + "/" + "model-7" + '".\n'
    append(tree, "AGENTS.md", assignment)
    result = sweep("agnosticism", repo=tree, pending=())
    assert result.returncode == 2, result.stdout
    assert "model assignment" in result.stderr, result.stderr

    tree2 = copy_tree(tmp_path / "second")
    mutate(tree2, "tiers.toml", 'frontier = "unset"\n', "")
    result = sweep("agnosticism", repo=tree2, pending=())
    assert result.returncode == 2, result.stdout
    assert "frontier" in result.stderr, result.stderr


# --- B7.4 -----------------------------------------------------------------

def test_b7_4_every_link_and_section_reference_resolves(tmp_path):
    """B7.4 / I5: links resolve from their base; every § and rule N exists.

    Kill tests: a broken relative link -> red; a section that does not exist ->
    red; a rule number that does not exist -> red.
    """
    result = sweep("refs")
    assert result.returncode == 0, result.stderr + result.stdout

    tree = copy_tree(tmp_path)
    append(tree, "AGENTS.md", "\nSee [the missing page](docs/missing.md).\n")
    result = sweep("refs", repo=tree, pending=())
    assert result.returncode == 2, result.stdout
    assert "docs/missing.md" in result.stderr, result.stderr

    tree2 = copy_tree(tmp_path / "second")
    append(tree2, "AGENTS.md", "\nSee §9.9 for the rule.\n")
    result = sweep("refs", repo=tree2, pending=())
    assert result.returncode == 2, result.stdout
    assert "§9.9" in result.stderr, result.stderr

    tree3 = copy_tree(tmp_path / "third")
    append(tree3, "AGENTS.md", "\nSee §2.10 rule 9 for the rule.\n")
    result = sweep("refs", repo=tree3, pending=())
    assert result.returncode == 2, result.stdout
    assert "no rule 9" in result.stderr, result.stderr


# --- B7.5 -----------------------------------------------------------------

@needs_layer
@template_only
def test_b7_5_folder_map_equals_the_tracked_inventory(tmp_path):
    """B7.5 / I5: the map is a checked block, not a drawing.

    Kill tests: add a file without regenerating -> red; delete a map line ->
    red.
    """
    result = sweep("map")
    assert result.returncode == 0, result.stderr + result.stdout

    tree = copy_tree(tmp_path)
    (tree / "gates" / "extra_gate.py").write_text("# new\n", encoding="utf-8")
    stage(tree)
    result = sweep("map", repo=tree, pending=())
    assert result.returncode == 2, result.stdout
    assert "extra_gate.py" in result.stderr, result.stderr

    tree2 = copy_tree(tmp_path / "second")
    mutate(tree2, "README.md", "  tw-gates\n", "")
    result = sweep("map", repo=tree2, pending=())
    assert result.returncode == 2, result.stdout
    assert "tw-gates" in result.stderr, result.stderr


# --- B7.6 -----------------------------------------------------------------

@template_only
def test_b7_6_rename_instruction_is_generated_not_enumerated(tmp_path):
    """B7.6 / I5: one command over the whole tree, never a hand list.

    Kill test: restore a fixed list of paths -> red (it missed the ignore
    file, which is the defect R48 records).
    """
    result = sweep("rename")
    assert result.returncode == 0, result.stderr + result.stdout

    tree = copy_tree(tmp_path)
    mutate(tree, "README.md", "git grep -l 'tw-'",
           "git grep -l 'tw-' -- bin/ AGENTS.md roles/ tools/protocol_guards.py")
    result = sweep("rename", repo=tree, pending=())
    assert result.returncode == 2, result.stdout
    assert "explicit path list" in result.stderr, result.stderr


# --- B7.7 -----------------------------------------------------------------

def test_b7_7_the_bounded_sweep_is_a_real_killable_command(tmp_path):
    """B7.7 / I5: scope, pass criterion, and an injection that turns it red."""
    wrapper = ROOT / "bin" / "tw-sweep"
    assert wrapper.is_file() and os.access(wrapper, os.X_OK), "bin/tw-sweep missing"

    # The handoff's own files are not yet tracked: declare them, exactly as a
    # pre-commit run must. After the commit the same flags are a no-op.
    pending: list[str] = []
    for path in PENDING:
        pending += ["--pending", path]
    clean = subprocess.run([str(wrapper), *pending], cwd=str(ROOT),
                           capture_output=True, text=True)
    assert clean.returncode == 0, clean.stdout + clean.stderr
    assert "ok [sweep]" in clean.stdout, clean.stdout

    tree = copy_tree(tmp_path)
    append(tree, "AGENTS.md", "\nSee [nowhere](nope/nothing.md).\n")
    dirty = subprocess.run([str(tree / "bin" / "tw-sweep")],
                           cwd=str(tree), capture_output=True, text=True)
    assert dirty.returncode == 2, dirty.stdout
    assert "FAIL [refs]" in dirty.stderr, dirty.stderr


# --- B7.9 -----------------------------------------------------------------

def test_b7_9_effort_instruction_has_a_fallback(tmp_path):
    """B7.9 / I5 + I7: the pin is an instruction, with a fallback for a host
    that exposes no control. Kill test: delete the fallback -> red."""
    result = sweep("effort")
    assert result.returncode == 0, result.stderr + result.stdout

    tree = copy_tree(tmp_path)
    mutate(tree, "AGENTS.md",
           " If your host\n   exposes no effort control, record the equivalent setting it applied — the\n"
           "   default you got — in the same table.",
           "")
    result = sweep("effort", repo=tree, pending=())
    assert result.returncode == 2, result.stdout
    assert "fallback" in result.stderr, result.stderr


# --- B7.10 ----------------------------------------------------------------

def test_b7_10_usage_strings_are_uniform(tmp_path):
    """B7.10 / I5: one spelling per argument, balanced brackets.

    Kill tests: a second spelling of one command's first argument -> red; an
    unbalanced bracket -> red.
    """
    result = sweep("usage")
    assert result.returncode == 0, result.stderr + result.stdout

    tree = copy_tree(tmp_path)
    mutate(tree, "AGENTS.md", "`bin/tw-test <target>`", "`bin/tw-test <node>`")
    result = sweep("usage", repo=tree, pending=())
    assert result.returncode == 2, result.stdout
    assert "spellings" in result.stderr, result.stderr

    tree2 = copy_tree(tmp_path / "second")
    mutate(tree2, "AGENTS.md", "`bin/tw-test <target>`", "`bin/tw-test <target`")
    result = sweep("usage", repo=tree2, pending=())
    assert result.returncode == 2, result.stdout
    assert "unbalanced" in result.stderr, result.stderr


# --- the carried defects ---------------------------------------------------

@template_only
def test_carried_readme_map_lists_every_wrapper_and_the_template_only_set():
    """Carried 2: the folder map omits neither `bin/tw-gates` nor
    `template_only/`."""
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    start = readme.index("<!-- BEGIN FOLDER MAP")
    block = readme[start:readme.index("<!-- END FOLDER MAP -->")]
    assert "tw-gates" in block, block
    assert "template_only/" in block, block
    for wrapper in sorted(p.name for p in (ROOT / "bin").iterdir()):
        assert wrapper in block, f"{wrapper} missing from the folder map"


@template_only
def test_carried_copy_step_excludes_the_template_only_check():
    """Carried 3: "copy everything" would copy `template_only/`."""
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    step = readme[readme.index("1. **Copy the tracked skeleton**"):]
    step = step[:step.index("2. **Configure host adapters")]
    assert "template_only/" in step, step
    assert "grep -zvE" in step, "no exclusion in the copy command"
    assert "ls-files -z" in step, step


@template_only
def test_carried_theorist_row_uses_the_closed_vocabulary():
    """Carried 1: no retired verdict token survives in a README row."""
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    row = next(line for line in readme.splitlines()
               if line.lstrip().startswith("|") and "theorist** *(gate mode" in line)
    assert "`PASS` / `FAIL` / `VOID`" in row, row
    assert "HEURISTIC" not in readme


def test_carried_manual_lists_every_wrapper_in_the_environment_section():
    """Carried 5: §2.2 names every wrapper that exists."""
    agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    section = agents[agents.index("### 2.2 Environment wrappers"):]
    section = section[:section.index("### 2.3")]
    for wrapper in sorted(p.name for p in (ROOT / "bin").iterdir()):
        assert f"bin/{wrapper}" in section, f"bin/{wrapper} is not documented in §2.2"


@pytest.mark.skipif(not (LAYER / "planner" / "STATE.md").is_file(),
                    reason="coordination layer absent (detach harness)")
def test_carried_situation_report_corrects_the_math_owner_by_append():
    """Carried 4: the situation report's owner row is corrected by an appended
    line, never an in-place edit — and the appended line is the correction."""
    state = LAYER / "planner" / "STATE.md"
    text = state.read_text(encoding="utf-8")
    assert "## 9. Appended Corrections" in text, text[-800:]
    tail = text[text.index("## 9. Appended Corrections"):]
    assert "MATH-REVIEW.md" in tail and "orchestrator" in tail, tail
    assert "docs/" in tail, tail
    committed = subprocess.run(
        ["git", "show", "HEAD:workspace/planner/STATE.md"],
        cwd=str(ROOT), capture_output=True, text=True)
    if committed.returncode == 0:
        # Everything committed is preserved, except the ONE dead link this
        # batch repaired in place; the rest of the change is a pure append.
        repairs = (
            ("[GATE_MANIFEST.md](../gates/GATE_MANIFEST.md)",
             "[GATE_MANIFEST.md](../../gates/GATE_MANIFEST.md)"),
            ("bin/tw-test <node>  # targeted", "bin/tw-test <target>  # targeted"),
        )
        base = committed.stdout
        for old, new in repairs:
            base = base.replace(old, new)
        base = base.rstrip("\n")
        assert text.startswith(base), (
            "the correction rewrote committed bytes instead of appending")


def test_carried_math_reviewer_charter_names_the_orchestrator_as_owner():
    """Carried 4 (second half): the charter already says who writes the ledger."""
    charter = (ROOT / "roles" / "math-reviewer.md").read_text(encoding="utf-8")
    assert "orchestrator" in charter
    assert "single writer" in charter, charter[:1200]
