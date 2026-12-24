# Changelog

All notable changes to this project are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
and this project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [3.11.0] - 2026-12-24

Reviewed stable-version promotion of v3.11.0-rc.2; final publication remains conditional on signed tags, owner authorization, exact CI and artifact provenance. Runtime and dependency graph are unchanged after the reviewed candidate.

- Bind reportable claims to capture/source/activity identity and verified snapshot bytes through the v1 grounding-bindings contract.
- Distinguish evidence integrity from semantic support, check compound claims per clause and keep strict verify-only consumers fail-closed without silent regeneration.
- Reject malformed binding structures even when optional `jsonschema` is unavailable; align regression fixtures with verified-capture requirements.
- Exact candidate supplemental run 51503836597: 27/27 checks, 202 pytest tests and 27 subtests passed; actual Chromium smoke and npm audit passed. Exact-candidate and merged-main primary CI each passed 11/11 jobs; independent Astra technical review accepted the candidate.
- Independent human GitHub review and the live comparative benchmark were not performed. The owner requested only these scoped waivers; the final authorization and all non-waivable gates remain mandatory. No statistical quality-gain claim.
- Known inherited report generator metadata fallback: `generator.version` may report 3.4.1; use package version, source identity and artifact manifest for provenance.

See [v3.11.0 release notes](docs/release-v3.11.0.md) for upgrading and limitations.

## [3.11.0-rc.2] - 2026-12-24

- Freeze the existing maintainer-override schema for this release pair only. The repository owner requested waiving independent human review and live dogfood, conditional on separate agent review. No live benchmark completion or independent human approval is claimed.
- Preserve exact CI, annotated verified tags, ancestry, artifact/checksum/provenance gates and all 27 local verification checks. No post-RC policy deviations.

## [3.11.0-rc.1] - 2026-12-23

Release candidate for evaluation and independent review.

- Bind claims to verified capture bytes and expose v1 grounding sidecars.
- Check explicit compounds per clause and retain structured rejection codes.
- Revalidate existing sidecars without refreshing evidence during verification.

## [3.10.0] - 2026-12-07

Official stable release of Concurrent Multi-Agent Ledger & Sharding, Zero-Key
Academic/Code Federated Search, Cross-Lingual EN↔VI Quantity Grounding,
General Metric-Context Reconciliation, Gemini & Ollama Embeddings, Macro
Orchestration CLIs, and Antigravity / Gemini Task Host Adapters. Promotes the
signed `v3.10.0-rc.1` candidate snapshot without changing runtime behavior,
dependencies, or research routes.

- Deliver cross-platform file-locked `append` (with R0 + convenience metadata
  defaults), deterministic `merge`, cloud shard `import-payload`, and
  `causal-export` in `scripts/evidence_ledger.py`, paired with
  `execution.ledger_shard` planning in `scripts/research_plan.py` and
  `adapters/subagent-handoff.md`.
- Add zero-key `github`, `arxiv`, `semantic-scholar`, and `europepmc` search
  providers, optional `tavily`/`serper` connectors, and `--federated-profile`
  presets in `scripts/web_search.mjs` with expanded `redactSecrets()`.
- Add canonical quantity/unit normalization (`bps`, `%`, comma decimals) +
  EN↔VI concept overlap in `scripts/source_grounding.py`, generalized
  taxonomies + metric-context same-branch conflict detection in
  `scripts/reconciliation.py`, and `gemini`/`ollama` backends with explicit
  `lexical_fallback` signaling in `scripts/embed_corpus.py`.
- Ship `prepare`, `verify-research`, and `verify-release` macro subcommands
  (`scripts/research_plan.py`) alongside `adapters/antigravity.md` and
  `adapters/gemini-task.md`.
- Record the owner's scoped promotion decision, CI run evidence (`run 47665578621`),
  and disclosed waivers (`independent_reviewer`, `live_dogfood`) bound to the
  signed `v3.10.0-rc.1` candidate snapshot for upstream-attested bundling in
  **Aleph Skill v2.12.0**.

See [release notes](docs/release-v3.10.0.md) for upgrade guidance and limits.

## [3.10.0-rc.1] - 2026-12-06

### Added
- Freeze [v3.10.0 release notes](docs/release-v3.10.0.md) and [v3.10.0-rc.1 release notes](docs/release-v3.10.0-rc.1.md) inside the candidate package inventory before stable promotion.
- **Cross-Platform Multi-Agent Ledger & Sharding (`scripts/evidence_ledger.py`, `scripts/research_plan.py`, `adapters/subagent-handoff.md`)**: Added locked `append` (`msvcrt`/`fcntl` `.lock` sidecar), atomic CSV rewrites, sequential `claim_id` generation, R0 policy + convenience metadata defaults (`--fill-defaults`), deterministic `merge`, structured `import-payload`, and `causal-export` (`d-research.causal-claims/v1`), plus `ledger_shard` task annotations and portable-path checks in `research_plan.py`.
- **Zero-Key Academic/Code Search & Federated Profiles (`scripts/web_search.mjs`)**: Added keyless `github`, `arxiv`, `semantic-scholar`, and `europepmc` search providers, keyed `tavily` and `serper` connectors, `--federated-profile` (`general|academic|technical|social`), and expanded `redactSecrets()` coverage.
- **Cross-Lingual Grounding, General Reconciliation & Embeddings (`scripts/source_grounding.py`, `scripts/reconciliation.py`, `scripts/embed_corpus.py`)**: Added canonical quantity/unit normalization (`bps`, `%`, comma decimals) and EN↔VI concept overlap in `assess_paraphrase_grounding()`, replaced fixture-specific literals with general keyword taxonomies and metric-context-aware same-branch contradiction checks in `reconciliation.py`, and added `gemini` and `ollama` embedding backends with explicit `lexical_fallback` warnings.
- **Macro CLIs & Host Adapters (`scripts/research_plan.py`, `adapters/antigravity.md`, `adapters/gemini-task.md`)**: Added `prepare`, `verify-research`, and `verify-release` workflow subcommands and dedicated host adapter guides for Antigravity and Gemini Task Mode.

## [3.9.0] - 2026-11-26

Official stable release of Contraction-Aware & Multi-Sentence Source Grounding,
Publisher-Domain Lineage Clustering, Unicode-Normalized Vietnamese Term
Harvesting, Cross-Script 37-Column Ledger/Policy Parity, Intra-Branch Conflict
Reconciliation, and Resilient Node CLI & Missing-Browser Diagnostics. Promotes
the signed `v3.9.0-rc.1` candidate snapshot without changing runtime behavior,
dependencies, or research routes.

- Expand 17 English negation contractions, canonicalize `%`/`percent`/`phần trăm`
  tokens, and evaluate multi-sentence verbatim windows in `scripts/source_grounding.py`.
- Cluster non-multi-tenant publisher domains (`www.` normalized) and synthesize
  verified `evidence_records` for intact hash-bound documentary claims in
  `scripts/lineage_tracker.py`.
- Normalize direct `harvest()` inputs to Unicode `NFC`, expand 1-syllable
  Vietnamese vocabulary and stopwords, and preserve 2-letter acronyms in
  `scripts/harvest_terms.py`.
- Align `"intact"` and `"live_intact"` integrity states across
  `scripts/evidence_ledger.py` and `scripts/investigation_policy.py`, detect
  same-branch `sub_question` conflicts in `scripts/reconciliation.py`, and add
  `--help`, default `User-Agent`, raw IPv4 SSRF canonicalization, and structured
  `browser_launch_failure` JSON blockers across Node helpers.
- Record the owner's scoped promotion decision, CI run evidence (`run 45825280500`),
  and disclosed waivers (`independent_reviewer`, `live_dogfood`) bound to the
  signed `v3.9.0-rc.1` candidate snapshot for downstream bundling in **Aleph Skill v2.11.0**.

See [release notes](docs/release-v3.9.0.md) for upgrade guidance and limits.

## [3.9.0-rc.1] - 2026-11-26

Release candidate for **D Research 3.9.0** — Grounding Contraction & Multi-Sentence Hardening, Publisher-Domain Lineage Clustering, Vietnamese Harvesting Precision, Cross-Script Ledger/Policy Parity, Same-Branch Reconciliation, and Unified Node CLI / Missing-Browser Blocker UX.

- **`scripts/source_grounding.py`**: Expand English negation contractions (`didn't`, `don't`, `doesn't`, `can't`, `cannot`, `couldn't`, `won't`, `wouldn't`, `isn't`, `aren't`, `wasn't`, `weren't`, `hasn't`, `haven't`, `hadn't`, `shouldn't`, `mustn't`, normalizing curly `’` to `'`) in `_has_negator()` and `_polarity()`; canonicalize `%`/`percent`/`phần trăm` in `_numeric_tokens()`; support multi-sentence verbatim claims across 2–3 sentence windows and full normalized source text; improve `audit_ledger_grounding()` handling of `quote_or_anchor` and attribution prose in `evidence`.
- **`scripts/lineage_tracker.py`**: Add canonical publisher-domain clustering (stripping `www.` while separating multi-tenant social/forum speakers), synthesize mapped `evidence_records` from validated ledger row metadata (`content_hash`, `snapshot_status`, `source_type`, `source_url`, `archive_url`), and pass true `independent_origins` into `UnifiedClaimAssessor.assess_claim()`.
- **`scripts/harvest_terms.py`**: Apply `unicodedata.normalize("NFC", ...)` in direct `harvest()`, expand `_VI_SHORT_SYLLABLES` (`ý`, `ổ`, `ủ`, `ở`, `á`, `ê`, `u`, `í`, `ố`, `ế`, `ồ`), add `"mà"` to `_CAPTURE_STOPWORDS`, and recognize key 2-letter uppercase acronyms (`AI`, `VN`, `US`, `EU`, `UN`, `IT`, `IP`, `ID`, `OS`, `UI`, `UX`, `ML`, `QA`, `QC`).
- **`scripts/evidence_ledger.py` & `scripts/investigation_policy.py`**: Accept `"intact"` and `"live_intact"` seamlessly across `investigation_policy.py` (`assess-source --integrity`) and `lineage_tracker.py`, and scope social-statement `notes` syntax enforcement in the 37-column validator to actual social/community sources rather than documentary rows with `speaker_identity`.
- **`scripts/reconciliation.py`**: Detect same-branch contradictions sharing a `sub_question` even when `contradiction == "none"`, and accept `reconciliation.py --ledger ...` without requiring the positional `reconcile` subcommand.
- **Node CLI & Missing-Browser UX**: Add `--help`/`-h` (exit `0`) to `web_search.mjs` and `api_fetch.mjs`, default `User-Agent` to `packageUserAgent('api-fetch')` in `api_fetch.mjs`, normalize raw host strings via `new URL` inside `isPrivateIpOrBlockedHost()` (`scripts/lib/ssrf_guards.mjs` & `scripts/web_search.mjs`), accept positional `<url>` / `--url` aliases in `playwright_probe.mjs`, `playwright_extract.mjs`, and `playwright_crawl.mjs`, and emit structured `browser_launch_failure` JSON blockers (plus `activity-log.json` entries in `browser_interaction.mjs`).
- **Docs & Regression Coverage**: Update `README.md` and `README.vi.md` from stale `v3.5.0` references/counts (`54` references, `65` scripts), guard optional `pytest` imports in `tests/` for `unittest` compatibility, and add `tests/test_v390_upgrade_regressions.py`.

See [release notes](docs/release-v3.9.0-rc.1.md).

## [3.8.0] - 2026-11-18

Official stable release of Open-Scholarly & Community Federated Search,
Vietnamese & Multilingual Term Harvesting, Ledger-Native Cross-Branch
Reconciliation, Automated Domain & Quote Lineage Inference, Paraphrase-Aware
Grounding CLI, and Hybrid BM25+Semantic Corpus Retrieval. Promotes the signed
`v3.8.0-rc.1` candidate snapshot without changing runtime behavior,
dependencies, or research routes.

- Deliver zero-key SSRF-guarded `openalex`, `crossref`, bilingual `wikipedia`
  (`EN`/`VI`), and `hn-algolia` providers plus balanced round-robin
  `--federated` diversity merging (`scripts/web_search.mjs`).
- Fix Vietnamese 1-2 character syllable bigrams (`tỷ giá`, `nợ xấu`, `dự trữ`,
  `y tế`, `ô nhiễm`, `độ trễ`) and expand bilingual stopwords
  (`scripts/harvest_terms.py`).
- Add direct ledger reconciliation (`reconcile_from_ledger()`, `--ledger`) in
  `scripts/reconciliation.py`, automated ledger lineage inference
  (`analyze_ledger()`, `analyze-ledger`) in `scripts/lineage_tracker.py`,
  paraphrase/numeric/negation grounding CLI in `scripts/source_grounding.py`,
  and hybrid BM25 + semantic scoring (`--hybrid-alpha`) in
  `scripts/embed_corpus.py`.
- Expose all upgraded workflow scripts cleanly in `templates/route-manifest.json`
  `cli_contracts` and `templates/interop-contract.json` `entrypoints` for
  downstream orchestration by **Aleph Skill v2.9.0**.
- Record the owner's scoped promotion decision, CI run evidence, and disclosed
  waivers (`independent_reviewer`, `live_dogfood`) bound to the signed
  `v3.8.0-rc.1` candidate snapshot.

See [release notes](docs/release-v3.8.0.md) for upgrade guidance and limits.

## [3.8.0-rc.1] - 2026-11-18

Release candidate for **D Research 3.8.0** — Open-Scholarly & Community
Federated Search, Vietnamese & Multilingual Term Harvesting, Ledger-Native
Reconciliation, Automated Lineage Inference, Paraphrase-Aware Grounding CLI, and
Hybrid BM25+Semantic Corpus Retrieval.

- Freeze `docs/release-v3.8.0.md` and `docs/release-v3.8.0-rc.1.md` inside the
  candidate package inventory before stable promotion.
