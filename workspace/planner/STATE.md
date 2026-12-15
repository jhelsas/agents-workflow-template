# STATE.md — Situation Report

> **Owner:** `planner`. **Append-only sections:** a correction in an append-only
> section is an appended dated line, never a rewritten header. Sections 2, 5, 7,
> and 8 are the one narrow in-place refresh exception (`AGENTS.md`, Part 7): a
> refresh replaces only that section's current value in place and appends a dated
> re-dating line in section 9 naming the refreshed section and its new source,
> which is retained as the dated record. Every other section is append-only. This
> file is not compaction-eligible and stays as written outside those refreshable
> sections; only closed rounds in `workspace/planner/SPEC.md` and closed index
> entries in `workspace/orchestrator/REVIEW_LOG.md` are eligible for compaction
> (`AGENTS.md`, Part 7).
> **Audience:** whoever picks this repository up cold. It points at everything
> else. Read after `AGENTS.md` and your charter.
>
> **This is a schema, not a report.** Fields ship as double-brace adoption
> parameters and `<...>` entry examples.

---

## 1. Identity and priority order

`{{PROJECT}}` — `{{ONE_LINER}}`. Goals in priority order:

1. `<goal 1>`
2. `<goal 2>`
3. `<goal 3>`

A later goal never weakens an earlier one.

- **Adopted:** `{{DATE}}`
- **Default branch:** `{{branch}}`

---

## 2. Current standing

Refreshable current-value section.

- **Headline claim:** `<the claim, with the artifact and revision that support it>`
- **Findings:** `<three to six lines, each citing an artifact and a revision>`
- **Optional modules in use:** `<the descriptive list of enabled optional modules, or none>`; this describes what is enabled and grants no authority.
- **Optional seats staffed:** `<none | theorist | math reviewer | both>`; a tier value of `unset` staffs no seat, and an optional seat is live only when listed here.
- **Theorist session workspace:** `<staffed | unstaffed>`
- **Theorist interpretation gate:** `<staffed | unstaffed>`
- **Open risks:** `<what could invalidate the headline claim>`

---

## 3. Repository layout

| Path | Contents |
|---|---|
| `<your-package>/` | the project's implementation |
| `tests/` | the permanent test suite (see `tests/README.md`) |
| `gates/` | frozen acceptance gates (see `gates/GATE_MANIFEST.md`) |
| `docs/` | the project's own documentation (see `docs/README.md`) |
| `roles/` | role charters and direct-call rubrics |
| `workspace/` | the coordination layer — this file lives here |
| `bin/` *(optional)* | the project's wrappers, if it implements them |
| `tools/` *(optional)* | the project's checks and ownership map, if it implements them |

---

## 4. Channels and their writers

| Channel | Writer |
|---|---|
| `workspace/planner/SPEC.md`, `workspace/planner/STATE.md`, `workspace/planner/BACKLOG.md` | `planner` |
| `workspace/orchestrator/LOG.md`, `workspace/orchestrator/REVIEW_LOG.md`, `workspace/orchestrator/REGISTRY.md`, `workspace/orchestrator/payload/` | `orchestrator` |
| `workspace/worker/LOG.md` | `worker` |
| `workspace/test-creator/IDEAS.md` | `test-creator` |
| `gates/` | `test-creator` for candidate trees, including rejected bytes landed record-only under the test-creator trailer; `orchestrator` is the sole post-PASS appender of `gates/GATE_MANIFEST.md` |
| `AGENTS.md`, `roles/`, `tiers.toml` | owner; the planner may propose, never write, protocol changes |
| distribution paths outside the 33-seed set | owner (distribution documentation; never project seeds) |
| project-created wrapper and guard paths named in `workspace/orchestrator/payload/README.md`, heading `Wrapper and Guard Contract` | owner, or a worker only when a milestone names the path |
| `<your-package>/`, `tests/`, `docs/` | worker, only when the milestone names the path |
| `workspace/theorist/` *(optional)* | `theorist` |
| `workspace/owner/INVARIANTS.md` | the owner |
| `workspace/_shared/reports/` | any role |
| `workspace/_archive/` | the owner |
| `workspace/plan-reviewer/`, `workspace/test-validator/`, `workspace/diff-adjudicator/`, `workspace/math-reviewer/`, `workspace/interpretation/` | `orchestrator` lands each verdict verbatim |
| the project incident register | the owner named for it here, in section 4 |

Reading any `workspace/<role>/` subtree is open to every role; writing it is
not. Reading grants no scope and endorses nothing.

**Project incident register:** the project names its incident register and its
owner here; until it does, dated reports in `workspace/_shared/reports/` are the
interim incident register.

---

## 5. Active work

Refreshable current-value section.

This section names the current active round — the last round heading in
`workspace/planner/SPEC.md` whose round has no appended closed-round row or status
transition — and is refreshed at compile and close.

`<the active round in workspace/planner/SPEC.md, the milestone in flight, and
the next decision point>`

---

## 6. Pointers

| Question | Answer |
|---|---|
| How the chain runs | `AGENTS.md` |
| What is in flight | `workspace/planner/SPEC.md` |
| What is frozen | `gates/GATE_MANIFEST.md` |
| What each gate said | `workspace/orchestrator/REVIEW_LOG.md` |
| What the orchestrator did | `workspace/orchestrator/LOG.md` |
| What the worker handed over | `workspace/worker/LOG.md` |
| What is deferred or written off | `workspace/planner/BACKLOG.md` |

---

## 7. Commands

Refreshable current-value section.

| Purpose | Command |
|---|---|
| one target | `{{TEST_CMD}} <target>` |
| everything, before a commit | `{{SUITE_CMD}}` |
| commit with the required trailers | `<your-commit-command> "<message>"` |

The targeted command is {{TEST_CMD}}; the whole-suite command is {{SUITE_CMD}}.

The skeleton ships none of these. A project that implements wrappers records
the platform and contract in its own records.

**Runner mapping.** This project is a Git repository with an automated check
runner. Map the runner's terminology here: `--lf` is the recorded last-failure
selector of `{{TEST_CMD}}`, `discovery` is the runner's collection pass, and a
node is one collected check. When a project runner has no last-failure flag,
record the failing target explicitly.

---

## 8. Housekeeping

Refreshable current-value section.

`<open housekeeping items and channel sizes; whether any eligible channel —
closed rounds in workspace/planner/SPEC.md or closed index entries in
workspace/orchestrator/REVIEW_LOG.md — is nearing about 50k tokens>`

---

## 9. Appended corrections

A correction in an append-only section is an appended line; the superseded
text above stays in place. A refresh of a refreshable current-value section
(2, 5, 7, or 8) replaces that section's current value in place and appends a
dated re-dating line here naming the refreshed section and its new source.

- `<YYYY-MM-DD>` — `<what was corrected, and what showed it was wrong>`.
