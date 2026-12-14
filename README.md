# Multi-Agent Coordination Skeleton

**What you are looking at:** the instruction and coordination layer of a multi-agent
engineering setup, stripped of every subject. It ships obligations, seat charters,
channel schemas, and an empty tier map; your project supplies the subject, the gates,
the tests, the documentation, and any executable machinery.

This skeleton ships no executable machinery: it states the obligations, and your project supplies the implementations.

## What this is

- An operating manual (`AGENTS.md`) covering read order, the test-driven loop, the
  seats and roster arithmetic, the gate-before-commit chain, ownership ranks, the
  channel table, read-open and write-closed workspace rules, the delegation payload
  contract, the direct-call provenance invariants, containment and compaction, hazard
  classes, standing rules, and a quick reference.
- Nine seat charters plus an advisor pattern document under `roles/`: seven core
  seats (orchestrator, planner, test creator, worker, and the direct-call seats plan
  reviewer, test validator, diff adjudicator) and two optional seats (theorist and
  math reviewer). The theorist holds one session seat and one interpretation direct-call
  transport. `roles/advisor.md` is an optional pattern document, not a seat.
- A coordination layer under `workspace/`: empty schemas and short readmes for the
  planner files, orchestrator log, review index, optional registry, payload archive,
  worker handoff log, test-creator idea file, direct-call verdict directories, optional
  theorist and math-reviewer workspaces, owner invariant register, shared reports, and
  archive.
- Boundary seeds: an empty `gates/GATE_MANIFEST.md`, and short `tests/README.md` and
  `docs/README.md` pages stating that the project roster generates those contents.

## What this is not

This is not a test suite and not a gate tree; the roster authors tests and frozen gates
against your subject. This is not a runner, guard, archive helper, or commit wrapper;
none ships, and the optional implementer contract is owned by one seed document. This
is not a worked example: it contains no subject, no history, no revision identifier,
and no filled roster. It is not runnable as shipped: every command slot is a project
value or an angle-bracket project-created path until you implement it.

## Prerequisites and scope

Adopting this skeleton assumes a Git repository, a software project with an
automated check runner, and a host for session/direct-call models. The runner
terms `--lf`, discovery, and node are examples to map to the project's own runner
in `workspace/planner/STATE.md` section 7. The 35-file distribution contains
33 seeds + 2 documents: a 33-seed adoption copies the 33 project seeds, and the
two distribution documents are `README.md` and `MIGRATION.md`. Tier staffing is
part of MIGRATION Fill, together with effort staffing and the no-per-seat-override
rule.

## File classes

The 35 shipped files have two adoption classes:

| class | paths | count | adoption action |
|---|---|---|---|
| **skeleton documentation** | `README.md`, `MIGRATION.md` | 2 | distribution documentation; never a project seed |
| **project-specific seed** | `AGENTS.md`, `tiers.toml`, `roles/**` (10), `workspace/**` (18), `gates/GATE_MANIFEST.md`, `tests/README.md`, `docs/README.md` | 33 | the project's seed files |

## Adoption pointer

The only adoption procedure is MIGRATION.md, "Adoption".

no script ships; copy the seed files into an empty directory; if the target is not empty, stop and inspect every collision by hand.

## Placeholders

The single placeholder definition table lives in MIGRATION.md, "Placeholders"
(also reachable as [MIGRATION.md#1-placeholders](MIGRATION.md#1-placeholders)).
This README never reproduces that table: the twelve canonical parameter names, their
meanings, examples, and their literal-path licenses are defined once, there. In prose,
use the angle-bracket forms `<your-test-command>` and `<your-suite-command>` for
project-created commands.

## Optional seats

The theorist and the math reviewer are optional seats; they are not live unless
staffed. The advisor pattern is a document, not a seat. Optional seats are not live unless staffed. Optional seats may be left unstaffed; their shipped files are not removed during adoption.

## Layout (35 files)

```text
template-skeleton/
├── AGENTS.md
├── README.md
├── MIGRATION.md
├── tiers.toml
├── roles/
│   ├── orchestrator.md
│   ├── planner.md
│   ├── test-creator.md
│   ├── worker.md
│   ├── theorist.md                  # OPTIONAL seat
│   ├── plan-reviewer.md
│   ├── test-validator.md
│   ├── diff-adjudicator.md
│   ├── math-reviewer.md             # OPTIONAL seat
│   └── advisor.md                   # OPTIONAL PATTERN — not a live seat
├── workspace/
│   ├── planner/
│   │   ├── SPEC.md
│   │   ├── STATE.md
│   │   └── BACKLOG.md
│   ├── orchestrator/
│   │   ├── LOG.md
│   │   ├── REVIEW_LOG.md
│   │   ├── REGISTRY.md              # OPTIONAL process registry
│   │   └── payload/
│   │       └── README.md            # carries the wrapper/guard contract
│   ├── worker/
│   │   └── LOG.md
│   ├── test-creator/
│   │   └── IDEAS.md
│   ├── theorist/
│   │   └── README.md                # OPTIONAL session workspace
│   ├── interpretation/
│   │   └── README.md                # OPTIONAL gate verdicts
│   ├── plan-reviewer/
│   │   └── README.md
│   ├── test-validator/
│   │   └── README.md
│   ├── diff-adjudicator/
│   │   └── README.md
│   ├── math-reviewer/
│   │   └── README.md                # OPTIONAL gate verdicts
│   ├── owner/
│   │   └── INVARIANTS.md
│   ├── _shared/
│   │   └── reports/
│   │       └── README.md
│   └── _archive/
│       └── README.md
├── gates/
│   └── GATE_MANIFEST.md
├── tests/
│   └── README.md
└── docs/
    └── README.md
```

Counts: 4 top-level files + 10 role documents + 18 workspace files + 1 gate manifest
+ 1 tests page + 1 docs page = 35 files. No `bin/`, `tools/`, `.agents/`, or
`template_only/` directory ships; no Python file ships; no gate tree ships inside the
artifact; no symlink ships.

## Where to read next

- **Adopting a project:** start from the Adoption pointer above and MIGRATION.md,
  "Placeholders".
- **Implementing optional wrappers or guards:** read
  `workspace/orchestrator/payload/README.md`, heading `Wrapper and Guard Contract`.
- **Known instruction-layer hazards:** see MIGRATION.md, "Known Issues".