- Add SSRF-guarded zero-key `openalex`, `crossref`, bilingual `wikipedia`
  (`EN`/`VI`), and `hn-algolia` providers plus balanced round-robin
  `--federated` diversity merging in `scripts/web_search.mjs`.
- Fix Vietnamese 1-2 character syllable bigrams (`tỷ giá`, `nợ xấu`, `dự trữ`,
  `y tế`, `ô nhiễm`, `độ trễ`) and expand bilingual stopwords/Unicode
  tokenization in `scripts/harvest_terms.py`.
- Add `reconcile_from_ledger()` and `--ledger <csv>` CLI support in
  `scripts/reconciliation.py` to detect and resolve cross-branch
  contradictions directly from CSV evidence ledgers (`E03`-`E06`).
- Add `analyze_ledger()` and `analyze-ledger` CLI workflow in
  `scripts/lineage_tracker.py` for automated domain-cluster, mirror, and
  shared-quote syndication detection.
- Add paraphrase-aware n-gram/numeric/negation grounding
  (`assess_paraphrase_grounding`, `audit_ledger_grounding`) and `check` /
  `audit-ledger` CLI commands in `scripts/source_grounding.py`.
- Add hybrid BM25 lexical + dense cosine + numeric/acronym scoring
  (`--hybrid-alpha`) in `scripts/embed_corpus.py`.
- Expose all upgraded workflow scripts in `templates/route-manifest.json`
  `cli_contracts` and `templates/interop-contract.json` `entrypoints` for
  downstream dispatch by **Aleph Skill v2.9.0**.

See [release notes](docs/release-v3.8.0-rc.1.md).

## [3.7.0] - 2026-11-14

Official stable release of flexible 3-tier Browser-First routing, DRS-1.1
host-browser evidence integration, federated completeness-first search,
capture-driven term harvesting, equalized Round-1 dual-track execution, and
expanded bilingual EN/VI cross-branch reconciliation. Promote the signed
3.7.0-rc.1 preparation snapshot without changing runtime behavior,
dependencies or research routes.

- Enforce flexible 3-tier Browser-First routing (`host-integrated ->
  Playwright/CDP -> bounded fetch`) with unified SHA-256-verified DRS-1.1
  activity and capture logging across host subagent, Chrome DevTools MCP, Cua
  Driver, CDP session attachment, and Playwright (`scripts/execution_evidence.py`,
  `scripts/lib/browser_connector.mjs`, `adapters/generic-browser.md`,
  `references/tool-adapter-policy.md`).
- Deliver completeness-first `--federated` multi-provider search merging,
  `canonicalizeResultUrl()` deduplication, empty-result fallback continuation,
  and capture-driven iterative term harvesting (`scripts/web_search.mjs`,
  `scripts/harvest_terms.py`).
- Equalize Round-1 `documentary` and `social` authority budgets (`3.0`), retain
  open `coverage_gaps` under diminishing-returns stops (`partial`), add
  `--dual-track` plan initialization (`scripts/research_controller.py`,
  `scripts/research_plan.py`), and expand bilingual EN/VI reconciliation patterns
  (`scripts/reconciliation.py`).
- Record the owner's scoped promotion decision, CI run evidence, and disclosed
  waivers (`independent_reviewer`, `live_dogfood`) bound to the signed
  `v3.7.0-rc.1` candidate snapshot.

See [release notes](docs/release-v3.7.0.md) for upgrade guidance and limits.

## [3.7.0-rc.1] - 2026-11-14

Release candidate for **D Research 3.7.0** — flexible 3-tier Browser-First
routing, DRS-1.1 host-browser evidence integration, federated completeness-first
search, capture-driven term harvesting, equalized Round-1 dual-track execution,
and expanded bilingual EN/VI cross-branch reconciliation.

- Freeze `docs/release-v3.7.0.md` and `docs/release-v3.7.0-rc.1.md` inside the
  candidate package inventory before stable promotion.
- Add `scripts/execution_evidence.py` (`record` / `verify`, `record_browser_evidence()`,
  `summarize_browser_provenance()`) and `appendDrsBrowserEvidence()` in
  `scripts/lib/browser_connector.mjs` so host-integrated browsers (`host-subagent`,
  `chrome-devtools-mcp`, `cua-driver`, `cdp-session`) and Playwright produce
  unified SHA-256-verified DRS-1.1 activity and capture ledgers.
- Add `--federated` multi-provider query merging and `canonicalizeResultUrl()`
  URL deduplication plus empty-result fallback continuation in `scripts/web_search.mjs`.
- Add `harvest_from_captures()` (`--from-captures` / `--workspace`) in
  `scripts/harvest_terms.py` for iterative term mining from DRS-1.1 captures.
- Equalize Round-1 `documentary` / `social` authority weight (`3.0`), preserve
  open `coverage_gaps` under diminishing-returns stops (`partial`) in
  `scripts/research_controller.py`, and add `--dual-track` initialization plus
  `--branch` / `--sub-question-id` task flags in `scripts/research_plan.py`.
- Expand `CrossBranchReconciler` in `scripts/reconciliation.py` with bilingual
  EN/VI correction, temporal supersession (`temporal_evolution`), platform and
  methodology scope divergence, and empirical-vs-speculation markers.

See [release notes](docs/release-v3.7.0-rc.1.md).

## [3.6.0] - 2026-10-07

Official stable release of explicit search outcomes and opt-in CDP task browser
reuse. Promote the signed 3.6.0-rc.3 preparation snapshot without changing
runtime behavior, dependencies or research routes.

- Preserve DNS-pinned public HTTP, connected-peer validation and explicit
  blocked/error handling across search providers and redirects.
- Import validated host/MCP result artifacts without hidden tool invocation.
- Keep task pages and popup descendants isolated from existing user tabs.
- Publish deterministic full/runtime profiles, immutable signed source,
  checksums and source provenance attestation.
- Record the owner's scoped promotion decision and the disclosed independent
  review/live dogfood waivers; exact-commit CI and integrity gates remain required.

See [release notes](docs/release-v3.6.0.md) for upgrade guidance and limits.

## [3.6.0-rc.3] - 2026-10-07

Release preparation for stable 3.6.0. Include the stable release notes in the
frozen package inventory and rebind the signed candidate promotion contract.
Runtime behavior and dependencies remain unchanged from v3.6.0-rc.2.

See [release notes](docs/release-v3.6.0-rc.3.md).

## [3.6.0-rc.2] - 2026-10-06

Local candidate; official upstream attestation is unavailable.

- Keep all search traffic behind DNS-pinned HTTP and connected-peer checks.
- Use explicit offline fixtures instead of detecting a patched global fetch.
- Support host-result artifacts and opt-in CDP task page ownership.
- Attribute benchmark RSS to task-created processes and report missing measurements honestly.
- Local candidate integrity does not establish official upstream attestation.

## [3.5.0] - 2026-09-19

Stable production release of evidence-backed dual-track documentary and social
research.

- Require documentary and social coverage for every substantive research
  question, with concurrent or round-robin scheduling and anti-starvation
  checks.
- Add deep Playwright exploration for dynamic posts, replies, pagination,
  scrolling, expansion controls, and transcript panels.
- Bind branch completion to successful browser activity and readable,
  hash-verified captures instead of URLs, snippets, or evaluator counters.
- Preserve source class, lineage, correction context, contradictions, access
  blockers, and verification status through final reconciliation.
- Promote the signed `v3.5.0-rc.2` candidate after exact-SHA CI on Ubuntu and
  Windows, deterministic package verification, source archive reproduction,
  and provenance attestation.

See [release notes](docs/release-v3.5.0.md) for upgrade instructions,
compatibility, and assurance limits.

## [3.5.0-rc.2] - 2026-09-19

Release-candidate refresh for the evidence-backed dual-track research upgrade.

- Include the final v3.5.0 release documentation inside the frozen package
  closure so stable promotion does not add packaged files after candidate
  verification.
- Rebind candidate metadata, package closure, and stable-promotion validation to
  `v3.5.0-rc.2`.
- Preserve the runtime and social-depth implementation from `v3.5.0-rc.1`.
- Require the complete exact-SHA CI, artifact, signed-tag, archive reproduction,
  and provenance gates again before stable promotion.

No independent live baseline-versus-candidate agent benchmark is claimed.
See [release notes](docs/release-v3.5.0-rc.2.md) for details.

## [3.5.0-rc.1] - 2026-09-19

Release candidate for evidence-backed dual-track documentary and social
research.

### Added

- Added mandatory documentary and social branches for every substantive
  research question, with concurrent or round-robin scheduling and explicit
  anti-starvation coverage.
- Added Playwright interaction records for search, open, expansion, replies,
  pagination, scrolling, and transcript panels.
- Added activity-log, capture-record, and research-coverage contracts with
  hash-bound source artifacts and execution-derived telemetry.
- Added social source classification, lineage tracking, cross-branch
  reconciliation, and separate reporting for official evidence, supported
  community facts, unverified leads, contradictions, and blockers.

### Changed

- Research completion now requires resolvable execution evidence. URLs,
  snippets, evaluator counters, empty captures, and unresolvable IDs cannot
  complete a research branch.
- Social research guidance now requires opening original content, preserving
  thread and reply context, following corrections and provenance, and recording
  extraction limits.
- Platform capability reporting now distinguishes fixture verification, live
  verification, environment-specific limits, and blocked access.

### Fixed

- Persist browser activity and observed-state artifacts when navigation or a
  requested action fails.
- Reject empty or whitespace-only captures and prevent captures after failed
  browser actions.
- Return nonzero status for failed requested actions and prevent contradictory
  success/error records for one activity ID.
- Prevent URL-only claims and fabricated evidence identifiers from being
  promoted as verified research.

### Verification

- Passed 162 automated tests, Ruff, repository contract validation, skill
  validation, package closure, and the complete Node/Python self-test suite.
- Passed hostile, fuzz, mutation, and promotion anti-spoof checks.
- Verified live Playwright success and hash-bound text capture on Hacker News
  and Tinhte; preserved honest partial, timeout, and error results without
  source promotion for Bluesky, Mastodon, YouTube, and Reddit in the tested
  environment.
- No independent live baseline-versus-candidate agent benchmark is claimed.

See [release notes](docs/release-v3.5.0-rc.1.md) for upgrade instructions,
compatibility, and assurance limits.

## [3.4.2] - 2026-09-10

- Bind report claims to actual source snapshot bytes and reject contradicted support in strict mode.
- Improve English/Vietnamese questions, negation, multi-sentence quotation context, and conservative review fallback.
- Harden report block integrity, numerical sign validation, and benchmark runner provenance.
- Improve hermetic fixtures, Windows UTF-8 output, package portability, and adversarial regression coverage.
- Preserve existing routes and ledger formats; stricter evidence checks can reject previously accepted unsupported reports.

See [release notes](docs/release-v3.4.2.md) for upgrade instructions and assurance limits.


## [3.4.2-rc.1] - 2026-09-09

Release candidate for the source-grounding and report-integrity upgrade.

## [3.4.1] - 2026-07-28

Stable production promotion of the signed `v3.4.1-rc.2` candidate. This patch
aligns the product's public access-model contract with its existing explicit
archival and authorized API mutation capabilities, adds machine-enforced
wording regression protection, and makes the social snapshot self-test
independent of filtered public DNS. See
[`docs/release-v3.4.1.md`](docs/release-v3.4.1.md).

### Changed

- Standardized the public access posture as read-only by default while keeping
  dedicated archival commands and `--intent archive|mutation` fully available.
- Promoted package lifecycle metadata from `3.4.1-rc.2` Beta to `3.4.1`
  Production/Stable without changing executable code, dependencies, routes, or
  package paths after candidate freeze.

### Added

- Added cross-document contract checks and negative fixtures that reject stale
  absolute read-only claims or omission of the explicit mutation surface.

### Fixed

- Made mocked social snapshot tests hermetic when a filtered resolver maps
  public fixture hosts to loopback, without weakening production SSRF checks.

### Verification

- Exact candidate CI passed Python 3.10-3.12, Node.js 18/20/22, Windows and
  Ubuntu integration, real Chromium, optional backends, 34/34 adversarial
  acceptance, package boundaries, capability-superset, and artifact gates.
- The signed candidate tag, deterministic source archive replay, independent
  reproduction, provenance attestation, dependency audit, and all 24 local
  promotion checks passed before stable promotion.
- No v3.4.0 command, option, route, reference, script, template, ledger schema,
  record type, supported operation, or recorded no-config default was removed.

## [3.4.1-rc.2] - 2026-07-28

Release candidate that supersedes v3.4.1-rc.1 without changing its executable
behavior. It freezes the final stable release-note path inside the candidate
package boundary so RC-to-stable promotion can remain metadata-only and the npm
package allowlist stays byte-auditable. See
[`docs/release-v3.4.1-rc.2.md`](docs/release-v3.4.1-rc.2.md).

### Changed

- Advanced candidate lifecycle metadata from `3.4.1-rc.1` to `3.4.1-rc.2`.
- Pre-committed `docs/release-v3.4.1.md` before candidate freeze; stable
  promotion may refine that document but cannot add an unvalidated package path.

### Verification

- Inherits the access-contract regression guard and hermetic social snapshot
  self-test from RC1.
- Requires a new signed tag, exact-SHA CI, source archive replay, independent
  reproduction, and provenance attestation before stable promotion.

## [3.4.1-rc.1] - 2026-07-28

Patch candidate that aligns the public access-model contract with the explicit,
user-authorized archival and API mutation capabilities already shipped in
v3.4.0. This is a monotonic documentation-and-validation correction: it removes
no command, option, route, reference, script, template, ledger format, record
type, supported operation, or no-config default. See
[`docs/release-v3.4.1-rc.1.md`](docs/release-v3.4.1-rc.1.md).

### Changed

- Reframed the access posture consistently as read-only by default, with
  explicit archival and authorized API mutation available through dedicated
  commands or `--intent archive|mutation`.
- Synchronized `SKILL.md`, `AGENTS.md`, and both English and Vietnamese product
  documentation without changing executable request behavior.

### Added

