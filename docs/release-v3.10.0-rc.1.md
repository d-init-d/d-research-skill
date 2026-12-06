# D Research v3.10.0-rc.1

## v3.10.0-rc.1 Release Notes

This release-candidate snapshot prepares **D Research 3.10.0** for evaluation and downstream bundling in **Aleph Skill v2.12.0** (`local_candidate` runtime profile).

### Highlights in this candidate

- **Concurrent Multi-Agent Ledger & Sharding (`scripts/evidence_ledger.py`, `scripts/research_plan.py`, `adapters/subagent-handoff.md`)**: Added cross-platform file-locked `append` (`msvcrt` / `fcntl` lock with `.lock` sidecar), atomic CSV writes, auto-generated sequential `claim_id`s, R0 defaults, deterministic `merge`, structured shard `import-payload`, and `causal-export` (`d-research.causal-claims/v1`) for downstream causal engines. Added optional `ledger_shard` task annotations in `research_plan.py` plus portable-path validation.
- **Zero-Key & Federated Multi-Engine Web Search (`scripts/web_search.mjs`)**: Added keyless `github`, `arxiv`, `semantic-scholar`, and `europepmc` search providers, keyed `tavily` and `serper` connectors, `--federated-profile` (`general|academic|technical|social`), and expanded `redactSecrets()` patterns.
- **Cross-Lingual Grounding, General Reconciliation & Local/Gemini Embeddings (`scripts/source_grounding.py`, `scripts/reconciliation.py`, `scripts/embed_corpus.py`)**: Added canonical quantity/unit normalization (`bps`, `%`, comma decimals, magnitude suffixes) and EN↔VI bilingual concept overlap in `assess_paraphrase_grounding()`, replaced fixture-tied strings with general keyword taxonomies and metric-context-aware same-branch contradiction detection in `reconciliation.py`, and added `gemini` (`text-embedding-004` via `GEMINI_API_KEY`) and `ollama` (`nomic-embed-text`) embedding backends with explicit `lexical_fallback` warnings.
- **Agent Ergonomics & Host Adapters (`scripts/research_plan.py`, `adapters/antigravity.md`, `adapters/gemini-task.md`)**: Added macro CLI subcommands (`prepare`, `verify-research`, `verify-release`) alongside host adapters for Antigravity IDE/CLI and Gemini Task Mode (`Cuộc trò chuyện` vs `Nhiệm vụ`).

### Verification notes

- All changes are verified offline with unit, regression, contract, capability, and artifact self-tests (`npm run self-test`, `pytest`, `D_RESEARCH_SKIP_BROWSER_SMOKE=1 npm run acceptance`, `npm run capability:check`, `npm run artifact:build`).
- This candidate freezes [v3.10.0 release notes](release-v3.10.0.md) inside the package inventory before stable promotion.
- This candidate tag is not itself a stable release; final promotion awaits exact-SHA CI and upstream release signing.
