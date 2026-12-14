# Shared Reports

`workspace/_shared/reports/` holds dated shared reports written by any seat.
Reports record evidence, measurements, and handoffs; they carry no verdicts and
never substitute for a gate capture. This subtree is read-open to every role:
any role may read a report, and reading grants no write authority outside its
own report.

Name a new report with the literal pattern `<date>-<milestone-slug>-<subject>.md`.
Reports are written once; a correction is a new dated report that cites the
earlier one.

Reports may hold rejected-generation bytes and draft manifest rows as the
preserved evidence of a rejected gate generation. They are the interim incident
register until `workspace/planner/STATE.md` section 4 names the project incident
register. A record-only report carries no verdict and never substitutes for a
gate capture; report wording separates the baseline recorded at its declared class
from the post-change result.
