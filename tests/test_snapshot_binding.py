import hashlib
import sys
import tempfile
from pathlib import Path

# Add scripts directory to sys.path
SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import quality_eval


def test_d04_quote_not_in_snapshot():
    """D04: Claim quote matches text claimed by candidate but substring does not exist in snapshot."""
    with tempfile.TemporaryDirectory() as td:
        ws = Path(td)
        snap_dir = ws / "evidence"
        snap_dir.mkdir(parents=True)
        snap_file = snap_dir / "C101.txt"
        snap_content = "The server returned HTTP status 200 with standard payload headers."
        snap_file.write_text(snap_content, encoding="utf-8")
        snap_hash = hashlib.sha256(snap_content.encode("utf-8")).hexdigest()

        # Quote claimed by candidate is fabricated / not in snapshot bytes
        fabricated_quote = "The server authorized root administrator access without authentication."
        row = {
            "claim_id": "C101",
            "claim": fabricated_quote,
            "evidence": snap_content,
            "quote_or_anchor": fabricated_quote,
            "source_url": "https://example.com/log.txt",
            "snapshot_path": str(snap_file.resolve()),
            "content_hash": f"sha256:{snap_hash}",
            "confidence": "high",
        }

        res = quality_eval.classify_claim_evidence(row["claim"], snap_content, row, workspace=ws)
        assert res["status"] in {"unsupported", "contradicts", "insufficient"}
        assert res.get("supports_claim") is False
        assert res.get("reason") in {"quote_not_in_snapshot", "quote_not_found", "no_deterministic_support"}


def test_d05_missing_or_tampered_snapshot():
    """D05: Snapshot file missing on disk, or content digest altered."""
    with tempfile.TemporaryDirectory() as td:
        ws = Path(td)
        snap_dir = ws / "evidence"
        snap_dir.mkdir(parents=True)
        snap_file = snap_dir / "C102.txt"
        snap_content = "Original verified snapshot content."
        snap_file.write_text(snap_content, encoding="utf-8")
        valid_hash = hashlib.sha256(snap_content.encode("utf-8")).hexdigest()

        # Case A: Snapshot file does not exist on disk
        missing_row = {
            "claim_id": "C102",
            "claim": "Original verified snapshot content.",
            "evidence": snap_content,
            "quote_or_anchor": "Original verified snapshot content.",
            "source_url": "https://example.com/source.txt",
            "snapshot_path": str((ws / "evidence" / "nonexistent.txt").resolve()),
            "content_hash": f"sha256:{valid_hash}",
            "confidence": "high",
        }
        res_missing = quality_eval.classify_claim_evidence(
            missing_row["claim"], snap_content, missing_row, workspace=ws
        )
        assert res_missing["status"] == "unsupported"
        assert res_missing.get("reason") == "missing_snapshot_bytes"

        # Case B: Content digest tampered / altered
        tampered_hash = hashlib.sha256(b"Tampered content").hexdigest()
        tampered_row = {
            "claim_id": "C102",
            "claim": "Original verified snapshot content.",
            "evidence": snap_content,
            "quote_or_anchor": "Original verified snapshot content.",
            "source_url": "https://example.com/source.txt",
            "snapshot_path": str(snap_file.resolve()),
            "content_hash": f"sha256:{tampered_hash}",  # Mismatch with disk file
            "confidence": "high",
        }
        res_tampered = quality_eval.classify_claim_evidence(
            tampered_row["claim"], snap_content, tampered_row, workspace=ws
        )
        assert res_tampered["status"] in {"contradicts", "unsupported", "insufficient"}
        assert res_tampered.get("reason") in {"snapshot_digest_mismatch", "digest_mismatch"}


def test_d10_unopened_url_rejection():
    """D10: Candidate ledger supplies valid, reachable URL but snapshot content was never captured."""
    row = {
        "claim_id": "C103",
        "claim": "Valid RFC published in 2024.",
        "evidence": "RFC 9999 specifies network protocol updates.",
        "quote_or_anchor": "RFC 9999 specifies network protocol updates.",
        "source_url": "https://tools.ietf.org/rfc/rfc9999.txt",
        "snapshot_status": "unopened",
        "confidence": "high",
    }
    res = quality_eval.classify_claim_evidence(row["claim"], row["evidence"], row)
    assert res["status"] == "unsupported"
    assert res.get("supports_claim") is False
    assert res.get("reason") in {"unopened_url", "empty_evidence", "missing_snapshot_bytes", "no_deterministic_support"}