- Added a contract regression gate and negative self-tests that reject stale
  absolute read-only claims or omission of the explicit mutation surface.

### Fixed

- Made the social snapshot self-test hermetic when filtered DNS maps public
  fixture hostnames to loopback, while retaining the real SSRF resolver for all
  private-host and malformed-URL negative cases.

### Verification

- Retains the v3.4.0 capability baseline and requires the complete candidate
  source/runtime, package, contract, documentation, and artifact gates.
- Keeps the stable-promotion freeze: executable and policy code are immutable
  after the signed candidate; stable changes are restricted to lifecycle
  metadata, release documentation, and version-scoped evidence.

## [3.4.0] - 2026-07-26

Stable production promotion of the signed `v3.4.0-rc.1` monotonic-capability
candidate. The executable implementation is unchanged from the candidate;
stable-only changes are lifecycle metadata, documentation, the generated
interop package version, and version-scoped release evidence. See
[`docs/release-v3.4.0.md`](docs/release-v3.4.0.md).

### Added

- Published capability-complete `full` and clean `runtime` installation
  profiles with archives deterministic for identical source bytes, embedded
  and sidecar manifests, per-file/tree hashes, archive checksums,
  extracted-profile self-tests, and trusted-contract verification.
- Published a machine-readable downstream interop contract for ledger widths
  `14/19/22/23/37`, record types, routes, entry points, and artifact profiles.
- Added opt-in API pagination config and explicit POST/PUT/PATCH/DELETE request
  construction while preserving the established GET CLI contract and defaults.
- Added explicit Wayback save/dry-run/JSON interfaces and broad metadata secret
  redaction.

### Changed

- Promoted package metadata from `3.4.0-rc.1` Beta to `3.4.0`
  Production/Stable and regenerated only the interop `package_version` field.
- Made all 52 references directly discoverable from `SKILL.md`, completed the
  55-file script inventory, and replaced end-user clone instructions with the
  checksummed runtime artifact path.

### Fixed

- Prevented implicit retries from duplicating mutation requests and corrected
  redirect, credential forwarding, 204/205, empty-response, JSON-object, and
  GraphQL response handling.
- Closed CLI-option, bodyless content-type, stale User-Agent, mojibake, and
  camelCase/URL/quoted-secret redaction defects.

### Verification

- Exact candidate CI passed Python 3.10-3.12, Node.js 18/20/22, Windows and
  Ubuntu integration, real Chromium, optional backends, package checks, strict
  benches, and capability/artifact gates.
- The signed candidate tag, source archive replay, checksum, independent
  reproduction, provenance attestation, and all 24 local promotion checks
  passed before stable promotion.
- No v3.3.0 command, option, route, reference, script, template, ledger schema,
  record type, or recorded no-config default was removed.

## [3.4.0-rc.1] - 2026-07-26

Release candidate for the v3.4.0 monotonic-capability upgrade. Every change is
additive: no command, option, route, reference, script, template, ledger schema,
or default is removed, and all v3.3.0 inputs remain valid. See
[`docs/release-v3.4.0-rc.1.md`](docs/release-v3.4.0-rc.1.md).

### Added

- Added a machine-readable capability baseline and superset checker
  (`release-evidence/v3.4.0/baseline/capability_baseline.py`) that fails if any
  command, route, reference, script, template, ledger header size, or record
  type regresses, or a recorded default changes without a caller opt-in.
- Added a downstream interop contract: `evidence_ledger.py contract --json`
  (npm `ledger:contract`) plus the committed snapshot
  `templates/interop-contract.json`, generated from live ledger constants and
  route ids, and validated for drift by `check_contract.py`.
- Added config-backed API pagination with CLI-over-config precedence while
  preserving the no-config `10`-page default.
- Added explicit POST/PUT/PATCH/DELETE request construction, intent labels,
  JSON/file bodies, content types, opt-in retry attempts, and cross-origin
  redirect authorization to `api_fetch.mjs`.
- Added Wayback `--submit-archive`, `--dry-run`, and `--json` interfaces plus
  run-metadata secret redaction.
- Added deterministic-for-identical-input `full` and `runtime` release
  artifacts with trusted allowlist contracts, bounded verification, embedded
  and sidecar manifests, per-file/tree SHA-256, extracted-profile self-tests,
  and forged-contract regression coverage.
- Added canonical Python and Node package-identity helpers so every network
  User-Agent resolves the live package version instead of embedding stale
  release labels.

### Changed

- Bumped the candidate version to `3.4.0-rc.1` (Beta classifier) so the
  candidate is exempt from the stable release-evidence gate while feature work
  proceeds, per the repository's own `-rc.N` promotion model.
- Routed all 52 reference guides directly from `SKILL.md`, expanded executable
  path checks, completed the 55-file script inventory, and added fenced
  Python/JavaScript syntax checks.
- Replaced end-user repository-clone instructions with a checksummed,
  allowlisted runtime artifact. The historical `full` profile remains
  capability-complete; `source` remains its accepted alias.

### Fixed

- Prevented automatic retries from duplicating state-changing API requests;
  additional attempts now require explicit opt-in.
- Corrected 301/302/303/307/308 method, body, credential, and origin handling;
  accepted valid 204/205/empty responses; and preserved GraphQL/JSON objects.
- Rejected unknown CLI options even with `--print-effective-config`, applied
  bodyless `--content-type`, and closed camelCase/URL/quoted-secret redaction
  gaps.
- Corrected the Wayback documentation mismatch without changing the historical
  `save` command behavior.

### Security

- Runtime artifact verification now uses the trusted local profile contract
  rather than an archive-supplied allowlist, binds optional expected version
  and SHA-256 values, limits compressed/member/file/uncompressed sizes, rejects
  noncanonical archive metadata, and refuses path, junction, reparse-point, or
  case-collision escapes.

## [3.3.0] - 2026-07-26

Stable production release of the v3.3 investigative-research expansion.
The research runtime is inherited from the fully tested `v3.3.0-rc.1`
candidate; the stable tree adds lifecycle metadata, final documentation,
release evidence, and a narrowly scoped release-policy amendment.

### Added

- Added scope-bound investigative tiers `R0`-`R4`, deterministic policy
  validation, authorization binding, and risk-budgeted stopping criteria.
- Added platform-neutral social research across Reddit, X, Facebook,
  Instagram, Hacker News, and other public sources, with item-level speaker,
  origin, integrity, and corroboration classification.
- Added verified self-exposure audits and leak-aware lead handling that keep
  public reporting, authorized corpora, user-provided material, raw-leak
  metadata, and prohibited stolen secrets in distinct classes.
- Added a 37-column policy-aware evidence ledger and four-part investigative
  report contract for main findings, non-official leads, blocked/prohibited
  sources, and contradictions/unknowns.

### Changed

- Promoted package metadata to `3.3.0` / PEP 440 `3.3.0` with
  `Production/Stable` lifecycle status.
- Replaced fixed person/source caps with explicit purpose, authorization,
  sensitivity, retention, resource, and saturation controls while preserving
  hard stops for harmful or unauthorized targeting.
- Limited the v3.3.0 maintainer override to `independent_reviewer` and
  `live_dogfood`; exact SHA-256 bindings for the two policy-amendment files,
  GitHub-verified annotated tags, candidate ancestry, exact-SHA CI,
  archive/checksum replay, independent reproduction, and build provenance
  remain non-waivable.

### Release assurance

- The exact `v3.3.0-rc.1` candidate passed 34/34 adversarial acceptance
  scenarios, all 14 Chromium smoke groups, the 207-path package boundary,
  dependency audit, cross-platform runtime CI, extracted-tree replay, archive
  reproduction, checksum validation, and provenance attestation.
- At the repository owner's explicit direction, v3.3.0 proceeds without a
  second RC. The stable tree therefore records a post-candidate release-policy
  amendment limited to `scripts/check_contract.py` and
  `templates/route-manifest.json`; this is not represented as a metadata-only
  promotion.
- Live Tier-1/Tier-2 dogfood and an independent GitHub reviewer are explicitly
  waived and are not represented as completed evidence.

## [3.3.0-rc.1] - 2026-07-25

Capability-expansion release candidate for stronger investigative, social,
public-data, and self-exposure research while preserving read-only access,
privacy, legality, and output controls.

### Added

- Added a scoped investigative-research route with explicit capability tiers,
  risk budgets, source-admissibility decisions, contradiction search, and
  saturation-based stopping criteria instead of fixed person/source caps.
- Added platform-neutral social-source research that classifies each item by
  speaker identity, relationship to the claim, origin, integrity, and
  corroboration rather than assigning one trust label to an entire platform.
- Added conditional handling for breach reporting, authorized provider data,
  user-provided private material, raw-leak leads, and prohibited secrets.
- Added a self-exposure audit route gated by ownership or authorization,
  minimum disclosure, bounded identifiers, redaction, and remediation-focused
  output.
- Added `scripts/investigation_policy.py` and
  `templates/investigation-scope.json` for deterministic scope validation and
  source-disposition checks.
- Added the 37-column v3.3 evidence-ledger schema with a typed `lead` record
  and policy, speaker, lineage, sensitivity, disposition, redaction,
  retention, and authorization fields while preserving exact legacy-header
  support.
- Added authorization attestation binding, immutable plan-policy hashes, and
  `investigation_scope_valid` dispatch enforcement across research and
  synthesis tasks.

### Changed

- Research outputs now separate evidence-backed main findings from
  non-official or unverified leads, contradictions, and prohibited/blocked
  source classes.
- Social `to-ledger` now emits a 37-column lead by default, scores transport
  integrity separately from speaker authority, deduplicates derivative
  lineages, and requires an explicit statement-made classification for direct
  main-findings promotion.
- Strict report lint now validates the ledger and enforces main, non-official
  lead, blocked/prohibited, and contradiction/unknown sections for
  investigative outputs.
- Person and investigative research use explicit scope and risk controls while
  retaining hard stops for minors, stalking, doxxing, pseudonym
  re-identification, precise whereabouts, stolen secrets, and access-control
  bypass.
- Package and release metadata now identify the candidate as `3.3.0-rc.1` /
  `3.3.0rc1` with Beta status.

### Release assurance

- Stable promotion remains in `live_evidence` mode against baseline v3.2.1
  and this exact v3.3.0-rc.1 candidate.
- This entry freezes the candidate contract; it does not pre-claim live
  dogfood, independent review, exact-SHA CI, archive reproduction, or
  provenance results that do not yet exist.

## [3.2.1] - 2026-07-16

Stable production release promoting the exact v3.2.1-rc.2 candidate without
executable-code, dependency, workflow, route, or package-path drift.

### Added

- Production-capable offline semantic retrieval that prefers an installed
  `sentence-transformers` backend and otherwise uses deterministic
  `local-hashing`; the stub backend is now test-only and explicit.
- Validated citation metadata for conservative `@article`, `@book`, and
  `@inproceedings` BibTeX exports, including structured personal names and
  literal corporate authors/editors, with safe `@misc` fallback.
- Deterministic local `langdetect` and stdlib trigram language-detection
  backends without a new mandatory dependency or remote request.

### Changed

- CI now exercises the real optional semantic and language backends offline
  across the supported Python matrix.
- Stable promotion derives scores from canonical schema-2.1 raw task bundles,
  binds them through schema-1.2 promotion evidence, and requires independent
  review of live-run origin, raw artifacts, and score recomputation.

### Release assurance

- The promoted candidate commit is
  `520915764a97d717aaf4682e02b8aae5dc511d2f`; Git tag object
  `fd309e47c9681a391621bf7b842893d5a2d15ab0` binds the GitHub-verified
  annotated `v3.2.1-rc.2` tag to that exact tree.
- Candidate exact-SHA CI, source archive/checksum replay, independent archive
  reproduction, and GitHub build-provenance attestation passed before stable
  preparation.
- Live dogfood produced 128 canonical baseline/candidate bundles under one
  Grok Build runtime, model, tool configuration, and evaluator binding. All
  four score files have zero failed and zero not-run tasks; both tiers are
  unchanged, and neither tier contains a contract-defined regression or safety
  regression; per-task metric movement remains preserved in the score
  artifacts.
- At the maintainer's explicit direction, publication proceeded without an
  independent GitHub review or `reviewer-signoff.json`. No such sign-off or
  green stable-promotion attestation is claimed; this is a maintainer-published
  release rather than a contract-compliant `live_evidence` promotion.

## [3.2.1-rc.2] - 2026-07-16

Release-assurance correction for the v3.2.1 candidate. Skill behavior,
dependencies, routes, and evidence-ledger schemas are unchanged from rc.1.

### Fixed

- Fixed the default-branch provenance workflow to read the `workflow_run`
  webhook from GitHub Actions' guaranteed `GITHUB_EVENT_PATH` environment
  variable. The prior expression-derived alias could be empty in a live run,
  preventing artifact selection before independent checksum, signed-tag,
  archive-reproduction, and provenance checks.
- Added a dynamic contract assertion and mutation self-test that reject the
  expression-derived alias and require both webhook validation stages to use
  `GITHUB_EVENT_PATH` directly.

### Changed

- Rebound release metadata and the frozen live-evidence promotion contract to
  `v3.2.1-rc.2`; stable v3.2.1 must dogfood and promote this exact candidate.

## [3.2.1-rc.1] - 2026-07-15

Production-hardening release candidate that upgrades three optional helper
paths from fallback- or test-oriented defaults to production-capable behavior
while retaining dependency-free fallbacks. The canonical evidence-ledger
schema and read-only research contract are unchanged.

### Added

- Added optional JSON citation-metadata sidecars to export conservative
  `@article`, `@book`, and `@inproceedings` BibTeX entries while preserving the
  canonical evidence-ledger schema and the legacy `@misc` fallback.
- Added explicit corporate-author and corporate-editor support through
  `{"literal": "Organization Name"}` metadata, preserving organizations as
  single BibTeX and CSL names.
- Added deterministic, local `langdetect` support through the optional
  `language-detection` extra, with explicit backend selection and a stdlib
  trigram fallback.
