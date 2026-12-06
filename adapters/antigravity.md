# Antigravity Host Adapter

Use this adapter when running `d-research` inside Google Antigravity (`invoke_subagent`).

## Tool & Sub-Agent Mapping

- **Parallel Discovery:** Spawn concurrent `research` subagents (`invoke_subagent`,
  `TypeName: "research"`) for documentary and social/community tracks, or `browser`
  subagents (`Model: "flash"`) when live DOM interaction is required.
- **Host Browser Evidence:** Record `browser` subagent captures with
  `scripts/execution_evidence.py record --engine host-subagent` using
  `adapters/generic-browser.md`.
- **Shard Isolation:** Give each parallel `research` subagent a distinct shard path
  under `research-output/shards/` (`adapters/subagent-handoff.md`) and run
  `scripts/evidence_ledger.py merge` before `scripts/reconciliation.py`.
- **AGY Research Studio Sync:** Write `evidence-ledger.csv`, `capture-records.json`,
  `reconciliation-report.json`, and `research-coverage.json` in the workspace root so
  the sidecar viewer stays synchronized.
