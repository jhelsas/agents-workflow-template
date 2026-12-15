# Shared Reports

`workspace/_shared/reports/` holds dated shared reports written by any seat.
Reports record evidence, measurements, and handoffs; they carry no verdicts and
never substitute for a gate capture. This subtree is read-open to every role:
any role may read a report, and reading grants no write authority outside its
own report.

Name a new report with the literal pattern `<date>-<milestone-slug>-<subject>.md`.
Reports are written once; a correction is a new dated report that cites the
earlier one.

A report may name a rejected-generation and hold its draft manifest rows as the
preserved evidence of a rejected gate generation, but never its rejected bytes or
verdict: the rejected bytes have one home at the prior generation path under the
test-creator trailer and the verdict has one home in its canonical capture
directory under the orchestrator trailer, in two separate path-disjoint record-only
commits. A rejected plan's candidate bytes are preserved in the dated shared report
named with the pattern `<date>-plan-round-<N>-gen-<NN>.md`. Reports are the
interim incident register until `workspace/planner/STATE.md` section 4 names the
project incident register. A record-only report carries no verdict and never
substitutes for a gate capture; report wording separates the baseline recorded at
its declared class from the post-change result.
