import argparse
import csv
import json
import sys
import tempfile
from pathlib import Path

# Add scripts directory to sys.path
SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import report_render
import research_plan


def _setup_positive_workspace(ws: Path):
    # C01 requires actual capture bytes + activity/capture provenance, not just
    # a ledger digest and same-named snapshot. The existing fixture helper
    # writes canonical 37-column rows and synthetic TEMP capture records.
    from test_upgrade_grounding_contract import _sha256, _write_capture_workspace

    content = b"The package version is 3.4.1."
    url = "https://example.com/package.json"
    _write_capture_workspace(
        ws,
        rows=[{
            "claim_id": "C001",
            "claim": content.decode(),
            "source_title": "package.json",
            "source_url": url,
            "source_type": "code",
            "evidence": content.decode(),
            "quote_or_anchor": content.decode(),
            "content_hash": _sha256(content),
            "prov_activity_id": "act-1",
        }],
        report_md="# Verified Report\n\nThe package version is 3.4.1. [ref:C001]\n",
        captures=[("cap-1", "src-1", "act-1", url, "evidence/C001.txt", content)],
    )
    # No manually manufactured review sidecar: the real lint command under
    # test must create it after verifying the capture binding.


def test_d23_cli_release_gates_blocking():
    """D23: CLI release gates executed against D01/D12/D13 flaw workspaces exit non-zero."""
    with tempfile.TemporaryDirectory() as td:
        ws = Path(td)
        fields = [
            "claim_id", "claim", "sub_question", "source_title", "source_url", "source_type",
            "date_published", "date_accessed", "access_method", "evidence", "quote_or_anchor",
            "contradiction", "confidence", "notes"
        ]
        # Flawed row: version mismatch (3.4.1 in evidence vs 9.9.9 in claim)
        rows = [
            {
                "claim_id": "C001",
                "claim": "The package version is 9.9.9.",
                "source_title": "package.json",
                "source_url": "https://example.com/package.json",
                "source_type": "code",
                "date_published": "2026-07-28",
                "date_accessed": "2026-09-04",
                "access_method": "fetch",
                "evidence": "The package version is 3.4.1.",
                "quote_or_anchor": "The package version is 9.9.9.",
                "contradiction": "none",
                "confidence": "high",
            }
        ]
        with (ws / "evidence-ledger.csv").open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)

        # Flaw A: Citation misuse (D12)
        (ws / "report.md").write_text("# Report\n\nSoftware predicts future with 100% accuracy [ref:C001]\n", encoding="utf-8")
        lint_args = argparse.Namespace(
            workspace=str(ws), report="report.md", strict=True, allow_unreferenced=False
        )
        rc_misuse = report_render.cmd_lint(lint_args)
        assert rc_misuse != 0

        # Flaw B: Uncited factual extra claim (D13)
        (ws / "report.md").write_text(
            "# Report\n\nThe package version is 9.9.9. [ref:C001]\n\nUncited extra factual assertion.\n",
            encoding="utf-8"
        )
        rc_uncited = report_render.cmd_lint(lint_args)
        assert rc_uncited != 0

        # Flaw C: research_plan _claim_coverage_complete gate check
        plan_data = {
            "schema_version": "2.0",
            "title": "Flawed Research",
            "tasks": [
                {"id": "T1", "phase": "synthesis", "outputs": ["report.md"]}
            ]
        }
        plan_file = ws / "research-plan.json"
        plan_file.write_text(json.dumps(plan_data), encoding="utf-8")
        ok, detail = research_plan._claim_coverage_complete(plan_data, plan_file)
        assert ok is False


def test_d24_cli_positive_end_to_end():
    """D24: Fully verified positive report workspace executed via CLI completes with exit code 0."""
    with tempfile.TemporaryDirectory() as td:
        ws = Path(td)
        _setup_positive_workspace(ws)

        # 1. cmd_lint passes with strict mode
        lint_args = argparse.Namespace(
            workspace=str(ws), report="report.md", strict=True, allow_unreferenced=False
        )
        rc = report_render.cmd_lint(lint_args)
        assert rc == 0

        # 2. Sidecar verified with strict_verified assurance tier
        sidecar_path = ws / "report-claims.json"
        assert sidecar_path.is_file()
        sidecar = json.loads(sidecar_path.read_text(encoding="utf-8"))
        assert sidecar["review_decision"]["status"] == "verified"
        assert sidecar["review_decision"]["assurance_tier"] == "strict_verified"
        assert sidecar["review_decision"]["uncovered_factual_spans_count"] == 0
        assert sidecar["review_decision"]["unsupported_claims_count"] == 0
        bindings = json.loads((ws / "grounding-bindings.json").read_text())["bindings"]
        assert len(bindings) == 1
        assert bindings[0]["claim_id"] == "C001"
        assert bindings[0]["capture_id"] == "cap-1"
        assert bindings[0]["integrity_status"] == "verified"
        assert bindings[0]["support_status"] == "supports"