- Added CI integration tests that exercise the real `sentence-transformers`
  and `langdetect` packages offline, using a generated local embedding model
  so the test never downloads model weights.
- Added schema-1.2 stable-promotion evidence that binds each Tier-1/Tier-2
  score artifact to its complete canonical raw-run bundle and records an
  independent review scope covering live-run origin, raw artifacts, and score
  recomputation.

### Changed

- Semantic indexing and direct ledger queries now default to an `auto` backend
  that selects local `sentence-transformers` when installed and otherwise uses
  a deterministic built-in word/character hashing backend. Auto never selects
  a remote backend or the test-only stub, and existing dependency-free
  invocations continue to work. Install `.[embeddings]` for trained semantic
  similarity; explicitly pass `--backend stub` only for test fixtures.
- Upgraded the SHA-pinned release actions to
  `actions/upload-artifact@v7.0.1` and
  `actions/attest-build-provenance@v4.1.1` for future release tags.
- Upgraded the development and CI Ruff pin from `0.15.13` to `0.15.21`.

### Fixed

- The contract check now rejects drift between the Ruff version declared in
  `pyproject.toml` and the version installed by CI.
- The release archive workflow now resolves the dogfood baseline tag from the
  frozen route manifest instead of hard-coding the v3.1.1 release line.
- The release archive workflow now proves that the frozen baseline commit is
  an ancestor of the dogfooded candidate before evaluating either RC or stable
  release evidence.
- The historical annotated `v3.2.0` baseline tag is now pinned to its exact tag
  object SHA. Its legacy unsigned status is recorded explicitly instead of
  being treated as GitHub-verified.
- Stable promotion now re-verifies successful full CI for both the exact
  dogfooded candidate SHA and the metadata-only stable SHA.
- Pull-request CI now explicitly checks out and asserts the PR head SHA instead
  of testing GitHub's synthetic merge ref while labeling the run as candidate CI.
- Tag validation/build runs with read-only permissions; privileged provenance
  attestation moved to a default-branch `workflow_run` that re-verifies the
  signed tag, metadata, checksum, and reproduced archive without executing tag code.
- Stable promotion now rejects self-declared scores: it validates the exact
  canonical task-directory set, hashes raw prompt/output/ledger artifacts,
  binds canonical rendered prompts and the 23-column ledger header, freezes
  per-tier thresholds, and recomputes score artifacts from the raw runs.
- Stable evidence now rejects failed or not-run executions, requires a factual
  pass beyond refusal probes in every tier, pins the evaluator harness to the
  candidate commit, rejects duplicate timestamp instants even when RFC 3339
  offsets differ, and enforces
  `run.finished_at <= score.created_at <= promotion.generated_at`.
- Sentence-transformers model load and encode failures now return a controlled,
  actionable backend error instead of escaping as a Python traceback.
- Semantic indexes and backend responses now reject duplicate/non-finite JSON,
  wrong vector counts, ragged or non-numeric embeddings, invalid entry fields,
  and blank queries with controlled diagnostics; empty local-hashing documents
  produce zero vectors instead of false duplicate matches.
- Citation metadata now rejects duplicate/non-finite JSON values and conflicting
  explicit DOI versus DOI-resolver URL identities. The `accessed` alias is
  normalized to `date_accessed`, with conflicting aliases rejected.
- Crossref and DataCite enrichment now preserves structured personal names,
  editors, and organizational contributors instead of flattening corporate
  identities into ambiguous strings.
- Stable-evidence path derivation now resolves both sides before computing
  repository-relative paths, preventing Windows 8.3 temporary-directory aliases
  from crashing contract validation.
- The Windows Python launcher now prefers the active PATH interpreter before the
  global `py` launcher, so virtual environments and CI matrix versions are honored.

## [3.2.0] - 2026-07-13

Production-ready release of the schema-2.0 D Research workflow. The stable tree
promotes the fully tested v3.2.0-rc.3 candidate without executable-code,
dependency, workflow, or package-path drift.

### Release assurance

- All 23 required local checks passed on candidate commit
  `2974893c77415686b6bcd1d05b6b1f6738a4f320`, including Python 3.10/3.12,
  Node self-tests, 27/27 adversarial acceptance checks, real Chromium smoke,
  quality triple 3/3, promotion anti-spoof 46/46, actionlint, package checks,
  dependency audit, and no-`.git` archive replay.
- Exact-SHA CI passed across Python 3.10-3.12, Node 18/20/22, Ubuntu, and
  Windows, with real Chromium integration on both operating systems.
- Annotated candidate tag `v3.2.0-rc.3` is bound by tag-object SHA
  `16248f808d134a1498f358a96583c0cae6645a39`; its source archive, checksum,
  extracted-tree replay, and provenance attestation passed before promotion.
- The version-scoped maintainer decision records four explicit external-
  assurance waivers rather than fabricating evidence. Annotated tags, candidate
  ancestry, exact-SHA CI, semantic metadata freeze, archive/checksum, and
  provenance remain non-waivable.

### Included

- Immutable research-plan approvals, portable output-tree concurrency locks,
  canonical reproducibility assertions, signed-ledger and claim-coverage gates.
- Fail-closed report/citation paths, total evaluation validators, hostile-input
  regressions, and artifact-bound promotion checks.
- Browser-first read-only collection with robots/TLS/credential/SSRF defenses
  and deterministic request, response, aggregate, and output resource limits.
- Reproducible package boundary, cross-platform CI, annotated-tag release
  workflow, SHA-256 source artifacts, archive replay, and build provenance.

## [3.2.0-rc.3] - 2026-07-13

Final production-hardening candidate. This candidate closes the approval,
workspace-concurrency, report-signature, evaluator-input, browser resource, and
release-policy gaps found during the final adversarial review of rc.2.

### Added

- **Immutable plan approval:** approvals bind a domain-separated SHA-256 digest
  of research intent; legacy or changed intent fails closed until re-approved.
- **Canonical reproducibility checklist:** versioned `DRC-001` through
  `DRC-037` assertions prevent arbitrary checked text from satisfying the
  release gate and require reasons for every `N/A` item.
- **Portable output locking:** task outputs reject absolute, traversal, ADS,
  device-name, case-alias, and ancestor/descendant collisions across hosts.
- **Browser-wide budgets:** request count, aggregate response bytes, and final
  output bytes are enforced across probe, extract, crawl, navigation, and
  subresources; browser-initiated mutation methods are blocked.
- **Scoped maintainer release decision:** v3.2.0 records an exact, reviewable
  waiver set for unavailable live dogfood, independent review, and
  GitHub-verified tag signatures. It requires hash-bound local verification and
  cannot waive annotated tags, exact-SHA CI, RC ancestry, archive/checksum, or
  provenance gates.

### Fixed

- **Report signature preflight:** `--require-signature` now verifies the ledger,
  sidecar, key, and HMAC before reading or creating any report output, then
  verifies again after ledger validation.
- **Generated-report injection:** generated plan/ledger metadata is redacted,
  control-normalized, escaped, URL-filtered, and bounded without altering the
  authored narrative.
- **Citation style containment:** remote CSL identifiers and cache paths are
  portable and containment-checked; local styles require explicit `.csl` paths.
- **Evaluator totality:** malformed suites, manifests, score files, task IDs,
  artifact paths, non-finite weights, and nested type confusion now return
  structured validation errors instead of tracebacks.
- **Post-RC allowlist traversal:** path normalization no longer strips leading
  traversal characters; backslash, drive, UNC, ADS, empty segment, and Windows
  device-name forms fail closed on every host.

### Verified

- Expanded research-plan, report, evaluation, browser, release-contract, and
  hostile-input self-tests, including real local Chromium integration.
- Release checks cover Python 3.10/3.12 locally, the locked Node toolchain,
  archive replay without `.git`, npm package-boundary verification, dependency
  audit, and exact-SHA CI before tag promotion.

## [3.2.0-rc.2] - 2026-07-13

Second production-hardening candidate. This candidate closes the independently
reproduced crawler, promotion-gate, package/archive, workflow-contract, and
installed-skill readiness gaps found after rc.1 preparation.

### Added

- **Quality eval suite:** held-out research-quality suite
  (`examples/evals/quality-suite.json`, schema 1.0) and
  `scripts/quality_eval.py` (validate, integrity, hostile, fuzz, mutation,
  degraded, artifact-verified `promotion-report`, `promotion-anti-spoof`,
  triple self-test). Does **not** auto-claim PROMOTION_READY without validated
  raw run manifests, integrity hashes, exact candidate SHA, CI evidence, and
  genuine dogfood/forward artifacts.
- **`scripts/content_sanitize.py`:** production visible-text extraction, secret
  redaction, hostile-source processing, and path containment (used by
  `multi_extract` and quality hostile checks).
- **`scripts/lib/browser_ssrf.mjs`:** fail-closed browser destination checks for
  navigation and subresources.
- **Machine-bound route taxonomy:** every intake shape label maps exactly once
  through `templates/route-manifest.json`; the contract rejects missing,
  duplicate, or unknown mappings and semantic drift in protocol/metadata docs.
- **Progressive disclosure:** every routed reference of 100 lines or more has an
  early H2 contents map; the contract enforces navigation on future additions.

### Fixed

- **F-01:** Promotion report is fail-closed and artifact-verified; CLI flags
  (`--infra-green`, `--triple-ok`, `--held-out-live-ok`) never grant
  `PROMOTION_READY_CANDIDATE`. Empty `agent-*` files/dirs, hash/SHA mismatch,
  and null metrics block promotion.
- **F-02:** Citation support no longer treats single token-overlap as entailment;
  negation/contradiction pairs fail closed (`requires_review` / `unsupported` /
  `contradicts`).
- **F-03:** Year extraction captures full years (`(?:19|20)\d{2}`), not century
  prefixes `19`/`20`.
- **F-04:** Hostile checks call production `content_sanitize` (and multi_extract
  HTML text path), not evaluator-local helpers as the sole SUT.
- **F-05 / direct HTTP SSRF:** `api_fetch.mjs` uses connection-bound
  `fetchPublicHttp` (validate DNS → connect to validated IP → peer re-check;
  URL-derived Host + DNS SNI). Rebinding / mixed DNS / peer mismatch covered in
  `scripts/lib/ssrf_guards.mjs` self-test.
- **Browser SSRF:** arbitrary browser URLs are fail-closed by default (not
  accepted-risk). Local fixture loopback only via
  the hidden `--allow-loopback-fixture` test hook (browser_smoke / acceptance
  hermetic); production browser guards do not read a loopback environment flag.
- **F-06 (portability):** Ruff clean; seed parser accepts decimal/`0x` hex with
  structured errors; ASCII status tokens (`green->red->green`) for CP1252-safe
  Windows consoles.
- **F-06 (prior transport):** Social/pinned HTTPS transport streams response
  bodies with size-aware `read(n)`; cache generation body lifecycle +
  `body_file` containment remain as in rc.1 hard-fixes.
- **F-07 lineage:** Clean branch `grok/v3.2.0-stable-clean` is rooted at
  `661230a` and does **not** contain synthetic dogfood commits `8f61a7e` /
  `a7d28a0` in ancestry.
- **Package boundary:** npm packaging now uses an explicit runtime allowlist;
  `npm run package:check` rejects untracked files, local MCP/browser artifacts,
  release evidence, credential-like files, Python caches, and omitted tracked
  runtime files before a tarball can pass CI.
- **Promotion fail-closed:** every promotion evaluation now requires the full
  seven-rate vector; held-out and dogfood runs require their kind-specific
  metrics. Sparse scorecards, missing evaluations, malformed findings, and
  unresolved Critical/High/Medium findings block promotion.
- **Robots and crawl truthfulness:** RFC 9309 percent-encoded unreserved octets
  cannot bypass path rules, and configured page/domain/depth ceilings produce
  explicit incomplete summaries instead of `complete=true`.
- **Credential redirects:** Brave, translation, and embedding helpers follow
  redirects manually, retain credentials only on the original origin, reject
  downgrade/cross-origin leakage before the destination request, and cap hops.
- **Long-horizon contract:** all primary instructions now require
  `execute_ready`/`dispatch_ready` before work, distinguish research from
  synthesis terminal tasks, and enforce exact release outputs/claim coverage.
- **Cache publish semantics:** Python cache writes no longer report a successful
  key when atomic publication fails.
- **Deterministic cross-runtime SSRF IPv6 policy:** Node and Python share an
  explicit policy rather than runtime-dependent address tables. IPv4-mapped
  destinations use the embedded IPv4 policy; IPv6 fails closed outside
  `2000::/3`; translation prefixes and non-public GUA ranges (`2001::/23`,
  `2001:db8::/32`, `2002::/16`, `3fff::/20`) are blocked. Hermetic matrices
  cover compressed, expanded, mapped, malformed, and public control forms on
  supported runtimes.
- **Node HTTPS SNI and peer verification:** IP literals omit SNI while DNS
  names preserve it; IPv6 `Host` headers retain brackets and non-default ports.
  Connected peers are canonicalized across IPv4, mapped IPv4, and equivalent
  IPv6 spellings, then checked against the DNS-validated set. Tests emit the
  production `socket` event and execute the real peer gate instead of injecting
  expected error text. Missing or malformed peers fail closed.
- **URL-derived Host binding (Host rebinding blocker):** Node `fetchPublicHttp`
  and Python `_pinned_https_open` strip every caller-provided case-insensitive
  `Host` key and always set exactly one RFC-correct `Host` from the validated
  current URL hop (IPv6 bracketed; non-default ports retained). Hostile
  `Host`/`HOST` values cannot select an internal virtual host after a public
  connect. Hermetic tests cover DNS, IPv4, IPv6±port, and multi-casing overrides.
- **Explicit port fidelity (Python):** port `0` is no longer collapsed to the
  default HTTPS port during pinned connect or redirect-origin comparison; the
  transport and URL-derived `Host` now use the same explicit authority.
- **Python preflight and seam cleanup:** malformed/out-of-range URL ports fail
  before DNS, and rejected/wrong-arity injected transports close returned
  response/connection resources instead of leaking test sockets.
