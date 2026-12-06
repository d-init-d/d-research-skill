# D Research v3.10.0

## v3.10.0 Release Notes

## Concurrent multi-agent ledgers. Zero-key scholarly discovery. Bilingual grounding & hybrid embeddings.

**D Research 3.10.0** elevates multi-agent research coordination, zero-credential academic and engineering discovery, cross-lingual English/Vietnamese evidence verification, generalized contradiction reconciliation, local/hosted vector retrieval, and host-ergonomic CLI automation — shipping ready for standalone production workflows and upstream-attested bundling inside **Aleph Skill v2.12.0**.

This official stable release promotes the signed `v3.10.0-rc.1` candidate tag under the repository owner's scoped promotion contract (`release-evidence/v3.10.0/`), preserving deterministic `full` and `runtime` distribution profiles, immutable annotated Git source archives, and GitHub SLSA build provenance attestation.

---

### What's New in v3.10.0

#### 1. Concurrent Multi-Agent Ledger & Sharding (`scripts/evidence_ledger.py`, `scripts/research_plan.py`, `adapters/subagent-handoff.md`)
- **Cross-Platform Locked `append` & Convenience Defaults:** `evidence_ledger.py append` acquires an exclusive cross-platform lock (`msvcrt` / `fcntl` with `.lock` sidecars), generates sequential collision-free `claim_id`s (`DOC-001`, `SOC-001`, ...), populates conservative R0 public policy fields plus safe convenience metadata defaults (`date_accessed`, `date_published`, `access_method`, `source_type`, `contradiction`, `confidence`) via `--fill-defaults`, validates candidate rows out-of-line before committing atomically via `_atomic_write_text()`, and leaves legacy `merge` cells unmodified.
- **Deterministic Merging, Cloud Shard Import & Causal Export:** Adds `merge` (schema upcasting to 37 columns, deterministic ID remapping with `corroborated_by=` rewriting, exact deduplication, and SHA-256 merge receipts), `import-payload` (parsing fenced `d-research-shard`, JSON, and JSONL blocks from cloud subagents), and `causal-export` (`d-research.causal-claims/v1` extracting `causal_src`/`causal_tgt`/`causal_sign`/`causal_lag` or `causal: A -> B [...]` annotations for direct Aleph consumption).
- **Shard-Aware Task Planning:** `research_plan.py` adds optional `execution.ledger_shard` (`research-output/shards/<task>.ledger.csv`) annotations validated for workspace-portable relative paths, paired with standardized worker handoff contracts in `adapters/subagent-handoff.md`.

#### 2. Zero-Key Academic/Code Search & Federated Profiles (`scripts/web_search.mjs`)
- **Four Zero-Key Search Engines:** Adds SSRF-guarded keyless providers for `github` (`api.github.com/search/repositories`), `arxiv` (`export.arxiv.org/api/query`), `semantic-scholar` (`api.semanticscholar.org`), and `europepmc` (`www.ebi.ac.uk/europepmc/webservices/rest/search`) alongside existing zero-key `duckduckgo`, `searxng`, `wikipedia`, `openalex`, `crossref`, and `hn-algolia` providers.
- **Keyed Connectors & Profile Presets:** Adds optional API-keyed `tavily` (`TAVILY_API_KEY`) and `serper` (`SERPER_API_KEY`) engines plus `--federated-profile <general|academic|technical|social>` for curated multi-engine provider routing and expanded secret patterns in `redactSecrets()`.

