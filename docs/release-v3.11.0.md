# D Research v3.11.0

## v3.11.0 Release Notes

### Claim-level grounding, verified evidence, and reproducible release checks

This stable-version preparation promotes the reviewed v3.11.0-rc.2 code without changing runtime behavior, dependencies, research routes, or the package path set. The exact reviewed candidate is `7a08a88ab6c918f85a02e2ad2ffc26cd451fe87f` (Git tree `5f484b8f63e2701f4c82b85d22d5f54c2c2138a2`). Publication is conditional on the signed annotated RC and stable tags, owner authorization, exact release CI, verified artifacts and provenance; this note does not itself attest their completion.

### Highlights

- Bind each reportable claim to a specific capture, source and execution activity; verify snapshot path, byte length and SHA-256 before treating captured bytes as evidence.
- Emit `grounding-bindings.json` using the v1 contract. Keep integrity status and semantic support distinct; missing, ambiguous, stale or mismatched bindings cannot become strict-verified evidence.
- Evaluate compound statements clause by clause and reject unsupported or contradictory claims. Keep exact structured reasons for review.
- Revalidate existing sidecar/ledger/snapshot relationships on strict verify-only and release-verification routes rather than silently refreshing them. Legacy snapshots remain readable for review but cannot self-certify capture provenance or elevate assurance.
- Fail closed on malformed grounding-binding structures with or without optional `jsonschema`. Preserve the established 37-column evidence ledger, browser safety boundaries and prior research capabilities.
- Extend technical regression coverage for claim grounding, capture identity, semantic support, legacy behavior and release gates. The older test fixtures were aligned to the stricter capture contract without weakening the production checks.

### Observed technical verification

- Exact-candidate supplemental GitHub Actions run [51503836597](https://github.com/d-init-d/d-research-skill/actions/runs/51503836597): **27/27 actual checks passed**, including **202 pytest tests and 27 subtests**; 0 failures. The acceptance suite reported 32 passes and two browser cases delegated to the real, successful Chromium smoke in the same job. Actual npm audit reported zero vulnerabilities at execution time; this is not a perpetual security guarantee.
- Exact-candidate primary CI [51503472970](https://github.com/d-init-d/d-research-skill/actions/runs/51503472970) and exact merged-main CI [51505486351](https://github.com/d-init-d/d-research-skill/actions/runs/51505486351): 11/11 jobs passed in each. Independent GPT-6.3 Astra technical review accepted the candidate after the fixture corrections.
- Full/runtime packaging and deterministic artifact checks were part of the actual supplemental run. A stable release must still pass its own exact-SHA release checks and artifact/provenance verification.

### Scope and limitations

The owner requested a scoped promotion waiver for independent human GitHub review and the 128-run live comparative dogfood benchmark, conditional on technical review and mandatory release gates. Neither independent human GitHub review nor the live benchmark has been performed. These technical checks establish tested contract behavior, not a measured live-agent quality gain or a general statistical performance claim. The final owner authorization must bind the verified signed RC tag and actual verification receipt after those are available. No other mandatory release gate is waived.

An inherited metadata limitation remains: the `report-claims.json` `generator.version` field can display the historical fallback `3.4.1` even in newer packages (and generator commit can be `unknown` outside Git without package metadata). Treat that field as advisory rather than a release attestation. Use the package version, verified source commit, artifact manifests/digests and capture/ledger binding records for identity. The runtime is intentionally unchanged after freeze.

### Upgrade guidance

Keep existing evidence ledgers, captures and reports. Preserve original bytes. For legacy evidence without a verified capture record, run a new authorized capture/verification workflow rather than declaring it strict-verified or editing old records to invent provenance. Use strict verify-only mode to check existing artifacts without rewriting them. Install the runtime archive only after the official release assets and checksums are published; use the full archive for development/audit. See `docs/release-v3.11.0-rc.2.md` and `docs/eval.md` for promotion scope and evaluation rules.

License remains CC BY-NC 4.0 (non-commercial use with attribution).
