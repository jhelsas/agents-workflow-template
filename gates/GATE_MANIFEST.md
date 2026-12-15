# GATE_MANIFEST.md — Frozen Gate Manifest

> **Owner:** `test-creator` authors the gate files and drafts the row;
> `orchestrator` appends the reviewed row after the test validator returns
> `PASS`. **Append-only:** an entry is added, never rewritten or deleted; a
> correction is a new dated entry.
>
> The orchestrator is the sole post-PASS appender. Only PASS rows are appended;
> rejected draft rows stay in evidence reports. For a rejected gate tree the
> two-commit rule applies: the rejected bytes have one home at the prior
> generation's path under the test-creator trailer, and the verdict has one home
> in its canonical capture directory under the orchestrator trailer, in two
> separate path-disjoint record-only commits that never mix. The PASS row is the
> generation authority for the worker: it names the frozen gate generation the
> worker runs, and it is read before implementation. Gate and suite discovery is
> manifest-scoped — only the manifest's frozen generation paths are collected, and
> non-manifest generation paths are records, never live checks. The gate-tree path
> is `gates/R<NN>/<milestone-id>/gen-<NN>/`.
>
> **This is a schema, not a manifest.** The table ships empty; no entry ships.

---

## 1. Manifest-row schema

Each frozen gate tree has one append-only row carrying these fields:

- **generation:** the gate-tree generation identifier.
- **round/milestone:** the round and milestone the gate serves.
- **class:** exactly `RED-first` or `GREEN-baseline`.
- **exact command:** the declared gate command, using the project's targeted
  runner `{{TEST_CMD}}` followed by the gate target.
- **base revision:** the revision the gate was authored against.
- **per-file raw-byte SHA-256:** the raw-byte SHA-256 of every gate file.
- **node map:** each gate node and the criterion it checks.
- **measured baseline:** the observed result at the declared class.
- **mutation status:** the recorded mutation evidence that each mutation turned
  the gate red.

| generation | round/milestone | class | exact command | base revision | per-file raw-byte SHA-256 | node map | measured baseline | mutation status |
|---|---|---|---|---|---|---|---|---|
