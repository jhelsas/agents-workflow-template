# Gate Manifest (`workspace/test-creator/gates/GATE_MANIFEST.md`)

Single index of frozen acceptance gates authored by the **test creator**
(`roles/test-creator.md`) and validated by the **test validator** direct-call
gate before any worker sees the milestone (`AGENTS.md §2.16`).

## Ownership & Immutability

- `workspace/test-creator/gates/` is owned wholesale by `test-creator` (`tools/ownership_map.py`).
- Any `worker` commit touching `workspace/test-creator/gates/` is refused by `guard_ownership` (exit 2).
- Once a gate passes the **test validator** (`PASS`), its SHA-256 blob hash is
  pinned in the table below. The worker executes the frozen gate as its
  baseline `RED` check and iterates until it turns `GREEN` without modifying
  any file under `workspace/test-creator/gates/`.

## Directory Layout

```text
gates/
├── GATE_MANIFEST.md          # this file (append-only index of frozen gates)
└── R<NN>/
    └── m<NNN>/
        ├── test_gate.py      # standalone acceptance test file
        └── conftest.py       # optional local fixtures (also hashed)
```

## Gate Classification

| Kind | Baseline Behavior | When Used |
|---|---|---|
| `RED-first` | Fails on current `HEAD` before worker edits; passes after worker implementation. | New behavior, bug fixes, new invariants. |
| `GREEN-baseline` | Passes on current `HEAD` before worker edits; must stay green across refactoring. | Behavior-preserving refactors, performance changes, migrations. |

## Frozen Gate Table

<!-- Append one row per validated gate. Never rewrite closed rows. -->

| Round / Milestone | Path | Kind | Killable / Mutation Check | SHA-256 (staged blob) | Validator Verdict |
|---|---|---|---|---|---|
| *(example)* `R01 / m001` | `workspace/test-creator/gates/R01/m001/test_gate.py` | `RED-first` | mutant fails 1/1 | `<64-hex-sha256>` | `PASS` |
