"""§2.17 multi-leg block: a total decision rule, stated in machine-checkable form.

Two jobs, kept apart (R17, R18):

1. **The block must state a total decision rule.** The gate below reads
   `AGENTS.md`, isolates the multi-leg block between its own markers, and checks
   that each quorum cell is present *with the action it prescribes* — not merely
   with a substring that a semantically replaced cell would still satisfy. On top
   of that it evaluates a reference implementation of the block's rule over a
   transition matrix (one leg, odd and even leg counts, a tie, a missing leg, an
   out-of-schema token, a zero-leg configuration) and requires exactly one
   outcome per input. A hardcoded numeric leg count, a replaced escalation step,
   or a rule that is partial over the inputs turns it red; the mutation controls
   at the bottom prove each half is killable.

2. **The adopter's suite asserts a configured addressee** (R18). The raw
   `{{SLOT}}` is a *template* property and is asserted by the template-only check
   (`template_only/check_template_contract.py`), which is not part of an adopted
   tree. In the un-adopted template this assertion therefore skips rather than
   passing or failing — the tree is not yet a consumer of the slot.

The verdict vocabulary pinned here is the block's OWN (`APPROVE` / `FAIL`). One
closed vocabulary across every rubric and transition is a separate repair (R21,
gated on an owner ruling); this file does not decide it.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
AGENTS = ROOT / "AGENTS.md"

BLOCK_START = "**Multi-leg gate discipline.**"
BLOCK_END = "### 2.18"

# The block's own outcome tokens. `ESCALATE` and `PARK` are the two states the
# block names without emitting them as a leg's verdict, which is why the rule is
# only total once they are in the vocabulary.
APPROVE, FAIL, ESCALATE, PARK = "APPROVE", "FAIL", "ESCALATE", "PARK"

# Every cell, keyed to the phrases that make it that cell rather than a
# lookalike. A cell whose action verb (or whose "no escalation" clause, or its
# park instruction) is gone is a different rule and must be reported.
CELLS = {
    "unanimous-approve": (
        APPROVE,
        ["**Every leg `APPROVE` → `APPROVE`.**"],
    ),
    "unanimous-fail": (
        FAIL,
        ["**Every leg `FAIL` → `FAIL`.**"],
    ),
    "fail-majority": (
        FAIL,
        ["**Any `FAIL` majority → `FAIL`**", "recorded verbatim", "No escalation"],
    ),
    "otherwise-escalate": (
        ESCALATE,
        ["**Otherwise**", "escalate to", "park the gate", "Nothing is auto-resolved"],
    ),
}

# Rule 4: a failed leg (transport, truncation, missing usage record, model-echo
# mismatch, out-of-schema verdict) is never counted as a verdict.
PARK_CELL = (PARK, ["**A failed leg parks the gate.**"])

# A configured single leg degenerates to that leg's verdict, so `N = 1` is the
# documented default shape and the ONLY literal leg count the block may carry.
ALLOWED_LITERAL_LEG_COUNTS = {"1"}

_NUMERIC_LEG = re.compile(r"\b\d+\s*-?\s*legs?\b", re.IGNORECASE)
_SPELLED_LEG = re.compile(
    r"\b(two|three|four|five|six|seven|eight|nine|ten|triple|quadruple)\b"
    r"[\s-]*legs?\b",
    re.IGNORECASE,
)
_BARE_MULTIPLIER = re.compile(r"\b(triple|quadruple)\b", re.IGNORECASE)
_PINNED_N = re.compile(r"\bN\s*=\s*(\d+)\b")

ESCALATION_SLOT = "{{ESCALATION_ADDRESSEE}}"
_ADDRESSEE = re.compile(r"escalate to `([^`]+)`")
_PLACEHOLDER = re.compile(r"^\{\{[A-Z0-9_]+\}\}$")


def _norm(text: str) -> str:
    """Collapse whitespace so a phrase that wraps across lines still matches."""
    return re.sub(r"\s+", " ", text)


def _block() -> str:
    """The multi-leg quorum block, bounded by its own markers."""
    text = AGENTS.read_text(encoding="utf-8")
    start = text.index(BLOCK_START)
    end = text.index(BLOCK_END, start)
    return text[start:end]


def _adopted() -> bool:
    """True once the tree has filled its adoption slots (§4 of the README).

    `{{PROJECT}}` is the first placeholder the checklist replaces, so its
    absence is the cheapest reliable signal that this is a consumer's tree and
    not the un-adopted template.
    """
    return "{{PROJECT}}" not in AGENTS.read_text(encoding="utf-8")


# --- the reference decision rule -------------------------------------------


def decide(legs: int, verdicts: list[str]) -> str:
    """The block's rule as a total function over (leg count, surviving verdicts).

    `verdicts` are the verdicts of the SURVIVING legs in configuration order. A
    configured leg with no verdict in the list is a failed leg (rule 4), and so
    is an out-of-schema token; both park the gate rather than counting as a vote.
    """
    if legs < 1 or len(verdicts) != legs:
        return PARK
    for verdict in verdicts:
        if verdict not in (APPROVE, FAIL):
            return PARK
    approvals = verdicts.count(APPROVE)
    failures = verdicts.count(FAIL)
    if approvals == legs:
        return APPROVE
    if failures == legs:
        return FAIL
    if failures * 2 > legs:          # strict majority of the configured legs
        return FAIL
    return ESCALATE


# (legs, surviving verdicts, expected outcome). One leg; odd and even counts;
# a tie at two and at four legs; a missing leg; an out-of-schema token; and the
# degenerate zero-leg configuration.
MATRIX = [
    (1, [APPROVE], APPROVE),
    (1, [FAIL], FAIL),
    (2, [APPROVE, APPROVE], APPROVE),
    (2, [FAIL, FAIL], FAIL),
    (2, [APPROVE, FAIL], ESCALATE),
    (2, [FAIL, APPROVE], ESCALATE),
    (3, [APPROVE, APPROVE, APPROVE], APPROVE),
    (3, [APPROVE, APPROVE, FAIL], ESCALATE),
    (3, [APPROVE, FAIL, FAIL], FAIL),
    (3, [FAIL, FAIL, FAIL], FAIL),
    (4, [APPROVE, APPROVE, APPROVE, APPROVE], APPROVE),
    (4, [APPROVE, APPROVE, APPROVE, FAIL], ESCALATE),
    (4, [APPROVE, APPROVE, FAIL, FAIL], ESCALATE),
    (4, [APPROVE, FAIL, FAIL, FAIL], FAIL),
    (2, [APPROVE], PARK),                       # a configured leg has no verdict
    (3, [APPROVE, "MAYBE", FAIL], PARK),        # out-of-schema token
    (0, [], PARK),                              # degenerate configuration
]


def _matrix_failures(rule) -> list[str]:
    return [
        f"legs={legs} verdicts={verdicts} -> {rule(legs, verdicts)}, expected {want}"
        for legs, verdicts, want in MATRIX
        if rule(legs, verdicts) != want
    ]


# --- prose checks -----------------------------------------------------------


def _leg_count_problems(block: str) -> list[str]:
    """No hardcoded leg count: the count is an adoption choice, never a literal."""
    problems: list[str] = []
    for pattern, label in (
        (_NUMERIC_LEG, "numeric leg count"),
        (_SPELLED_LEG, "spelled-out leg count"),
        (_BARE_MULTIPLIER, "multiplier noun"),
    ):
        hits = sorted({m.group(0).strip().lower() for m in pattern.finditer(block)})
        if hits:
            problems.append(
                f"hardcoded {label} in the block: " + ", ".join(hits)
                + " — the leg count is an adoption choice (N), never a literal"
            )
    for match in _PINNED_N.finditer(block):
        if match.group(1) not in ALLOWED_LITERAL_LEG_COUNTS:
            problems.append(
                f"hardcoded leg count in the block: {match.group(0).strip()!r}"
                f" — only the degenerate single-leg default may be a literal"
            )
    return problems


def _addressee_problems(block: str, *, adopted: bool) -> list[str]:
    """The escalation cell must name an addressee; an adopted tree must
    configure it, while the un-adopted template may still carry the slot."""
    problems: list[str] = []
    match = _ADDRESSEE.search(_norm(block))
    if match is None:
        return ["the escalation cell must read `escalate to `<addressee>``"]
    addressee = match.group(1).strip()
    if not addressee:
        problems.append("the escalation addressee is empty")
    elif _PLACEHOLDER.match(addressee) and adopted:
        problems.append(
            f"adopted tree still carries the raw slot {addressee!r} — the "
            "checklist tells the adopter to name a real addressee (R18); the "
            "template-only check asserts the slot exists in the template"
        )
    return problems


def _violations(block: str, *, adopted: bool) -> list[str]:
    """Every defect the gate rejects in a candidate block."""
    text = _norm(block)
    problems: list[str] = []
    for name, (_outcome, phrases) in {**CELLS, "parked": PARK_CELL}.items():
        for phrase in phrases:
            if _norm(phrase) not in text:
                problems.append(f"missing quorum cell {name}: marker {phrase!r}")
    problems.extend(_leg_count_problems(block))
    problems.extend(_addressee_problems(block, adopted=adopted))
    return problems


# --- the block is real and locatable ---------------------------------------


def test_the_multi_leg_block_is_locatable():
    assert len(_block()) > 200


# --- the gate against the live protocol text -------------------------------


def test_current_block_states_all_four_quorum_cells():
    text = _norm(_block())
    for name, (_outcome, phrases) in CELLS.items():
        for phrase in phrases:
            assert _norm(phrase) in text, f"quorum cell not stated: {name} ({phrase!r})"


def test_current_block_states_the_park_rule():
    assert _norm(PARK_CELL[1][0]) in _norm(_block())


def test_current_block_has_no_hardcoded_leg_count():
    assert _leg_count_problems(_block()) == []


def test_current_block_names_a_configured_addressee():
    block = _block()
    match = _ADDRESSEE.search(_norm(block))
    assert match, "the escalation cell must name its addressee in backticks"
    if not _adopted():
        pytest.skip(
            "un-adopted template: the raw slot is asserted by the template-only "
            "check, not by the adopter's suite (R18)"
        )
    assert _addressee_problems(block, adopted=True) == []


def test_current_block_passes_the_gate():
    assert _violations(_block(), adopted=_adopted()) == []


# --- the transition table (I10) --------------------------------------------


def test_quorum_matrix_is_a_total_function_over_the_decision_inputs():
    """One, odd and even leg counts; ties; a missing leg; an invalid token;
    the degenerate configuration — exactly one outcome per row, and none of the
    rows left undecided. Kill tests: hardcode `legs == 3` in the rule, make the
    majority test inclusive (`>=`), or drop the park branch -> red."""
    assert _matrix_failures(decide) == []


def _hardcoded_leg_count(legs: int, verdicts: list[str]) -> str:
    """Mutant: the shape is fixed at three legs — the defect R17 names."""
    if legs != 3:
        return PARK
    return decide(3, verdicts)


def _inclusive_majority(legs: int, verdicts: list[str]) -> str:
    """Mutant: a tie counts as a block, so an even split is silently FAIL."""
    if legs < 1 or len(verdicts) != legs:
        return PARK
    if verdicts.count(FAIL) * 2 >= legs and verdicts.count(FAIL) < legs:
        return FAIL
    return decide(legs, verdicts)


def _plurality(legs: int, verdicts: list[str]) -> str:
    """Mutant: whoever has more votes wins, so a 2-1 APPROVE passes ungated."""
    if legs < 1 or len(verdicts) != legs:
        return PARK
    if verdicts.count(APPROVE) > verdicts.count(FAIL):
        return APPROVE
    return FAIL


def _counts_failed_legs(legs: int, verdicts: list[str]) -> str:
    """Mutant: a failed leg is counted as a FAIL vote instead of parking."""
    if legs < 1:
        return PARK
    padded = list(verdicts) + [FAIL] * (legs - len(verdicts))
    return decide(legs, padded)


@pytest.mark.parametrize(
    "mutant",
    [_hardcoded_leg_count, _inclusive_majority, _plurality, _counts_failed_legs],
)
def test_quorum_matrix_kills_a_mutated_decision_rule(mutant):
    """Mutation control: each defective rule must disagree with the matrix."""
    assert _matrix_failures(mutant) != [], "the matrix does not kill this mutant"


@pytest.mark.parametrize(
    "injected",
    ["A three-leg seat is the only supported shape.",
     "A 3-leg seat is the only supported shape.",
     "N = 3 for every seat.",
     "two legs are enough.",
     "It is a triple: three legs."],
)
def test_quorum_matrix_kills_a_hardcoded_leg_count(injected):
    """Mutation: a literal leg count in the block turns the gate red."""
    problems = _leg_count_problems(_block() + "\n" + injected + "\n")
    assert any("hardcoded" in problem for problem in problems), problems


@pytest.mark.parametrize("name", sorted({**CELLS, "parked": PARK_CELL}))
def test_quorum_matrix_kills_a_deleted_cell(name):
    """Mutation: deleting a cell's markers must be reported, cell by cell."""
    text = _norm(_block())
    for phrase in {**CELLS, "parked": PARK_CELL}[name][1]:
        text = text.replace(_norm(phrase), "")
    problems = _violations(text, adopted=_adopted())
    assert any(name in problem for problem in problems), problems