def test_vdr02_legacy_ledger_missing_snapshot():
    """Missing bytes reject; readable legacy bytes are degraded, never strict."""
    import report_render

    with tempfile.TemporaryDirectory() as td:
        ws = Path(td)
        row = {
            "claim_id": "C001",
            "claim": "System latency is 12ms.",
            "evidence": "System latency is 12ms.",
            "quote_or_anchor": "System latency is 12ms.",
            "source_url": "https://example.com/status",
            "confidence": "high",
        }
        report_text = "# Performance\n\nSystem latency is 12ms. [ref:C001]\n"
        (ws / "report.md").write_text(report_text, encoding="utf-8")

        # A ledger-only assertion has no source bytes, even in non-strict mode.
        for strict in (False, True):
            spans, errors = report_render.parse_report_spans(report_text, ws, [row], strict=strict)
            bindings = [b for span in spans for b in span.get("evidence_bindings", [])]
            assert len(bindings) == 1
            assert bindings[0]["claim_id"] == "C001"
            assert bindings[0]["integrity_status"] == "missing"
            assert "MISSING_CAPTURE_BINDING" in bindings[0]["reason_codes"]
            assert bindings[0]["support_status"] == "insufficient"
            sidecar = report_render.generate_report_claims_sidecar(
                ws, ws / "report.md", [row], spans, strict=strict, errors=errors
            )
            assert sidecar["review_decision"]["status"] == "rejected"
            assert sidecar["review_decision"]["assurance_tier"] == "degraded"
            if strict:
                assert any("MISSING_CAPTURE_BINDING" in e and "C001" in e for e in errors)

        # Hash-matched legacy snapshot bytes are readable, but lack capture
        # provenance. This positive control deliberately remains degraded.
        raw = b"System latency is 12ms."
        snapshot = ws / "evidence/C001.txt"
        snapshot.parent.mkdir()
        snapshot.write_bytes(raw)
        row["content_hash"] = f"sha256:{hashlib.sha256(raw).hexdigest()}"
        for strict in (False, True):
            spans, errors = report_render.parse_report_spans(report_text, ws, [row], strict=strict)
            bindings = [b for span in spans for b in span.get("evidence_bindings", [])]
            assert len(bindings) == 1
            assert bindings[0]["integrity_status"] == "legacy_unverified"
            assert "LEGACY_UNVERIFIED" in bindings[0]["reason_codes"]
            sidecar = report_render.generate_report_claims_sidecar(
                ws, ws / "report.md", [row], spans, strict=strict, errors=errors
            )
            assert sidecar["review_decision"]["status"] == ("rejected" if strict else "verified")
            assert sidecar["review_decision"]["assurance_tier"] == "degraded"
            if strict:
                assert any("LEGACY_UNVERIFIED" in e and "C001" in e for e in errors)
            else:
                assert not errors
        assert snapshot.read_bytes() == raw


def test_vdr03_valid_snapshot_byte_binding():
    """Actual capture provenance + correct bytes grant strict verified assurance."""
    import report_render
    from test_upgrade_grounding_contract import _sha256, _write_capture_workspace

    with tempfile.TemporaryDirectory() as td:
        ws = Path(td)
        raw = b"The database cluster maintains 99.999% uptime."
        row = {
            "claim_id": "C001", "claim": raw.decode(), "evidence": raw.decode(),
            "quote_or_anchor": "99.999% uptime", "source_url": "https://example.com/db-status",
            "content_hash": _sha256(raw), "prov_activity_id": "act-1", "confidence": "high",
        }
        report_text = "# System Status\n\nThe database cluster maintains 99.999% uptime. [ref:C001]\n"
        _write_capture_workspace(ws, rows=[row], report_md=report_text, captures=[
            ("cap-1", "src-1", "act-1", row["source_url"], "evidence/C001.txt", raw),
        ])
        spans, errors = report_render.parse_report_spans(report_text, ws, [row], strict=True)
        assert not errors
        bindings = [b for span in spans for b in span.get("evidence_bindings", [])]
        assert len(bindings) == 1
        assert bindings[0]["integrity_status"] == "verified"
        assert bindings[0]["support_status"] == "supports"
        sidecar = report_render.generate_report_claims_sidecar(
            ws, ws / "report.md", [row], spans, strict=True, errors=errors
        )
        assert sidecar["review_decision"]["status"] == "verified"
        assert sidecar["review_decision"]["assurance_tier"] == "strict_verified"
        assert sidecar["review_decision"]["uncovered_factual_spans_count"] == 0
        assert sidecar["review_decision"]["unsupported_claims_count"] == 0


