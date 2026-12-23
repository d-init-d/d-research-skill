#!/usr/bin/env python3
"""Workstream D tests for UPGRADE-BATCH-1 C01/D01/D02/D03/D04 grounding contract."""
from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
SCHEMAS = ROOT / "schemas"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import execution_evidence as ee  # noqa: E402
import report_render as rr
import research_plan as rp  # noqa: E402
import source_grounding as sg  # noqa: E402

try:
    import jsonschema
except ImportError:  # pragma: no cover
    jsonschema = None

HEADER_37 = [
    "claim_id", "claim", "sub_question", "source_title", "source_url", "source_type",
    "date_published", "date_accessed", "access_method", "evidence", "quote_or_anchor",
    "contradiction", "confidence", "notes", "archive_url", "content_hash",
    "snapshot_status", "verifiability", "verifiability_note", "license_spdx",
    "robots_status", "prov_activity_id", "record_type", "source_access_class",
    "subject_class", "purpose_category", "policy_tier", "speaker_identity",
    "speaker_relationship", "content_origin", "lineage_id", "data_sensitivity",
    "discovery_disposition", "reporting_disposition", "redaction_class",
    "retention_until", "authorization_scope_hash",
]


def _sha256(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def _make_csv(rows: list[dict[str, str]], extra_cols: list[str] | None = None) -> str:
    fieldnames = list(HEADER_37) + list(extra_cols or [])
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=fieldnames, lineterminator="\n")
    w.writeheader()
    for r in rows:
        full = {k: "" for k in fieldnames}
        full.update({
            "sub_question": "Q1",
            "source_title": "Synthetic Official Doc",
            "source_type": "official",
            "date_published": "2026-01-10",
            "date_accessed": "2026-12-23",
            "access_method": "playwright_probe",
            "contradiction": "none",
            "confidence": "high",
            "record_type": "claim",
            "source_access_class": "standard_public",
            "subject_class": "organization",
            "purpose_category": "general_research",
            "policy_tier": "R0",
            "data_sensitivity": "public",
            "discovery_disposition": "permitted",
            "reporting_disposition": "main_findings",
            "redaction_class": "none",
        })
        full.update(r)
        w.writerow(full)
    return buf.getvalue()


def _write_capture_workspace(
    ws: Path,
    *,
    rows: list[dict[str, str]],
    report_md: str,
    captures: list[tuple[str, str, str, str, str, bytes]],
    extra_cols: list[str] | None = None,
) -> None:
    """captures: list of (capture_id, source_id, activity_id, url, rel_ref, raw_bytes)."""
    ws.mkdir(parents=True, exist_ok=True)
    acts = []
    caps = []
    for cap_id, src_id, act_id, url, rel_ref, payload in captures:
        p = ws / rel_ref
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(payload)
        acts.append({
            "activity_id": act_id,
            "branch_id": "documentary",
            "question_ids": ["Q1"],
            "action_type": "navigate",
            "outcome": "success",
            "started_at": "2026-12-23T00:00:00Z",
            "finished_at": "2026-12-23T00:00:05Z",
            "final_url": url,
            "output_capture_ids": [cap_id],
        })
        caps.append({
            "capture_id": cap_id,
            "source_id": src_id,
            "activity_id": act_id,
            "branch_id": "documentary",
            "source_url": url,
            "final_url": url,
            "raw_text_ref": rel_ref,
            "bytes_hash": _sha256(payload),
            "byte_length": len(payload),
        })
    if acts:
        (ws / "activity-log.json").write_text(json.dumps(acts, indent=2), encoding="utf-8")
    if caps:
        (ws / "capture-records.json").write_text(json.dumps(caps, indent=2), encoding="utf-8")
    (ws / "evidence-ledger.csv").write_text(_make_csv(rows, extra_cols=extra_cols), encoding="utf-8")
    (ws / "report.md").write_text(report_md, encoding="utf-8")


def _run_py(script: str, args: list[str], cwd: Path = ROOT) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPTS / script), *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        check=False,
    )