def test_quorum_matrix_kills_a_semantically_replaced_escalation_step():
    """Mutation: keeping the words but replacing the action must not pass.

    Two independent replacements: dropping the escalation verb, and dropping the
    park instruction. A substring gate that only looked for `Otherwise` (or for
    the word `escalate` anywhere in the block) survives both.
    """
    block = _block()
    no_verb = block.replace(
        "**escalate to", "**the orchestrator auto-resolves", 1,
    )
    assert "**the orchestrator auto-resolves" in no_verb
    assert _violations(no_verb, adopted=_adopted()) != []

    no_park = block.replace("park the gate until that ruling", "and proceed")
    assert "and proceed" in no_park
    problems = _violations(no_park, adopted=_adopted())
    assert any("otherwise-escalate" in problem for problem in problems), problems


def test_quorum_matrix_kills_an_unconfigured_addressee_in_an_adopted_tree():
    """Kill test for R18: the adopter's half must go red on the raw slot."""
    block = _block()
    if ESCALATION_SLOT not in block:
        block = block.replace("escalate to `", f"escalate to `{ESCALATION_SLOT}` — `", 1)
    problems = _addressee_problems(block, adopted=True)
    assert any("raw slot" in problem for problem in problems), problems
    assert _addressee_problems(block, adopted=False) == []
