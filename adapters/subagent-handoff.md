# Sub-Agent Handoff Adapter

Use this adapter when dispatching parallel documentary and social/community tracks
or parallel-safe plan tasks across two or more workers.

## Mode 1: Shared-Filesystem Shard Mode

Use in local IDE/CLI hosts where workers share a workspace (`inherit` or `share`
workspace mode, e.g. Antigravity, Gemini CLI, Claude Code, OpenCode):

1. Assign each worker its own shard CSV path (`research-output/shards/<task_id>.ledger.csv`,
   annotated automatically as `execution.ledger_shard` by `scripts/research_plan.py`).
2. Workers append validated rows using `scripts/evidence_ledger.py append --file <shard> --row-json @row.json --fill-defaults`
   (protected by an exclusive cross-platform file lock).
3. After workers complete, the main orchestrator merges shards cleanly:

```sh
python3 scripts/evidence_ledger.py merge \
  --inputs research-output/shards/*.csv \
  --out evidence-ledger.csv \
  --receipt-out research-output/merge-receipt.json
```

Colliding `claim_id` values are automatically namespaced and `corroborated_by=`
references within each shard are updated before deduplication and validation.

## Mode 2: Message-Passing MicroVM Mode

Use in cloud sandbox hosts where each sub-agent runs in an isolated microVM
without shared disk (e.g. Gemini Task / Spark):

1. Instruct each sub-agent to return a fenced `d-research-shard` JSON block at the
   end of its final response (`{"schema": "d-research-shard/v1", "rows": [...]}`).
2. Save each worker response and convert it into a validated shard CSV:

```sh
python3 scripts/evidence_ledger.py import-payload --input worker-doc.txt --out research-output/shards/doc.ledger.csv --id-prefix DOC
python3 scripts/evidence_ledger.py import-payload --input worker-soc.txt --out research-output/shards/soc.ledger.csv --id-prefix SOC
```

3. Run `scripts/evidence_ledger.py merge` (or `scripts/research_plan.py verify-research --merge-shards`)
   to produce the unified `evidence-ledger.csv` before signing and synthesis.