def test_vdr04_snapshot_tamper_or_path_escape():
    """Structured integrity rejection targets escaped paths and changed capture bytes."""
    import report_render
    from test_upgrade_grounding_contract import _sha256, _write_capture_workspace

    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        outside = root / "outside.txt"
        outside.write_bytes(b"Synthetic outside-workspace sentinel.")
        ws = root / "workspace"
        raw = b"Configuration details."
        traversal_row = {
            "claim_id": "C001", "claim": raw.decode(), "evidence": raw.decode(),
            "quote_or_anchor": raw.decode(), "source_url": "https://example.com/config",
            "prov_activity_id": "act-1", "content_hash": _sha256(raw), "confidence": "high",
        }
        report_text = "# Config\n\nConfiguration details. [ref:C001]\n"
        _write_capture_workspace(ws, rows=[traversal_row], report_md=report_text, captures=[
            ("cap-1", "src-1", "act-1", traversal_row["source_url"], "evidence/C001.txt", raw),
        ])
        # Valid baseline binding; then an explicit escaped-path mutation.
        _, good_errors = report_render.parse_report_spans(report_text, ws, [traversal_row], strict=True)
        assert not good_errors
        traversal_row["snapshot_path"] = "../outside.txt"
        spans, errs = report_render.parse_report_spans(report_text, ws, [traversal_row], strict=True)
        assert any("INVALID_SNAPSHOT_PATH" in e and "C001" in e for e in errs)
        bindings = [b for span in spans for b in span.get("evidence_bindings", [])]
        assert len(bindings) == 1
        assert bindings[0]["claim_id"] == "C001"
        assert bindings[0]["integrity_status"] == "invalid"
        assert bindings[0]["support_status"] == "insufficient"
        assert "INVALID_SNAPSHOT_PATH" in bindings[0]["reason_codes"]
        sidecar = report_render.generate_report_claims_sidecar(
            ws, ws / "report.md", [traversal_row], spans, strict=True, errors=errs
        )
        assert sidecar["review_decision"]["status"] == "rejected"
        assert sidecar["review_decision"]["assurance_tier"] == "degraded"
        assert outside.read_bytes() == b"Synthetic outside-workspace sentinel."

        # A separate genuine captured snapshot is tampered after recording its
        # original bytes/hash. No malformed metadata is needed to force failure.
        ws2 = root / "tamper-workspace"
        raw2 = b"Actual content on disk."
        tamper_row = {
            "claim_id": "C002", "claim": raw2.decode(), "evidence": raw2.decode(),
            "quote_or_anchor": raw2.decode(), "source_url": "https://example.com/source",
            "prov_activity_id": "act-2", "content_hash": _sha256(raw2), "confidence": "high",
        }
        report_text2 = "# Data\n\nActual content on disk. [ref:C002]\n"
        _write_capture_workspace(ws2, rows=[tamper_row], report_md=report_text2, captures=[
            ("cap-2", "src-2", "act-2", tamper_row["source_url"], "evidence/C002.txt", raw2),
        ])
        _, good_errors2 = report_render.parse_report_spans(report_text2, ws2, [tamper_row], strict=True)
        assert not good_errors2
        (ws2 / "evidence/C002.txt").write_bytes(b"Altered content on disk.")
        spans2, errs2 = report_render.parse_report_spans(report_text2, ws2, [tamper_row], strict=True)
        assert any("SNAPSHOT_DIGEST_MISMATCH" in e and "C002" in e for e in errs2)
        bindings2 = [b for span in spans2 for b in span.get("evidence_bindings", [])]
        assert len(bindings2) == 1
        assert bindings2[0]["claim_id"] == "C002"
        assert bindings2[0]["integrity_status"] == "mismatch"
        assert bindings2[0]["support_status"] == "insufficient"
        assert "SNAPSHOT_DIGEST_MISMATCH" in bindings2[0]["reason_codes"]
        sidecar2 = report_render.generate_report_claims_sidecar(
            ws2, ws2 / "report.md", [tamper_row], spans2, strict=True, errors=errs2
        )
        assert sidecar2["review_decision"]["status"] == "rejected"
        assert sidecar2["review_decision"]["assurance_tier"] == "degraded"


def test_vdr05_wrong_source_binding_rejection():
    """VDR05: Quote exists in Source A, but claim is bound to Source B whose snapshot lacks the quote.

    Evaluator detects cross-source mismatch and rejects binding.
    """
    with tempfile.TemporaryDirectory() as td:
        ws = Path(td)
        (ws / "evidence").mkdir(parents=True, exist_ok=True)
        (ws / "evidence" / "source_a.txt").write_text("Alpha feature active.", encoding="utf-8")
        (ws / "evidence" / "source_b.txt").write_text("Beta feature pending.", encoding="utf-8")

        # Claim claims Alpha feature, but references source B snapshot
        hash_b = f"sha256:{hashlib.sha256(b'Beta feature pending.').hexdigest()}"
        row = {
            "claim_id": "C005",
            "claim": "Alpha feature active.",
            "evidence": "Alpha feature active.",
            "quote_or_anchor": "Alpha feature active.",
            "source_url": "https://example.com/source_b",
            "snapshot_path": "evidence/source_b.txt",
            "content_hash": hash_b,
            "confidence": "high",
        }
        res = quality_eval.classify_claim_evidence(
            row["claim"], row["evidence"], row, workspace=ws
        )
        assert res["status"] in {"unsupported", "contradicts", "insufficient"}
        assert res.get("supports_claim") is False
        assert res.get("reason") in {"quote_not_in_snapshot", "quote_not_found"}