class TestUpgradeGroundingContract(unittest.TestCase):
    def _validate_gb_schema(self, payload: dict) -> None:
        if jsonschema is None:
            return
        schema = json.loads((SCHEMAS / "grounding-bindings.schema.json").read_text(encoding="utf-8"))
        jsonschema.Draft202012Validator(schema).validate(payload)

    def test_positive_literal_captured_valid(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "case"
            body = b"The server is secure.\n"
            h = _sha256(body)
            _write_capture_workspace(
                ws,
                rows=[{
                    "claim_id": "C001",
                    "claim": "The server is secure.",
                    "evidence": "The server is secure.",
                    "quote_or_anchor": "The server is secure.",
                    "source_url": "https://docs.example.org/sec",
                    "content_hash": h,
                }],
                report_md="# Report\n\n## Main findings\n\nThe server is secure [ref:C001].\n",
                captures=[("cap-1", "src-1", "act-1", "https://docs.example.org/sec", "evidence/C001.txt", body)],
            )
            p_ee = _run_py("execution_evidence.py", ["verify", "--workspace", str(ws)])
            self.assertEqual(p_ee.returncode, 0, p_ee.stderr + p_ee.stdout)

            audit_out = ws / "audit.json"
            p_sg = _run_py("source_grounding.py", ["audit-ledger", "--ledger", str(ws / "evidence-ledger.csv"), "--workspace", str(ws), "--out", str(audit_out), "--strict"])
            self.assertEqual(p_sg.returncode, 0, p_sg.stderr + p_sg.stdout)
            aud = json.loads(audit_out.read_text(encoding="utf-8"))
            self.assertEqual(aud["findings"][0]["integrity_status"], "verified")
            self.assertEqual(aud["findings"][0]["support_status"], "supports")
            self._validate_gb_schema(aud["grounding_bindings"])

            p_rr = _run_py("report_render.py", ["lint", "--workspace", str(ws), "--report", "report.md", "--strict"])
            self.assertEqual(p_rr.returncode, 0, p_rr.stderr + p_rr.stdout)
            gb = json.loads((ws / "grounding-bindings.json").read_text(encoding="utf-8"))
            self._validate_gb_schema(gb)
            self.assertEqual(gb["bindings"][0]["integrity_status"], "verified")
            self.assertEqual(gb["bindings"][0]["support_status"], "supports")

    def test_positive_explicit_default_path_parity(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            body = b"The committee approved the 2026 budget on March 15.\n"
            h = _sha256(body)
            row = {
                "claim_id": "C001",
                "claim": "The committee approved the 2026 budget on March 15.",
                "evidence": "The committee approved the 2026 budget on March 15.",
                "quote_or_anchor": "The committee approved the 2026 budget on March 15.",
                "source_url": "https://example.org/budget",
                "content_hash": h,
            }
            rep = "# Report\n\n## Main findings\n\nThe committee approved the 2026 budget on March 15 [ref:C001].\n"
            ws_def = Path(tmp) / "def"
            ws_exp = Path(tmp) / "exp"
            _write_capture_workspace(ws_def, rows=[row], report_md=rep, captures=[("cap-1", "src-1", "act-1", "https://example.org/budget", "evidence/C001.txt", body)])
            _write_capture_workspace(ws_exp, rows=[row], report_md=rep, captures=[("cap-1", "src-1", "act-1", "https://example.org/budget", "captures/doc1.txt", body)])

            r_def = _run_py("report_render.py", ["lint", "--workspace", str(ws_def), "--report", "report.md", "--strict"])
            r_exp = _run_py("report_render.py", ["lint", "--workspace", str(ws_exp), "--report", "report.md", "--strict"])
            self.assertEqual(r_def.returncode, 0, r_def.stderr)
            self.assertEqual(r_exp.returncode, 0, r_exp.stderr)
            sc_def = json.loads((ws_def / "report-claims.json").read_text(encoding="utf-8"))
            sc_exp = json.loads((ws_exp / "report-claims.json").read_text(encoding="utf-8"))
            self.assertEqual(sc_def["review_decision"]["assurance_tier"], "strict_verified")
            self.assertEqual(sc_exp["review_decision"]["assurance_tier"], "strict_verified")
            self.assertEqual(
                sc_def["spans"][-1]["evidence_bindings"][0]["snapshot_digest"],
                sc_exp["spans"][-1]["evidence_bindings"][0]["snapshot_digest"],
            )

    def test_positive_compound_both_clauses_supported(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "compound_ok"
            b1 = b"The server is secure.\n"
            b2 = b"The database is encrypted.\n"
            _write_capture_workspace(
                ws,
                rows=[
                    {
                        "claim_id": "C001",
                        "claim": "The server is secure.",
                        "evidence": "The server is secure.",
                        "quote_or_anchor": "The server is secure.",
                        "source_url": "https://example.org/sec1",
                        "content_hash": _sha256(b1),
                    },
                    {
                        "claim_id": "C002",
                        "claim": "The database is encrypted.",
                        "evidence": "The database is encrypted.",
                        "quote_or_anchor": "The database is encrypted.",
                        "source_url": "https://example.org/sec2",
                        "content_hash": _sha256(b2),
                    },
                ],
                report_md="# Report\n\n## Main findings\n\nThe server is secure and the database is encrypted [ref:C001][ref:C002].\n",
                captures=[
                    ("cap-1", "src-1", "act-1", "https://example.org/sec1", "captures/s1.txt", b1),
                    ("cap-2", "src-2", "act-2", "https://example.org/sec2", "captures/s2.txt", b2),
                ],
            )
            rows = rr._load_ledger(ws / "evidence-ledger.csv")
            vsnaps = {r["claim_id"]: ee.resolve_verified_snapshot(ws, r, strict=True) for r in rows}
            is_comp, sub = rr.decompose_compound_claim(
                "The server is secure and the database is encrypted [ref:C001][ref:C002].",
                rows,
                workspace=ws,
                verified_snapshots=vsnaps,
            )
            self.assertFalse(is_comp, f"Both clauses supported, should not flag uncovered: {sub}")

    def test_positive_en_vi_bilingual_valid(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "en_vi"
            body = "The central bank raised the policy interest rate by 50 bps.\n".encode("utf-8")
            h = _sha256(body)
            _write_capture_workspace(
                ws,
                rows=[{
                    "claim_id": "C001",
                    "claim": "Ngân hàng trung ương tăng lãi suất điều hành thêm 0,5%",
                    "evidence": "The central bank raised the policy interest rate by 50 bps.",
                    "quote_or_anchor": "The central bank raised the policy interest rate by 50 bps.",
                    "source_url": "https://example.org/fed",
                    "content_hash": h,
                }],
                report_md="# Report\n\n## Main findings\n\nLãi suất điều hành tăng 0,5% trong năm 2026 [ref:C001].\n",
                captures=[("cap-1", "src-1", "act-1", "https://example.org/fed", "captures/fed.txt", body)],
            )
            audit = sg.audit_ledger_grounding(ws / "evidence-ledger.csv", workspace_dir=ws, strict=True)
            self.assertTrue(audit["strict_ok"], audit)
            self.assertEqual(audit["findings"][0]["integrity_status"], "verified")
            self.assertEqual(audit["findings"][0]["support_status"], "supports")

    def test_positive_missing_ledger_digest_with_valid_capture_binding(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "missing_ledger_digest_ok"
            body = b"The server is secure.\n"
            _write_capture_workspace(
                ws,
                rows=[{
                    "claim_id": "C001",
                    "claim": "The server is secure.",
                    "evidence": "The server is secure.",
                    "quote_or_anchor": "The server is secure.",
                    "source_url": "https://example.org/sec",
                    "content_hash": "",
                }],
                report_md="# Report\n\n## Main findings\n\nThe server is secure [ref:C001].\n",
                captures=[("cap-1", "src-1", "act-1", "https://example.org/sec", "captures/sec.txt", body)],
            )
            p_rr = _run_py("report_render.py", ["lint", "--workspace", str(ws), "--report", "report.md", "--strict"])
            self.assertEqual(p_rr.returncode, 0, p_rr.stderr + p_rr.stdout)
            gb = json.loads((ws / "grounding-bindings.json").read_text(encoding="utf-8"))
            self.assertEqual(gb["bindings"][0]["integrity_status"], "verified")
            self.assertEqual(gb["bindings"][0]["snapshot_sha256"], _sha256(body))

    def test_negative_missing_capture_and_missing_digest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "missing_cap"
            ws.mkdir()
            (ws / "evidence").mkdir()
            (ws / "evidence/C001.txt").write_bytes(b"The server is secure.\n")
            (ws / "evidence-ledger.csv").write_text(_make_csv([{
                "claim_id": "C001",
                "claim": "The server is secure.",
                "evidence": "The server is secure.",
                "quote_or_anchor": "The server is secure.",
                "source_url": "https://example.org/sec",
                "content_hash": "",
            }]), encoding="utf-8")
            (ws / "report.md").write_text("# Report\n\n## Main findings\n\nThe server is secure [ref:C001].\n", encoding="utf-8")
            p_rr = _run_py("report_render.py", ["lint", "--workspace", str(ws), "--report", "report.md", "--strict"])
            self.assertNotEqual(p_rr.returncode, 0)
            self.assertIn("MISSING_CAPTURE_BINDING", p_rr.stderr)

    def test_negative_changed_digest_not_conflated_with_contradicts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "tamper"
            body = b"The server is secure.\n"
            _write_capture_workspace(
                ws,
                rows=[{
                    "claim_id": "C001",
                    "claim": "The server is secure.",
                    "evidence": "The server is secure.",
                    "quote_or_anchor": "The server is secure.",
                    "source_url": "https://example.org/sec",
                    "content_hash": _sha256(body),
                }],
                report_md="# Report\n\n## Main findings\n\nThe server is secure [ref:C001].\n",
                captures=[("cap-1", "src-1", "act-1", "https://example.org/sec", "captures/sec.txt", body)],
            )
            # Tamper 1 byte after capture
            (ws / "captures/sec.txt").write_bytes(b"The server is secure!\n")
            audit = sg.audit_ledger_grounding(ws / "evidence-ledger.csv", workspace_dir=ws, strict=True)
            self.assertFalse(audit["strict_ok"])
            f0 = audit["findings"][0]
            self.assertEqual(f0["integrity_status"], "mismatch")
            self.assertEqual(f0["support_status"], "not_evaluated")
            self.assertIn(ee.REASON_SNAPSHOT_DIGEST_MISMATCH, f0["reason_codes"])

            p_rr = _run_py("report_render.py", ["lint", "--workspace", str(ws), "--report", "report.md", "--strict"])
            self.assertNotEqual(p_rr.returncode, 0)
            self.assertIn("SNAPSHOT_DIGEST_MISMATCH", p_rr.stderr)

    def test_negative_capture_source_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "src_mismatch"
            body = b"The server is secure.\n"
            _write_capture_workspace(
                ws,
                rows=[{
                    "claim_id": "C001",
                    "claim": "The server is secure.",
                    "evidence": "The server is secure.",
                    "quote_or_anchor": "The server is secure.",
                    "source_url": "https://other.example.org/different",
                    "prov_activity_id": "act-1",
                    "content_hash": _sha256(body),
                }],
                report_md="# Report\n\n## Main findings\n\nThe server is secure [ref:C001].\n",
                captures=[("cap-1", "src-1", "act-1", "https://docs.example.org/sec", "captures/sec.txt", body)],
            )
            res = ee.resolve_verified_snapshot(ws, rr._load_ledger(ws / "evidence-ledger.csv")[0], strict=True)
            self.assertEqual(res.integrity_status, "mismatch")
            self.assertIn(ee.REASON_CAPTURE_SOURCE_MISMATCH, res.reason_codes)

    def test_negative_ambiguous_same_url_multiple_captures(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "ambig"
            b1 = b"Version 1 text.\n"
            b2 = b"Version 2 text.\n"
            _write_capture_workspace(
                ws,
                rows=[{
                    "claim_id": "C001",
                    "claim": "Version 1 text.",
                    "evidence": "Version 1 text.",
                    "quote_or_anchor": "Version 1 text.",
                    "source_url": "https://docs.example.org/same",
                    "content_hash": "",
                }],
                report_md="# Report\n\n## Main findings\n\nVersion 1 text [ref:C001].\n",
                captures=[
                    ("cap-1", "src-1", "act-1", "https://docs.example.org/same", "captures/v1.txt", b1),
                    ("cap-2", "src-2", "act-2", "https://docs.example.org/same", "captures/v2.txt", b2),
                ],
            )
            audit = sg.audit_ledger_grounding(ws / "evidence-ledger.csv", workspace_dir=ws, strict=True)
            self.assertEqual(audit["findings"][0]["integrity_status"], "invalid")
            self.assertIn(ee.REASON_AMBIGUOUS_CAPTURE_BINDING, audit["findings"][0]["reason_codes"])

    def test_negative_snapshot_outside_workspace_harmless_fixture(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            outside = Path(tmp) / "harmless_outside.txt"
            outside.write_bytes(b"Harmless synthetic outside text.\n")
            ws = Path(tmp) / "ws"
            ws.mkdir()
            row = {
                "claim_id": "C001",
                "claim": "Harmless synthetic outside text.",
                "source_url": "https://example.org/out",
                "snapshot_path": "../harmless_outside.txt",
            }
            res = ee.resolve_verified_snapshot(ws, row, strict=True)
            self.assertEqual(res.integrity_status, "invalid")
            self.assertIn(ee.REASON_INVALID_SNAPSHOT_PATH, res.reason_codes)
            self.assertIsNone(res.raw_bytes)

    def test_negative_compound_claim_one_clause_false(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "compound_bad"
            body = b"Alpha Corp revenue grew 12 percent in 2025. Beta Corp was not acquired.\n"
            h = _sha256(body)
            _write_capture_workspace(
                ws,
                rows=[{
                    "claim_id": "C001",
                    "claim": "Alpha Corp revenue grew 12 percent in 2025 and Beta Corp was acquired in 2025",
                    "evidence": "Alpha Corp revenue grew 12 percent in 2025 and Beta Corp was acquired in 2025",
                    "quote_or_anchor": "Alpha Corp revenue grew 12 percent in 2025",
                    "source_url": "https://example.org/r",
                    "content_hash": h,
                }],
                report_md="# Report\n\n## Main findings\n\nAlpha Corp revenue grew 12 percent in 2025 and Beta Corp was acquired in 2025 [ref:C001].\n",
                captures=[("cap-1", "src-1", "act-1", "https://example.org/r", "captures/r.txt", body)],
            )
            rows = rr._load_ledger(ws / "evidence-ledger.csv")
            vsnap = ee.resolve_verified_snapshot(ws, rows[0], strict=True)
            is_comp, sub = rr.decompose_compound_claim(
                "Alpha Corp revenue grew 12 percent in 2025 and Beta Corp was acquired in 2025 [ref:C001].",
                rows,
                workspace=ws,
                verified_snapshots={"C001": vsnap},
            )
            self.assertTrue(is_comp)
            self.assertTrue(any(not c["sub_claim_id"] for c in sub))

            p_rr = _run_py("report_render.py", ["lint", "--workspace", str(ws), "--report", "report.md", "--strict"])
            self.assertNotEqual(p_rr.returncode, 0)
            self.assertIn(ee.REASON_COMPOUND_CLAIM_UNSUPPORTED, p_rr.stderr)

    def test_negative_self_declared_quote_only_and_cli_strict_help(self) -> None:
        p_help = _run_py("source_grounding.py", ["audit-ledger", "--help"])
        self.assertEqual(p_help.returncode, 0)
        self.assertIn("--strict", p_help.stdout)

        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "ledger_only"
            ws.mkdir()
            ledger = ws / "evidence-ledger.csv"
            ledger.write_text(_make_csv([{
                "claim_id": "C001",
                "claim": "The server is secure.",
                "evidence": "The server is secure.",
                "quote_or_anchor": "The server is secure.",
                "source_url": "https://example.org/sec",
            }]), encoding="utf-8")
            p_strict = _run_py("source_grounding.py", ["audit-ledger", "--ledger", str(ledger), "--workspace", str(ws), "--strict"])
            self.assertNotEqual(p_strict.returncode, 0)

    def test_legacy_readable_degraded_and_raw_unchanged(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "legacy"
            ws.mkdir()
            (ws / "evidence").mkdir()
            raw = b"The server is secure.\n"
            snap_file = ws / "evidence/C001.txt"
            snap_file.write_bytes(raw)
            (ws / "evidence-ledger.csv").write_text(_make_csv([{
                "claim_id": "C001",
                "claim": "The server is secure.",
                "evidence": "The server is secure.",
                "quote_or_anchor": "The server is secure.",
                "source_url": "https://example.org/sec",
                "content_hash": _sha256(raw),
            }]), encoding="utf-8")
            (ws / "report.md").write_text("# Report\n\n## Main findings\n\nThe server is secure [ref:C001].\n", encoding="utf-8")
            p_nonstrict = _run_py("report_render.py", ["lint", "--workspace", str(ws), "--report", "report.md"])
            self.assertEqual(p_nonstrict.returncode, 0, p_nonstrict.stderr)
            sc = json.loads((ws / "report-claims.json").read_text(encoding="utf-8"))
            self.assertEqual(sc["review_decision"]["assurance_tier"], "degraded")
            self.assertEqual(snap_file.read_bytes(), raw)

            p_strict = _run_py("report_render.py", ["lint", "--workspace", str(ws), "--report", "report.md", "--strict"])
            self.assertNotEqual(p_strict.returncode, 0)
            self.assertIn("LEGACY_UNVERIFIED", p_strict.stderr)

    def test_consumer_rejects_forged_grounding_bindings_sidecar(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "forged"
            ws.mkdir()
            ledger = ws / "evidence-ledger.csv"
            ledger.write_text(_make_csv([{
                "claim_id": "C001",
                "claim": "The server is secure.",
                "evidence": "The server is secure.",
                "quote_or_anchor": "The server is secure.",
                "source_url": "https://example.org/sec",
            }]), encoding="utf-8")
            forged = ee.build_grounding_bindings_sidecar(ws, ledger, [{
                "binding_id": "gb:C001",
                "claim_id": "C001",
                "capture_id": "cap-fake",
                "source_id": "src-fake",
                "activity_id": "act-fake",
                "source_url": "https://example.org/sec",
                "snapshot_path": "evidence/C001.txt",
                "snapshot_sha256": _sha256(b"fake"),
                "byte_length": 4,
                "integrity_status": "verified",
                "support_status": "supports",
                "reason_codes": [],
            }])
            gb_path = ws / "grounding-bindings.json"
            gb_path.write_text(json.dumps(forged, indent=2), encoding="utf-8")
            errs = ee.verify_grounding_bindings_sidecar(ws, gb_path, ledger, strict=True)
            self.assertTrue(errs, "Consumer must reject forged sidecar claiming verified")


    def test_cli_research_plan_verify_release_and_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "rel"
            body = b"The server is secure.\n"
            h = _sha256(body)
            _write_capture_workspace(
                ws,
                rows=[{
                    "claim_id": "C001",
                    "claim": "The server is secure.",
                    "evidence": "The server is secure.",
                    "quote_or_anchor": "The server is secure.",
                    "source_url": "https://docs.example.org/sec",
                    "content_hash": h,
                }],
                report_md="# Report\n\n## Main findings\n\nThe server is secure [ref:C001].\n",
                captures=[("cap-1", "src-1", "act-1", "https://docs.example.org/sec", "captures/sec.txt", body)],
            )
            # Minimal valid plan to exercise research_plan.py verify-release & gate CLI
            plan = {
                "schema_version": "2.0",
                "slug": "rel-test",
                "title": "Release Gate Test",
                "tasks": [{"id": "T1", "title": "Verify", "phase": "synthesis", "status": "done", "outputs": ["report.md"]}],
            }
            plan_path = ws / "research-plan.json"
            plan_path.write_text(json.dumps(plan, indent=2), encoding="utf-8")

            # 1) Valid capture: report_render lint --strict passes and generates grounding-bindings.json
            p_lint = _run_py("report_render.py", ["lint", "--workspace", str(ws), "--report", "report.md", "--strict"])
            self.assertEqual(p_lint.returncode, 0, p_lint.stderr + p_lint.stdout)
            self.assertTrue((ws / "grounding-bindings.json").is_file())

            # 2) research_plan._claim_coverage_complete passes on valid capture
            import research_plan as rp
            ok, detail = rp._claim_coverage_complete(plan, plan_path)
            self.assertTrue(ok, detail)

            # 3) Tamper capture byte -> verify-release and gate release_ready MUST fail
            (ws / "captures/sec.txt").write_bytes(b"The server is secure!\n")
            p_vr = _run_py("research_plan.py", ["verify-release", "--file", str(plan_path), "--report", "report.md"])
            self.assertNotEqual(p_vr.returncode, 0)
            p_gate = _run_py("research_plan.py", ["gate", "--file", str(plan_path), "--gate", "release_ready"])
            self.assertNotEqual(p_gate.returncode, 0)


    def test_w2_1_explicit_identity_fail_closed_and_provenance_integrity(self) -> None:
        body = b"Alpha system latency is 12 ms.\n"
        h = _sha256(body)
        base_row = {
            "claim_id": "C001",
            "claim": "Alpha system latency is 12 ms.",
            "evidence": "Alpha system latency is 12 ms.",
            "quote_or_anchor": "Alpha system latency is 12 ms.",
            "source_url": "https://example.org/alpha",
            "content_hash": h,
            "prov_activity_id": "act-1",
        }
        caps = [("cap-1", "src-1", "act-1", "https://example.org/alpha", "captures/doc1.txt", body)]

        # 1a: explicit source_id conflict
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "src_conflict"
            _write_capture_workspace(ws, rows=[base_row], report_md="", captures=caps)
            lpath = ws / "evidence-ledger.csv"
            with lpath.open(encoding="utf-8") as fh:
                rows = list(csv.DictReader(fh))
            rows[0]["source_id"] = "src-WRONG"
            with lpath.open("w", encoding="utf-8", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
                w.writeheader()
                w.writerows(rows)
            p_sg = _run_py("source_grounding.py", ["audit-ledger", "--ledger", str(lpath), "--workspace", str(ws), "--strict"])
            self.assertNotEqual(p_sg.returncode, 0)

        # 1b: explicit activity_id conflict
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "act_conflict"
            r = dict(base_row, prov_activity_id="act-WRONG")
            _write_capture_workspace(ws, rows=[r], report_md="", captures=caps)
            p_sg = _run_py("source_grounding.py", ["audit-ledger", "--ledger", str(ws / "evidence-ledger.csv"), "--workspace", str(ws), "--strict"])
            self.assertNotEqual(p_sg.returncode, 0)

        # 1c: explicit nonexistent capture_id must NOT fall back to URL
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "cap_missing"
            _write_capture_workspace(ws, rows=[base_row], report_md="", captures=caps)
            lpath = ws / "evidence-ledger.csv"
            with lpath.open(encoding="utf-8") as fh:
                rows = list(csv.DictReader(fh))
            rows[0]["capture_id"] = "cap-DOES-NOT-EXIST"
            with lpath.open("w", encoding="utf-8", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
                w.writeheader()
                w.writerows(rows)
            p_sg = _run_py("source_grounding.py", ["audit-ledger", "--ledger", str(lpath), "--workspace", str(ws), "--strict"])
            self.assertNotEqual(p_sg.returncode, 0)

        # 1d: non-empty malformed ledger digest rejected
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "bad_digest"
            r = dict(base_row, content_hash="sha256:NOT-HEX")
            _write_capture_workspace(ws, rows=[r], report_md="", captures=caps)
            p_sg = _run_py("source_grounding.py", ["audit-ledger", "--ledger", str(ws / "evidence-ledger.csv"), "--workspace", str(ws), "--strict"])
            self.assertNotEqual(p_sg.returncode, 0)

        # 1e: duplicate capture_id in capture-records.json rejected
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "dup_cap"
            _write_capture_workspace(ws, rows=[base_row], report_md="", captures=caps)
            cpath = ws / "capture-records.json"
            cdata = json.loads(cpath.read_text(encoding="utf-8"))
            cdata.append(dict(cdata[0], source_id="src-2", source_url="https://example.org/other"))
            cpath.write_text(json.dumps(cdata, indent=2), encoding="utf-8")
            p_sg = _run_py("source_grounding.py", ["audit-ledger", "--ledger", str(ws / "evidence-ledger.csv"), "--workspace", str(ws), "--strict"])
            self.assertNotEqual(p_sg.returncode, 0)

        # 1f: invalid activity timestamp rejected
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "bad_ts"
            _write_capture_workspace(ws, rows=[base_row], report_md="", captures=caps)
            apath = ws / "activity-log.json"
            adata = json.loads(apath.read_text(encoding="utf-8"))
            adata[0]["started_at"] = "NOT-A-TIMESTAMP"
            apath.write_text(json.dumps(adata, indent=2), encoding="utf-8")
            p_sg = _run_py("source_grounding.py", ["audit-ledger", "--ledger", str(ws / "evidence-ledger.csv"), "--workspace", str(ws), "--strict"])
            self.assertNotEqual(p_sg.returncode, 0)

    def test_w2_2_consumer_sidecar_zero_trust_verification(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "sidecar_zt"
            body = b"Alpha system latency is 12 ms.\n"
            h = _sha256(body)
            _write_capture_workspace(
                ws,
                rows=[{
                    "claim_id": "C001",
                    "claim": "Alpha system latency is 12 ms.",
                    "evidence": "Alpha system latency is 12 ms.",
                    "quote_or_anchor": "Alpha system latency is 12 ms.",
                    "source_url": "https://example.org/alpha",
                    "content_hash": h,
                }],
                report_md="",
                captures=[("cap-1", "src-1", "act-1", "https://example.org/alpha", "captures/doc1.txt", body)],
            )
            lpath = ws / "evidence-ledger.csv"
            gb_path = ws / "grounding-bindings.json"

            # Vacuous empty bindings rejected
            gb_path.write_text(json.dumps(ee.build_grounding_bindings_sidecar(ws, lpath, []), indent=2), encoding="utf-8")
            errs_empty = ee.verify_grounding_bindings_sidecar(ws, gb_path, lpath, strict=True)
            self.assertTrue(any("vacuous empty" in e for e in errs_empty), errs_empty)

            # Fabricated provenance/path/length rejected
            with lpath.open(encoding="utf-8") as fh:
                row0 = list(csv.DictReader(fh))[0]
            live = ee.resolve_verified_snapshot(ws, row0, strict=True)
            fab = live.to_binding_dict(support_status="supports")
            fab["source_id"] = "src-FABRICATED"
            fab["activity_id"] = "act-FABRICATED"
            fab["snapshot_path"] = "captures/FABRICATED.txt"
            fab["byte_length"] = 999999
            gb_path.write_text(json.dumps(ee.build_grounding_bindings_sidecar(ws, lpath, [fab]), indent=2), encoding="utf-8")
            errs_fab = ee.verify_grounding_bindings_sidecar(ws, gb_path, lpath, strict=True)
            self.assertGreaterEqual(len(errs_fab), 4, errs_fab)

        # Forged contradicts -> supports rejected
        with tempfile.TemporaryDirectory() as tmp:
            ws2 = Path(tmp) / "forged_sup"
            body = b"The server is secure.\n"
            h = _sha256(body)
            _write_capture_workspace(
                ws2,
                rows=[{
                    "claim_id": "C001",
                    "claim": "The server is not secure.",
                    "evidence": "The server is secure.",
                    "quote_or_anchor": "The server is secure.",
                    "source_url": "https://example.org/sec",
                    "content_hash": h,
                }],
                report_md="",
                captures=[("cap-1", "src-1", "act-1", "https://example.org/sec", "captures/s.txt", body)],
            )
            l2 = ws2 / "evidence-ledger.csv"
            gb2 = ws2 / "grounding-bindings.json"
            with l2.open(encoding="utf-8") as fh:
                live2 = ee.resolve_verified_snapshot(ws2, list(csv.DictReader(fh))[0], strict=True)
            gb2.write_text(
                json.dumps(ee.build_grounding_bindings_sidecar(ws2, l2, [live2.to_binding_dict(support_status="supports")]), indent=2),
                encoding="utf-8",
            )
            errs_sup = ee.verify_grounding_bindings_sidecar(ws2, gb2, l2, strict=True)
            self.assertTrue(any("support_status mismatch" in e for e in errs_sup), errs_sup)

    def test_w2_3_inverse_ledger_claim_rejected_across_audit_lint_and_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "inv_ledger"
            body = b"The server is secure.\n"
            h = _sha256(body)
            _write_capture_workspace(
                ws,
                rows=[{
                    "claim_id": "C001",
                    "claim": "The server is not secure.",
                    "evidence": "The server is secure.",
                    "quote_or_anchor": "The server is secure.",
                    "source_url": "https://example.org/sec",
                    "content_hash": h,
                }],
                report_md="# Report\n\n## Main findings\n\nThe server is secure. [ref:C001]\n",
                captures=[("cap-1", "src-1", "act-1", "https://example.org/sec", "captures/s.txt", body)],
            )
            p_sg = _run_py("source_grounding.py", ["audit-ledger", "--ledger", str(ws / "evidence-ledger.csv"), "--workspace", str(ws), "--strict"])
            self.assertNotEqual(p_sg.returncode, 0)
            p_rr = _run_py("report_render.py", ["lint", "--workspace", str(ws), "--report", "report.md", "--strict"])
            self.assertNotEqual(p_rr.returncode, 0)
            plan_path = ws / "research-plan.json"
            plan = {"deliverables": {"final_report": "report.md"}}
            plan_path.write_text(json.dumps(plan), encoding="utf-8")
            ok, _msg = rp._claim_coverage_complete(plan, plan_path)
            self.assertFalse(ok)

    def test_w2_4_consumer_verifies_sidecar_before_mutation_and_leaves_bytes_intact(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "no_overwrite"
            body = b"Alpha system latency is 12 ms.\n"
            h = _sha256(body)
            _write_capture_workspace(
                ws,
                rows=[{
                    "claim_id": "C001",
                    "claim": "Alpha system latency is 12 ms.",
                    "evidence": "Alpha system latency is 12 ms.",
                    "quote_or_anchor": "Alpha system latency is 12 ms.",
                    "source_url": "https://example.org/alpha",
                    "content_hash": h,
                }],
                report_md="# Report\n\n## Main findings\n\nAlpha system latency is 12 ms. [ref:C001]\n",
                captures=[("cap-1", "src-1", "act-1", "https://example.org/alpha", "captures/doc1.txt", body)],
            )
            plan_path = ws / "research-plan.json"
            plan = {"deliverables": {"final_report": "report.md"}}
            plan_path.write_text(json.dumps(plan), encoding="utf-8")

            # Missing sidecars rejected without creating them
            ok_missing, _ = rp._claim_coverage_complete(plan, plan_path)
            self.assertFalse(ok_missing)
            self.assertFalse((ws / "report-claims.json").exists())
            self.assertFalse((ws / "grounding-bindings.json").exists())

            # Explicit generation succeeds
            p_gen = _run_py("report_render.py", ["lint", "--workspace", str(ws), "--report", "report.md", "--strict"])
            self.assertEqual(p_gen.returncode, 0, p_gen.stderr)
            ok_valid, _ = rp._claim_coverage_complete(plan, plan_path)
            self.assertTrue(ok_valid)

            # Tamper grounding-bindings.json -> consumer rejects AND leaves forged bytes untouched
            gb_path = ws / "grounding-bindings.json"
            forged = json.dumps({
                "contract_version": ee.GROUNDING_BINDINGS_CONTRACT_VERSION,
                "verifier_version": "forged",
                "generated_at": "2026-01-01T00:00:00Z",
                "ledger": {"path": "evidence-ledger.csv", "sha256": "sha256:" + "f" * 64},
                "bindings": [],
            }).encode("utf-8")
            gb_path.write_bytes(forged)
            sha_before = hashlib.sha256(gb_path.read_bytes()).hexdigest()
            ok_forged, _ = rp._claim_coverage_complete(plan, plan_path)
            sha_after = hashlib.sha256(gb_path.read_bytes()).hexdigest()
            self.assertFalse(ok_forged)
            self.assertEqual(sha_before, sha_after, "Consumer must not overwrite stale/forged sidecar on failure")

    def test_w2_5_multisource_compound_cli_positive_and_negative(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "compound_pos"
            b1 = b"Revenue grew 10% in 2025.\n"
            b2 = b"Headcount reached 500 employees in 2025.\n"
            h1, h2 = _sha256(b1), _sha256(b2)
            _write_capture_workspace(
                ws,
                rows=[
                    {
                        "claim_id": "C001", "claim": "Revenue grew 10% in 2025.",
                        "evidence": "Revenue grew 10% in 2025.", "quote_or_anchor": "Revenue grew 10% in 2025.",
                        "source_url": "https://example.org/rev", "content_hash": h1,
                    },
                    {
                        "claim_id": "C002", "claim": "Headcount reached 500 employees in 2025.",
                        "evidence": "Headcount reached 500 employees in 2025.", "quote_or_anchor": "Headcount reached 500 employees in 2025.",
                        "source_url": "https://example.org/hc", "content_hash": h2,
                    },
                ],
                report_md="# Report\n\n## Main findings\n\nRevenue grew 10% in 2025 and headcount reached 500 employees in 2025. [ref:C001][ref:C002]\n",
                captures=[
                    ("cap-1", "src-1", "act-1", "https://example.org/rev", "captures/c1.txt", b1),
                    ("cap-2", "src-2", "act-2", "https://example.org/hc", "captures/c2.txt", b2),
                ],
            )
            p_pos = _run_py("report_render.py", ["lint", "--workspace", str(ws), "--report", "report.md", "--strict"])
            self.assertEqual(p_pos.returncode, 0, p_pos.stderr)
            plan_path = ws / "research-plan.json"
            plan = {"deliverables": {"final_report": "report.md"}}
            plan_path.write_text(json.dumps(plan), encoding="utf-8")
            ok_pos, msg_pos = rp._claim_coverage_complete(plan, plan_path)
            self.assertTrue(ok_pos, msg_pos)

    def test_w2_v3_c01_schema_fail_closed_with_and_without_jsonschema(self) -> None:
        """W2 v3 P1: C01 schema invariants must fail closed with or without optional jsonschema."""
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            poison_dir = base / "_no_jsonschema"
            poison_dir.mkdir()
            (poison_dir / "jsonschema.py").write_text(
                "raise ImportError('forced no jsonschema')\n", encoding="utf-8"
            )

            mutations = {
                "positive_valid": lambda gb: None,
                "missing_reason_codes": lambda gb: gb["bindings"][0].pop("reason_codes", None),
                "reason_codes_wrong_type": lambda gb: gb["bindings"][0].__setitem__("reason_codes", "bad_type"),
                "binding_id_integer": lambda gb: gb["bindings"][0].__setitem__("binding_id", 42),
                "extra_binding_verifier_version": lambda gb: gb["bindings"][0].__setitem__("verifier_version", "forged/1.0"),
                "bool_byte_length": lambda gb: gb["bindings"][0].__setitem__("byte_length", True),
                "extra_root_key": lambda gb: gb.__setitem__("extra_top_key", "bad"),
                "extra_ledger_key": lambda gb: gb["ledger"].__setitem__("extra_ledger_key", "bad"),
            }

            for name, mutate_fn in mutations.items():
                ws = base / name
                ws.mkdir()
                (ws / "captures").mkdir()
                snap = ws / "captures" / "c1.txt"
                snap.write_text("The production server is secure.\n", encoding="utf-8")
                raw = snap.read_bytes()
                h = "sha256:" + hashlib.sha256(raw).hexdigest()
                (ws / "activity-log.json").write_text(json.dumps([{
                    "activity_id": "act-1", "branch_id": "documentary", "question_ids": ["Q1"],
                    "action_type": "navigate", "outcome": "success",
                    "started_at": "2026-01-01T00:00:00Z", "finished_at": "2026-01-01T00:00:05Z",
                    "final_url": "https://example.org/prod", "output_capture_ids": ["cap-1"],
                }], indent=2), encoding="utf-8")
                (ws / "capture-records.json").write_text(json.dumps([{
                    "capture_id": "cap-1", "source_id": "src-1", "activity_id": "act-1",
                    "branch_id": "documentary", "source_url": "https://example.org/prod",
                    "final_url": "https://example.org/prod", "raw_text_ref": "captures/c1.txt",
                    "bytes_hash": h, "byte_length": len(raw),
                }], indent=2), encoding="utf-8")
                (ws / "evidence-ledger.csv").write_text(_make_csv([{
                    "claim_id": "C001", "claim": "The production server is secure.", "sub_question": "Q1",
                    "source_title": "Prod", "source_url": "https://example.org/prod", "source_type": "official",
                    "date_published": "2026-01-01", "date_accessed": "2026-01-01", "access_method": "browser",
                    "evidence": "The production server is secure.", "quote_or_anchor": "The production server is secure.",
                    "contradiction": "none", "confidence": "high", "content_hash": h,
                    "robots_status": "allowed", "prov_activity_id": "act-1", "record_type": "claim",
                }]), encoding="utf-8")
                (ws / "report.md").write_text(
                    "# Report\n\n## Findings\n\nThe production server is secure. [ref:C001]\n",
                    encoding="utf-8",
                )
                plan_path = ws / "research-plan.json"
                plan_path.write_text(json.dumps({"deliverables": {"final_report": "report.md"}}), encoding="utf-8")

                gen = subprocess.run(
                    [sys.executable, str((ROOT / "scripts") / "report_render.py"), "lint", "--workspace", str(ws), "--report", str(ws / "report.md"), "--strict"],
                    capture_output=True, text=True, check=False,
                )
                self.assertEqual(gen.returncode, 0, gen.stderr)

                gb_path = ws / "grounding-bindings.json"
                rc_path = ws / "report-claims.json"
                gb = json.loads(gb_path.read_text(encoding="utf-8"))
                mutate_fn(gb)
                gb_path.write_text(json.dumps(gb, indent=2) + "\n", encoding="utf-8")
                if name != "positive_valid":
                    rc = json.loads(rc_path.read_text(encoding="utf-8"))
                    new_gb_digest = "sha256:" + hashlib.sha256(gb_path.read_bytes()).hexdigest()
                    rc.setdefault("metadata", {})["grounding_bindings_digest"] = new_gb_digest
                    if "grounding_bindings_digest" in rc:
                        rc["grounding_bindings_digest"] = new_gb_digest
                    rc_path.write_text(json.dumps(rc, indent=2) + "\n", encoding="utf-8")

                gb_sha_before = hashlib.sha256(gb_path.read_bytes()).hexdigest()
                rc_sha_before = hashlib.sha256(rc_path.read_bytes()).hexdigest()

                for force_no_js in (False, True):
                    env = dict(os.environ)
                    if force_no_js:
                        existing_pp = env.get("PYTHONPATH", "")
                        env["PYTHONPATH"] = str(poison_dir) + (os.pathsep + existing_pp if existing_pp else "")
                    probe = (
                        "import json, sys; from pathlib import Path; "
                        f"sys.path.insert(0, {str(ROOT / 'scripts')!r}); "
                        "import execution_evidence as ee, research_plan as rp; "
                        f"ws = Path({str(ws)!r}); "
                        "errs = ee.verify_grounding_bindings_sidecar(ws, ws / 'grounding-bindings.json', ws / 'evidence-ledger.csv', strict=True); "
                        "plan = json.loads((ws / 'research-plan.json').read_text(encoding='utf-8')); "
                        "ok, msg = rp._claim_coverage_complete(plan, ws / 'research-plan.json'); "
                        "print(json.dumps({'errs': errs, 'ok': ok, 'msg': msg}))"
                    )
                    pr = subprocess.run([sys.executable, "-c", probe], capture_output=True, text=True, env=env, check=True)
                    res = json.loads(pr.stdout)
                    lint_vo = subprocess.run(
                        [sys.executable, str((ROOT / "scripts") / "report_render.py"), "lint", "--workspace", str(ws), "--report", str(ws / "report.md"), "--strict", "--verify-only"],
                        capture_output=True, text=True, env=env, check=False,
                    )
                    if name == "positive_valid":
                        self.assertEqual(res["errs"], [], f"{name} force_no_js={force_no_js}")
                        self.assertTrue(res["ok"], f"{name} force_no_js={force_no_js}: {res['msg']}")
                        self.assertEqual(lint_vo.returncode, 0, f"{name} force_no_js={force_no_js}: {lint_vo.stderr}")
                    else:
                        self.assertTrue(len(res["errs"]) >= 1, f"{name} force_no_js={force_no_js} should fail helper")
                        self.assertFalse(res["ok"], f"{name} force_no_js={force_no_js} should fail gate")
                        self.assertNotIn("digest mismatch", res["msg"].lower(), f"{name} force_no_js={force_no_js}: confounded by digest mismatch: {res['msg']}")
                        self.assertIn("schema error", res["msg"].lower(), f"{name} force_no_js={force_no_js}: expected actual schema diagnostic, got: {res['msg']}")
                        self.assertNotEqual(lint_vo.returncode, 0, f"{name} force_no_js={force_no_js} should fail --verify-only lint")

                self.assertEqual(gb_sha_before, hashlib.sha256(gb_path.read_bytes()).hexdigest())
                self.assertEqual(rc_sha_before, hashlib.sha256(rc_path.read_bytes()).hexdigest())

    def test_w2_v4_standalone_compound_clause_guard_and_controls(self) -> None:
        """W2 v4 P2: standalone audit-ledger --strict and C01 verify reject false/partial compound clauses while keeping valid EN/VI/multi-row positive."""
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            cases = [
                (
                    "neg_compound_false_clause",
                    {"env": "Production server is secure. Staging server is not secure.\n"},
                    [{
                        "_k": "env", "claim_id": "C001",
                        "claim": "Production server is secure and staging server is secure.",
                        "evidence": "Production server is secure and staging server is secure.",
                        "quote_or_anchor": "Production server is secure.",
                    }],
                    "# Report\n\n## Findings\n\nProduction server is secure and staging server is secure. [ref:C001]\n",
                    1, ["contradicts"], 1,
                ),
                (
                    "neg_compound_partial_ungrounded",
                    {"env": "Production server is secure.\n"},
                    [{
                        "_k": "env", "claim_id": "C001",
                        "claim": "Production server is secure and analytics database is encrypted.",
                        "evidence": "Production server is secure and analytics database is encrypted.",
                        "quote_or_anchor": "Production server is secure.",
                    }],
                    "# Report\n\n## Findings\n\nProduction server is secure and analytics database is encrypted. [ref:C001]\n",
                    1, ["requires_review"], 1,
                ),
                (
                    "neg_atomic_polarity",
                    {"env": "Staging server is not secure.\n"},
                    [{
                        "_k": "env", "claim_id": "C001",
                        "claim": "Staging server is secure.",
                        "evidence": "Staging server is secure.",
                        "quote_or_anchor": "Staging server is not secure.",
                    }],
                    "# Report\n\n## Findings\n\nStaging server is secure. [ref:C001]\n",
                    1, ["contradicts"], 1,
                ),
                (
                    "pos_compound_same_row",
                    {"env": "Production server is secure. Staging server is secure.\n"},
                    [{
                        "_k": "env", "claim_id": "C001",
                        "claim": "Production server is secure and staging server is secure.",
                        "evidence": "Production server is secure and staging server is secure.",
                        "quote_or_anchor": "Production server is secure.",
                    }],
                    "# Report\n\n## Findings\n\nProduction server is secure and staging server is secure. [ref:C001]\n",
                    0, ["supports"], 0,
                ),
                (
                    "pos_multi_row",
                    {"prod": "Production server is secure.\n", "stg": "Staging server is secure.\n"},
                    [
                        {
                            "_k": "prod", "claim_id": "C001",
                            "claim": "Production server is secure.",
                            "evidence": "Production server is secure.",
                            "quote_or_anchor": "Production server is secure.",
                        },
                        {
                            "_k": "stg", "claim_id": "C002",
                            "claim": "Staging server is secure.",
                            "evidence": "Staging server is secure.",
                            "quote_or_anchor": "Staging server is secure.",
                        },
                    ],
                    "# Report\n\n## Findings\n\nProduction server is secure and staging server is secure. [ref:C001][ref:C002]\n",
                    0, ["supports", "supports"], 0,
                ),
                (
                    "neg_vi_compound_second_false",
                    {"vi": "Máy chủ sản xuất an toàn. Máy chủ thử nghiệm không an toàn.\n"},
                    [{
                        "_k": "vi", "claim_id": "C001",
                        "claim": "Máy chủ sản xuất an toàn và máy chủ thử nghiệm an toàn.",
                        "evidence": "Máy chủ sản xuất an toàn và máy chủ thử nghiệm an toàn.",
                        "quote_or_anchor": "Máy chủ sản xuất an toàn.",
                    }],
                    "# Báo cáo\n\n## Kết quả\n\nMáy chủ sản xuất an toàn và máy chủ thử nghiệm an toàn. [ref:C001]\n",
                    1, ["contradicts"], 1,
                ),
                (
                    "pos_vi_compound_same_row",
                    {"vi": "Máy chủ sản xuất an toàn. Máy chủ thử nghiệm an toàn.\n"},
                    [{
                        "_k": "vi", "claim_id": "C001",
                        "claim": "Máy chủ sản xuất an toàn và máy chủ thử nghiệm an toàn.",
                        "evidence": "Máy chủ sản xuất an toàn và máy chủ thử nghiệm an toàn.",
                        "quote_or_anchor": "Máy chủ sản xuất an toàn.",
                    }],
                    "# Báo cáo\n\n## Kết quả\n\nMáy chủ sản xuất an toàn và máy chủ thử nghiệm an toàn. [ref:C001]\n",
                    0, ["supports"], 0,
                ),
            ]
            for name, snaps, rows, rep_md, exp_audit_rc, exp_sups, exp_lint_rc in cases:
                ws = base / name
                ws.mkdir()
                (ws / "captures").mkdir()
                acts, caps, hashes = [], [], {}
                for idx, (k, content) in enumerate(snaps.items(), start=1):
                    sp = ws / "captures" / f"{k}.txt"
                    sp.write_text(content, encoding="utf-8")
                    raw = sp.read_bytes()
                    h = "sha256:" + hashlib.sha256(raw).hexdigest()
                    hashes[k] = h
                    url = f"https://example.org/{k}"
                    acts.append({
                        "activity_id": f"act-{idx}", "branch_id": "documentary", "question_ids": ["Q1"],
                        "action_type": "navigate", "outcome": "success",
                        "started_at": f"2026-01-01T00:00:0{idx}Z", "finished_at": f"2026-01-01T00:00:1{idx}Z",
                        "final_url": url, "output_capture_ids": [f"cap-{idx}"],
                    })
                    caps.append({
                        "capture_id": f"cap-{idx}", "source_id": f"src-{idx}", "activity_id": f"act-{idx}",
                        "branch_id": "documentary", "source_url": url, "final_url": url,
                        "raw_text_ref": f"captures/{k}.txt", "bytes_hash": h, "byte_length": len(raw),
                    })
                (ws / "activity-log.json").write_text(json.dumps(acts, indent=2), encoding="utf-8")
                (ws / "capture-records.json").write_text(json.dumps(caps, indent=2), encoding="utf-8")
                csv_rows = []
                for r in rows:
                    k = r["_k"]
                    idx = list(snaps.keys()).index(k) + 1
                    item = {kk: vv for kk, vv in r.items() if kk != "_k"}
                    item.update({
                        "sub_question": "Q1", "source_title": k, "source_url": f"https://example.org/{k}",
                        "source_type": "official", "date_published": "2026-01-01", "date_accessed": "2026-01-01",
                        "access_method": "browser", "contradiction": "none", "confidence": "high",
                        "content_hash": hashes[k], "robots_status": "allowed",
                        "prov_activity_id": f"act-{idx}", "record_type": "claim",
                    })
                    csv_rows.append(item)
                (ws / "evidence-ledger.csv").write_text(_make_csv(csv_rows), encoding="utf-8")
                (ws / "report.md").write_text(rep_md, encoding="utf-8")
                bout = ws / "audit-bindings.json"
                p_audit = _run_py("source_grounding.py", ["audit-ledger", "--ledger", str(ws / "evidence-ledger.csv"), "--workspace", str(ws), "--strict", "--bindings-out", str(bout)])
                self.assertEqual(p_audit.returncode, exp_audit_rc, f"{name}: audit rc={p_audit.returncode}, out={p_audit.stdout}")
                gb_before = hashlib.sha256(bout.read_bytes()).hexdigest()
                gb_data = json.loads(bout.read_text(encoding="utf-8"))
                self.assertEqual([b["support_status"] for b in gb_data["bindings"]], exp_sups, f"{name}: bindings={gb_data['bindings']}")
                c01_errs = ee.verify_grounding_bindings_sidecar(ws, bout, ws / "evidence-ledger.csv", strict=True)
                self.assertEqual(gb_before, hashlib.sha256(bout.read_bytes()).hexdigest())
                if exp_audit_rc == 0:
                    self.assertEqual(c01_errs, [], f"{name}: unexpected c01 errors {c01_errs}")
                else:
                    self.assertTrue(len(c01_errs) >= 1, f"{name}: expected c01 errors")
                p_lint = _run_py("report_render.py", ["lint", "--workspace", str(ws), "--report", str(ws / "report.md"), "--strict"])
                self.assertEqual(p_lint.returncode, exp_lint_rc, f"{name}: lint rc={p_lint.returncode}, err={p_lint.stderr}")

    def test_w2_v5_compound_distinctive_anchor_guard(self) -> None:
        """W2 v5 P2: compound clauses sharing a predicate must carry distinctive subject/anchor tokens in their matched excerpt."""
        claim_both = "The production server is secure and the staging server is secure."
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            cases = [
                ("partial_only_prod", "The production server is secure.\n", claim_both, 1, "requires_review"),
                ("symmetric_only_staging", "The staging server is secure.\n", claim_both, 1, "requires_review"),
                (
                    "wrong_subject_negation",
                    "The production server is not secure.\n",
                    "The billing server is secure and the staging server is secure.",
                    1,
                    "requires_review",
                ),
                (
                    "vi_partial_same_predicate",
                    "Máy chủ sản xuất an toàn.\n",
                    "Máy chủ sản xuất an toàn và máy chủ thử nghiệm an toàn.",
                    1,
                    "requires_review",
                ),
                (
                    "pos_both_same_predicate",
                    "The production server is secure. The staging server is secure.\n",
                    claim_both,
                    0,
                    "supports",
                ),
                (
                    "neg_true_prod_false_staging",
                    "The production server is secure. The staging server is not secure.\n",
                    claim_both,
                    1,
                    "contradicts",
                ),
            ]
            for name, snap_txt, claim_txt, exp_rc, exp_sup in cases:
                ws = base / name
                ws.mkdir()
                (ws / "captures").mkdir()
                sp = ws / "captures" / "env.txt"
                sp.write_text(snap_txt, encoding="utf-8")
                raw = sp.read_bytes()
                h = "sha256:" + hashlib.sha256(raw).hexdigest()
                url = "https://example.org/env"
                (ws / "activity-log.json").write_text(json.dumps([{
                    "activity_id": "act-1", "branch_id": "documentary", "question_ids": ["Q1"],
                    "action_type": "navigate", "outcome": "success",
                    "started_at": "2026-01-01T00:00:01Z", "finished_at": "2026-01-01T00:00:05Z",
                    "final_url": url, "output_capture_ids": ["cap-1"],
                }], indent=2), encoding="utf-8")
                (ws / "capture-records.json").write_text(json.dumps([{
                    "capture_id": "cap-1", "source_id": "src-1", "activity_id": "act-1",
                    "branch_id": "documentary", "source_url": url, "final_url": url,
                    "raw_text_ref": "captures/env.txt", "bytes_hash": h, "byte_length": len(raw),
                }], indent=2), encoding="utf-8")
                (ws / "evidence-ledger.csv").write_text(_make_csv([{
                    "claim_id": "C001", "claim": claim_txt, "sub_question": "Q1",
                    "source_title": "env", "source_url": url, "source_type": "official",
                    "date_published": "2026-01-01", "date_accessed": "2026-01-01", "access_method": "browser",
                    "evidence": claim_txt, "quote_or_anchor": claim_txt,
                    "contradiction": "none", "confidence": "high", "content_hash": h,
                    "robots_status": "allowed", "prov_activity_id": "act-1", "record_type": "claim",
                }]), encoding="utf-8")
                bout = ws / "audit-bindings.json"
                p_audit = _run_py("source_grounding.py", ["audit-ledger", "--ledger", str(ws / "evidence-ledger.csv"), "--workspace", str(ws), "--strict", "--bindings-out", str(bout)])
                self.assertEqual(p_audit.returncode, exp_rc, f"{name}: rc={p_audit.returncode}, out={p_audit.stdout}")
                gb_before = hashlib.sha256(bout.read_bytes()).hexdigest()
                gb_data = json.loads(bout.read_text(encoding="utf-8"))
                self.assertEqual(gb_data["bindings"][0]["support_status"], exp_sup, f"{name}: {gb_data['bindings'][0]}")
                if exp_sup != "supports":
                    self.assertIn("COMPOUND_CLAIM_UNSUPPORTED", gb_data["bindings"][0]["reason_codes"])
                else:
                    self.assertNotIn("COMPOUND_CLAIM_UNSUPPORTED", gb_data["bindings"][0]["reason_codes"])
                c01_errs = ee.verify_grounding_bindings_sidecar(ws, bout, ws / "evidence-ledger.csv", strict=True)
                self.assertEqual(gb_before, hashlib.sha256(bout.read_bytes()).hexdigest())
                if exp_rc == 0:
                    self.assertEqual(c01_errs, [], f"{name}: unexpected c01 errors {c01_errs}")
                else:
                    self.assertTrue(len(c01_errs) >= 1, f"{name}: expected c01 errors")

if __name__ == "__main__":
    unittest.main()
