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

The verdict vocabulary is **closed** and single-sourced in `AGENTS.md §2.17`
(R21/R22, decided by D1): the success token is the one the rubrics already
emitted (`PASS`), and `VOID` is a distinct state for "the artifact was never
reviewed" so a record cannot imply a judgement that never happened. Every
rubric, every transition and every log format speaks that one vocabulary, and
the sweep below fails if any of them drifts. `ESCALATE` and `PARK` are gate
states the orchestrator's transition table produces; no rubric may emit them.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
AGENTS = ROOT / "AGENTS.md"

sys.path.insert(0, str(ROOT / "tools"))
import ownership_map as om  # noqa: E402  (root tool: single source of the layer root)

BLOCK_START = "**Multi-leg gate discipline.**"
BLOCK_END = "### 2.18"

# The closed verdict vocabulary (§2.17). `PASS`/`FAIL`/`VOID` are the only
# verdict tokens a rubric may emit; `ESCALATE`/`PARK` are gate states the
# orchestrator's transition table produces.
PASS, FAIL, VOID, ESCALATE, PARK = "PASS", "FAIL", "VOID", "ESCALATE", "PARK"

RUBRIC_TOKENS = {PASS, FAIL, VOID}
GATE_TOKENS = {PASS, FAIL, VOID, ESCALATE, PARK}

