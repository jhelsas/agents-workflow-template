# REGISTRY — Process Findings (Optional)

> **Append-only contract.** Owned by `orchestrator` (`tools/ownership_map.py`):
> entries are appended, never edited after landing; a correction is a new entry
> that supersedes by id. Not compaction-eligible (`AGENTS.md` §2.13, §2.19).
>
> **Optional.** Delete this channel (and its row) if your project does not run
> enough rounds for process defects to recur. It records what the loop has
> learned about **itself**, not about an artifact under review.

## Entry Format

```text
### R-NNN — <one-line title>
- **class:** rule-cannot-fail | claim-exceeds-evidence | packet-defect | identity-drift | scope-smuggle | convergence | evidence-gap
- **date:** YYYY-MM-DD
- **symptom:** what was observed
- **rule it implies:** the sentence a future session should follow
- **incident:** the concrete case, with the artifact path
- **status:** open | settled | proposed-to-planner
```

No entries are shipped. The first entry is yours.
