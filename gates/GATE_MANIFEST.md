# Gate Manifest (`gates/GATE_MANIFEST.md`)

Single index of frozen acceptance gates authored by the **test creator**
(`roles/test-creator.md`) and validated by the **test validator** direct-call
gate before any worker sees the milestone (`AGENTS.md §2.16`).

## Ownership & Immutability

- `gates/` is owned wholesale by `test-creator` (`tools/ownership_map.py`).
- Any `worker` commit touching `gates/` is refused by `guard_ownership` (exit 2).
- **This file is the one authoritative gate record.** No second copy of a gate
  hash exists anywhere: the frozen-packet guard does not carry its own index, it
  consumes a conversion of this file (see *Conversion* below).
- **Order of operations, and it is not negotiable:** a gate is authored, the
  **test validator** returns `PASS`, and only after the validator's `PASS` is
  each gate's SHA-256 computed over exactly the blobs the validator saw and its
  row appended here. A row is never appended before its validation, and a landed
  row is never rewritten. `roles/test-creator.md` states the same order.
- The row is appended **once**, complete. A draft row held by the author before
  the `PASS` is a *candidate record*: it has not landed, and it carries no hash.

## Directory Layout

```text
gates/
├── GATE_MANIFEST.md          # this file (append-only index of frozen gates)
└── R<NN>/
    └── m<NNN>/
        ├── test_gate.py      # standalone acceptance test file
        └── conftest.py       # optional local fixtures (also hashed)
```

## Record Schema

Every row of the table below carries seven fields, and each one is there because
a consumer reads it:

- **Round / Milestone** — the round and milestone the gate belongs to.
  A row whose cell contains `example` is a template placeholder: it is skipped
  by every consumer and never pins anything.
- **Path** — the gate file, repo-relative (`gates/.../test_*.py`).
- **Kind** — the declared class: `RED-first` or `GREEN-baseline`.
- **Run command** — the exact command that re-runs this gate.
- **Base revision** — the revision the gate was authored and validated against.
- **SHA-256** — the 64-hex digest of the gate file's bytes, or of each file in
  the gate directory when a gate ships more than one.
- **Validator verdict** — the test validator's token for this gate.

## Conversion — the one documented step

The frozen-packet guard (`guard_packet_hash`, `AGENTS.md §2.15`) consumes a JSON
array of `{path, hash}`, and this Markdown record is its only source. The
conversion is one command, run from the repository root, whose output is written
to the file `TW_PACKET_MANIFEST` names:

```bash gate-record-to-packet-manifest
python3 - <<'PY'
import hashlib, json, pathlib, re, sys

RECORD = pathlib.Path("gates/GATE_MANIFEST.md")
TREE = pathlib.Path("gates")
COLUMNS = ("Round / Milestone", "Path", "Kind", "Run command",
           "Base revision", "SHA-256", "Validator verdict")


def cells(line):
    return [c.strip().strip("`").strip()
            for c in line.strip().strip("|").split("|")]


header = None
rows = []
for line in RECORD.read_text(encoding="utf-8").splitlines():
    if not line.lstrip().startswith("|"):
        continue
    c = cells(line)
    if header is None:
        if "Path" in c and "SHA-256" in c:
            header = c
        continue
    if not set("".join(c)) - set("-: "):
        continue
    rows.append(c)

if header is None:
    print("VIOLATION: the gate record declares no column header", file=sys.stderr)
    raise SystemExit(2)
missing = [n for n in COLUMNS if n not in header]
if missing:
    print("VIOLATION: the gate record is missing column(s): " + ", ".join(missing),
          file=sys.stderr)
    raise SystemExit(2)


def get(c, name):
    return c[header.index(name)]


declared = [c for c in rows
            if "example" not in get(c, "Round / Milestone")
            and re.fullmatch(r"gates/.+\.py", get(c, "Path"))]
found = sorted(str(p) for p in TREE.rglob("test_*.py")) if TREE.is_dir() else []

if not declared:
    if found:
        print("VIOLATION: empty gate record for a gated tree — " + str(len(found))
              + " gate file(s) present and none declared; an authorised empty "
              "packet is not a packet", file=sys.stderr)
        raise SystemExit(2)
    print("inert (the record declares no frozen gates and gates/ holds none)")
    raise SystemExit(0)

entries = []
problems = []
for c in declared:
    path = get(c, "Path")
    if not get(c, "Run command"):
        problems.append(path + " (no run command)")
    if not get(c, "Base revision"):
        problems.append(path + " (no base revision)")
    sha = get(c, "SHA-256")
    if not re.fullmatch(r"[0-9a-f]{64}", sha):
        problems.append(path + " (no pinned SHA-256)")
        continue
    blob = pathlib.Path(path)
    if not blob.is_file():
        problems.append(path + " (declared gate does not exist)")
        continue
    if hashlib.sha256(blob.read_bytes()).hexdigest() != sha:
        problems.append(path + " (recorded SHA-256 does not match the blob)")
    entries.append({"path": path, "hash": sha})

if problems:
    print("VIOLATION: the gate record is not consumable: " + "; ".join(problems),
          file=sys.stderr)
    raise SystemExit(2)
print(json.dumps(entries))
PY
```

Exit `0` emits the packet, or prints `inert (…)` when the template has no gates
yet. Exit `2` refuses: an empty record over a gated tree, a row with no run
command, base revision or pinned hash, a declared gate that does not exist, or a
blob whose bytes no longer match the record. The *absent* state and the
*empty-but-authorised* state are different outcomes with different words, on
purpose: one is a template, the other is a packet defect.

## Gate Classification

| Kind | Baseline Behavior | When Used |
|---|---|---|
| `RED-first` | Fails on the pre-change tree; passes after the implementation. | New behavior, bug fixes, new invariants. |
| `GREEN-baseline` | Passes on the pre-change tree; must stay green across the refactor. | Behavior-preserving refactors, performance changes, migrations. |

## The Worker's Baseline Step Follows the Declared Class

There is no single baseline step. The gate's declared class *is* the baseline,
and the corpus command `bin/tw-gates --expect-class` reads it from this record:

| Declared class | What the worker establishes before editing | What a deviation means |
|---|---|---|
| `RED-first` | The gate must FAIL on the pre-change tree, for the intended reason. Iterate the implementation until it passes without touching `gates/`. | A gate that is already green before any edit means the fix had already landed or the gate no longer discriminates — report it; never make a gate red to satisfy the ritual. |
| `GREEN-baseline` | The gate must PASS on the pre-change tree and stay green. | A red `GREEN-baseline` gate is a regression, not this milestone's baseline: stop and report it. |

## Frozen Gate Table

<!-- Append one row per validated gate. Never rewrite closed rows.
     A row is appended only after its test-validator PASS, carrying all seven
     fields; the conversion above is the only reader of this table. -->

| Round / Milestone | Path | Kind | Run command | Base revision | SHA-256 | Validator verdict |
|---|---|---|---|---|---|---|
| *(example)* `R01 / m001` | `gates/R01/m001/test_gate.py` | `RED-first` | `bin/tw-gates --expect-class` | `<base-rev>` | `<64-hex-sha256>` | `PASS` |