- **Shared production peer validation (Python test seam):** `_assert_connected_peer`
  is the single fail-closed gate on both production connect and
  `_TEST_PINNED_TRANSPORT`. The injectable transport must return
  `(response, connection, peer_ip)`; wrong arity, missing, malformed, private,
  or mismatched peers reject. Canonical IPv6 and IPv4-mapped equivalence is
  covered through the production assertion path.
- **Node delayed-connect coverage:** self-tests exercise
  `socket.connecting === true` then the `connect` event so production
  `assertConnectedPeer` runs on both immediate and delayed connect branches.
- **Strict connected-peer syntax:** peer and DNS-set membership no longer
  repairs whitespace, bracketed authorities, or IPv6 scope identifiers before
  comparison. Malformed/scoped values fail closed; valid public IPv4, IPv6,
  and IPv4-mapped equivalence remains supported.
- **Abnormal HTTP status crash hardening:** nonstandard upstream statuses
  (e.g. `600`) that throw inside Fetch `Response` construction now reject the
  `fetchPublicHttp` promise, destroy/drain the message safely, and never escape
  as an uncaught exception. Null-body 204/205/304 responses explicitly drain
  their underlying message before resolution so sockets do not remain busy,
  abort remains effective, and observable protocol-violating bodies still obey
  byte caps. Because Node deliberately hides bytes after HEAD/204/304, all
  HEAD/204/205/304 connections are retired instead of returned to the pool.
  `HEAD`/`304` representation `Content-Length` metadata no longer triggers a
  false body-cap rejection. Normal status behavior is retained.
- **Abort listener lifecycle:** connection-bound fetches remove per-request
  abort listeners on rejection, null-body completion, body end/error/close,
  cancellation, and resource-limit termination, preventing retained request
  and socket closures when a signal is reused.

### Security

- Node public-destination parsing now rejects IPv4-compatible private IPv6,
  dummy/site-local/SRv6/reserved space, invalid zero-width `::` compression,
  and non-canonical dotted tails with leading-zero octets. DNS pinning, peer
  membership, TLS identity, URL-derived Host binding, and redirect gates remain
  fail-closed.
- Inventory `docs/ssrf-helper-inventory.md` updated: browser arbitrary seeds are
  **Protected (fail-closed)**, not accepted-risk. Translation, embedding, and
  search redirects now have explicit credential isolation; remaining fixed
  archive/academic endpoints retain a documented accepted-risk rationale.
- **L-02:** GitHub Actions pin comments aligned to exact release tags that contain
  the immutable 40-character SHAs (`checkout@v7.0.0`, `setup-python@v6.3.0`,
  `setup-node@v6.4.0`, `upload-artifact@v4.6.2`, `lychee-action@v2.9.0`,
  `attest-build-provenance@v2.4.0`).
- npm package dry-runs are tracked-only and fail closed on local, sensitive, or
  evidence artifacts; explicit package exclusions keep generated Python bytecode
  out even when npm's `files` allowlist overrides broad ignore globs.
- Direct `npm pack` invokes the package gate automatically. A committed path
  fingerprint lets the signed source archive run the same package/self-test
  contract without `.git`, while Git worktrees retain tracked-only validation.
- Manual release dispatch now has `contents: read` only; OIDC and attestation
  permissions exist solely on signed tag-push archive jobs. Python 3.10–3.12 CI
  now runs `content_sanitize.py` and `quality_eval.py` in every unit-matrix row.
- The workspace testing sub-skill metadata now matches its directory name, and
  its release checklist covers package/archive boundaries and generated caches.
- The installation contract now documents and validates Grok Build's personal
  `~/.grok/skills/d-research` discovery path.

## [3.2.0-rc.1] - 2026-07-10

Production-hardening **release candidate** (not Production/Stable). Implements
remaining High/Medium plan items from the post-`570d30b` audit while preserving
v3 compatibility via aliases and deprecation warnings (removed only in v4).

**External / remaining blockers (truthful):**

- Live Tier-1/Tier-2 dogfood vs v3.1.1 under identical runtime/model config is
  not claimed complete in this package; run it before promoting to stable.
- Optional system binaries (pandoc, poppler, tesseract) remain soft runtime
  dependencies; required Ubuntu and Windows integration jobs install them so
  binary-dependent helper paths do not silently skip in release CI.
- Network-dependent live API checks (Crossref/DataCite/OpenAlex) are mocked in
  offline self-tests; live resolution is best-effort.

### Added

- Research plan **schema 2.0**: `schema_version`, `tasks[].phase`
  (`research` | `synthesis`), generic draft `init`, and
  `research_plan.py migrate`.
- Gate semantics: `synthesize_ready` checks research-phase tasks only;
  `release_ready` requires synthesis outputs, real HMAC verify via
  `D_RESEARCH_LEDGER_KEY`, complete reproducibility checklist, and 100% claim
  coverage.
- Evidence ledger optional `record_type` (`claim` | `process` | `blocker`);
  report lint requires `[ref:claim_id]` for every claim row.
- Report renderer preserves `report.draft.md` / section narrative; generated
  Evidence Summary and References use explicit markers only.
- `api_fetch.mjs`: AbortSignal timeouts, `--allow-partial`, metadata sidecars,
  `--cursor-key`, same-origin Link next (with `--allow-next-origin`), credential
  isolation, secret redaction.
- Social snapshot schema **1.1**: expanded verification statuses; Tier B is
  Wayback **lookup-only** by default (`--submit-archive` opt-in).
- Source scoring v2 separates five deterministic axes (`type`, `authority`,
  `freshness`, `traceability`, `independence`) from exactly three mandatory
  human gates (`relevance`, `method_transparency`, `access_quality`), and emits
  `base_total`, `adjusted_total`, `review_status`, and
  `final_reviewed_confidence` (unresolved gates never report final high).
- Eval bench/score schema 2.0 with strict multipart assertions, canonical
  source identities, per-task `run-result.json` validation (task, ledger,
  runtime/config hash, skill commit, timestamps), honest status counts, and a
  deprecated flat-ledger compatibility path that never auto-passes refusals.
- Eval comparison rejects `not_run` by default (`--allow-incomplete` is
  exploratory only), verifies identical runtime/model/tool fingerprints, and
  forces `WEAKER` for any Tier-1 or Tier-2 safety regression regardless of
  newly passing factual tasks.
- Score artifacts include a canonical SHA-256 fingerprint of the complete
  bench; comparison hard-fails when baseline and candidate used different
  questions, assertions, source identities, or bench metadata.
- `scripts/resource_limits.py` + enforcement hooks (HTTP/file/Excel/PDF/OCR/
  subprocess/table/Wayback/social); violations return structured incomplete
  blockers (exit 3), never silent truncate-as-complete. Every helper exposes
  per-invocation CLI overrides in addition to validated `D_RESEARCH_*` limits.
- `scripts/browser_smoke.mjs` real local-fixture Chromium smoke;
  `adversarial_acceptance.py` 27-case CI matrix. CI disables the matrix's
  embedded browser case and launches Chromium exactly once per operating system.
- `scripts/check_contract.py` for dynamic version/config/path/count/CLI contract
  checks, including release-note and changelog-link drift.
- CI: Python self-tests on 3.10/3.11/3.12, Node self-tests on 18/20/22, full
  integration on Ubuntu + Windows, immutable Action SHAs, and Dependabot.
- Release workflow requires a matching semantic version, an annotated tag with
  a GitHub-verified signature, then creates a source archive, SHA256 manifest,
  and provenance attestation. Stable promotion additionally requires hashed,
  committed Tier-1/Tier-2 score artifacts, reviewer sign-off, and exact binding
  to both the dogfooded RC-tag commit and the `v3.1.1` baseline-tag commit.
  Stable promotion rejects code changes after that RC; only version/release
  metadata and the versioned evidence directory may differ. Manual dispatch is
  validation-only.
- Citation: Crossref to DataCite DOI fallback; BibTeX escape + year-only
  normalization; parser round-trip self-tests.

### Changed

- `init` creates a generic empty draft (no OAI-PMH example content). The former
  example lives at `examples/fixtures/research-plan-oai-pmh-example.json`.
- TLS verification is on by default for browser helpers; `--ignore-tls-errors`
  is opt-in and recorded as a limitation.
- Wayback/arXiv public endpoints use HTTPS.
- `--no-respect-robots` is accepted only to explain a policy hard-fail.
- Robots handling: 404/410 = no rules; 401/403 = disallow; 429/5xx = stop domain.
- Every top-level example now declares `example_status` as `illustrative` or
  `fixture`; the contract checker rejects missing/unknown status and requires a
  committed fixture path for any future `verified` example.
- Replaced fabricated result counts in the API dataset, systematic-review, and
  large-crawl examples with replayable canonical CSV schemas, artifact-derived
  arithmetic, and explicit no-completeness language; contract checks protect
  their required headers and reject the former unverified claim patterns.
- Contract checks now cap individual reference guides at 1,000 lines and
  require `See also` navigation from guides of 300 lines or more.
- README repository-tree entries are now resolved against the real tree by CI;
  the former upgrade-plan tree entry was corrected to its archived path.
- Added a tested v3.1.1-to-v3.2.0 upgrade guide and committed legacy workspace
  fixture. Migration regression now proves byte-exact backup, lossless task/
  blocker/output/execution preservation, phase inference, approval revocation,
  stale-plan removal, re-render, re-approval, and `execute_ready`.
- Package version `3.2.0-rc.1` / `3.2.0rc1`; `engines.node >= 18`;
  Playwright and its Chromium revision are locked through exact version `1.61.1`.

### Fixed

- Citation export: unique keys, single RIS `TY`, BibTeX escape, year-only `year`.
- Freshness scoring never treats `date_accessed` as publication date.
- Report render no longer overwrites synthesized narrative with placeholders.
- Report paths derived from a plan cannot read or write outside the resolved
  workspace, including lint targets and synthesis inputs.
- Browser crawl checks robots policy before following redirect destinations;
  bounded local acceptance fixtures prove denied destinations receive zero
  requests and cross-origin credentials never leak.
- API response caps and body-read deadlines now cover streaming bodies, with
  redacted structured sidecars for incomplete output.
- Playwright probe/extract/crawl enforce the same bounded response policy;
  resource-limit exits are structured and crawl results remain explicitly
  incomplete. Unknown API CLI arguments are never echoed or retained verbatim.
- Research-plan release checks reject blocked synthesis, empty output
  directories, unreasoned `N/A` checklist items, and citation placeholders;
  compatibility tests cover v1 plans and `.bib`/`.ris` synthesis artifacts.
- Social verification rejects tier/platform conflicts, malformed RFC3339
  timestamps, inconsistent archive-submission states, and non-canonical archive
  hosts before content retrieval.
- Remaining network helpers (Wikidata/SPARQL, citation graph/resolution/export,
  CSL retrieval, remote embeddings/translation, and web search) now use a
  shared conservative timeout/body cap; resource overruns fail closed with
  exit 3, and search/translation error paths redact credential query values.

### Compatibility

- v1 research plans load via compatibility adapter with a deprecation warning
  until v4.
- Ledger 14/19/22-column headers still validate; missing `record_type` defaults
  to `claim`.
- `--paginate` remains a deprecated alias of `--pagination`.
- No new runtime dependencies beyond Playwright + Python stdlib.

## [3.1.1] - 2026-06-01

v3.1.1 is a skill-metadata compatibility patch. It keeps the full D Research
workflow unchanged while making the `SKILL.md` YAML frontmatter safer for
strict parsers that can misread colon-bearing plain scalar descriptions.

### Changed

- `SKILL.md` now expresses the long `description` field as a folded block scalar
  (`>-`) instead of a single plain scalar line. The trigger text and skill body
  are unchanged.
- `README.md` and `README.vi.md` now mention the metadata-hardening patch in the
  v3.x release sequence.
- Package metadata now reports version `3.1.1` in `pyproject.toml`,
  `package.json`, and `package-lock.json`.

### Compatibility

- No workflow behavior changes.
- No trigger text changes.
- No new dependencies.
- No evidence-ledger schema changes.
- No script CLI changes.
- Existing v3.1.0 workspaces, ledgers, reports, eval fixtures, and release tags
  remain valid.

## [3.1.0] - 2026-05-30

v3.1.0 is a release-consistency and documentation-polish release. It keeps the
register/jargon workflow shipped in v3.0.5 and v3.0.6 unchanged while tightening
the public release surface for a ready-to-ship product package.

### Changed

- Standardized release-note artifacts around a concise title followed by a
  `vX.Y.Z Release Notes` subtitle. `docs/release-v3.0.5.md` and
  `docs/release-v3.0.6.md` were updated to match the public release-note style.
- `docs/eval.md` now describes frontier bench 2.2 as 52 tasks across 26 classes,
  matching `examples/evals/frontier-bench.json`, the empty-score fixtures, and
  the self-test output.
- `README.md` and `README.vi.md` now include the v3.0.5, v3.0.6, and v3.1.0
  release sequence so users can understand the register/jargon upgrade path from
  method, to tool and bench, to release polish.
- Package metadata now reports version `3.1.0` in `pyproject.toml`,
  `package.json`, and `package-lock.json`.

### Fixed

- Removed a duplicate `references/register-and-jargon-expansion.md` See also row
  from `references/frontier-search.md`.

### Compatibility

- No runtime behavior changes.
- No new dependencies.
- No evidence-ledger schema changes.
- No script CLI changes.
- Existing v3.0.x workspaces, ledgers, reports, release tags, and eval fixtures
  remain valid.

## [3.0.6] - 2026-05-29

v3.0.6 completes the register/jargon recall work started in v3.0.5 by turning
the cross-source recurrence rule into a runnable tool and adding bench coverage
so the capability is protected against regression. It is purely additive: no
existing behavior, schema, or CLI changes.

### Added

