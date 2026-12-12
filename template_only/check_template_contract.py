#!/usr/bin/env python3
"""Template-only contract check: the adoption slots still exist HERE.

The adopter's suite asserts a **configured** value (`tests/test_quorum_policy.py`,
R18): once an adopter fills a slot, a gate that demanded the raw placeholder would
go red on exactly the step the checklist tells them to perform. The other half of
that split lives here — the template must still ship the slot, or the checklist's
instruction refers to nothing.

This file is deliberately **outside the adopted set**: it asserts a property of
the un-adopted template, which is not a property of anything a consumer owns.
An adopted tree skips it (named cause, exit 0) rather than failing, so a copy
that survives adoption can never redden a consumer's gate.

    python3 template_only/check_template_contract.py [--repo .]

Exit codes: 0 = every check passed, or the tree is already adopted (named
skip); 2 = a check failed, with a named cause.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

# Adoption slots this check owns. One entry per slot the template must ship.
TEMPLATE_SLOTS = {
    "{{ESCALATION_ADDRESSEE}}": {
        "where": ("AGENTS.md", "README.md"),
        "why": "the multi-leg gate escalates to it (§2.17) and §4 of the README "
               "documents it as an adoption parameter",
    },
}

BLOCK_START = "**Multi-leg gate discipline.**"
BLOCK_END = "### 2.18"
ADOPTED_MARKER = "{{PROJECT}}"


def _block(text: str) -> str:
    start = text.index(BLOCK_START)
    end = text.index(BLOCK_END, start)
    return text[start:end]


def _adopted(repo: Path) -> bool:
    """True when the tree has filled its slots: the slot check then does not apply."""
    agents = repo / "AGENTS.md"
    return agents.is_file() and ADOPTED_MARKER not in agents.read_text(encoding="utf-8")


def check(repo: Path) -> tuple[int, list[str]]:
    """Run every template-only check; return (rc, messages)."""
    agents = repo / "AGENTS.md"
    readme = repo / "README.md"
    for path in (agents, readme):
        if not path.is_file():
            return 2, [f"FAIL: {path.name} is absent — this is not a template tree"]

    if _adopted(repo):
        return 0, [
            "SKIP: this tree has filled its adoption slots ({ADOPTED_MARKER} is "
            "absent), so the template-only slot checks do not apply — the "
            "adopter's suite owns the configured-value half (R18)".format(
                ADOPTED_MARKER=ADOPTED_MARKER)
        ]

    messages: list[str] = []
    failures = 0
    block = _block(agents.read_text(encoding="utf-8"))
    readme_text = readme.read_text(encoding="utf-8")
    for slot, spec in sorted(TEMPLATE_SLOTS.items()):
        surfaces = {"AGENTS.md": block, "README.md": readme_text}
        for name in spec["where"]:
            if slot not in surfaces[name]:
                failures += 1
                messages.append(
                    f"FAIL: {slot} is absent from {name} — {spec['why']}"
                )
            else:
                messages.append(f"ok: {slot} present in {name}")
    # A slot that survives only as prose is not a slot the checklist can fill:
    # every template slot must also be a row of the README placeholder table.
    for slot in sorted(TEMPLATE_SLOTS):
        row = re.compile(r"^\|\s*`" + re.escape(slot) + r"`\s*\|", re.MULTILINE)
        if not row.search(readme_text):
            failures += 1
            messages.append(
                f"FAIL: {slot} is not a row of the README placeholder table — "
                "an adoption parameter must be documented, not merely used"
            )
    return (2 if failures else 0), messages


def _tree(root: Path, *, agents: str, readme: str) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    (root / "AGENTS.md").write_text(agents)
    (root / "README.md").write_text(readme)
    return root


def selfcheck() -> int:
    """Prove every branch of `check` can fail — and that the skip is a real skip.

    Pins (all four must pass):
      1. the un-adopted template with the slot   -> exit 0, no FAIL;
      2. the slot absent from the manual block   -> exit 2, named cause;
      3. the slot present but not a README row   -> exit 2, named cause;
      4. an adopted tree (slot filled)           -> exit 0, named SKIP.
    """
    import tempfile

    template_agents = (
        f"# A — {ADOPTED_MARKER}\n\n{BLOCK_START}\n\nescalate to "
        f"`{next(iter(TEMPLATE_SLOTS))}`\n\n{BLOCK_END}\n"
    )
    template_readme = (
        "| Placeholder | Meaning |\n|---|---|\n"
        + "".join(f"| `{slot}` | who |\n" for slot in sorted(TEMPLATE_SLOTS))
    )
    pins: list[tuple[str, bool]] = []
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        rc, out = check(_tree(base / "ok", agents=template_agents, readme=template_readme))
        pins.append(("template with the slot passes", rc == 0))
        rc, out = check(_tree(
            base / "gone",
            agents=f"# A — {ADOPTED_MARKER}\n\n{BLOCK_START}\n\nescalate to `the owner`\n\n{BLOCK_END}\n",
            readme=template_readme))
        pins.append(("a missing slot fails closed", rc == 2 and any("absent" in m for m in out)))
        rc, out = check(_tree(
            base / "nodoc", agents=template_agents, readme="| Placeholder |\n|---|\n"))
        pins.append(("an undocumented slot fails closed",
                     rc == 2 and any("placeholder table" in m for m in out)))
        adopted_agents = template_agents.replace(ADOPTED_MARKER, "consumer").replace(
            next(iter(TEMPLATE_SLOTS)), "the owner")
        rc, out = check(_tree(base / "adopted", agents=adopted_agents, readme=template_readme))
        pins.append(("an adopted tree skips with a named cause",
                     rc == 0 and any(m.startswith("SKIP") for m in out)))
    failed = [name for name, ok in pins if not ok]
    for name, ok in pins:
        print(f"{'PASS' if ok else 'FAIL'}: {name}")
    print(f"{len(pins) - len(failed)}/{len(pins)} PASS")
    return 2 if failed else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repo", default=".", help="repository root (default: .)")
    parser.add_argument("--selfcheck", action="store_true",
                        help="run this check's own pins in throwaway trees")
    args = parser.parse_args(argv)
    if args.selfcheck:
        return selfcheck()
    rc, messages = check(Path(args.repo).resolve())
    for message in messages:
        print(message, file=sys.stderr if message.startswith("FAIL") else sys.stdout)
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
