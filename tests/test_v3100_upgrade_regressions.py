from __future__ import annotations

import csv
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))


def _load_script(name: str) -> Any:
    spec = importlib.util.spec_from_file_location(name, SCRIPTS_DIR / f"{name}.py")
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def test_ledger_locked_append_merge_import_payload_and_causal_export(tmp_path: Path) -> None:
    el = _load_script("evidence_ledger")

    shard_doc = tmp_path / "shard-doc.csv"
    shard_soc = tmp_path / "shard-soc.csv"
    merged = tmp_path / "merged.csv"

    el.init_ledger(shard_doc)
    el.init_ledger(shard_soc)

    for idx in range(3):
        rc, cid = el.append_ledger_row(
            shard_doc,
            {
                "record_type": "claim",
                "claim": f"Policy rate hike {idx} slows CPI inflation by 0.5%",
                "source_url": f"https://example.org/doc/{idx}",
                "source_type": "official",
                "source_tier": "official",
                "sub_question": "SQ1",
                "quote_or_anchor": "rate hike slows inflation",
                "confidence": "high",
                "notes": "causal_src=policy_rate; causal_tgt=inflation_rate; causal_sign=negative",
            },
            id_prefix="DOC",
            fill_defaults=True,
        )
        assert rc == 0
        assert cid.startswith("DOC")

    shard_payload = tmp_path / "shard-payload.json"
    shard_payload.write_text(
        json.dumps(
            {
                "rows": [
                    {
                        "record_type": "claim",
                        "claim": "Lãi suất tăng làm giảm lạm phát CPI 50 bps",
                        "source_url": "https://forum.example.org/post/1",
                        "source_type": "community",
                        "source_tier": "community",
                        "sub_question": "SQ1",
                        "quote_or_anchor": "lãi suất tăng 50 bps",
                        "confidence": "medium",
                        "notes": "platform=forum; speaker=user1; capture=2026-12-06; post_url=https://forum.example.org/post/1; intact",
                    }
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    assert el.import_shard_payload(shard_payload, shard_soc, id_prefix="SOC") == 0
    assert el.merge_ledgers([shard_doc, shard_soc], merged, dedup=True) == 0

    with merged.open("r", encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == 4
    assert len({r["claim_id"] for r in rows}) == 4
    for row in rows:
        assert row["date_accessed"]
        assert row["date_published"] == "unknown"
        assert row["access_method"] == "http_get"
        assert row["contradiction"] == "none"
        assert row["source_type"] in {"official", "community", "secondary"}
        assert row["confidence"] in {"high", "medium", "low"}

    # Verify minimal row with omitted optional metadata gets all convenience defaults
    min_shard = tmp_path / "min-shard.csv"
    el.init_ledger(min_shard)
    rc_min, _ = el.append_ledger_row(
        min_shard,
        {
            "claim": "Inflation expectations anchor bond yields",
            "source_url": "https://example.org/min",
            "evidence": "Anchor keeps yields stable",
        },
        id_prefix="MIN",
        fill_defaults=True,
    )
    assert rc_min == 0
    with min_shard.open("r", encoding="utf-8", newline="") as fh:
        min_rows = list(csv.DictReader(fh))
    assert len(min_rows) == 1
    assert min_rows[0]["date_accessed"]
    assert min_rows[0]["date_published"] == "unknown"
    assert min_rows[0]["access_method"] == "http_get"
    assert min_rows[0]["source_type"] == "secondary"
    assert min_rows[0]["contradiction"] == "none"
    assert min_rows[0]["confidence"] == "medium"

    causal_out = tmp_path / "causal-claims.json"
    assert el.causal_export(merged, causal_out) == 0
    causal_report = json.loads(causal_out.read_text(encoding="utf-8"))
    assert causal_report["schema_version"] == "1.0.0"
    assert len(causal_report["claims"]) == 4
    first_claim = causal_report["claims"][0]
    assert first_claim["source_factor"] == "policy_rate"
    assert first_claim["target_factor"] == "inflation_rate"
    assert first_claim["sign"] == -1


def test_research_plan_ledger_shard_and_macro_prepare_verify(tmp_path: Path) -> None:
    rp = _load_script("research_plan")
    ws = tmp_path / "ws"
    plan_file = ws / "research-plan.json"
    assert (
        rp.main(
            [
                "init",
                "--workspace",
                str(ws),
                "--slug",
                "macro-prepare-test",
                "--title",
                "Macro prepare smoke test",
                "--dual-track",
                "--question",
                "How do rate hikes affect inflation?",
            ]
        )
        == 0
    )
    cfg_file = ws / "research.config.json"
    cfg_file.write_text(
        json.dumps(
            {
                "researchPlan": {
                    "subagents": {
                        "slots": [
                            {
                                "id": "worker-1",
                                "agent": "explore",
                                "contextLength": 32000,
                                "maxParallel": 2,
                            }
                        ]
                    }
                }
            }
        )
        + "\n",
        encoding="utf-8",
    )
    plan_raw = json.loads(plan_file.read_text(encoding="utf-8"))
    plan_raw["scope"] = "Monetary policy rate hikes and inflation response"
    plan_raw["stopping_criteria"] = "All dual-track shards reconciled and signed"
    plan_raw["tasks"][0]["owner"] = "sub-1"
    plan_file.write_text(json.dumps(plan_raw, indent=2) + "\n", encoding="utf-8")
    assert (
        rp.main(
            [
                "prepare",
                "--file",
                str(plan_file),
                "--config",
                str(cfg_file),
                "--allow-unattended",
            ]
        )
        == 0
    )
    updated = json.loads(plan_file.read_text(encoding="utf-8"))
    assert updated["tasks"][0]["execution"]["ledger_shard"].startswith("research-output/shards/")

    bad_plan = tmp_path / "bad-plan.json"
    bad_plan.write_text(
        json.dumps(
            {
                **updated,
                "tasks": [
                    {
                        **updated["tasks"][0],
                        "execution": {
                            **updated["tasks"][0]["execution"],
                            "ledger_shard": "../escape.csv",
                        },
                    },
                    *updated["tasks"][1:],
                ],
            }
        ),
        encoding="utf-8",
    )
    assert rp.main(["check", "--file", str(bad_plan)]) != 0


def test_web_search_providers_profiles_and_secret_redaction() -> None:
    script = r"""
import assert from 'node:assert/strict';
import {
  SearchGateway,
  redactSecrets,
  setSearchTestResponse,
  searchGitHub,
} from './scripts/web_search.mjs';

const leaked = redactSecrets(
  'Authorization: Bearer ghp_abc123456789?api_key=tvly-secret-123&key=AIzaSyDummyKey99'
);
assert.equal(leaked.includes('ghp_abc123456789'), false);
assert.equal(leaked.includes('tvly-secret-123'), false);
assert.equal(leaked.includes('AIzaSyDummyKey99'), false);

setSearchTestResponse(async (url) => {
  if (url.includes('api.github.com')) {
    return new Response(
      JSON.stringify({
        items: [
          {
            full_name: 'openai/codex',
            html_url: 'https://github.com/openai/codex',
            description: 'Lightweight coding agent',
            stargazers_count: 1000,
          },
        ],
      }),
      { status: 200, headers: { 'content-type': 'application/json' } }
    );
  }
  if (url.includes('export.arxiv.org')) {
    return new Response('<feed></feed>', { status: 200, headers: { 'content-type': 'application/atom+xml' } });
  }
  return new Response(JSON.stringify({ results: [], data: [], message: { items: [] }, query: { search: [] }, resultList: { result: [] } }), {
    status: 200,
    headers: { 'content-type': 'application/json' },
  });
});

const gh = await searchGitHub('codex', 3);
assert.equal(gh.length, 1);
assert.equal(gh[0].provider, 'github');

const gw = new SearchGateway();
const res = await gw.execute({
  query: 'causal',
  limit: 4,
  federated: true,
  federatedProfile: 'academic',
});
const tried = res.envelope.attempts.map((a) => a.provider);
assert.ok(tried.includes('arxiv'));
assert.ok(tried.includes('semantic-scholar'));
assert.ok(tried.includes('europepmc'));
setSearchTestResponse(null);
console.log('NODE_UPGRADE_CHECKS_OK');
"""
    proc = subprocess.run(
        ["node", "--input-type=module", "-e", script],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr + proc.stdout
    assert "NODE_UPGRADE_CHECKS_OK" in proc.stdout


def test_bilingual_grounding_reconciliation_and_embedding_fallback(tmp_path: Path) -> None:
    sg = _load_script("source_grounding")
    res = sg.assess_paraphrase_grounding(
        "The central bank raised its benchmark policy rate by 50 bps to curb inflation.",
        "Ngân hàng trung ương tăng lãi suất điều hành 0,5% để kiềm chế lạm phát.",
    )
    assert res["status"] == "paraphrase_supported", res

    el = _load_script("evidence_ledger")
    rc = _load_script("reconciliation")

    disjoint_ledger = tmp_path / "disjoint.csv"
    el.init_ledger(disjoint_ledger)
    for cid, claim in (
        ("C1", "ExampleSoft repo earned 6 stars today"),
        ("C2", "ExampleSoft issue tracker lists 8 open issues"),
    ):
        rc_code, _ = el.append_ledger_row(
            disjoint_ledger,
            {
                "claim_id": cid,
                "record_type": "claim",
                "claim": claim,
                "source_url": f"https://example.org/{cid}",
                "source_type": "official",
                "source_tier": "official",
                "sub_question": "SQ-metrics",
                "quote_or_anchor": claim,
                "confidence": "high",
            },
            fill_defaults=True,
        )
        assert rc_code == 0
    report_disjoint = rc.CrossBranchReconciler().reconcile_from_ledger(disjoint_ledger)
    assert len(report_disjoint.pairs) == 0

    conflict_ledger = tmp_path / "conflict.csv"
    el.init_ledger(conflict_ledger)
    for cid, claim in (
        ("C1", "GDP growth rate reached 6.5% in 2025"),
        ("C2", "GDP growth rate reached 4.8% in 2025"),
    ):
        rc_code, _ = el.append_ledger_row(
            conflict_ledger,
            {
                "claim_id": cid,
                "record_type": "claim",
                "claim": claim,
                "source_url": f"https://example.org/{cid}",
                "source_type": "official",
                "source_tier": "official",
                "sub_question": "SQ-macro",
                "quote_or_anchor": claim,
                "confidence": "high",
            },
            fill_defaults=True,
        )
        assert rc_code == 0
    report_conflict = rc.CrossBranchReconciler().reconcile_from_ledger(conflict_ledger)
    assert len(report_conflict.pairs) >= 1

    ec = _load_script("embed_corpus")
    corpus_dir = tmp_path / "corpus"
    corpus_dir.mkdir()
    (corpus_dir / "doc1.md").write_text(
        "Climate policy increases carbon price\n",
        encoding="utf-8",
    )
    idx_file = tmp_path / "idx.json"
    proc = subprocess.run(
        [
            sys.executable,
            str(SCRIPTS_DIR / "embed_corpus.py"),
            "index",
            "--in",
            str(corpus_dir),
            "--out",
            str(idx_file),
            "--backend",
            "auto",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr + proc.stdout
    meta, _ = ec._read_index(idx_file)
    if meta.get("backend") == ec.LOCAL_HASHING_BACKEND:
        assert meta.get("lexical_fallback") is True
        assert "lexical" in proc.stderr.lower() and "falling back" in proc.stderr.lower()
    try:
        ec._ollama_embed(["hello"], ollama_url="https://remote.example/api/embed")
        raise AssertionError("expected ValueError for non-loopback ollama_url")
    except ValueError as exc:
        assert "loopback" in str(exc).lower()
    old_gemini = os.environ.pop("GEMINI_API_KEY", None)
    try:
        try:
            ec._gemini_embed(["hello"])
            raise AssertionError("expected SystemExit without GEMINI_API_KEY")
        except SystemExit as exc:
            assert exc.code == 1
    finally:
        if old_gemini is not None:
            os.environ["GEMINI_API_KEY"] = old_gemini


def test_new_adapters_exist() -> None:
    for adapter_name in ("subagent-handoff.md", "antigravity.md", "gemini-task.md"):
        assert (ROOT / "adapters" / adapter_name).is_file()