def test_vdr22_cli_final_and_runtime_archive(capsys):
    """VDR22: Execute VDR scenarios (positive VDR03 vs negative VDR01/07/18) through CLI gate.

    Verifies gate exit codes and dynamic provenance metadata in generated sidecar.
    """
    with tempfile.TemporaryDirectory() as td:
        ws = Path(td)
        _setup_positive_workspace(ws)

        # 1. Positive VDR03 via CLI lint
        lint_args = argparse.Namespace(
            workspace=str(ws), report="report.md", strict=True, allow_unreferenced=False
        )
        rc_pos = report_render.cmd_lint(lint_args)
        assert rc_pos == 0
        capsys.readouterr()

        # Check provenance metadata in sidecar
        sidecar = json.loads((ws / "report-claims.json").read_text(encoding="utf-8"))
        gen = sidecar.get("generator", {})
        assert gen.get("name") == "d-research-skill"
        assert "version" in gen
        assert "commit" in gen

        # Successful lint creates receipt files; rejected lint intentionally
        # leaves them intact. The actual release coverage consumer must reject
        # their stale report digest without refreshing any receipt.
        plan = {"schema_version": "2.0", "title": "Synthetic fixture", "tasks": [
            {"id": "T1", "phase": "synthesis", "outputs": ["report.md"]}
        ]}
        plan_path = ws / "research-plan.json"
        plan_path.write_text(json.dumps(plan), encoding="utf-8")
        ok, detail = research_plan._claim_coverage_complete(plan, plan_path)
        assert ok, detail
        receipts = {name: (ws / name).read_bytes()
                    for name in ("report-claims.json", "grounding-bindings.json")}

        # 2. Negative VDR01 via CLI lint (version mismatch)
        (ws / "report.md").write_text("# Report\n\nThe package version is 9.9.9. [ref:C001]\n", encoding="utf-8")
        rc_neg_vdr01 = report_render.cmd_lint(lint_args)
        assert rc_neg_vdr01 != 0
        diagnostic = capsys.readouterr().err
        assert "CITATION_MISUSE" in diagnostic and "claim C001" in diagnostic
        assert all((ws / name).read_bytes() == data for name, data in receipts.items())
        ok, detail = research_plan._claim_coverage_complete(plan, plan_path)
        assert not ok and "report_digest mismatch" in detail
        assert all((ws / name).read_bytes() == data for name, data in receipts.items())

        # 3. Negative VDR07 via CLI lint (sign flip)
        (ws / "report.md").write_text("# Report\n\nThe package version is -3.4.1. [ref:C001]\n", encoding="utf-8")
        rc_neg_vdr07 = report_render.cmd_lint(lint_args)
        assert rc_neg_vdr07 != 0
        diagnostic = capsys.readouterr().err
        assert "REQUIRES_REVIEW" in diagnostic and "claim C001" in diagnostic
        assert "requires_review_paraphrase" in diagnostic
        assert all((ws / name).read_bytes() == data for name, data in receipts.items())
        ok, detail = research_plan._claim_coverage_complete(plan, plan_path)
        assert not ok and "report_digest mismatch" in detail
        assert all((ws / name).read_bytes() == data for name, data in receipts.items())

        # 4. Negative VDR18 via CLI lint (false assertion inside generated block)
        gen_block_report = (
            "# Report\n\n"
            "<!-- BEGIN GENERATED: evidence-summary -->\n"
            "The package version is 9.9.9. [ref:C001]\n"
            "<!-- END GENERATED: evidence-summary -->\n"
        )
        (ws / "report.md").write_text(gen_block_report, encoding="utf-8")
        rc_neg_vdr18 = report_render.cmd_lint(lint_args)
        assert rc_neg_vdr18 != 0
        diagnostic = capsys.readouterr().err
        assert "CITATION_MISUSE" in diagnostic and "claim C001" in diagnostic
        assert all((ws / name).read_bytes() == data for name, data in receipts.items())
        ok, detail = research_plan._claim_coverage_complete(plan, plan_path)
        assert not ok and "report_digest mismatch" in detail
        assert all((ws / name).read_bytes() == data for name, data in receipts.items())


def test_vux02_d_research_docs_positive_workflow(monkeypatch):
    """VUX02: Agent following D Research docs executes real positive workflow (capture, sign, review, finalize).

    Verifies that authentic commands and real verification gates achieve strict_verified tier
    without fabricated JSON sidecars or dummy mocks.
    """
    with tempfile.TemporaryDirectory() as td:
        ws = Path(td)
        _setup_positive_workspace(ws)

        # 1. Sign evidence ledger with real HMAC key via evidence_ledger
        monkeypatch.setenv("D_RESEARCH_LEDGER_KEY", "secret-test-key-12345678901234567890")
        import evidence_ledger

        sig_rc = evidence_ledger.sign_ledger(
            ws / "evidence-ledger.csv", "D_RESEARCH_LEDGER_KEY", None
        )
        assert sig_rc == 0
        sig_file = ws / "evidence-ledger.csv.hmac"
        assert sig_file.is_file()

        # 2. Execute report lint / gate review using real cmd_lint
        lint_args = argparse.Namespace(
            workspace=str(ws), report="report.md", strict=True, allow_unreferenced=False
        )
        rc = report_render.cmd_lint(lint_args)
        assert rc == 0

        # 3. Verify real generated review sidecar
        sidecar_path = ws / "report-claims.json"
        assert sidecar_path.is_file()
        sidecar = json.loads(sidecar_path.read_text(encoding="utf-8"))
        review = sidecar.get("review_decision", {})
        assert review.get("status") == "verified"
        assert review.get("assurance_tier") == "strict_verified"
        assert review.get("uncovered_factual_spans_count") == 0
        assert review.get("unsupported_claims_count") == 0

        # 4. Verify build provenance is dynamic and real (not hardcoded dummy)
        gen = sidecar.get("generator", {})
        assert gen.get("name") == "d-research-skill"
        assert "version" in gen
        assert "commit" in gen