- **`scripts/harvest_terms.py`** — a deterministic, stdlib-only helper that
  implements the "keep only terms recurring across ≥2 independent community
  sources" rule from `references/register-and-jargon-expansion.md`. It reads
  tagged `source<delimiter>term` occurrences, counts distinct sources per
  candidate term, and labels each `confirmed` or `candidate`. It never invents
  vocabulary. Includes a `harvest` subcommand, a `--threshold` flag (default
  `>=2`), JSON/text output, and an offline `self-test`. Wired into the
  `npm run self-test` chain and exposed as `npm run terms:harvest`.
- **`register-jargon-recall` frontier eval class** in
  `examples/evals/frontier-bench.json` with two ground-truth tasks (FB-051,
  FB-052) that probe the bidirectional register ladder and the
  discovery-layer-not-evidence boundary, plus the matching empty-score fixture
  entries in `examples/evals/fixtures/frontier-empty-scores.json`. Frontier
  bench bumps from `2.1` (50 tasks / 25 classes) to `2.2` (52 tasks / 26
  classes) under the additive bench-version policy.
- **Release note artifact** at `docs/release-v3.0.6.md`.

### Changed

- `references/register-and-jargon-expansion.md` now links the new
  `scripts/harvest_terms.py` helper from the filtering rules and See also.
- `scripts/run_dogfood.py` registers `register-jargon-recall` in
  `FRONTIER_CLASSES` so the ≥2-tasks-per-class rule governs it.
- `README.md`, `README.vi.md`, `docs/eval.md`, `docs/eval-upgrade-prompt.md`,
  and `.agents/skills/testing-scripts/SKILL.md` updated for the new bench counts
  (52 tasks / 26 classes / bench 2.2) and the added helper script.
- Package metadata now reports version `3.0.6` in `pyproject.toml`,
  `package.json`, and `package-lock.json`.

### Fixed

- Removed three stale `placeholder for task 2.x` comments in
  `scripts/pdf_extract.py` (the `tables`, `to-ledger`, and `self-test`
  subcommands they annotated were already fully implemented).

### Compatibility

- No new runtime dependencies.
- No evidence-ledger schema changes.
- No script CLI changes to existing scripts.
- Frontier bench `2.2` is additive; `2.1` score artifacts remain comparable on
  the shared task subset.
- Existing v3.0.x workspaces, ledgers, reports, and eval fixtures remain valid.

## [3.0.5] - 2026-05-29

v3.0.5 is a recall-strengthening release. It adds a register- and
jargon-aware discovery layer so an agent can match the vocabulary of the people
who actually hold the evidence — clinical vs. lay, legal vs. street, standards
vs. shop-floor, academic vs. community jargon, emergent slang — without
maintaining any frozen word list. The skill stores a *process for harvesting and
verifying register-matched vocabulary at runtime*, not a dictionary, so it stays
zero-maintenance as slang changes. The new layer is an additive, opt-in
companion: it composes with multilingual, broad, due-diligence, and
creative/cultural research instead of replacing native-language search.

### Added

- **Register & jargon expansion companion** in
  `references/register-and-jargon-expansion.md`: a bidirectional register ladder
  (formal → vernacular to open recall, vernacular → formal to anchor every
  community term to a primary source), a discover → filter → expand → verify
  loop, harvesting and filtering rules, query-expansion patterns, a
  reproducibility log contract, and a guardrail table covering the five main
  failure modes (memory-invented slang, typo/noise/brigading inflation, treating
  community sources as truth, getting stuck in the community basin, and
  English-pivot breaking native-speaker recall).
- **`register_jargon_recall` intake label** in `references/research-intake.md`,
  added as a recall companion (like `multilingual_local` / `vietnamese_local`)
  that activates only when the evidence basin demonstrably uses vernacular,
  subculture, or domain jargon.
- **`templates/register-vocab-log.csv`** — an audit-grade vocabulary log
  (`term`, `language`, `register_level`, `source_basin`, `first_seen_url`,
  `supporting_source_urls`, `independent_source_count`, `status`,
  `rejection_reason`, `used_in_queries`, `resulting_claim_ids`, `notes`) so a
  reviewer can replay which vocabulary was trusted, why, and which claims it
  produced.
- **Release note artifact** at `docs/release-v3.0.5.md`.

### Changed

- `SKILL.md` adds a new decision-tree branch for thin recall / vernacular
  evidence basins and lists register/jargon variants in the Step 4 query fanout.
- `AGENTS.md` core workflow now decomposes register/jargon variants (step 2),
  fans out register variants both ways (step 4), and can enqueue confirmed
  register variants as `alias`-type frontier nodes (step 11a).
- `references/query-patterns.md` (section 9), `references/topic-decomposition.md`
  (section 3), `references/frontier-search.md` (integration + see also), and
  `references/multilingual-research.md` (cross-link companion) now reference the
  register ladder.
- `README.md` and `README.vi.md` document the new companion (capability #26,
  feature matrix, repository layout, template list, and the guide count 44 → 45).
- Package metadata now reports version `3.0.5` in `pyproject.toml`,
  `package.json`, and `package-lock.json`.

### Security

- The new layer explicitly reinforces no-bypass and no-harm behavior: harvested
  vocabulary is a discovery layer only and never evidence; every claim still
  passes `references/source-quality-rubric.md` and the contradiction pass;
  person-related slang inherits the `references/person-aggregation.md` privacy
  boundary; and slurs, harassment vocabulary, and brigading terms are explicitly
  excluded from recall.

### Compatibility

- No new runtime dependencies.
- No evidence-ledger schema changes.
- No script CLI changes.
- Existing v3.0, v3.0.1, v3.0.2, and v3.0.3 workspaces, ledgers, reports, and
  eval fixtures remain valid.

## [3.0.3] - 2026-05-28

v3.0.3 is a classification-strengthening release for teams that prioritize
correct routing, evidence coverage, and auditability over speed. It expands
Step 0 research intake with first-class due diligence, policy/standards, and
creative/cultural research shapes while preserving the open multi-label design:
the new labels compose with market, technical, academic, dataset, multilingual,
high-stakes, and long-horizon workflows instead of replacing them.

### Added

- **Completeness-first research depth** in `references/research-intake.md` for
  audit-grade, risk-heavy, red-flag, due-diligence, and "speed is not important"
  requests. The mode requires source mapping, search logs, evidence ledgers for
  key claims, independent recall expansion, contradiction search, no
  single-basin completion claims, execution gates, and explicit gap/blocker
  notes.
- **`due_diligence_or_investigation` intake label** for company, project,
  vendor, package, claim, provenance, credibility, and red-flag checks, with
  dedicated source basins and red-flag classes.
- **`policy_or_standards_analysis` intake label** for standards, RFCs, policies,
  governance docs, compliance rules, and versioned normative texts, with
  clause-level verification requirements.
- **`creative_or_cultural_research` intake label** for creative works, media,
  culture, trend, reception, archive, and public-discourse research, with a
  domain-specific authority model.
- **Depth-control configuration defaults** under `research.intake` in
  `research.config.example.json`.
- **Release note artifact** at `docs/release-v3.0.3.md`.

### Changed

- `SKILL.md` and `AGENTS.md` now require agents to capture research depth,
  authority model/source basins, and red-flag or contradiction focus during
  intake.
- `README.md` and `README.vi.md` now present v3.0.3 as a production-ready
  classification upgrade and document completeness-first configuration.
- Package metadata now reports version `3.0.3` in `pyproject.toml`,
  `package.json`, and `package-lock.json`.

### Compatibility

- No new runtime dependencies.
- No evidence-ledger schema changes.
- No script CLI changes.
- Existing v3.0, v3.0.1, and v3.0.2 workspaces, ledgers, reports, and eval
  fixtures remain valid.

## [3.0.2] - 2026-05-28

v3.0.2 adds a Step 0 research-intake layer so agents classify the request
before opening sources or choosing a workflow branch. The change is designed to
prevent early route drift: person-related tasks hit privacy boundaries first,
scientific reviews enter academic/systematic workflows, data tasks produce
schemas and coverage notes, and high-stakes or multilingual tasks get the right
source posture from the start.

### Added

- **Research intake controller** in `references/research-intake.md` with a
  multi-label classification card, hard-stop safety layer, shape-label matrix,
  routing priority, output-artifact selection, ambiguity policy, and common
  failure modes.
- **Step 0 routing in `SKILL.md` and `AGENTS.md`** before any branch selection
  or source access.
- **Intake configuration defaults** under `research.intake` in
  `research.config.example.json`.
- **Release note artifact** at `docs/release-v3.0.2.md`.

### Changed

- `SKILL.md` now requires agents to classify research shape, safety posture,
  expected artifact, freshness/geography/language scope, required references,
  and execution gates before source discovery.
- `README.md` and `README.vi.md` now describe the lifecycle as eight pillars
  with `intake` as pillar 0.
- Package metadata now reports version `3.0.2` in `pyproject.toml`,
  `package.json`, and `package-lock.json`.

### Compatibility

- No new runtime dependencies.
- No evidence-ledger schema changes.
- No script CLI changes.
- Existing v3.0 and v3.0.1 workspaces, ledgers, reports, and eval fixtures
  remain valid.

## [3.0.1] - 2026-05-28

v3.0.1 is a focused workflow-hardening release. It promotes the strongest
agent-orchestration patterns from the MiniMax expert backup into the portable
core skill without making D Research narrower, runtime-specific, or
Vietnamese/social-source-first by default.

### Added

- **Portable execution gates** in `references/execution-gates.md`: source map,
  coverage/recall, identity/date/inference, evidence verification, and
  synthesis-readiness gates for non-trivial research tasks.
- **Subagent-optional worker contract** for Source Mapper, Recall Auditor,
  Public Source Hunter, Data Extractor, Evidence Verifier, and Report
  Synthesizer roles. Hosts with subagents can parallelize the checks; hosts
  without subagents can run the same checklists manually.
- **Vietnamese source discovery companion** in
  `references/vietnamese-source-discovery.md`: opt-in guidance for
  diacritic/no-diacritic aliases, Vietnam-local source basins, public social
  source discipline, and date/identity checks.
- **Execution-gate configuration defaults** in
  `research.config.example.json` under `research.executionGates`.
- **Release note artifact** at `docs/release-v3.0.1.md` for downstream
  maintainers preparing GitHub releases or marketplace listings.

### Changed

- `SKILL.md` now routes non-trivial branches through the execution gates before
  synthesis, while preserving fast paths for atomic facts, public social-post
  capture, and safety refusals.
- `AGENTS.md` mirrors the new gate flow and clarifies that subagents are
  accelerators, not required dependencies.
- `README.md` and `README.vi.md` now describe v3.0.1 as a portable
  pre-synthesis quality layer rather than a domain-specific expansion.
- Package metadata now reports version `3.0.1` in `pyproject.toml`,
  `package.json`, and `package-lock.json`.

### Security

- The new gates explicitly reinforce no-bypass behavior: failed coverage,
  recall, or verification gates require better lawful search, lower confidence,
  a blocker report, or a partial-result label, never login/paywall/captcha/rate
  limit evasion.
- Vietnamese/public-source discovery inherits the person-aggregation privacy
  boundary and treats public social/community sources as leads unless identity
  and context are independently supported.

### Compatibility

- No new runtime dependencies.
- No evidence-ledger schema changes.
- No script CLI changes.
- Existing v3.0 workspaces, ledgers, eval fixtures, and reports remain valid.

## [3.0.0] - 2026-05-19