#### 3. Cross-Lingual Grounding, Metric Reconciliation & Local/Gemini Embeddings (`scripts/source_grounding.py`, `scripts/reconciliation.py`, `scripts/embed_corpus.py`)
- **Canonical Quantity & Bilingual EN↔VI Grounding:** Normalizes percentage, basis-point, European comma-decimal, and magnitude suffixes (`50 bps` ↔ `0,5%`, `1.2M` ↔ `1,200,000`) and evaluates bilingual English↔Vietnamese macroeconomic/policy concept equivalences inside `assess_paraphrase_grounding()`.
- **General Keyword Taxonomies & Metric-Context Conflict Detection:** Replaces fixture-specific string literals in `reconciliation.py` with general domain-neutral taxonomies and `_metric_context_map()` same-branch discrepancy detection across shared `sub_question` claims while preserving archaeological stratigraphy/radiocarbon (`E05`) compatibility.
- **Gemini & Ollama Embedding Backends (`scripts/embed_corpus.py`):** Adds `gemini` (`text-embedding-004` via `GEMINI_API_KEY`) and loopback-guarded `ollama` (`nomic-embed-text`) vector backends with bounded HTTP checks and explicit `lexical_fallback` metadata/warnings whenever callers degrade to `local-hashing`.

#### 4. Macro Workflow CLIs & Native Host Adapters (`scripts/research_plan.py`, `adapters/antigravity.md`, `adapters/gemini-task.md`)
- **Single-Shot Macro Orchestration:** Adds `prepare` (workspace scaffold + config validation + baseline shard init), `verify-research` (plan synthesis gate + ledger validation + optional HMAC check + coverage gate), and `verify-release` (release readiness gate + JSON report rendering) subcommands in `scripts/research_plan.py`.
- **Host Runtime Integration Guides:** Ships dedicated host adapters for Antigravity IDE/CLI (`adapters/antigravity.md`) and Gemini Task Mode (`adapters/gemini-task.md`, documenting `Nhiệm vụ` / Task Mode vs interactive chat delegation).

---

### Upgrade Guidance

- **Standard runtime deployment:** Download `d-research-3.10.0-runtime.tar.gz` (`254` allowlisted runtime files) for standalone agent execution, or install **Aleph Skill v2.12.0** where D Research `3.10.0` is vendored and upstream-verified at `aleph-component://d-research`.
- **Development, benchmarks & release auditing:** Download `d-research-3.10.0-full.tar.gz` (complete repository surface including CI, evaluations, hostile fixtures, and release evidence) or `d-research-skill-v3.10.0.tar.gz` (immutable tagged Git source archive).
- **Zero-migration backward compatibility:** Existing 14/19/22/23/37-column CSV evidence ledgers, HMAC-SHA256 `.hmac` sidecars, schema `2.0` research plans, and all `28` canonical research routes remain fully compatible.

| Component | Requirement / Support |
|---|---|
| Python | 3.10 or newer (stdlib-only core scripts) |
| Node.js | 18 or newer |
| Browser Automation | Host-integrated browser (Tier 1A) or Playwright `1.61.1` (Tier 1B) |
| Search Providers | Zero-key (`duckduckgo`, `searxng`, `wikipedia`, `openalex`, `crossref`, `hn-algolia`, `github`, `arxiv`, `semantic-scholar`, `europepmc`) + optional keyed (`tavily`, `serper`, `brave`, `google-cse`) |
| Embeddings | `local-hashing`, `sentence-transformers`, `ollama`, `gemini`, `cohere`, `llama-cli` |
| Evidence Ledger | 14 / 19 / 22 / 23 / 37-column contracts with cross-platform file locking & HMAC-SHA256 signing |
| License | `CC-BY-NC-4.0` (unchanged) |

---

### Release Assets & Verification

Download the release archives and `SHA256SUMS` into a single directory and verify cryptographic SHA-256 digests and GitHub SLSA build provenance attestation before extraction:

```sh
sha256sum -c SHA256SUMS  # macOS alternative: shasum -a 256 -c SHA256SUMS

gh attestation verify d-research-skill-v3.10.0.tar.gz \
  --repo d-init-d/d-research-skill \
  --signer-workflow d-init-d/d-research-skill/.github/workflows/release-attest.yml
```

From the extracted `full` or source directory, verify all local self-tests and adversarial gates:

```sh
npm ci --ignore-scripts --no-audit --no-fund
npm run self-test
D_RESEARCH_SKIP_BROWSER_SMOKE=1 npm run acceptance
```

**Full changelog:** [v3.9.0...v3.10.0](https://github.com/d-init-d/d-research-skill/compare/v3.9.0...v3.10.0)
