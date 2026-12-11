"""Stage-4 exit gate: the §2.17 multi-leg quorum block must state the four
quorum cells, name the escalation placeholder, and contain NO hardcoded leg count.

The protocol is written in terms of `N` legs on purpose: the adopter chooses `N`
at adoption, so a bare number in the normative text would silently fix a shape
that is meant to be a choice. This gate reads `AGENTS.md`, isolates the
multi-leg block, and checks it. It is built to FAIL, not to decorate: the
mutation-control tests below prove that a hardcoded count or a deleted cell turns
the same predicate red.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
AGENTS = ROOT / "AGENTS.md"

BLOCK_START = "**Multi-leg gate discipline.**"
BLOCK_END = "### 2.18"

# The four quorum cells, each keyed to a distinctive phrase from the block.
CELLS = {
    "unanimous approve": "Every leg `APPROVE` → `APPROVE`.",
    "unanimous fail": "Every leg `FAIL` → `FAIL`.",
    "fail majority": "`FAIL` majority → `FAIL`",
    "otherwise escalate": "Otherwise",
}
ESCALATION_PLACEHOLDER = "{{ESCALATION_ADDRESSEE}}"
HARDCODED_COUNT = re.compile(r"\b(three|two|triple)\b", re.IGNORECASE)


def _block() -> str:
    """The multi-leg quorum block, bounded by its own markers."""
    text = AGENTS.read_text(encoding="utf-8")
    start = text.index(BLOCK_START)
    end = text.index(BLOCK_END, start)
    return text[start:end]


def _violations(block: str) -> list[str]:
    """Every defect the gate rejects in a candidate block."""
    problems: list[str] = []
    for name, marker in CELLS.items():
        if marker not in block:
            problems.append(f"missing quorum cell: {name} (marker {marker!r})")
    if ESCALATION_PLACEHOLDER not in block:
        problems.append(
            f"missing escalation placeholder {ESCALATION_PLACEHOLDER!r} — the "
            "escalation target must stay an adoption placeholder"
        )
    hits = sorted({m.group(0).lower() for m in HARDCODED_COUNT.finditer(block)})
    if hits:
        problems.append(
            "hardcoded leg count in the block: " + ", ".join(hits)
            + " — the leg count is an adoption choice (N), never a literal"
        )
    return problems


# --- the block is real and locatable ---------------------------------------


def test_the_multi_leg_block_is_locatable():
    assert len(_block()) > 200


# --- the gate against the live protocol text -------------------------------


def test_current_block_states_all_four_quorum_cells():
    block = _block()
    for name, marker in CELLS.items():
        assert marker in block, f"quorum cell not stated: {name}"


def test_current_block_names_the_escalation_placeholder():
    assert ESCALATION_PLACEHOLDER in _block()


def test_current_block_has_no_hardcoded_leg_count():
    assert HARDCODED_COUNT.findall(_block()) == []


def test_current_block_passes_the_gate():
    assert _violations(_block()) == []


# --- mutation controls: the gate MUST be able to fail -----------------------


@pytest.mark.parametrize("count", ["three", "two", "triple"])
def test_gate_rejects_a_hardcoded_leg_count(count):
    """Mutation: injecting a bare count must turn the gate red."""
    mutated = _block() + f"\nA {count}-leg seat is the only supported shape.\n"
    problems = _violations(mutated)
    assert any("hardcoded leg count" in p for p in problems), problems


@pytest.mark.parametrize("name", sorted(CELLS))
def test_gate_rejects_a_missing_quorum_cell(name):
    """Mutation: deleting a cell must turn the gate red."""
    mutated = _block().replace(CELLS[name], "")
    problems = _violations(mutated)
    assert any(name in p for p in problems), problems


def test_gate_rejects_a_replaced_escalation_placeholder():
    """Mutation: hardcoding the escalation addressee must turn the gate red."""
    mutated = _block().replace(ESCALATION_PLACEHOLDER, "the owner")
    problems = _violations(mutated)
    assert any("escalation placeholder" in p for p in problems), problems
