# Gemini Task (Spark) Host Adapter

Use this adapter when invoking `d-research` inside Gemini Web **Nhiệm vụ (Task mode)**.
Standard `Cuộc trò chuyện (Chat mode)` on Gemini Web does not expose sandboxed tools
or parallel sub-agents; switch to `Nhiệm vụ` before starting dual-track research.

## Runtime Constraints & Mapping

- **1-Level Async Sub-Agents:** Gemini Task's main orchestrator can spawn parallel
  top-level sub-agents (e.g. Track 1 Documentary + Track 2 Social), each with its
  own isolated microVM and context window. Sub-agents cannot spawn nested sub-agents.
- **No Shared Disk Between Workers:** Workers cannot write to a common filesystem.
  Require each sub-agent to emit a fenced `d-research-shard` JSON block and merge
  via `scripts/evidence_ledger.py import-payload` + `merge` (`adapters/subagent-handoff.md`).
- **Headless / No-Chromium Fallback:** When the sandbox lacks a Chromium executable,
  fall back to `scripts/api_fetch.mjs` and `scripts/web_search.mjs --federated`
  (preferring keyless JSON/XML APIs: GitHub, OpenAlex, Crossref, arXiv, Semantic
  Scholar, Europe PMC, Wikipedia, Hacker News).
