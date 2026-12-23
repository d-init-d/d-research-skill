# D Research v3.11.0-rc.1

## v3.11.0-rc.1 Release Notes

**A verifiable path from a claim to its source.** This release candidate lets reviewers check which captured bytes support a report and see why a citation was rejected.

### What changes for researchers

- Strict grounding distinguishes capture integrity from semantic support. A missing digest, ambiguous capture or changed snapshot cannot establish support.
- Compound claims are checked clause by clause. A source that supports only one clause can no longer carry the tested two-clause assertion through strict review. Unsupported explicit compounds carry `COMPOUND_CLAIM_UNSUPPORTED`.
- The versioned `grounding-bindings.json` sidecar records the relationship between a ledger claim, capture and snapshot. Consumers can verify that relationship again. Verification checks existing evidence without refreshing it.

### Install and verify

Use `d-research-3.11.0-rc.1-runtime.tar.gz` for the skill or `d-research-3.11.0-rc.1-full.tar.gz` for source and tests. Compare SHA-256 with the supplied `.sha256` file before unpacking into an empty directory. Keep the extracted folder named `d-research`. From that directory, with Python 3.10 or newer, run

```sh
python3 scripts/source_grounding.py self-test
python3 scripts/source_grounding.py audit-ledger --workspace "$WS" --ledger "$WS/evidence-ledger.csv" --strict --bindings-out "$WS/grounding-bindings.json"
python3 scripts/report_render.py lint --workspace "$WS" --report report.md --strict
python3 scripts/report_render.py lint --workspace "$WS" --report report.md --strict --verify-only
```

Set `WS` to a **copy** of a captured workspace and adjust the report path. Audit output and normal lint create or refresh sidecars. Use the last command for a read-only check after generation. For planned research retain the full `research_plan.py verify-release` workflow.

### Compatibility and limits

CSV canonicalization and signature formats are unchanged. Existing v1 bindings from the 3.10.0 candidate require live re-verification against the preserved files. Ledger-only material remains readable with reduced assurance. Keep previous binaries and workspace snapshots together for rollback. Preserve literal quotes exactly, including conjunctions. The text checker cannot establish arbitrary paraphrase equivalence.

Evaluate in a separate workspace before migration. Stable promotion requires live comparative runs and independent approval. File checksums establish byte identity only.

Maintained by **d-init-d**. Distributed under **CC BY-NC 4.0** with attribution. See `LICENSE` for terms.