# Every cell, keyed to the phrases that make it that cell rather than a
# lookalike. A cell whose action verb (or whose "no escalation" clause, or its
# park instruction) is gone is a different rule and must be reported.
CELLS = {
    "unanimous-pass": (
        PASS,
        ["**Every leg `PASS` → `PASS`.**"],
    ),
    "unanimous-fail": (
        FAIL,
        ["**Every leg `FAIL` → `FAIL`.**"],
    ),
    "fail-majority": (
        FAIL,
        ["**Any `FAIL` majority → `FAIL`**", "strictly more than half of the configured legs",
         "recorded verbatim", "No escalation"],
    ),
    "void-artifact-not-reviewed": (
        VOID,
        ["**Any leg `VOID` → `VOID`.**", "never reviewed"],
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

    `VOID` takes precedence over every vote: the legs received the identical
    packet (rule 1), so a leg that reports the packet incomplete blocks any
    judgement — the artifact was never reviewed (Hazard 17).
    """
    if legs < 1 or len(verdicts) != legs:
        return PARK
    for verdict in verdicts:
        if verdict not in RUBRIC_TOKENS:
            return PARK
    if VOID in verdicts:
        return VOID
    passes = verdicts.count(PASS)
    failures = verdicts.count(FAIL)
    if passes == legs:
        return PASS
    if failures == legs:
        return FAIL
    if failures * 2 > legs:          # strict majority of the configured legs
        return FAIL
    return ESCALATE


# (legs, surviving verdicts, expected outcome). One leg; odd and even counts;
# a tie at two and at four legs; a missing leg; an out-of-schema token; a VOID
# leg beside a majority and beside a unanimous set; and the degenerate
# zero-leg configuration.
MATRIX = [
    (1, [PASS], PASS),
    (1, [FAIL], FAIL),
    (1, [VOID], VOID),
    (2, [PASS, PASS], PASS),
    (2, [FAIL, FAIL], FAIL),
    (2, [PASS, FAIL], ESCALATE),
    (2, [FAIL, PASS], ESCALATE),
    (2, [PASS, VOID], VOID),
    (3, [PASS, PASS, PASS], PASS),
    (3, [PASS, PASS, FAIL], ESCALATE),
    (3, [PASS, FAIL, FAIL], FAIL),
    (3, [FAIL, FAIL, FAIL], FAIL),
    (3, [PASS, PASS, VOID], VOID),               # packet defect blocks judgement
    (3, [FAIL, FAIL, VOID], VOID),               # even a FAIL majority
    (4, [PASS, PASS, PASS, PASS], PASS),
    (4, [PASS, PASS, PASS, FAIL], ESCALATE),
    (4, [PASS, PASS, FAIL, FAIL], ESCALATE),
    (4, [PASS, FAIL, FAIL, FAIL], FAIL),
    (2, [PASS], PARK),                           # a configured leg has no verdict
    (3, [PASS, "MAYBE", FAIL], PARK),            # out-of-schema token
    (3, [PASS, ESCALATE, FAIL], PARK),           # a gate state is not a leg verdict
    (0, [], PARK),                               # degenerate configuration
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
    """Mutant: whoever has more votes wins, so a 2-1 PASS passes ungated."""
    if legs < 1 or len(verdicts) != legs:
        return PARK
    if verdicts.count(PASS) > verdicts.count(FAIL):
        return PASS
    return FAIL


def _counts_failed_legs(legs: int, verdicts: list[str]) -> str:
    """Mutant: a failed leg is counted as a FAIL vote instead of parking."""
    if legs < 1:
        return PARK
    padded = list(verdicts) + [FAIL] * (legs - len(verdicts))
    return decide(legs, padded)


def _void_is_a_pass(legs: int, verdicts: list[str]) -> str:
    """Mutant: an unreviewed artifact is silently counted as reviewed-and-good."""
    return decide(legs, [PASS if verdict == VOID else verdict for verdict in verdicts])


def _void_is_excluded(legs: int, verdicts: list[str]) -> str:
    """Mutant: the VOID leg is dropped and the quorum runs on the remainder."""
    return decide(legs, [verdict for verdict in verdicts if verdict != VOID])


@pytest.mark.parametrize(
    "mutant",
    [
        _hardcoded_leg_count,
        _inclusive_majority,
        _plurality,
        _counts_failed_legs,
        _void_is_a_pass,
        _void_is_excluded,
    ],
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


# --- I12: one verdict schema, sweepable (R21/R22) ---------------------------

SECTION_START = "### 2.17"
SECTION_END = "### 2.18"
VOCAB_START = "**The closed verdict vocabulary.**"
VOCAB_END = "**The eight provenance invariants.**"
INVARIANTS_START = "**The eight provenance invariants.**"

RUBRICS = [
    "roles/plan-reviewer.md",
    "roles/test-validator.md",
    "roles/diff-adjudicator.md",
    "roles/math-reviewer.md",
    "roles/theorist.md",
]
SEAT_DIRS = {
    "roles/plan-reviewer.md": "workspace/plan-reviewer/",
    "roles/test-validator.md": "workspace/test-validator/",
    "roles/diff-adjudicator.md": "workspace/diff-adjudicator/",
    "roles/math-reviewer.md": "workspace/math-reviewer/",
    "roles/theorist.md": "workspace/theorist/",
}
RETIRED_TOKENS = ["APPROVE", "NEEDS_CLARIFICATION", "INCONCLUSIVE", "HEURISTIC"]

_VERDICT_LINE = re.compile(r"^## Verdict:[ \t]*(.+)$", re.MULTILINE)
_VOCAB_ROW = re.compile(
    r"^\|\s*`([A-Z]+)`\s*\|\s*(rubric|orchestrator)\s*\|\s*([^|]+)\|\s*([^|]+)\|\s*$",
    re.MULTILINE,
)
_INVARIANT_ITEM = re.compile(r"^(\d)\.\s+\*\*(.+?)\*\*", re.MULTILINE)
_INVARIANT_REF = re.compile(r"invariants?\s+(\d+)(?:\s*[-\u2013]\s*(\d+))?", re.IGNORECASE)


def _section(text: str, start: str, end: str) -> str:
    return text[text.index(start):text.index(end, text.index(start))]


def _vocab(text: str) -> dict[str, tuple[str, str, str]]:
    """token -> (emitter, meaning, transition) from the §2.17 vocabulary table."""
    section = _section(text, VOCAB_START, VOCAB_END)
    return {
        m.group(1): (m.group(2), m.group(3).strip(), m.group(4).strip())
        for m in _VOCAB_ROW.finditer(section)
    }


def _verdict_tokens(rubric_text: str) -> list[str]:
    """The tokens a rubric's single `## Verdict:` line offers."""
    lines = _VERDICT_LINE.findall(rubric_text)
    assert len(lines) == 1, f"expected one '## Verdict:' line, found {len(lines)}"
    return [token.strip() for token in lines[0].split("|")]


def _schema_problems(text: str) -> list[str]:
    """Every drift the I12 sweep rejects, from one candidate AGENTS.md text."""
    problems: list[str] = []
    try:
        vocab = _vocab(text)
    except ValueError:
        return ["the closed verdict vocabulary is absent from §2.17"]
    expected = {PASS: "rubric", FAIL: "rubric", VOID: "rubric",
                ESCALATE: "orchestrator", PARK: "orchestrator"}
    if set(vocab) != set(expected):
        problems.append(
            f"vocabulary tokens are {sorted(vocab)}, expected {sorted(expected)}"
        )
    for token, (emitter, _meaning, transition) in vocab.items():
        if expected.get(token) and emitter != expected[token]:
            problems.append(f"{token} is emitted by {emitter}, expected {expected[token]}")
        if not transition:
            problems.append(f"{token} has no transition")
    # Every gate state the transition table can produce must be listed, and no
    # listed rubric token may be missing from the rubric files (checked below by
    # the caller's file reads). The cells here are the transition table.
    outcomes = {outcome for outcome, _phrases in CELLS.values()} | {PARK_CELL[0]}
    if outcomes != set(expected):
        problems.append(
            f"the transition table produces {sorted(outcomes)}, the vocabulary lists "
            f"{sorted(expected)}"
        )
    return problems


def _destination_problems(docs: dict[str, str]) -> list[str]:
    """One canonical destination per gate mode, single writer (R27)."""
    problems: list[str] = []
    for name, text in docs.items():
        for lineno, line in enumerate(text.splitlines(), 1):
            if "_shared/verdicts" in line:
                problems.append(
                    f"{name}:{lineno}: names the retired shared verdict directory "
                    "`workspace/_shared/verdicts` — verdicts live under `workspace/<seat>/`"
                )
            if "verdict" in line.lower() and "_shared/reports" in line:
                problems.append(
                    f"{name}:{lineno}: files a verdict under `workspace/_shared/reports/` "
                    "— the seat directory is the only destination"
                )
    for rubric, seat_dir in SEAT_DIRS.items():
        text = docs.get(rubric)
        if text is not None and seat_dir not in text:
            problems.append(f"{rubric}: does not name its canonical destination {seat_dir}")
    return problems


def _protocol_docs(root: Path) -> dict[str, str]:
    """Every protocol document at ROOT — never one under the layer (§2.0).

    The layer's own channel headers are read by `_layer_docs`, only when the
    layer exists: a root test may not depend on it (the deletion invariant), so
    the layer half skips with the layer instead of failing.
    """
    paths = [root / "AGENTS.md", root / "README.md", root / "gates" / "GATE_MANIFEST.md"]
    paths += sorted((root / "roles").glob("*.md"))
    return {
        str(path.relative_to(root)): path.read_text(encoding="utf-8")
        for path in paths if path.is_file()
    }


def _layer_docs(layer: Path) -> dict[str, str]:
    """The layer's channel headers, keyed by their path under the layer."""
    return {
        str(path.relative_to(layer)): path.read_text(encoding="utf-8")
        for path in sorted(layer.glob("**/*.md")) if path.is_file()
    }


def test_the_verdict_vocabulary_is_closed():
    """B5.1/B5.2: one token set, every token emitted where it says, every
    token with a transition, and the transition table produces exactly it."""
    assert _schema_problems(AGENTS.read_text(encoding="utf-8")) == []


@pytest.mark.parametrize("rubric", RUBRICS)
def test_every_rubric_emits_exactly_the_rubric_tokens(rubric):
    """B5.1: each rubric's output line is the closed rubric set, no extras."""
    text = (ROOT / rubric).read_text(encoding="utf-8")
    assert set(_verdict_tokens(text)) == RUBRIC_TOKENS, rubric


@pytest.mark.parametrize("rubric", RUBRICS)
def test_no_rubric_emits_a_gate_state_or_a_retired_token(rubric):
    """B5.2: ESCALATE/PARK are transition-only, and the retired words are gone."""
    tokens = set(_verdict_tokens((ROOT / rubric).read_text(encoding="utf-8")))
    assert not tokens & {ESCALATE, PARK}, rubric
    for retired in RETIRED_TOKENS:
        assert retired not in tokens, f"{rubric} still emits the retired token {retired}"


def test_verdicts_have_exactly_one_destination():
    """B5.5: one destination per gate mode, one writer (the orchestrator).

    The root documents are always scanned. The layer's channel headers are
    scanned only while the layer exists — a permanent test may not depend on the
    layer (§2.0), so the deletion experiment skips that half rather than fail.
    """
    docs = _protocol_docs(ROOT)
    layer = ROOT / om.WORKSPACE_ROOT
    if layer.is_dir():
        docs.update(_layer_docs(layer))
    assert _destination_problems(docs) == []


def test_the_eight_invariants_are_numbered_and_referenced():
    """B5.3: the eight invariants exist as numbered items and every reference
    to `invariant N` resolves to one of them."""
    agents = AGENTS.read_text(encoding="utf-8")
    section = _section(agents, INVARIANTS_START, SECTION_END)
    numbers = sorted({int(m.group(1)) for m in _INVARIANT_ITEM.finditer(section)})
    assert numbers == list(range(1, 9)), f"numbered invariants found: {numbers}"

    texts = {"AGENTS.md": agents}
    texts.update(
        {p.name: p.read_text(encoding="utf-8") for p in sorted((ROOT / "roles").glob("*.md"))}
    )
    unresolved: list[str] = []
    for name, text in texts.items():
        for match in _INVARIANT_REF.finditer(text):
            low = int(match.group(1))
            high = int(match.group(2)) if match.group(2) else low
            if not (1 <= low <= high <= 8):
                unresolved.append(f"{name}: {match.group(0)!r}")
    assert unresolved == [], unresolved


# --- mutation controls for I12 -------------------------------------------------


def test_schema_sweep_kills_a_drifted_rubric():
    """Mutation: a rubric that emits a token the table does not list."""
    text = (ROOT / "roles/plan-reviewer.md").read_text(encoding="utf-8")
    drifted = text.replace("## Verdict: PASS | FAIL | VOID", "## Verdict: PASS | FAIL | APPROVE")
    assert drifted != text
    assert set(_verdict_tokens(drifted)) != RUBRIC_TOKENS


def test_schema_sweep_kills_an_unlisted_vocabulary_token():
    """Mutation: a token added to the table with no cell must be reported."""
    agents = AGENTS.read_text(encoding="utf-8")
    section = _section(agents, VOCAB_START, VOCAB_END)
    injected = section + "| `MIXED` | rubric | a token nobody defined | nowhere |\n\n"
    mutated = agents.replace(section, injected)
    assert "`MIXED`" in mutated
    assert _schema_problems(mutated) != []


def test_schema_sweep_kills_a_deleted_transition():
    """Mutation: dropping a row removes a transition and must be reported."""
    agents = AGENTS.read_text(encoding="utf-8")
    section = _section(agents, VOCAB_START, VOCAB_END)
    lines = [line for line in section.splitlines(keepends=True)
             if not line.startswith("| `PARK`")]
    mutated = agents.replace(section, "".join(lines))
    assert "| `PARK`" not in mutated
    assert _schema_problems(mutated) != []


def test_destination_sweep_kills_a_shared_verdict_path():
    """Mutation: re-introducing a shared verdict destination must go red."""
    docs = _protocol_docs(ROOT)
    injected = dict(docs)
    injected["AGENTS.md"] += "\nFull verdicts live in `workspace/_shared/verdicts/`.\n"
    assert _destination_problems(injected) != []


def test_invariant_check_kills_an_unresolved_reference():
    """Mutation: a reference past the eighth invariant must be reported."""
    agents = AGENTS.read_text(encoding="utf-8") + "\nSee §2.17 invariant 9.\n"
    refs = [m.group(0) for m in _INVARIANT_REF.finditer(agents)]
    assert "invariant 9" in refs
    unresolved = [
        ref for ref in refs
        if not (1 <= int(_INVARIANT_REF.match(ref).group(1)) <= 8)
    ]
    assert unresolved == ["invariant 9"]
