# D Research v3.11.0-rc.2

## v3.11.0-rc.2 Release Notes

This new candidate narrows promotion policy without changing the research
runtime or verifier protocol ID. The signed RC1 and its release notes remain
unchanged. No claim of stable promotion, signing, publication or completed live
dogfood is made by this candidate preparation.

Only `3.11.0-rc.2` to `3.11.0` may waive the independent human GitHub reviewer,
by explicit repository-owner direction. Promotion stays in `live_evidence`
mode. Schema 1.3 uses a canonical reviewer-only waiver receipt, bound to the
exact candidate commit/tag object and promotion SHA-256, and an actual agent
review report (`agent-review.json`) with its path and SHA-256. A strict positive
disposition, actual recorded agent/session identity, exact promotion binding,
review timestamp and zero unresolved blocking findings are required. The
canonical outer CI, tag, benchmark and run-evidence gates are checked even
by a standalone waiver query. The receipt explicitly states no
GitHub review was provided and live-run origin is not independently attested.
It must not invent human approval or an independent provenance attestation.

All 128 actual comparative live runs, canonical raw artifacts and score
recomputation, exact evaluator and candidate bindings, thresholds, signed tags,
ancestry, exact candidate/release CI, source/runtime archives, SHA-256 manifests
and provenance attestations remain required. RC1 execution must not be renamed
or relabeled as RC2 execution. All tests use isolated synthetic temporary
fixtures; they are not real release evidence.

Other versions retain their normal independent-review contract. Historical
owner overrides and the post-RC path allowlist are unchanged. Freeze this RC2
policy before actual RC2 live evaluation; only permitted metadata/evidence may
change afterward. Local artifact checks cannot establish independent live origin.

Validation commands for a prepared source copy:

```sh
python3 tests/test_reviewer_only_waiver.py
python3 scripts/check_contract.py self-test
python3 scripts/check_contract.py --release-tag v3.11.0-rc.2
node scripts/package_manifest_check.mjs
```

Use the eventual signed RC2 runtime/full archives and supplied SHA-256 files
when available; this document does not assert that they have been published.
License remains CC BY-NC 4.0. See `docs/eval.md` for the full live-evidence gate.
