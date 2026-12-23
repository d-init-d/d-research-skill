# Source grounding boundary

Strict rendering checks the snapshot bytes and the context of the cited
assertion. The shared `scripts/source_grounding.py` checker normalizes Unicode
and whitespace before locating text, retains attribution around colons/quotes,
and limits negation comparisons to the same proposition. Negation concerning a
different entity does not refute the cited statement.

Questions are not assertions. Quotation context is retained across sentence
boundaries, and quoted or interrogative negatives are not treated as factual
counter-evidence. Literal same-proposition negation is checked in English and
Vietnamese, including common English contractions. Adjacent explicit corrections
such as "This is false" or "Điều này là sai" prevent automatic verification.

## Verified capture binding contract (C01)

Integrity and semantic support are separated:

- **Capture integrity** (`integrity_status`: `verified | missing | mismatch | invalid | legacy_unverified`) is resolved through the shared verifier in `scripts/execution_evidence.py` (`load_evidence_index`, `_safe_artifact_path`, `resolve_verified_snapshot`), which validates workspace containment, symlink safety, `activity_id` / `capture_id` / `source_id` linkage, redirect URL rules, `bytes_hash`, and `byte_length`.
- **Semantic support** (`support_status`: `supports | contradicts | requires_review | not_evaluated`) runs only on the same verified snapshot bytes returned by the shared accessor. An integrity failure (`missing`, `mismatch`, `invalid`) never fabricates a `contradicts` verdict and never hashes an unbound disk file to self-certify a past capture.
- **Sidecar (`grounding-bindings.json`, contract `d-research.grounding-bindings/v1`)**: records `ledger.path`, `ledger.sha256`, and per-claim `bindings[]` without inventing placeholder URLs, IDs, or zero digests. Strict factual release gates require `integrity_status == "verified"` and `support_status == "supports"` across all required claims and compound sub-clauses. Legacy workspaces without capture records remain readable as `legacy_unverified` without elevating assurance.

A literal source assertion can pass automated support checks. A myth, refuted
quote, conditional statement or ambiguous attribution cannot become a verified
fact merely because its words occur in the snapshot. Paraphrases and unresolved
context enter `requires_review`; retain the source and explain the unresolved
support instead of inventing an adjudication receipt. This deterministic checker
does not establish the real-world truth of a source or replace semantic review.

Candidate ledger fields never supply grading oracles. Explicit evaluator oracle
arguments are for trusted evaluation calls only. They are not a route for a
candidate to sign its own report.

### C01 v1 Strict Consumer Policy Notes
- **Cardinality**: Exactly 1 binding per reportable `claim_id` in `grounding-bindings.json` (unique `binding_id` and `claim_id`, exact set equality with reportable ledger claims).
- **Container `verifier_version`**: Required non-empty string at root; per-binding `verifier_version` is forbidden (`additionalProperties: false`).
- **`generated_at` strict consumer policy**: While `generated_at` is optional in `schemas/grounding-bindings.schema.json` for schema compatibility, strict consumer verification (`verify_grounding_bindings_sidecar(..., strict=True)`) requires a valid ISO-8601 UTC timestamp on `generated_at`.
- **Compound claim guard**: Standalone `audit-ledger --strict` and C01 re-verification evaluate explicit coordinating compound claims (`and`, `while`, `whereas`, `but`, `và`, `nhưng`, `trong khi`, `;`) per clause when every clause has lexical anchors; any contradicted clause yields `contradicts` and any partial/ungrounded clause yields `requires_review`.