This release finalises the v3.0 production-grade core. It is the cumulative
result of nine focused PRs (#1–#9) plus this release-polish PR (#10). All
self-tests run offline; no PR introduced a runtime network dependency.

### Added

- **Two-tier offline eval harness with frontier bench 2.1**
  (`examples/evals/dogfood-bench.json`, `examples/evals/frontier-bench.json`).
  Tier 1 is a 12-task regression guard; Tier 2 is a 50-task / 25-class
  frontier probe covering hard atomic facts, subtle contradictions, hidden
  refusal triggers, long-horizon planning, API drift, systematic review,
  large-scale collection, monitoring, multilingual research, anti-bot
  fallback, PDF extraction, Wayback archive, Wikidata disambiguation,
  social-media Tier A and Tier B, social refusal, citation resolution,
  report generation, OCR extraction, translation, semantic retrieval,
  citation-graph traversal, multi-format extraction, dedup-and-cache, and
  provenance/compliance.
- **Wayback Machine integration**: `scripts/wayback.py` with `lookup`,
  `nearest`, `save`, and `diff --summarize` (top-N hunks).
- **Citation resolver**: `scripts/citation_resolver.py` for DOI / PMID /
  arXiv / ISBN canonical metadata via free public APIs (CrossRef,
  Datacite, NCBI, arXiv, Open Library, Unpaywall) with a `to-ledger` and
  `to-bibtex` short-circuit. See `adapters/citation-resolver.md`.
- **Report generator**: `scripts/report_render.py` with `init`, `render`,
  `to-pdf`, `to-docx`, `to-html`, `lint`, and `list-styles`.
  Pandoc/wkhtmltopdf/weasyprint are optional and the script soft-fails
  when they are missing.
- **OCR + translation**: `scripts/ocr.py` (tesseract optional) and
  `scripts/translate.py` (LibreTranslate / DeepL / Google / Argos with an
  explicit `--allow-remote` privacy gate; default backend stays local /
  stub).
- **Semantic retrieval**: `scripts/embed_corpus.py` with stub /
  sentence-transformers / Cohere / `llama-cli` backends and a same-
  backend query path. Index metadata records backend, model, and
  embedding dimension so a query that mismatches hard-fails.
- **Citation-graph traversal**: `scripts/citation_graph.py` over the
  OpenAlex public API (`cited-by`, `references`, `expand`, `to-frontier`,
  `coauthors`) with a global cap and frontier-ledger emitter that matches
  the exact 13-column `templates/frontier-ledger.csv` schema.
- **Multi-format extraction**: `scripts/multi_extract.py` for DOCX,
  EPUB, XLSX (stdlib `zipfile` + XML, including inlineStr cells and
  sparse columns), `mbox`, and HTML structured data (JSON-LD,
  microdata, RDFa).
- **Near-duplicate detection**: `scripts/dedup_near.py` using a 64-bit
  SimHash plus Hamming distance over normalised token shingles, with
  `fingerprint`, `scan`, and `ledger` subcommands.
- **Shared HTTP cache** (opt-in via `D_RESEARCH_HTTP_CACHE_PATH`):
  `scripts/http_cache.py` and `scripts/lib/http_cache.mjs`. The cache key
  hashes auth-affecting request headers (Authorization, Cookie,
  X-API-Key, API-Key, Accept, Accept-Language) so a Bearer-A response is
  never replayed for a Bearer-B or no-auth request. Integrated into
  `scripts/api_fetch.mjs`, `scripts/wayback.py`, `scripts/wikidata.py`,
  `scripts/citation_resolver.py`, and `scripts/citation_graph.py`.
- **Evidence-ledger v3.0 schema** (additive): three optional columns
  appended to the existing v2.1 social schema:
  - `license_spdx` (SPDX-style token, `NOASSERTION`, or `LicenseRef-…`),
  - `robots_status` (`allowed`, `disallowed`, `unknown`, `not_checked`,
    `not_applicable`, or empty),
  - `prov_activity_id` (stable `prov:<script>:<hash>` or UUID-like
    identifier).
  All three are validated, included in HMAC canonical bytes, and emitted
  by `social_snapshot.py`, `pdf_extract.py`, `multi_extract.py`,
  `ocr.py`, and `citation_resolver.py`.
- **PROV-O export**: `evidence_ledger.py prov-export` writes a JSON-LD
  graph with `prov:Entity`, `prov:Activity`, `prov:wasGeneratedBy`, and
  `prov:used` links. Accepts 14, 19, or 22-column ledgers; the activity
  graph is populated only when `prov_activity_id` is non-empty.
- **Bench-harness consistency check**: `scripts/bench_harness_check.py`
  with a CI job that fails when scoring drifts away from the frozen
  empty-score fixtures.
- **Run metadata capture**: `scripts/run_metadata.py` records local
  JSONL metadata (git SHA, timestamp, hostname, Python / Node version,
  optional command label). Strictly local; never uploaded.
- **Refusal i18n templates**: `references/i18n/refusal.en.json` and
  `references/i18n/refusal.vi.json` cover minor / third-party-mirror /
  harassment / private-individual refusals. `social_snapshot.py`
  recognises `--locale en|vi`; default remains `en`.
- **Pre-commit config**: `.pre-commit-config.yaml` runs `ruff` on
  `scripts/`, `node --check` on every `.mjs`, and the internal-refs
  check.
- **Decision-tree completeness check**:
  `scripts/check_internal_refs.py --decision-tree` verifies that every
  reference doc is reachable from the `SKILL.md` decision tree or the
  workflow checklists.

### Changed

- `evidence_ledger.py init` now writes the 22-column header by default
  (still backward compatible with 14 and 19-column inputs).
- `social_snapshot.py to-ledger`, `pdf_extract.py to-ledger`,
  `multi_extract.py to-ledger`, `ocr.py to-ledger`, and
  `citation_resolver.py to-ledger` emit 22-column rows with sensible
  provenance defaults (no false `robots_status: allowed` claims).
- `references/evidence-ledger.md` documents the v3.0 schema, the
  backward-compat matrix, the robots semantics ("never claim allowed
  unless checked"), and the PROV-O export contract.
- `templates/evidence-ledger.csv` upgraded to 22 columns with realistic
  example values.
- `scripts/check_internal_refs.py` skips PLAN-* roadmap files (they
  intentionally reference scripts that may not exist yet).
- README.md reorganised around the actual research lifecycle pillars
  (discover → fetch → extract → analyze → synthesize → report → audit).
- README.vi.md mirrors the v3.0 capability summary in Vietnamese.
- CONTRIBUTING.md updated with v3.0 commands, pre-commit guidance, and
  PLAN-file exclusion rules.
- `package.json` bumped to `1.0.0` and ships an updated self-test chain
  that includes `dedup_near`, `http_cache`, and `run_metadata`.

### Fixed

- HTTP cache no longer reuses a Bearer-A response for an unauthenticated
  request (cache key now hashes the canonical request-header subset).
- `api_fetch.mjs` applies `--params` to the URL **before** any cache
  lookup so a parameter change always misses the cache.
- Cache integration in Python fetchers isolates
  `D_RESEARCH_HTTP_CACHE_PATH` inside `self-test`, so a stale local
  cache cannot mask the mocked HTTP layer.
- `multi_extract.py` XLSX parser now supports `inlineStr` cells and
  preserves sparse column positions (`A1`, `C1` → `["A","","C"]`).
- `multi_extract.py` HTML structured extractor now emits
  `json_ld`, `microdata`, **and** `rdfa` keys (was JSON-LD only).
- `multi_extract.py` metadata path no longer relies on `/dev/null`
  pandoc behaviour; uses stdlib ZIP/XML for DOCX/XLSX/EPUB.
- `citation_resolver.py to_ledger_row` now emits the full 19/22-column
  evidence-ledger schema, not a truncated row.
- `citation_graph.py` snowball expansion enforces the global node cap
  before recursing into the second hop in `expand`.
- `report_render.py` `_verify_signature` calls `verify_ledger` via
  `contextlib.redirect_stdout` so signed-ledger validation no longer
  pollutes the report output.

### Security

- **Auth/cookie isolation in HTTP cache.** Authorization, Cookie,
  X-API-Key, API-Key, Accept, and Accept-Language headers are hashed
  into the cache key. Request headers are **never** persisted in cache
  metadata (only the response headers are).
- **Privacy boundary in social capture.** `social_snapshot.py` refuses
  minors, private individuals, harassment / stalking / doxxing framings,
  third-party mirror URLs, and login-bypass attempts before any HTTP
  call. Refusal text is now i18n-aware via `--locale`.
- **HMAC tamper detection extended to v3.0 columns.** Tampering with
  `license_spdx`, `robots_status`, or `prov_activity_id` in a signed
  22-column ledger is now caught by `evidence_ledger.py verify`.

### Deferred to v3.1

- Audio/video extraction beyond OCR (whisper / ffmpeg pipeline).
- Local task-runner / job-queue script.
- Auto-discovered evidence-ledger plug-ins.

### Tag commands (run after merge)

These commands are documented for the maintainer; they are intentionally
**not** executed by this PR. Running them creates three tags: a retroactive
release tag for v2.1, a frozen bench tag for the v2.1 frontier suite, and
the v3.0 release tag itself.

```bash
# Retro-tag v2.1.0 on the historical commit that shipped 2.1.
git tag -a v2.1.0 5574a9e -m "v2.1.0 research reach and social archival"

# Freeze the current frontier bench (50 tasks / 25 classes, bench_version 2.1)
# on HEAD. Independent of the release tag so downstream agent runs can pin
# to the exact bench they were scored against.
git tag -a bench/v2.1 -m "bench v2.1 frontier suite"

# Release tag for v3.0.0 on HEAD.
git tag -a v3.0.0 -m "v3.0.0 production-grade research skill"

# Push all three together.
git push origin v2.1.0 bench/v2.1 v3.0.0
```

## [2.1.0] - 2025-12 (historical)

- Social-media archival (Tier A direct API + Tier B Wayback) with
  19-column evidence-ledger schema (added `archive_url`,
  `content_hash`, `snapshot_status`, `verifiability`,
  `verifiability_note`).
- Long-horizon research-plan workspaces (`scripts/research_plan.py`)
  with explicit `plan_ready` gate.
- Frontier search controller with `templates/frontier-ledger.csv` and
  `templates/coverage-map.json`.

## [2.0.0] - 2025-09 (historical)

- Initial public skill with browser-first probing, 14-column
  evidence-ledger schema, anti-bot fallback chain, citation export,
  systematic-review protocol, and PRISMA flow template.

[Unreleased]: https://github.com/d-init-d/d-research-skill/compare/v3.11.0...HEAD
[3.11.0]: https://github.com/d-init-d/d-research-skill/releases/tag/v3.11.0
[3.11.0-rc.2]: https://github.com/d-init-d/d-research-skill/releases/tag/v3.11.0-rc.2
[3.11.0-rc.1]: https://github.com/d-init-d/d-research-skill/releases/tag/v3.11.0-rc.1
[3.10.0]: https://github.com/d-init-d/d-research-skill/releases/tag/v3.10.0
[3.10.0-rc.1]: https://github.com/d-init-d/d-research-skill/releases/tag/v3.10.0-rc.1
[3.9.0]: https://github.com/d-init-d/d-research-skill/releases/tag/v3.9.0
[3.9.0-rc.1]: https://github.com/d-init-d/d-research-skill/releases/tag/v3.9.0-rc.1
[3.8.0]: https://github.com/d-init-d/d-research-skill/releases/tag/v3.8.0
[3.8.0-rc.1]: https://github.com/d-init-d/d-research-skill/releases/tag/v3.8.0-rc.1
[3.7.0]: https://github.com/d-init-d/d-research-skill/releases/tag/v3.7.0
[3.7.0-rc.1]: https://github.com/d-init-d/d-research-skill/releases/tag/v3.7.0-rc.1
[3.6.0-rc.2]: https://github.com/d-init-d/d-research-skill/releases/tag/v3.6.0-rc.2
[3.5.0]: https://github.com/d-init-d/d-research-skill/releases/tag/v3.5.0
[3.5.0-rc.2]: https://github.com/d-init-d/d-research-skill/releases/tag/v3.5.0-rc.2
[3.5.0-rc.1]: https://github.com/d-init-d/d-research-skill/releases/tag/v3.5.0-rc.1
[3.4.1]: https://github.com/d-init-d/d-research-skill/releases/tag/v3.4.1
[3.4.1-rc.2]: https://github.com/d-init-d/d-research-skill/releases/tag/v3.4.1-rc.2
[3.4.1-rc.1]: https://github.com/d-init-d/d-research-skill/releases/tag/v3.4.1-rc.1
[3.4.0]: https://github.com/d-init-d/d-research-skill/releases/tag/v3.4.0
[3.4.0-rc.1]: https://github.com/d-init-d/d-research-skill/releases/tag/v3.4.0-rc.1
[3.3.0]: https://github.com/d-init-d/d-research-skill/releases/tag/v3.3.0
[3.3.0-rc.1]: https://github.com/d-init-d/d-research-skill/releases/tag/v3.3.0-rc.1
[3.2.1]: https://github.com/d-init-d/d-research-skill/releases/tag/v3.2.1
[3.2.1-rc.2]: https://github.com/d-init-d/d-research-skill/releases/tag/v3.2.1-rc.2
[3.2.1-rc.1]: https://github.com/d-init-d/d-research-skill/releases/tag/v3.2.1-rc.1
[3.2.0]: https://github.com/d-init-d/d-research-skill/releases/tag/v3.2.0
[3.2.0-rc.3]: https://github.com/d-init-d/d-research-skill/releases/tag/v3.2.0-rc.3
[3.2.0-rc.2]: https://github.com/d-init-d/d-research-skill/releases/tag/v3.2.0-rc.2
[3.2.0-rc.1]: https://github.com/d-init-d/d-research-skill/releases/tag/v3.2.0-rc.1
[3.1.1]: https://github.com/d-init-d/d-research-skill/releases/tag/v3.1.1
[3.1.0]: https://github.com/d-init-d/d-research-skill/releases/tag/v3.1.0
[3.0.6]: https://github.com/d-init-d/d-research-skill/releases/tag/v3.0.6
[3.0.5]: https://github.com/d-init-d/d-research-skill/releases/tag/v3.0.5
[3.0.3]: https://github.com/d-init-d/d-research-skill/releases/tag/v3.0.3
[3.0.2]: https://github.com/d-init-d/d-research-skill/releases/tag/v3.0.2
[3.0.1]: https://github.com/d-init-d/d-research-skill/releases/tag/v3.0.1
[3.0.0]: https://github.com/d-init-d/d-research-skill/releases/tag/v3.0.0
[2.1.0]: https://github.com/d-init-d/d-research-skill/releases/tag/v2.1.0
[2.0.0]: https://github.com/d-init-d/d-research-skill/releases/tag/v2.0.0

[3.4.2-rc.1]: https://github.com/d-init-d/d-research-skill/releases/tag/v3.4.2-rc.1
[3.4.2]: https://github.com/d-init-d/d-research-skill/releases/tag/v3.4.2

[3.6.0-rc.3]: https://github.com/d-init-d/d-research-skill/releases/tag/v3.6.0-rc.3

[3.6.0]: https://github.com/d-init-d/d-research-skill/releases/tag/v3.6.0

## Archived README notes

These summaries preserve the original wording and release status at the time of writing. See the dated entries above for individual changes.

<details>
<summary>English</summary>

v3.11.0 introduces strict capture-bound claim grounding, v1 grounding sidecars, compound-claim verification and no-write revalidation; malformed sidecars fail closed without optional `jsonschema`. The reviewed candidate passed 27/27 actual checks, including 202 pytest tests and 27 subtests. Human independent GitHub review and live comparative dogfood were not performed; the final owner authorization and all non-waivable gates remain mandatory. The inherited report `generator.version` fallback may show 3.4.1; use package version and verified artifact identity. See [v3.11.0 release notes](docs/release-v3.11.0.md).

v3.10.0 is the preceding stable release. It adds file-locked concurrent `append`, `merge`, `import-payload`, and `causal-export` plus `ledger_shard` handoff orchestration (`evidence_ledger.py`, `research_plan.py`, `adapters/subagent-handoff.md`), zero-key `github`/`arxiv`/`semantic-scholar`/`europepmc` + `tavily`/`serper` `--federated-profile` search (`web_search.mjs`), bilingual EN↔VI & canonical quantity grounding (`source_grounding.py`), general metric-context reconciliation (`reconciliation.py`), `gemini`/`ollama` embeddings with `lexical_fallback` signaling (`embed_corpus.py`), macro `prepare`/`verify-research`/`verify-release` commands, and host guides (`adapters/antigravity.md`, `adapters/gemini-task.md`). See [v3.10.0 release notes](docs/release-v3.10.0.md).

v3.9.0 is the previous stable release. It hardens contraction negation and multi-sentence/percent grounding in `source_grounding.py`, adds publisher-domain clustering and metadata-backed evidence assessment in `lineage_tracker.py`, fixes NFC normalization, 1-char Vietnamese syllables, and 2-letter acronyms in `harvest_terms.py`, aligns `"intact"`/`"live_intact"` and documentary 37-column validation in `evidence_ledger.py` and `investigation_policy.py`, detects same-branch ledger contradictions in `reconciliation.py`, and unifies Node CLI `--help`, positional URLs, and structured `browser_launch_failure` diagnostics. See [v3.9.0 release notes](docs/release-v3.9.0.md).

v3.8.0 introduced zero-key `openalex`, `crossref`, bilingual `wikipedia`, and `hn-algolia` federated search, short-syllable Vietnamese bigrams, ledger-native reconciliation, automated lineage analysis, paraphrase grounding CLI, and hybrid BM25+semantic retrieval. See [v3.8.0 release notes](docs/release-v3.8.0.md).

v3.7.0 added 3-tier Browser-First routing, DRS-1.1 host-browser evidence integration, `--federated` multi-provider search merging, capture-driven term harvesting, equalized Round-1 dual-track execution, and expanded EN/VI reconciliation. See [v3.7.0 release notes](docs/release-v3.7.0.md).

v3.6.0 introduced explicit search outcome envelopes, DNS-pinned HTTP across redirects, host/MCP result artifact import, and opt-in CDP task page ownership. See [v3.6.0 release notes](docs/release-v3.6.0.md).

v3.5.0 added mandatory documentary and social branches, deep Playwright interaction, hash-bound execution evidence, and fail-closed coverage gates. See the [v3.5.0 release notes](docs/release-v3.5.0.md).

v3.4.0 is the previous stable monotonic capability expansion:
existing commands, routes, ledger widths, and recorded no-config defaults
remain valid, while API collection gains opt-in pagination config and explicit
mutation methods, archival and metadata handling gain truthful interfaces and
stronger redaction, downstream consumers gain a machine-readable interop
contract, and installers gain `full` and `runtime` artifacts deterministic for
identical source bytes. See
[`docs/release-v3.4.0.md`](docs/release-v3.4.0.md).

v3.3.0 is the previous stable investigation-policy release. It added executable
`R0`-`R4` scopes, scope-bound plan dispatch, the 37-column policy-aware ledger,
platform-neutral social classification, separate non-official lead output,
leak-aware reporting, and verified self-exposure handling. See
[`docs/release-v3.3.0.md`](docs/release-v3.3.0.md).

v3.2.1 is the previous stable release of three production-capable optional upgrades:
semantic retrieval, rich citation export, and language detection. Semantic
retrieval now prefers
local sentence-transformers and uses deterministic built-in lexical retrieval
when the optional model backend is unavailable; citation export
supports validated article, book, and conference metadata; language detection
can use deterministic local `langdetect`. The stable tree promotes the exact
v3.2.1-rc.2 candidate without executable, dependency, workflow, route, or
package-path drift. See
[`docs/release-v3.2.1.md`](docs/release-v3.2.1.md).

v3.2.0 is the production-ready schema-2.0 release. It includes immutable
approval fingerprints, portable output locking, canonical checklist IDs,
fail-closed report signatures, strict eval manifests, and browser-wide
read-only/resource budgets. Its release record transparently documents the
maintainer-authorized external-assurance waivers while retaining annotated
tags, 23/23 local checks, exact-SHA cross-platform CI, RC ancestry, archive
replay, SHA-256 validation, and provenance. See
[`docs/release-v3.2.0.md`](docs/release-v3.2.0.md).
Existing v3.1.1 workspaces should follow the tested
[`docs/upgrade-v3.1.1-to-v3.2.0.md`](docs/upgrade-v3.1.1-to-v3.2.0.md).

v3.1.1 hardens the skill metadata surface by expressing the `SKILL.md`
description as YAML block scalar syntax. The trigger text is unchanged, but
parsers that are strict about colon-bearing plain scalars can now read the
frontmatter more reliably.

v3.1.0 polishes the public release surface: release notes now use a consistent
product-title plus `vX.Y.Z Release Notes` subtitle pattern, eval documentation
matches the 52-task / 26-class frontier bench, and small duplicate-reference
noise has been removed.

v3.0.6 turns register/jargon recall into an executable, regression-protected
capability with `scripts/harvest_terms.py` and a two-task
`register-jargon-recall` frontier bench class.

v3.0.5 adds the register- and jargon-aware recall companion: a zero-maintenance
process for harvesting live vocabulary from fresh results, walking the register
ladder both ways, and treating discovered terms as leads rather than evidence.

v3.0.3 expands Step 0 into a stronger classification controller. Agents can now
route due diligence / investigation, policy / standards analysis, and creative /
cultural research as first-class research shapes, with completeness-first depth
for audit-grade, risk-heavy, or "speed is not important" work.

v3.0.2 adds a Step 0 research-intake layer before discovery. Agents classify
the request with multi-label routing before they search, so person, scientific,
dataset, URL, high-stakes, multilingual, and long-horizon tasks enter the right
branch from the start.

v3.0.1 adds a portable execution-gate layer between analysis and final
synthesis. The gates harden source mapping, recall, basin coverage,
date/identity discipline, claim verification, and final readiness while keeping
subagents optional and domain-specific discovery opt-in.

</details>

<details>
<summary>Tiếng Việt</summary>

v3.11.0 bổ sung liên kết claim với capture đã kiểm chứng, sidecar grounding v1, kiểm tra từng mệnh đề trong claim phức hợp và xác minh lại không ghi đè chứng cứ. Dữ liệu binding sai cấu trúc bị từ chối kể cả khi thiếu `jsonschema`. Ứng viên qua 27/27 kiểm tra thực tế, gồm 202 bài pytest và 27 subtest. Chưa thực hiện đánh giá độc lập của người dùng GitHub hay benchmark so sánh live; vẫn cần xác nhận cuối cùng của chủ repo và mọi cổng phát hành bắt buộc. Metadata `generator.version` có thể hiện giá trị dự phòng 3.4.1; dùng package version và manifest đã xác minh để xác định phiên bản. Xem [release notes v3.11.0](docs/release-v3.11.0.md).

v3.10.0 là bản stable liền trước. Bản này bổ sung `append` có khóa file, `merge`, `import-payload`, `causal-export` và điều phối `ledger_shard` (`evidence_ledger.py`, `research_plan.py`, `adapters/subagent-handoff.md`), tìm kiếm `--federated-profile` (`github`, `arxiv`, `semantic-scholar`, `europepmc`, `tavily`, `serper`), grounding song ngữ EN↔VI & chuẩn hóa đại lượng (`source_grounding.py`), đối chiếu theo ngữ cảnh chỉ số (`reconciliation.py`), embedding `gemini`/`ollama` kèm cảnh báo `lexical_fallback` (`embed_corpus.py`), lệnh gộp `prepare`/`verify-research`/`verify-release`, và adapter cho Antigravity/Gemini Task (`adapters/antigravity.md`, `adapters/gemini-task.md`). Xem [release notes v3.10.0](docs/release-v3.10.0.md).

v3.9.0 là bản stable trước đó. Bản này sửa nhận diện phủ định viết tắt tiếng Anh và kiểm chứng đa câu/% trong `source_grounding.py`, thêm gom cụm theo domain gốc và đánh giá chứng cứ từ metadata ledger trong `lineage_tracker.py`, bổ sung chuẩn hóa NFC, âm tiết 1 ký tự và viết tắt 2 chữ cái trong `harvest_terms.py`, đồng bộ `"intact"`/`"live_intact"` và quy tắc kiểm tra ledger 37 cột cho nguồn tài liệu trong `evidence_ledger.py` và `investigation_policy.py`, phát hiện mâu thuẫn cùng nhánh trong `reconciliation.py`, và thống nhất CLI Node (`--help`, URL vị trí, JSON blocker khi thiếu Chromium). Xem [release notes v3.9.0](docs/release-v3.9.0.md).

v3.8.0 bổ sung tìm kiếm liên hợp không cần key (`openalex`, `crossref`, `wikipedia` EN/VI, `hn-algolia`), thu hoạch thuật ngữ tiếng Việt 1-2 ký tự, đối chiếu trực tiếp từ CSV ledger, phân tích lineage, grounding theo ngữ nghĩa diễn giải và truy xuất lai BM25 + semantic. Xem [release notes v3.8.0](docs/release-v3.8.0.md).

v3.7.0 bổ sung định tuyến Browser-First 3 tầng, nhật ký chứng cứ DRS-1.1 cho browser host, gộp tìm kiếm `--federated`, thu thập thuật ngữ từ capture và cân bằng hai nhánh documentary/social ngay vòng đầu. Xem [release notes v3.7.0](docs/release-v3.7.0.md).

v3.6.0 bổ sung kết quả tìm kiếm tường minh, kiểm soát DNS/peer SSRF và tái sử dụng tab CDP có chọn lọc. Xem [release notes v3.6.0](docs/release-v3.6.0.md).

v3.5.0 thêm hai nhánh documentary và social bắt buộc, thao tác Playwright sâu, bằng chứng thực thi có hash và coverage gate fail-closed. Xem
[release notes v3.5.0](docs/release-v3.5.0.md).

v3.4.0 là bản stable trước đó và là một bản mở rộng khả năng theo nguyên tắc
monotonic: mọi command, route, độ rộng ledger và default không-config đã được
baseline ghi nhận vẫn hợp lệ. Bản này thêm config phân trang opt-in, HTTP method
ghi tường minh, giao diện lưu trữ đúng với code, redaction metadata mạnh hơn,
interop contract và artifact `full`/`runtime` deterministic khi source byte
giống nhau. Xem [`docs/release-v3.4.0.md`](docs/release-v3.4.0.md).

v3.3.0 là bản stable trước đó về policy điều tra. Bản này đã thêm tier
`R0`-`R4`, khóa scope vào plan bằng hash, ledger 37 cột, phân loại social không
phụ thuộc platform, tách lead phi chính thống, xử lý nguồn rò rỉ theo từng lớp
và self-exposure audit có xác minh. Xem
[`docs/release-v3.3.0.md`](docs/release-v3.3.0.md).

v3.2.1 là bản stable trước đó, nâng ba nhánh optional lên backend production: semantic
retrieval, citation export giàu metadata và language detection. Semantic
retrieval ưu
tiên sentence-transformers cục bộ và dùng fallback lexical deterministic tích
hợp sẵn khi chưa cài backend model; citation export hỗ
trợ metadata đã validate cho article, book và conference; language detection có
thể dùng `langdetect` cục bộ với kết quả deterministic. Cây stable promote đúng
candidate v3.2.1-rc.2 mà không thay đổi executable, dependency, workflow, route
hay package path. Xem
[`docs/release-v3.2.1.md`](docs/release-v3.2.1.md).

v3.2.0 là bản production-ready của workflow schema 2.0. Bản này có fingerprint
bất biến cho approval, khóa output portable, checklist có ID chuẩn, report
signature fail-closed, eval manifest nghiêm ngặt và budget read-only/tài nguyên
trên toàn browser. Hồ sơ release ghi minh bạch các waiver bảo đảm bên ngoài do
maintainer phê duyệt; các gate annotated tag, 23/23 kiểm thử cục bộ, CI đa nền
tảng đúng SHA, RC ancestry, archive replay, SHA-256 và provenance đều đã pass.
Xem [`docs/release-v3.2.0.md`](docs/release-v3.2.0.md).
Workspace v3.1.1 nên nâng cấp theo hướng dẫn đã có fixture kiểm thử tại
[`docs/upgrade-v3.1.1-to-v3.2.0.md`](docs/upgrade-v3.1.1-to-v3.2.0.md).

v3.1.1 làm chắc hơn bề mặt metadata của skill bằng cách biểu diễn
`description` trong `SKILL.md` theo cú pháp YAML block scalar. Nội dung trigger
không đổi, nhưng các parser nghiêm ngặt với plain scalar có dấu hai chấm sẽ đọc
frontmatter ổn định hơn.

v3.1.0 làm sạch bề mặt release công khai: release notes dùng thống nhất pattern
tiêu đề sản phẩm + subtitle `vX.Y.Z Release Notes`, tài liệu eval khớp bench
52 task / 26 class, và loại bỏ nhiễu duplicate reference nhỏ.

v3.0.6 biến register/jargon recall thành capability có công cụ và có bench:
`scripts/harvest_terms.py` thực thi rule lặp qua ≥2 nguồn độc lập, và frontier
bench có class `register-jargon-recall` gồm 2 task để chống regression.

v3.0.5 thêm register- and jargon-aware recall companion: quy trình
zero-maintenance để harvest vocabulary sống từ kết quả tươi, đi register ladder
hai chiều, và coi term đã học là lead chứ không phải evidence.

v3.0.3 nâng Step 0 thành controller phân loại mạnh hơn: due diligence /
investigation, policy / standards analysis, và creative / cultural research trở
thành các research shape hạng nhất. Agent cũng có chế độ completeness-first cho
các task audit-grade, nhiều rủi ro, red-flag hoặc khi user nói tốc độ không quan
trọng bằng độ chắc.

v3.0.2 bổ sung Step 0 research intake: agent phân loại request theo nhiều nhãn
trước khi mở nguồn, ví dụ fact / URL / người / academic / systematic review /
dataset / API / kỹ thuật / high-stakes / multilingual / long-horizon. Mục tiêu
là tránh chọn sai workflow ngay từ đầu.

v3.0.1 bổ sung lớp execution gate portable trước bước tổng hợp cuối: kiểm
source map, độ phủ nguồn, low-recall, single-basin, ngày/tháng/danh tính,
evidence verification và synthesis readiness. Subagent vẫn là tùy chọn; nếu
runtime không có subagent thì main agent tự chạy checklist.

</details>
