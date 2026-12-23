#!/usr/bin/env python3
"""Final report generator for research workspaces.

Takes a research workspace (plan + evidence ledger + optional screening log)
and produces a structured Markdown report with citations. Depends on
citation_render.py for style rendering and evidence_ledger.py for validation.

Subcommands
-----------
* ``init``        - write report.draft.md skeleton from template + plan
* ``render``      - produce final report.md from workspace artifacts
* ``to-pdf``      - convert markdown to PDF via pandoc
* ``to-docx``     - convert markdown to DOCX via pandoc
* ``to-html``     - convert markdown to HTML via pandoc
* ``list-styles`` - list available CSL citation styles
* ``lint``        - check workspace for missing/unused claims
* ``self-test``   - run offline self-tests with synthetic workspace

Pandoc export commands soft-fail with a helpful message if pandoc is missing.
"""
from __future__ import annotations

from source_grounding import assess_source_context, detect_context_refutation as _detect_context_refutation

import argparse
import csv
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from content_sanitize import redact_secrets

import hashlib

try:
    import jsonschema
except ImportError:
    jsonschema = None

try:
    from quality_eval import (
        classify_claim_evidence,
        _normalize_text,
        _extract_versions,
        _extract_percentages,
        _extract_quantities,
        _extract_years,
        _NEGATION_RE,
    )
except ImportError:
    classify_claim_evidence = None

    def _normalize_text(s: str) -> str:
        return re.sub(r"\s+", " ", str(s or "").strip().lower())

    def _extract_versions(s: str) -> set[str]:
        return set(re.findall(r"\b\d+\.\d+(?:\.\d+)?\b", str(s or "")))

    def _extract_percentages(s: str) -> set[str]:
        return set(re.findall(r"\b\d+(?:\.\d+)?%", str(s or "")))

    def _extract_quantities(s: str) -> dict[str, Any]:
        return {}

    def _extract_years(s: str) -> set[str]:
        return set(re.findall(r"\b(?:19\d\d|20\d\d)\b", str(s or "")))

    _NEGATION_RE = re.compile(r"\b(?:not|never|no|none|neither|cannot|refute|contradict)\b", re.I)

_STOP_WORDS = frozenset({
    "the", "a", "an", "is", "are", "was", "were", "has", "have", "been",
    "with", "from", "and", "for", "about", "which", "whose", "their", "its",
    "that", "this", "these", "those", "to", "in", "on", "at", "by", "it",
    "của", "và", "là", "trong", "được", "có", "với", "cho", "này", "đó",
})


def _normalize_tokens(text: str) -> str:
    """Normalize text while strictly preserving mathematical signs (+/-), decimals, percentages, units, inequalities."""
    if not text:
        return ""
    s = re.sub(r"\s+", " ", str(text).strip().lower())
    # Normalize signs attached to numbers: "+ 5" -> "+5", "- 5" -> "-5"
    s = re.sub(r"([+-])\s+(\d)", r"\1\2", s)
    # Remove clause punctuation: , ; : ! ? " ' ` ( ) [ ] { } ~
    s = re.sub(r"[\"\'`()\[\]{}~,;:!?]", " ", s)
    # Remove trailing periods at end of words/sentence without breaking decimal numbers (e.g. 3.4.1 or 5.2)
    s = re.sub(r"(?<=[a-zA-Z\u00C0-\u1EF9])\.(?=\s|$)", "", s)
    s = re.sub(r"\.(?=\s|$)", "", s)
    return re.sub(r"\s+", " ", s).strip()


def _extract_signed_numbers(text: str) -> list[str]:
    """Extract signed numbers (+5, -5, +5.2, -5.2, +5%, -5%)."""
    return [re.sub(r"\s+", "", m.group(1)) for m in re.finditer(r"(?:^|\s)([+-]\s*\d+(?:\.\d+)?(?:%|[a-zA-Z]+)?)", str(text or ""))]


REPO_ROOT = Path(__file__).resolve().parent.parent
TEMPLATE_PATH = REPO_ROOT / "templates" / "report-template.md"
REPORT_CLAIMS_SCHEMA_PATH = REPO_ROOT / "schemas" / "report-claims.schema.json"
if not REPORT_CLAIMS_SCHEMA_PATH.is_file():
    REPORT_CLAIMS_SCHEMA_PATH = REPO_ROOT / "templates" / "report-claims.schema.json"

REPORT_CLAIMS_SCHEMA_VERSION = "1.0.0"
REPORT_CLAIMS_SCHEMA_ID = "d-research-report-claims/v1"
REPORT_CLAIMS_SCHEMA_STRICT_ID = "d-research-report-claims/v1-strict"

_INFERENCE_MARKER_RE = re.compile(
    r"^\s*(?:inference|hypothesis|assumption|analytical assumption|we infer|we hypothesize|based on inference)\b",
    re.IGNORECASE,
)
_INSTRUCTIONAL_MARKER_RE = re.compile(
    r"<!--\s*(?:replace with|document limitations|fill draft|todo)\b|\bTODO:\b",
    re.IGNORECASE,
)
_NON_FACTUAL_PHRASES = frozenset({
    "none", "none.", "n/a", "no", "no.", "nil", "no material limitations for self-test.",
    "no material limitations for self-test", "no unresolved contradictions.",
    "no blocked sources.", "no material limitations.",
})

_MARKDOWN_SPECIAL_RE = re.compile(r"([\\`*_[\]{}()#+!|])")
_CONTROL_RE = re.compile(r"[\x00-\x1f\x7f]+")
_MAX_SOURCE_URL_LENGTH = 2048


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _load_json(path: Path) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError) as e:
        print(f"error: cannot load {path}: {e}", file=sys.stderr)
        raise SystemExit(1)


def _load_ledger(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        return []
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _generated_markdown_text(value: Any, *, limit: int) -> str:
    """Render untrusted generated metadata as inert single-line Markdown text."""

    text = _CONTROL_RE.sub(" ", str(value or ""))
    text = re.sub(r"\s+", " ", redact_secrets(text)).strip()
    text = text[:limit]
    text = html.escape(text, quote=True)
    return _MARKDOWN_SPECIAL_RE.sub(r"\\\1", text)


def _safe_source_url(value: Any) -> str | None:
    """Return a displayable HTTP(S) URL without credentials or controls."""

    raw = str(value or "").strip()
    if not raw or len(raw) > _MAX_SOURCE_URL_LENGTH:
        return None
    if any(ch.isspace() or ord(ch) < 0x20 or ord(ch) == 0x7F for ch in raw):
        return None
    if redact_secrets(raw) != raw:
        return None
    try:
        parsed = urlsplit(raw)
        _ = parsed.port
    except ValueError:
        return None
    if parsed.scheme.lower() not in {"http", "https"} or not parsed.hostname:
        return None
    if parsed.username is not None or parsed.password is not None:
        return None
    return raw


def _path_in_workspace(workspace: Path, raw: str | Path, *, label: str) -> Path:
    """Resolve a user/plan path and require it to remain inside ``workspace``.

    Research plans are agent-generated input, so report rendering must not trust
    their input/output paths. ``Path.resolve(strict=False)`` also resolves any
    existing symlinked parent before the containment check.
    """
    root = workspace.resolve()
    value = Path(raw)
    candidate = value if value.is_absolute() else root / value
    resolved = candidate.resolve(strict=False)
    try:
        resolved.relative_to(root)
    except ValueError as exc:
        raise ValueError(f"{label} must stay inside workspace: {raw!s}") from exc
    return resolved


def _has_pandoc() -> bool:
    return shutil.which("pandoc") is not None


def _run_pandoc(args: list[str]) -> int:
    if not _has_pandoc():
        print(
            "error: pandoc is not installed. Install pandoc >= 2.11 for export.\n"
            "  Ubuntu/Debian: sudo apt-get install pandoc\n"
            "  macOS: brew install pandoc\n"
            "  Windows: choco install pandoc",
            file=sys.stderr,
        )
        return 1
    try:
        result = subprocess.run(
            ["pandoc", *args],
            capture_output=True,
            text=True,
            timeout=60,
        )
        if result.returncode != 0:
            print(f"error: pandoc failed: {result.stderr}", file=sys.stderr)
            return 1
        return 0
    except subprocess.TimeoutExpired:
        print("error: pandoc timed out", file=sys.stderr)
        return 1
    except FileNotFoundError:
        print("error: pandoc binary not found", file=sys.stderr)
        return 1


def _validate_ledger(ledger_path: Path) -> int:
    """Validate ledger using evidence_ledger.py's validate function."""
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "evidence_ledger",
        Path(__file__).resolve().parent / "evidence_ledger.py",
    )
    el_mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(el_mod)
    return el_mod.validate_ledger(ledger_path)


def _verify_signature(ledger_path: Path) -> bool:
    """Verify the ledger HMAC sidecar. Return ``True`` only when valid."""
    if not ledger_path.is_file():
        print(f"error: evidence ledger not found: {ledger_path}", file=sys.stderr)
        return False

    hmac_path = Path(str(ledger_path) + ".hmac")
    if not hmac_path.is_file():
        print(f"error: signature file not found: {hmac_path}", file=sys.stderr)
        return False

    key = os.environ.get("D_RESEARCH_LEDGER_KEY", "")
    if not key:
        print(
            "error: D_RESEARCH_LEDGER_KEY not set but signature sidecar exists; "
            "cannot verify ledger integrity",
            file=sys.stderr,
        )
        return False

    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "evidence_ledger",
        Path(__file__).resolve().parent / "evidence_ledger.py",
    )
    el_mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(el_mod)

    import contextlib
    import io as _io

    try:
        with contextlib.redirect_stdout(_io.StringIO()):
            rc = el_mod.verify_ledger(
                ledger_path, "D_RESEARCH_LEDGER_KEY", hmac_path
            )
    except Exception as exc:
        print(f"error: ledger signature verification failed: {exc}", file=sys.stderr)
        return False
    return rc == 0


def _required_signature_preflight(ledger_path: Path) -> bool:
    """Fail closed before report inputs are loaded when HMAC is mandatory."""
    if not ledger_path.is_file():
        print(
            "error: --require-signature requires evidence-ledger.csv",
            file=sys.stderr,
        )
        return False

    hmac_path = Path(str(ledger_path) + ".hmac")
    if not hmac_path.is_file():
        print(
            "error: --require-signature set but no signature sidecar found",
            file=sys.stderr,
        )
        return False

    if not _verify_signature(ledger_path):
        print(
            "error: ledger signature verification FAILED - refusing to render",
            file=sys.stderr,
        )
        return False
    return True


# ---------------------------------------------------------------------------
# Subcommands
# ---------------------------------------------------------------------------


def cmd_init(args: argparse.Namespace) -> int:
    """Write report.draft.md skeleton from template + plan."""
    workspace = Path(args.workspace)
    if not workspace.is_dir():
        print(f"error: workspace not found: {workspace}", file=sys.stderr)
        return 1

    plan_path = workspace / "research-plan.json"
    out_path = workspace / "report.draft.md"

    # Load template
    if TEMPLATE_PATH.is_file():
        template = TEMPLATE_PATH.read_text(encoding="utf-8")
    else:
        template = _default_template()

    # Load plan if exists
    title = "Research Report"
    sections: list[str] = []
    if plan_path.is_file():
        plan = _load_json(plan_path)
        title = _generated_markdown_text(
            plan.get("title", plan.get("slug", "Research Report")), limit=200
        )
        tasks = plan.get("tasks", [])
        for task in tasks:
            if not isinstance(task, dict):
                continue
            task_title = _generated_markdown_text(
                task.get("title", task.get("id", "Section")), limit=160
            )
            sections.append(f"## {task_title}\n\n<!-- findings from task -->\n")

    # Fill template
    content = template.replace("{{title}}", title)
    content = content.replace("{{date}}", _utc_now())
    content = content.replace("{{sections}}", "\n".join(sections) if sections else "## Findings\n\n<!-- Add findings here -->\n")

    out_path.write_text(content, encoding="utf-8")
    print(f"wrote {out_path}")
    return 0



GENERATED_EVIDENCE_BEGIN = "<!-- BEGIN GENERATED: evidence-summary -->"
GENERATED_EVIDENCE_END = "<!-- END GENERATED: evidence-summary -->"
GENERATED_REFS_BEGIN = "<!-- BEGIN GENERATED: references -->"
GENERATED_REFS_END = "<!-- END GENERATED: references -->"

PLACEHOLDER_SNIPPETS = (
    "<!-- Replace with synthesis of key findings -->",
    "<!-- Findings for task:",
    "<!-- Document limitations, blocked sources, confidence gaps -->",
    "<!-- Add findings here -->",
    "<!-- findings from task -->",
    "[placeholder]",
    "[PLACEHOLDER]",
)

# Bounded placeholder patterns (case-insensitive). Avoid matching prose about TODOs.
_PLACEHOLDER_RES = (
    r"\[placeholder\]",
    r"<!--\s*todo[\s:].*?-->",
    r"<!--\s*replace with\b",
    r"<!--\s*findings for task\b",
    r"<!--\s*add findings\b",
    r"<!--\s*document limitations\b",
    r"\bTODO:\b",
    r"\bTBD\b",
)


def _authored_narrative(content: str) -> tuple[str, list[str]]:
    """Return authored prose only, plus parse errors for malformed markers."""
    import re

    errors: list[str] = []
    text = content
    # Generated blocks must be well-formed pairs.
    for begin, end in (
        (GENERATED_EVIDENCE_BEGIN, GENERATED_EVIDENCE_END),
        (GENERATED_REFS_BEGIN, GENERATED_REFS_END),
    ):
        bcount = text.count(begin)
        ecount = text.count(end)
        if bcount != ecount:
            errors.append(f"unmatched generated markers: {begin!r} / {end!r}")
        if bcount > 1 or ecount > 1:
            errors.append(f"duplicate generated markers: {begin!r}")
        text = _strip_generated_block(text, begin, end)

    # Strip HTML comments
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    # Strip fenced code blocks
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    # Strip indented code-ish quote blocks used for evidence excerpts (lines starting with >)
    # Keep them out of coverage scanning.
    lines = []
    for line in text.splitlines():
        if line.lstrip().startswith(">"):
            continue
        lines.append(line)
    text = "\n".join(lines)
    return text, errors


def _has_placeholder(content: str) -> list[str]:
    import re

    hits: list[str] = []
    lower = content
    for snip in PLACEHOLDER_SNIPPETS:
        if snip.lower() in lower.lower():
            hits.append(snip)
    for pat in _PLACEHOLDER_RES:
        if re.search(pat, content, flags=re.I | re.S):
            hits.append(pat)
    return hits


def _infer_task_phase(task: dict[str, Any]) -> str:
    phase = task.get("phase")
    if phase in {"research", "synthesis"}:
        return phase
    for op in task.get("outputs") or []:
        op_norm = str(op).replace("\\", "/").lower()
        if any(
            m in op_norm
            for m in ("report.md", "report-citations", "citations.md", "bibliography")
        ):
            return "synthesis"
    return "research"


def _resolve_report_out(workspace: Path, plan: dict[str, Any] | None, out_arg: str | None) -> Path:
    if out_arg:
        return _path_in_workspace(workspace, out_arg, label="report output")
    if plan:
        for task in plan.get("tasks") or []:
            if not isinstance(task, dict):
                continue
            if _infer_task_phase(task) != "synthesis":
                continue
            for op in task.get("outputs") or []:
                op_norm = str(op).replace("\\", "/")
                if op_norm.lower().endswith("report.md"):
                    return _path_in_workspace(workspace, op_norm, label="plan report output")
    canonical = workspace / "research-output" / "report.md"
    if (workspace / "research-output").is_dir():
        return canonical
    print(
        "warning: using deprecated root report.md; prefer research-output/report.md",
        file=sys.stderr,
    )
    return workspace / "report.md"


def _strip_generated_block(text: str, begin: str, end: str) -> str:
    import re

    pattern = re.compile(
        re.escape(begin) + r".*?" + re.escape(end),
        flags=re.DOTALL,
    )
    return pattern.sub("", text)


def _row_is_reportable_claim(row: dict[str, str]) -> bool:
    record_type = (row.get("record_type") or "claim").strip().lower() or "claim"
    reporting = (row.get("reporting_disposition") or "").strip().lower()
    source_access = (row.get("source_access_class") or "").strip().lower()
    sensitivity = (row.get("data_sensitivity") or "").strip().lower()
    return bool(
        record_type == "claim"
        and reporting in {"", "main_findings", "context_only"}
        and source_access not in {"raw_leak_lead_only", "prohibited_secret"}
        and sensitivity not in {"secret", "minor"}
    )


def _build_evidence_block(rows: list[dict[str, str]]) -> list[str]:
    claim_rows = [row for row in rows if _row_is_reportable_claim(row)]
    lines = [
        GENERATED_EVIDENCE_BEGIN,
        "## Evidence Summary",
        "",
        f"Total claims: {len(claim_rows)}",
        "",
        "| # | Claim | Source | Confidence |",
        "|---|-------|--------|------------|",
    ]
    for i, row in enumerate(claim_rows[:50], 1):
        claim = _generated_markdown_text(row.get("claim", ""), limit=160)
        safe_url = _safe_source_url(row.get("source_url", ""))
        source = (
            _generated_markdown_text(safe_url, limit=_MAX_SOURCE_URL_LENGTH)
            if safe_url
            else "[invalid URL omitted]"
        )
        conf = _generated_markdown_text(row.get("confidence", ""), limit=32)
        lines.append(f"| {i} | {claim} | {source} | {conf} |")
    if len(claim_rows) > 50:
        lines.append(f"| ... | *{len(claim_rows) - 50} more rows* | | |")
    lines.extend(["", GENERATED_EVIDENCE_END, ""])
    return lines


def _build_references_block(rows: list[dict[str, str]]) -> list[str]:
    lines = [GENERATED_REFS_BEGIN, "## References", ""]
    seen_urls: set[str] = set()
    ref_num = 1
    for row in rows:
        record_type = (row.get("record_type") or "claim").strip().lower() or "claim"
        reporting = (row.get("reporting_disposition") or "").strip().lower()
        source_access = (row.get("source_access_class") or "").strip().lower()
        sensitivity = (row.get("data_sensitivity") or "").strip().lower()
        if (
            record_type in {"lead", "process", "blocker"}
            or reporting
            in {
                "non_official_unverified_leads",
                "blocked_prohibited_sources",
                "redacted",
                "excluded",
                "prohibited",
            }
            or source_access in {"raw_leak_lead_only", "prohibited_secret"}
            or sensitivity in {"secret", "minor"}
        ):
            continue
        url = _safe_source_url(row.get("source_url", ""))
        title_ref = _generated_markdown_text(row.get("source_title", ""), limit=300)
        if url and url not in seen_urls:
            seen_urls.add(url)
            display_url = _generated_markdown_text(url, limit=_MAX_SOURCE_URL_LENGTH)
            lines.append(f"{ref_num}. {title_ref or display_url} — {display_url}")
            ref_num += 1
        elif not url and title_ref:
            lines.append(f"{ref_num}. {title_ref} — [invalid URL omitted]")
            ref_num += 1
    lines.extend(["", GENERATED_REFS_END, ""])
    return lines


def _collect_narrative(workspace: Path, plan: dict[str, Any] | None) -> str | None:
    """Primary narrative from report.draft.md or synthesis task section inputs."""
    draft = workspace / "report.draft.md"
    if draft.is_file() and draft.stat().st_size > 0:
        text = draft.read_text(encoding="utf-8").strip()
        if text:
            return text
    if not plan:
        return None
    parts: list[str] = []
    for task in plan.get("tasks") or []:
        if not isinstance(task, dict):
            continue
        if _infer_task_phase(task) != "synthesis":
            continue
        for rel in task.get("inputs") or []:
            path = _path_in_workspace(
                workspace,
                str(rel).replace("\\", "/"),
                label="synthesis input",
            )
            if path.is_file() and path.stat().st_size > 0:
                parts.append(path.read_text(encoding="utf-8").strip())
    if not parts:
        # Fall back to research section files in declaration order.
        for task in plan.get("tasks") or []:
            if not isinstance(task, dict):
                continue
            if _infer_task_phase(task) != "research":
                continue
            for rel in task.get("outputs") or []:
                path = _path_in_workspace(
                    workspace,
                    str(rel).replace("\\", "/"),
                    label="research output",
                )
                if path.is_file() and path.suffix.lower() in {".md", ".txt"}:
                    body = path.read_text(encoding="utf-8").strip()
                    if body:
                        heading = _generated_markdown_text(
                            task.get("title") or task.get("id") or path.stem,
                            limit=160,
                        )
                        parts.append(f"## {heading}\n\n{body}")
    if not parts:
        return None
    return "\n\n".join(parts)


def cmd_render(args: argparse.Namespace) -> int:
    """Produce final report from draft/sections + generated evidence/refs blocks."""
    workspace = Path(args.workspace).resolve()
    if not workspace.is_dir():
        print(f"error: workspace not found: {workspace}", file=sys.stderr)
        return 1

    ledger_path = workspace / "evidence-ledger.csv"
    plan_path = workspace / "research-plan.json"
    screening_path = workspace / "screening-log.csv"
    require_sig = getattr(args, "require_signature", False)

    # Signature-required rendering is a preflight gate. Run it before parsing
    # the plan, collecting narrative, resolving the output path, or validating
    # any other report input so a missing/tampered ledger always fails first.
    if require_sig and not _required_signature_preflight(ledger_path):
        return 1

    plan: dict[str, Any] | None = None
    if plan_path.is_file():
        plan = _load_json(plan_path)

    try:
        out_path = _resolve_report_out(workspace, plan, getattr(args, "out", None))
        narrative = _collect_narrative(workspace, plan)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    # Step 1: Validate ledger schema
    if ledger_path.is_file():
        rc = _validate_ledger(ledger_path)
        if rc != 0:
            print("error: evidence ledger failed schema validation", file=sys.stderr)
            return 1

        hmac_path = Path(str(ledger_path) + ".hmac")
        # Re-verify after schema validation as a defense-in-depth check against
        # changes between the early required-signature preflight and rendering.
        if hmac_path.is_file():
            if not _verify_signature(ledger_path):
                print(
                    "error: ledger signature verification FAILED — refusing to render",
                    file=sys.stderr,
                )
                return 1
        elif not hmac_path.is_file():
            print(
                "warning: ledger is not signed; rendering without signature verification",
                file=sys.stderr,
            )

    if not narrative:
        print(
            "error: no narrative found; write report.draft.md or synthesis section inputs",
            file=sys.stderr,
        )
        return 1

    # Strip prior generated blocks if re-rendering an existing draft that already has them.
    narrative = _strip_generated_block(
        narrative, GENERATED_EVIDENCE_BEGIN, GENERATED_EVIDENCE_END
    )
    narrative = _strip_generated_block(
        narrative, GENERATED_REFS_BEGIN, GENERATED_REFS_END
    )

    for snip in PLACEHOLDER_SNIPPETS:
        if snip in narrative:
            print(
                f"error: narrative still contains placeholder {snip!r}; "
                "fill draft/sections before render",
                file=sys.stderr,
            )
            return 1

    lines: list[str] = [narrative.rstrip(), ""]

    # Screening summary (non-placeholder factual block when present)
    if screening_path.is_file():
        screening_rows = _load_ledger(screening_path)
        lines.append("## Screening Summary (PRISMA)")
        lines.append("")
        lines.append(f"Total screened: {len(screening_rows)}")
        included = sum(
            1 for r in screening_rows if r.get("decision", "").lower() == "include"
        )
        excluded = sum(
            1 for r in screening_rows if r.get("decision", "").lower() == "exclude"
        )
        lines.append(f"Included: {included}")
        lines.append(f"Excluded: {excluded}")
        lines.append("")

    if ledger_path.is_file():
        rows = _load_ledger(ledger_path)
        if rows:
            lines.extend(_build_evidence_block(rows))
            lines.extend(_build_references_block(rows))

    body = "\n".join(lines).rstrip() + "\n"
    if not body.strip():
        print("error: render produced empty output", file=sys.stderr)
        return 1

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(body, encoding="utf-8")
    print(f"wrote {out_path}")

    # R02: Generate report-claims sidecar for newly rendered report
    if ledger_path.is_file():
        rows = _load_ledger(ledger_path)
        spans, _ = parse_report_spans(body, workspace, rows, strict=False)
        generate_report_claims_sidecar(workspace, out_path, rows, spans, strict=False)

    return 0


def cmd_to_pdf(args: argparse.Namespace) -> int:
    """Convert markdown to PDF via pandoc."""
    return _run_pandoc([args.input, "-o", args.out, "--pdf-engine=xelatex"])


def cmd_to_docx(args: argparse.Namespace) -> int:
    """Convert markdown to DOCX via pandoc."""
    return _run_pandoc([args.input, "-o", args.out])


def cmd_to_html(args: argparse.Namespace) -> int:
    """Convert markdown to HTML via pandoc."""
    return _run_pandoc([args.input, "-o", args.out, "--standalone"])


def cmd_list_styles(_args: argparse.Namespace) -> int:
    """List available CSL citation styles."""
    styles = [
        "apa", "apa7", "mla", "mla9", "ieee", "chicago-author-date",
        "chicago-note", "vancouver", "harvard-cite-them-right", "nature",
        "science", "acm-sig-proceedings", "ama", "elsevier-harvard", "acs", "aiaa",
    ]
    print("Available citation style aliases:")
    for s in styles:
        print(f"  {s}")
    print("\nAny CSL identifier is also accepted (pandoc will download it).")
    return 0


# ---------------------------------------------------------------------------
# Bidirectional Verification & Report-Claims Sidecar (R02)
# ---------------------------------------------------------------------------


def _is_inference_statement(text: str) -> bool:
    """Check if statement is explicitly qualified as an inference/hypothesis."""
    s = text.strip()
    return bool(
        _INFERENCE_MARKER_RE.search(s)
        or "[inference]" in s.lower()
        or "(inference)" in s.lower()
    )


def _is_non_factual_text(text: str, section_heading: str) -> bool:
    """Check if text is structural, commentary, or non-factual."""
    s = text.strip().lower()
    if not s or s in _NON_FACTUAL_PHRASES:
        return True
    if re.match(r"^(?:generated|date|version|author|status)\s*:\s*\S+", s):
        return True
    if re.match(r"^[-*_]{3,}$", s):
        return True
    if s.startswith("total claims:") or s.startswith("total screened:") or s.startswith("included:") or s.startswith("excluded:"):
        return True
    sec_lower = section_heading.lower()
    if "screening summary" in sec_lower:
        return True
    if any(
        k in sec_lower
        for k in (
            "caveats and limitations",
            "limitations",
            "references",
            "evidence summary",
            "screening summary",
            "blocked / prohibited",
            "contradictions and unknowns",
        )
    ):
        if "references" in sec_lower and (
            re.match(r"^(\d+\.|[-*])?\s*\[ref:[^\]]+\]", s)
            or re.match(r"^\d+\.\s+", s)
            or s.startswith("http://")
            or s.startswith("https://")
            or s.startswith("[ref:")
        ):
            return True
        if (
            s in _NON_FACTUAL_PHRASES
            or s.startswith("no material limitations")
            or s.startswith("no unresolved")
            or s.startswith("no blocked")
        ):
            return True
    return False


_REFUTATION_PREFIX_PATTERNS = [
    re.compile(r"(?i)\b(?:assertion|claim|statement|premise|hypothesis|rumor|allegation|finding|proposition)\s+(?:is|was|are|were)\s+(?:false|untrue|incorrect|wrong|unfounded|baseless|fake|a\s+lie|disproven|refuted|debunked|denied)\b"),
    re.compile(r"(?i)\b(?:the\s+following|this)\s+(?:assertion|claim|statement|premise|proposition)\s+(?:is|was)\s+(?:false|untrue|incorrect|not\s+true|wrong)\b"),
    re.compile(r"(?i)\b(?:is|was|are|were)\s+(?:false|untrue|incorrect|wrong|fake|unfounded|baseless)\s*[:\-\u2014]"),
    re.compile(r"(?i)\b(?:falsely|erroneously|incorrectly|misleadingly)\s+(?:claim|claimed|claims|assert|asserted|asserts|state|stated|states|alleged|alleges|reported)\b"),
    re.compile(r"(?i)\b(?:refut(?:es|ed|ing)?|debunk(?:s|ed|ing)?|deni(?:es|ed|ing)?|disprov(?:es|ed|ing)?|reject(?:s|ed|ing)?)\b[^.!?\n]{0,40}\b(?:the\s+claim|that|assertion)\b"),
    re.compile(r"(?i)(?:khẳng\s+định|nhận\s+định|tuyên\s+bố|mệnh\s+đề|thông\s+tin)[^.!?\n]{0,60}(?:sai|không\s+đúng|bị\s+bác\s+bỏ|vô\s+căn\s+cứ|bịa\s+đặt)"),
    re.compile(r"(?i)(?:bác\s+bỏ|phủ\s+nhận)[^.!?\n]{0,40}(?:khẳng\s+định|tuyên\s+bố|thông\s+tin|rằng)"),
]

_REFUTATION_CONTRAST_PATTERNS = [
    re.compile(r"(?i)\b(?:in\s+fact|actually|the\s+reality\s+is|on\s+the\s+contrary|trên\s+thực\s+tế|thực\s+tế\s+là)\b[^.!?\n]{0,80}\b(?:not|never|is\s+not|was\s+not|insecure|failed|không)\b"),
    re.compile(r"(?i)\b(?:contrary\s+to\s+(?:claims?|assertions?|popular\s+belief))\b"),
]


def _statement_supported_by_row(
    statement: str,
    row: dict[str, Any],
    workspace: Path | None = None,
    *,
    verified_snapshot: Any = None,
) -> tuple[str, str, str]:
    """Check whether a report statement is supported by a ledger row & verified snapshot.

    Returns (status, reason, verification_method).
    Status is in: supports | refutes | contradicts | insufficient | requires_review | unsupported
    """
    clean_s = re.sub(r"\[ref:[^\]]+\]", "", statement).strip()
    row_claim = (row.get("claim") or "").strip()
    row_evidence = (row.get("evidence") or "").strip()
    row_quote = (row.get("quote_or_anchor") or "").strip()

    # C01/D02: Use shared verified snapshot bytes without re-reading disk.
    snap_text: str | None = None
    if verified_snapshot is not None:
        if verified_snapshot.integrity_status in {"missing", "mismatch", "invalid"}:
            rc = verified_snapshot.reason_codes[0] if verified_snapshot.reason_codes else "integrity_failure"
            return "insufficient", rc, "normalized_span"
        snap_text = verified_snapshot.text
    elif workspace is not None:
        import execution_evidence as _ee

        resolved = _ee.resolve_verified_snapshot(workspace, row, strict=False)
        if resolved.integrity_status in {"missing", "mismatch", "invalid"}:
            rc = resolved.reason_codes[0] if resolved.reason_codes else "integrity_failure"
            return "insufficient", rc, "normalized_span"
        snap_text = resolved.text

    if snap_text is not None:
        clean_snap_toks = _normalize_tokens(snap_text)
        clean_quote_toks = _normalize_tokens(row_quote)
        is_locator = bool(re.match(r"^(?:page|p\.|line|l\.|section|sec\.|xpath:|css:|selector:|#|\.|\S+\.(?:png|jpg|jpeg|pdf))\b", row_quote, re.I))

        grounding = assess_source_context(snap_text, clean_s)
        if grounding.excerpt and grounding.status != "supports":
            return grounding.status, grounding.reason, "source_snapshot"
        # Numeric checks apply to the matched sentence, not unrelated entities.
        if grounding.status == "supports":
            snap_text = grounding.excerpt

        # 1. Quote must actually exist in the decoded snapshot text
        if clean_quote_toks and not is_locator and clean_quote_toks not in clean_snap_toks:
            return "contradicts", "quote_not_found_in_snapshot", "source_snapshot"

        # 2. Version numbers must match source snapshot
        snap_versions = _extract_versions(snap_text)
        sv_check = _extract_versions(clean_s)
        qv_check = _extract_versions(row_quote)
        ev_check = _extract_versions(row_evidence)
        if snap_versions:
            if sv_check and sv_check.isdisjoint(snap_versions):
                return "contradicts", "version_mismatch_with_source", "source_snapshot"
            if qv_check and qv_check.isdisjoint(snap_versions):
                return "contradicts", "version_mismatch_with_source", "source_snapshot"
            if ev_check and ev_check.isdisjoint(snap_versions):
                return "contradicts", "version_mismatch_with_source", "source_snapshot"

        # 3. Percentages must match source snapshot
        snap_percentages = _extract_percentages(snap_text)
        sp_check = _extract_percentages(clean_s)
        qp_check = _extract_percentages(row_quote)
        if snap_percentages:
            if sp_check and sp_check.isdisjoint(snap_percentages):
                return "contradicts", "percentage_mismatch_with_source", "source_snapshot"
            if qp_check and qp_check.isdisjoint(snap_percentages):
                return "contradicts", "percentage_mismatch_with_source", "source_snapshot"

        # 4. Quantities must match source snapshot
        snap_quantities = _extract_quantities(snap_text)
        su_check = _extract_quantities(clean_s)
        if snap_quantities and su_check:
            for k in su_check:
                if k in snap_quantities and su_check[k] != snap_quantities[k]:
                    return "contradicts", "quantity_mismatch_with_source", "source_snapshot"

        # 5. Years must match source snapshot
        snap_years = _extract_years(snap_text)
        sy_check = _extract_years(clean_s)
        if snap_years and sy_check and sy_check.isdisjoint(snap_years):
            return "contradicts", "year_mismatch_with_source", "source_snapshot"

        # 6. Signs (+ vs -) must match source snapshot
        snap_signed = _extract_signed_numbers(snap_text)
        cs_signed_check = _extract_signed_numbers(clean_s)
        for cs_num in cs_signed_check:
            if cs_num.startswith("+"):
                opposite = "-" + cs_num[1:]
                if opposite in snap_signed:
                    return "contradicts", "sign_inversion_with_source", "source_snapshot"
            elif cs_num.startswith("-"):
                opposite = "+" + cs_num[1:]
                if opposite in snap_signed:
                    return "contradicts", "sign_inversion_with_source", "source_snapshot"

    # Distortion checks: version must match actual evidence/quote bytes, NOT ungrounded claim!
    ev = _extract_versions(row_evidence) | _extract_versions(row_quote)
    cv = _extract_versions(row_claim)
    sv = _extract_versions(clean_s)
    if ev:
        if sv and sv.isdisjoint(ev):
            return "contradicts", "version_mismatch", "normalized_span"
        if cv and cv.isdisjoint(ev):
            return "contradicts", "version_mismatch", "normalized_span"
    elif sv and cv and sv.isdisjoint(cv):
        return "contradicts", "version_mismatch", "normalized_span"

    ep = _extract_percentages(row_evidence) | _extract_percentages(row_quote)
    cp = _extract_percentages(row_claim)
    sp = _extract_percentages(clean_s)
    if ep:
        if sp and sp.isdisjoint(ep):
            return "contradicts", "percentage_mismatch", "normalized_span"
        if cp and cp.isdisjoint(ep):
            return "contradicts", "percentage_mismatch", "normalized_span"
    elif sp and cp and sp.isdisjoint(cp):
        return "contradicts", "percentage_mismatch", "normalized_span"

    su = _extract_quantities(clean_s)
    cu = _extract_quantities(row_claim)
    eu = _extract_quantities(row_evidence) or _extract_quantities(row_quote)
    if eu:
        for k in su:
            if k in eu and su[k] != eu[k]:
                return "contradicts", "quantity_mismatch", "normalized_span"
        for k in cu:
            if k in eu and cu[k] != eu[k]:
                return "contradicts", "quantity_mismatch", "normalized_span"
    elif cu:
        for k in su:
            if k in cu and su[k] != cu[k]:
                return "contradicts", "quantity_mismatch", "normalized_span"

    ey = _extract_years(row_evidence) | _extract_years(row_quote)
    cy = _extract_years(row_claim)
    sy = _extract_years(clean_s)
    if ey:
        if sy and sy.isdisjoint(ey):
            return "contradicts", "year_mismatch", "normalized_span"
        if cy and cy.isdisjoint(ey):
            return "contradicts", "year_mismatch", "normalized_span"
    elif sy and cy and sy.isdisjoint(cy):
        return "contradicts", "year_mismatch", "normalized_span"

    # Distortion check: sign inversion (+ vs -)
    cs_signed = _extract_signed_numbers(clean_s)
    ev_signed = _extract_signed_numbers(f"{row_evidence} {row_quote} {row_claim}")
    for cs_num in cs_signed:
        if cs_num.startswith("+"):
            opposite = "-" + cs_num[1:]
            if opposite in ev_signed:
                return "contradicts", "sign_inversion", "normalized_span"
        elif cs_num.startswith("-"):
            opposite = "+" + cs_num[1:]
            if opposite in ev_signed:
                return "contradicts", "sign_inversion", "normalized_span"

    norm_s = _normalize_tokens(clean_s)
    norm_c = _normalize_tokens(row_claim)
    norm_e = _normalize_tokens(row_evidence)
    norm_q = _normalize_tokens(row_quote)

    s_neg = bool(_NEGATION_RE.search(norm_s))
    c_neg = bool(_NEGATION_RE.search(f"{norm_e} {norm_q}" or norm_c))
    s_toks = set(re.findall(r"[a-z0-9\u00C0-\u1EF9]{4,}", norm_s)) - {"that", "with", "this", "from", "have", "been", "were"}
    c_toks = set(re.findall(r"[a-z0-9\u00C0-\u1EF9]{4,}", f"{norm_e} {norm_q}" or norm_c)) - {"that", "with", "this", "from", "have", "been", "were"}
    overlap = s_toks & c_toks
    if overlap and s_neg != c_neg:
        return "contradicts", "negation_inversion", "normalized_span"

    clean_tok_s = _normalize_tokens(clean_s)
    clean_tok_e = _normalize_tokens(row_evidence)
    clean_tok_q = _normalize_tokens(row_quote)

    # Do not treat locators as literal quotes
    is_locator_quote = bool(re.match(r"^(?:page|p\.|line|l\.|section|sec\.|xpath:|css:|selector:|#|\.|\S+\.(?:png|jpg|jpeg|pdf))\b", row_quote, re.I))

    # Quote support check (short quotes must not prove longer claims with ungrounded assertions)
    if clean_tok_q and not is_locator_quote:
        refuted_ev, ref_reason_ev = _detect_context_refutation(row_evidence, row_quote, clean_s) if snap_text is None else (False, "")
        if refuted_ev:
            return "contradicts", ref_reason_ev, "normalized_span"
        if clean_tok_s == clean_tok_q or clean_tok_s in clean_tok_q:
            if snap_text is not None and clean_tok_s not in clean_snap_toks:
                return "contradicts", "statement_not_found_in_snapshot", "source_snapshot"
            return "supports", "exact_quote_offset", "exact_quote_offset"
        elif clean_tok_q in clean_tok_s:
            extra = clean_tok_s.replace(clean_tok_q, "", 1).strip()
            extra_tokens = set(re.findall(r"[a-z0-9\u00C0-\u1EF9]{3,}", extra)) - _STOP_WORDS
            if not extra_tokens:
                if snap_text is not None and clean_tok_s not in clean_snap_toks:
                    return "contradicts", "statement_not_found_in_snapshot", "source_snapshot"
                return "supports", "exact_quote_offset", "exact_quote_offset"

    # Evidence support check
    if clean_tok_e:
        refuted_ev, ref_reason_ev = _detect_context_refutation(row_evidence, row_quote, clean_s) if snap_text is None else (False, "")
        if refuted_ev:
            return "contradicts", ref_reason_ev, "normalized_span"
        if clean_tok_s == clean_tok_e or clean_tok_s in clean_tok_e:
            if snap_text is not None and clean_tok_s not in clean_snap_toks:
                return "contradicts", "statement_not_found_in_snapshot", "source_snapshot"
            return "supports", "evidence_substring_match", "normalized_span"
        elif clean_tok_e in clean_tok_s:
            extra = clean_tok_s.replace(clean_tok_e, "", 1).strip()
            extra_tokens = set(re.findall(r"[a-z0-9\u00C0-\u1EF9]{3,}", extra)) - _STOP_WORDS
            if not extra_tokens:
                if snap_text is not None and clean_tok_s not in clean_snap_toks:
                    return "contradicts", "statement_not_found_in_snapshot", "source_snapshot"
                return "supports", "evidence_substring_match", "normalized_span"

    if classify_claim_evidence is not None:
        try:
            eval_res = classify_claim_evidence(clean_s, row_evidence or row_quote, row=row, workspace=workspace)
            st = eval_res.get("status")
            if st == "supports":
                return "supports", eval_res.get("reason", "evaluator_supports"), "semantic_adjudication"
            elif st in {"contradicts", "refutes"}:
                return "contradicts", eval_res.get("reason", "evaluator_contradicts"), "semantic_adjudication"
            elif st == "requires_review":
                return "requires_review", eval_res.get("reason", "evaluator_requires_review"), "semantic_adjudication"
            elif st in {"unsupported", "insufficient"}:
                return "insufficient", eval_res.get("reason", "evaluator_insufficient"), "semantic_adjudication"
        except Exception:
            pass

    if overlap and len(overlap) >= min(2, len(s_toks)):
        return "requires_review", "semantic_paraphrase", "semantic_adjudication"

    return "insufficient", "citation_does_not_support_statement", "normalized_span"


def decompose_compound_claim(
    text: str,
    cited_rows: list[dict[str, Any]],
    workspace: Path | None = None,
    *,
    verified_snapshots: dict[str, Any] | None = None,
) -> tuple[bool, list[dict[str, str]]]:
    """Decompose compound sentence into sub-clauses and audit every clause against verified snapshot bytes."""
    clean = re.sub(r"\[ref:[^\]]+\]", "", text).strip()
    parts = re.split(
        r"\s+\b(?:and|while|whereas|as well as|but|although|và|đồng thời|trong khi|cũng như|nhưng|mặc dù)\b\s+|;\s*",
        clean,
        flags=re.IGNORECASE,
    )
    if len(parts) <= 1:
        return False, []
    sub_clauses: list[dict[str, str]] = []
    has_unverified = False
    for p in parts:
        p_clean = p.strip()
        if not p_clean or len(p_clean.split()) < 3:
            continue
        matched_cid = None
        for r in cited_rows:
            rcid = (r.get("claim_id") or "").strip()
            vsnap = verified_snapshots.get(rcid) if verified_snapshots is not None else None
            st, _, _ = _statement_supported_by_row(
                p_clean, r, workspace=workspace, verified_snapshot=vsnap
            )
            if st == "supports":
                matched_cid = rcid
                break
        if matched_cid:
            sub_clauses.append({"clause_text": p_clean, "sub_claim_id": matched_cid})
        else:
            sub_clauses.append({"clause_text": p_clean, "sub_claim_id": ""})
            has_unverified = True
    if len(sub_clauses) > 1:
        if has_unverified:
            return True, sub_clauses
        return False, sub_clauses
    return False, []


def parse_report_spans(
    content: str,
    workspace: Path | None,
    ledger_rows: list[dict[str, Any]],
    strict: bool = False,
) -> tuple[list[dict[str, Any]], list[str]]:
    """Parse report into discrete spans across narrative, tables, captions, footnotes."""
    errors: list[str] = []
    spans: list[dict[str, Any]] = []
    span_counter = 0

    rows_by_cid = {r.get("claim_id", "").strip(): r for r in ledger_rows if r.get("claim_id")}

    lines = content.splitlines(keepends=True)
    line_starts: list[int] = []
    curr = 0
    for line_item in lines:
        line_starts.append(curr)
        curr += len(line_item)

    def get_line_num(offset: int) -> int:
        for idx, start in enumerate(line_starts):
            if idx + 1 < len(line_starts) and line_starts[idx + 1] > offset:
                return idx + 1
        return len(line_starts) or 1

    occupied_ranges: list[tuple[int, int]] = []

    def is_occupied(start: int, end: int) -> bool:
        for o_start, o_end in occupied_ranges:
            if max(start, o_start) < min(end, o_end):
                return True
        return False

    # A. Fenced code blocks
    for m in re.finditer(r"```[^\n]*\n.*?```", content, re.DOTALL):
        span_counter += 1
        start, end = m.span()
        occupied_ranges.append((start, end))
        spans.append({
            "span_id": f"span:{span_counter}",
            "start_offset": start,
            "end_offset": end,
            "line_number": get_line_num(start),
            "text": m.group(0),
            "location_type": "code_block",
            "statement_type": "non_factual",
            "claim_ids": [],
            "evidence_bindings": [],
        })

    # B. HTML comments (includes generated block boundary markers)
    for m in re.finditer(r"<!--.*?-->", content, re.DOTALL):
        span_counter += 1
        start, end = m.span()
        occupied_ranges.append((start, end))
        text = m.group(0)
        st_type = "instructional" if _INSTRUCTIONAL_MARKER_RE.search(text) else "non_factual"
        spans.append({
            "span_id": f"span:{span_counter}",
            "start_offset": start,
            "end_offset": end,
            "line_number": get_line_num(start),
            "text": text,
            "location_type": "metadata_comment",
            "statement_type": st_type,
            "claim_ids": [],
            "evidence_bindings": [],
        })

    # Note: CR03 fix - Generated evidence blocks must undergo bidirectional verification.
    # We do NOT mark generated blocks as non_factual occupied ranges.
    # Text, tables, captions, and assertions inside generated blocks are audited line-by-line.

    # D. Line-by-line parsing for Headings, Footnotes, Table rows, Table captions
    current_section = "Preamble"
    in_table = False

    for line_idx, raw_line in enumerate(lines):
        line_start = line_starts[line_idx]
        line_end = line_start + len(raw_line)
        line = raw_line.rstrip("\r\n")

        if is_occupied(line_start, line_end):
            continue

        if not line.strip():
            in_table = False
            continue

        # Heading
        heading_match = re.match(r"^(#{1,6})\s+(.+?)\s*$", line)
        if heading_match:
            current_section = heading_match.group(2).strip()
            span_counter += 1
            occupied_ranges.append((line_start, line_end))
            head_text = heading_match.group(2).strip()
            head_refs = [c.strip() for c in re.findall(r"\[ref:([^\]]+)\]", line) if re.match(r"^C[0-9]{3,}$", c.strip())]
            is_factual_heading = bool(head_refs) or bool(re.search(r"\b\d+(?:\.\d+)?%?|\b(?:grew|dropped|increased|decreased|exceeded|achieved|deployed)\b", head_text, re.I))
            if any(k in head_text.lower() for k in ("executive summary", "references", "caveats", "limitations", "preamble", "findings", "methodology", "appendix", "introduction", "background", "report")):
                is_factual_heading = False
            head_type = "factual" if is_factual_heading and not _is_non_factual_text(head_text, current_section) else "non_factual"
            spans.append({
                "span_id": f"span:{span_counter}",
                "start_offset": line_start,
                "end_offset": line_end,
                "line_number": line_idx + 1,
                "text": line,
                "location_type": "heading",
                "statement_type": head_type,
                "claim_ids": head_refs,
                "evidence_bindings": [],
            })
            continue

        # Footnote
        fn_match = re.match(r"^\[\^([^\]]+)\]:\s*(.*)$", line)
        if fn_match:
            span_counter += 1
            occupied_ranges.append((line_start, line_end))
            fn_text = line
            fn_refs = [c.strip() for c in re.findall(r"\[ref:([^\]]+)\]", fn_text) if re.match(r"^C[0-9]{3,}$", c.strip())]
            fn_type = "factual" if fn_refs or not _is_non_factual_text(fn_match.group(2), current_section) else "non_factual"
            spans.append({
                "span_id": f"span:{span_counter}",
                "start_offset": line_start,
                "end_offset": line_end,
                "line_number": line_idx + 1,
                "text": fn_text,
                "location_type": "footnote",
                "statement_type": fn_type,
                "claim_ids": fn_refs,
                "evidence_bindings": [],
            })
            continue

        # Table caption
        caption_match = re.match(r"^(\*?Table\s*\d*[:\.]|\*?Caption[:\.])\s*(.*)$", line, re.IGNORECASE)
        if caption_match:
            span_counter += 1
            occupied_ranges.append((line_start, line_end))
            cap_refs = [c.strip() for c in re.findall(r"\[ref:([^\]]+)\]", line) if re.match(r"^C[0-9]{3,}$", c.strip())]
            cap_type = "factual" if cap_refs or not _is_non_factual_text(caption_match.group(2), current_section) else "non_factual"
            spans.append({
                "span_id": f"span:{span_counter}",
                "start_offset": line_start,
                "end_offset": line_end,
                "line_number": line_idx + 1,
                "text": line,
                "location_type": "table_caption",
                "statement_type": cap_type,
                "claim_ids": cap_refs,
                "evidence_bindings": [],
            })
            continue

        # Table row
        if line.strip().startswith("|") and line.strip().endswith("|"):
            cells = [c.strip() for c in line.strip().split("|")[1:-1]]
            if all(re.match(r"^:?-+:?$", c) for c in cells if c):
                occupied_ranges.append((line_start, line_end))
                continue
            if not in_table:
                in_table = True
                occupied_ranges.append((line_start, line_end))
                span_counter += 1
                spans.append({
                    "span_id": f"span:{span_counter}",
                    "start_offset": line_start,
                    "end_offset": line_end,
                    "line_number": line_idx + 1,
                    "text": line,
                    "location_type": "table_cell",
                    "statement_type": "non_factual",
                    "claim_ids": [],
                    "evidence_bindings": [],
                })
                continue

            occupied_ranges.append((line_start, line_end))
            for cell in cells:
                if not cell:
                    continue
                cell_refs = [c.strip() for c in re.findall(r"\[ref:([^\]]+)\]", cell) if re.match(r"^C[0-9]{3,}$", c.strip())]
                cell_type = "factual" if cell_refs or (not _is_non_factual_text(cell, current_section) and "evidence summary" not in current_section.lower()) else "non_factual"
                span_counter += 1
                spans.append({
                    "span_id": f"span:{span_counter}",
                    "start_offset": line_start,
                    "end_offset": line_end,
                    "line_number": line_idx + 1,
                    "text": cell,
                    "location_type": "table_cell",
                    "statement_type": cell_type,
                    "claim_ids": cell_refs,
                    "evidence_bindings": [],
                })
            continue

    # E. Remaining narrative paragraphs and sentences
    para_lines: list[tuple[int, str, int, int]] = []

    def process_paragraph(p_lines: list[tuple[int, str, int, int]]):
        nonlocal span_counter
        if not p_lines:
            return
        p_text = " ".join(ln[1].strip() for ln in p_lines)
        p_start = p_lines[0][2]
        p_end = p_lines[-1][3]
        p_line_num = p_lines[0][0] + 1

        if _is_non_factual_text(p_text, current_section):
            span_counter += 1
            spans.append({
                "span_id": f"span:{span_counter}",
                "start_offset": p_start,
                "end_offset": p_end,
                "line_number": p_line_num,
                "text": p_text,
                "location_type": "narrative_paragraph",
                "statement_type": "non_factual",
                "claim_ids": [],
                "evidence_bindings": [],
            })
            return

        if _INSTRUCTIONAL_MARKER_RE.search(p_text):
            span_counter += 1
            spans.append({
                "span_id": f"span:{span_counter}",
                "start_offset": p_start,
                "end_offset": p_end,
                "line_number": p_line_num,
                "text": p_text,
                "location_type": "narrative_paragraph",
                "statement_type": "instructional",
                "claim_ids": [],
                "evidence_bindings": [],
            })
            return

        if _is_inference_statement(p_text):
            span_counter += 1
            spans.append({
                "span_id": f"span:{span_counter}",
                "start_offset": p_start,
                "end_offset": p_end,
                "line_number": p_line_num,
                "text": p_text,
                "location_type": "narrative_paragraph",
                "statement_type": "inference",
                "claim_ids": [],
                "evidence_bindings": [],
            })
            return

        split_pat = re.compile(r"(?<=[.!?])(?!\s*\[ref:)\s+|(?<=\])\s+(?=[A-Z])")
        sentences = [s.strip() for s in split_pat.split(p_text) if s.strip()]
        if not sentences:
            sentences = [p_text]

        for s_idx, sent in enumerate(sentences):
            span_counter += 1
            sent_all_refs = [c.strip() for c in re.findall(r"\[ref:([^\]]+)\]", sent)]
            sent_refs = [c for c in sent_all_refs if re.match(r"^C[0-9]{3,}$", c)]
            has_lead_ref = any(rows_by_cid.get(c, {}).get("record_type") == "lead" for c in sent_all_refs)
            is_in_lead_section = any(k in current_section.lower() for k in ("lead", "non official", "unverified"))

            if _is_inference_statement(sent):
                spans.append({
                    "span_id": f"span:{span_counter}",
                    "start_offset": p_start,
                    "end_offset": p_end,
                    "line_number": p_line_num,
                    "text": sent,
                    "location_type": "narrative_paragraph",
                    "statement_type": "inference",
                    "claim_ids": [],
                    "evidence_bindings": [],
                })
                continue

            if has_lead_ref or is_in_lead_section or _is_non_factual_text(sent, current_section):
                spans.append({
                    "span_id": f"span:{span_counter}",
                    "start_offset": p_start,
                    "end_offset": p_end,
                    "line_number": p_line_num,
                    "text": sent,
                    "location_type": "narrative_paragraph",
                    "statement_type": "non_factual",
                    "claim_ids": [],
                    "evidence_bindings": [],
                })
                continue

            spans.append({
                "span_id": f"span:{span_counter}",
                "start_offset": p_start,
                "end_offset": p_end,
                "line_number": p_line_num,
                "text": sent,
                "location_type": "narrative_paragraph",
                "statement_type": "factual",
                "claim_ids": sent_refs,
                "evidence_bindings": [],
            })

    for line_idx, raw_line in enumerate(lines):
        line_start = line_starts[line_idx]
        line_end = line_start + len(raw_line)
        line = raw_line.rstrip("\r\n")
        if is_occupied(line_start, line_end):
            process_paragraph(para_lines)
            para_lines = []
            continue
        if not line.strip():
            process_paragraph(para_lines)
            para_lines = []
            continue
        para_lines.append((line_idx, line, line_start, line_end))

    process_paragraph(para_lines)

    # C01/D02: Load execution evidence index once and cache verified snapshot resolutions
    import execution_evidence as _ee

    ev_index = _ee.load_evidence_index(workspace) if workspace else None
    resolved_cache: dict[str, Any] = {}

    def _get_resolved(cid_key: str, row_obj: dict[str, Any]) -> Any:
        if cid_key not in resolved_cache:
            if workspace is not None:
                resolved_cache[cid_key] = _ee.resolve_verified_snapshot(
                    workspace, row_obj, index=ev_index, strict=strict
                )
            else:
                resolved_cache[cid_key] = _ee.VerifiedSnapshotResult(
                    claim_id=cid_key,
                    binding_id=f"gb:{cid_key}",
                    integrity_status="legacy_unverified",
                    reason_codes=[_ee.REASON_LEGACY_UNVERIFIED, _ee.REASON_MISSING_CAPTURE_BINDING],
                    source_url=(row_obj.get("source_url") or "").strip() or None,
                )
        return resolved_cache[cid_key]

    # Validate and bind evidence for all spans
    for span in spans:
        if span.get("statement_type") != "factual":
            continue

        cids = span.get("claim_ids") or []
        if not cids:
            errors.append(
                f"UNCOVERED_FACTUAL_SPAN (line {span['line_number']}): {span['text'][:100]}"
            )
            continue

        cited_rows = [rows_by_cid[c] for c in cids if c in rows_by_cid]
        span_resolved = {c: _get_resolved(c, rows_by_cid[c]) for c in cids if c in rows_by_cid}
        is_compound, sub_clauses = decompose_compound_claim(
            span["text"], cited_rows, workspace=workspace, verified_snapshots=span_resolved
        )
        compound_unsupported = False
        if is_compound:
            span["is_compound_claim"] = True
            span["sub_clauses"] = sub_clauses
            uncovered_clauses = [sc["clause_text"] for sc in sub_clauses if not sc.get("sub_claim_id")]
            if uncovered_clauses:
                compound_unsupported = True
                for ucl in uncovered_clauses:
                    errors.append(
                        f"{_ee.REASON_COMPOUND_CLAIM_UNSUPPORTED} (line {span['line_number']}): "
                        f"clause '{ucl[:80]}' unsupported by citation"
                    )

        import source_grounding as _sg

        matched_clauses_by_cid: dict[str, list[str]] = {}
        if sub_clauses and not compound_unsupported and len(sub_clauses) > 1:
            for sc in sub_clauses:
                sc_cid = sc.get("sub_claim_id") or ""
                if sc_cid:
                    matched_clauses_by_cid.setdefault(sc_cid, []).append(sc["clause_text"])

        for cid in cids:
            row = rows_by_cid.get(cid)
            if not row:
                errors.append(
                    f"MISSING_CLAIM (line {span['line_number']}): claim {cid} not found in ledger"
                )
                continue

            resolved = _get_resolved(cid, row)
            integrity_status = resolved.integrity_status
            reason_codes = list(resolved.reason_codes)

            if integrity_status in {"missing", "mismatch", "invalid"}:
                # Integrity failure is strictly separated from semantic contradiction.
                support_status = "insufficient"
                reason = reason_codes[0] if reason_codes else "integrity_failure"
                method = "unverified_legacy"
                if _ee.REASON_INVALID_SNAPSHOT_PATH in reason_codes:
                    errors.append(
                        f"INVALID_SNAPSHOT_PATH (line {span['line_number']}): snapshot path escapes workspace for {cid}"
                    )
                elif _ee.REASON_AMBIGUOUS_CAPTURE_BINDING in reason_codes:
                    errors.append(
                        f"AMBIGUOUS_CAPTURE_BINDING (line {span['line_number']}): ambiguous capture binding for {cid}"
                    )
                elif _ee.REASON_CAPTURE_SOURCE_MISMATCH in reason_codes:
                    errors.append(
                        f"CAPTURE_SOURCE_MISMATCH (line {span['line_number']}): capture source mismatch for {cid}"
                    )
                elif _ee.REASON_SNAPSHOT_DIGEST_MISMATCH in reason_codes:
                    errors.append(
                        f"SNAPSHOT_DIGEST_MISMATCH (line {span['line_number']}): snapshot digest mismatch for {cid}"
                    )
                elif strict:
                    errors.append(
                        f"MISSING_CAPTURE_BINDING (line {span['line_number']}): {reason_codes} for {cid}"
                    )
            else:
                # Separately evaluate the report span (or its matched compound sub-clauses) against verified bytes
                cid_clauses = matched_clauses_by_cid.get(cid)
                if cid_clauses:
                    support_status, reason, method = _statement_supported_by_row(
                        cid_clauses[0], row, workspace, verified_snapshot=resolved
                    )
                    for extra_cl in cid_clauses[1:]:
                        st_cl, rsn_cl, m_cl = _statement_supported_by_row(
                            extra_cl, row, workspace, verified_snapshot=resolved
                        )
                        if st_cl != "supports":
                            support_status, reason, method = st_cl, rsn_cl, m_cl
                            break
                else:
                    support_status, reason, method = _statement_supported_by_row(
                        span["text"], row, workspace, verified_snapshot=resolved
                    )

                # Fix (3): Independently verify exact ledger claim text against the same verified snapshot bytes;
                # never certify an inverse/contradicting ledger claim even if report text matches snapshot.
                ledger_claim_text = (row.get("claim") or "").strip()
                if integrity_status == "verified" and resolved.text is not None and ledger_claim_text:
                    ledger_eval = _sg.assess_paraphrase_grounding(resolved.text, ledger_claim_text)
                    ledger_sup = _sg._map_paraphrase_to_support(ledger_eval["status"])
                    if ledger_sup == "contradicts":
                        support_status = "contradicts"
                        reason = f"ledger_claim_contradicts_snapshot:{ledger_eval.get('reason', 'contradicts')}"
                    elif strict and ledger_sup != "supports" and support_status == "supports":
                        support_status = "requires_review"
                        reason = f"ledger_claim_unsupported:{ledger_eval.get('reason', ledger_sup)}" 
                if reason and reason not in reason_codes:
                    reason_codes.append(reason)
                if compound_unsupported and _ee.REASON_COMPOUND_CLAIM_UNSUPPORTED not in reason_codes:
                    reason_codes.append(_ee.REASON_COMPOUND_CLAIM_UNSUPPORTED)
                if integrity_status == "legacy_unverified":
                    method = "unverified_legacy"
                    if strict:
                        errors.append(
                            f"LEGACY_UNVERIFIED (line {span['line_number']}): claim {cid} lacks verified capture binding in strict mode"
                        )

            quote = (row.get("quote_or_anchor") or row.get("evidence") or row.get("claim") or span["text"]).strip()

            binding = {
                "claim_id": cid,
                "grounding_binding_id": resolved.binding_id,
                "integrity_status": integrity_status,
                "source_url": resolved.source_url,
                "snapshot_digest": resolved.snapshot_sha256,
                "snapshot_path": resolved.snapshot_path,
                "quote": quote,
                "support_status": support_status,
                "verification_method": method,
                "reason_codes": list(dict.fromkeys(reason_codes)),
            }
            span["evidence_bindings"].append(binding)

            if support_status in {"insufficient", "contradicts", "refutes"}:
                if integrity_status not in {"missing", "mismatch", "invalid"}:
                    errors.append(
                        f"CITATION_MISUSE (line {span['line_number']}): claim {cid} ({support_status}) "
                        f"does not support assertion: {span['text'][:100]}"
                    )
            elif support_status == "requires_review" and strict:
                errors.append(
                    f"REQUIRES_REVIEW (line {span['line_number']}): claim {cid} requires review: {reason}"
                )

    return spans, errors


def _get_generator_metadata() -> dict[str, str]:
    """Retrieve dynamic generator provenance metadata."""
    version = "3.4.1"
    commit = "unknown"
    try:
        git_dir = REPO_ROOT / ".git"
        if git_dir.exists():
            res = subprocess.run(
                ["git", "rev-parse", "HEAD"],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
            if res.returncode == 0 and res.stdout.strip():
                commit = res.stdout.strip()
    except Exception:
        pass
    if commit == "unknown":
        meta_file = REPO_ROOT / "package_metadata.json"
        if meta_file.is_file():
            try:
                data = json.loads(meta_file.read_text(encoding="utf-8"))
                version = data.get("version", version)
                commit = data.get("commit", commit)
            except Exception:
                pass
    return {
        "name": "d-research-skill",
        "version": version,
        "commit": commit,
    }


def generate_report_claims_sidecar(
    workspace: Path,
    report_path: Path,
    ledger_rows: list[dict[str, Any]],
    spans: list[dict[str, Any]],
    strict: bool = False,
    errors: list[str] | None = None,
) -> dict[str, Any]:
    """Generate and write report-claims.json sidecar adhering to contract schema."""
    content = report_path.read_text(encoding="utf-8") if report_path.is_file() else ""
    report_digest = f"sha256:{hashlib.sha256(content.encode('utf-8')).hexdigest()}"

    try:
        rel_report_path = report_path.resolve().relative_to(workspace.resolve()).as_posix()
    except ValueError:
        rel_report_path = report_path.name

    ledger_path = workspace / "evidence-ledger.csv"
    try:
        rel_ledger_path = ledger_path.resolve().relative_to(workspace.resolve()).as_posix()
    except ValueError:
        rel_ledger_path = "evidence-ledger.csv"

    uncovered = sum(
        1 for s in spans
        if s.get("statement_type") == "factual" and not s.get("claim_ids")
    )
    unsupported = sum(
        1 for s in spans
        for b in s.get("evidence_bindings", [])
        if b.get("support_status") in {"contradicts", "refutes", "insufficient"}
    )
    requires_review = sum(
        1 for s in spans
        for b in s.get("evidence_bindings", [])
        if b.get("support_status") == "requires_review"
    )

    import execution_evidence as _ee

    all_snapshots_verified = True
    has_legacy_unverified = False
    factual_bindings_count = 0
    for s in spans:
        if s.get("statement_type") != "factual":
            continue
        for b in s.get("evidence_bindings", []):
            factual_bindings_count += 1
            ist = b.get("integrity_status", "missing")
            if ist == "legacy_unverified":
                has_legacy_unverified = True
                all_snapshots_verified = False
            elif ist != "verified":
                all_snapshots_verified = False

    if factual_bindings_count == 0 and uncovered > 0:
        all_snapshots_verified = False

    # Emit C01 grounding-bindings.json sidecar using shared verifier (support from exact ledger claim text)
    import source_grounding as _sg

    ev_index = _ee.load_evidence_index(workspace) if workspace.is_dir() else None
    gb_bindings: list[dict[str, Any]] = []
    bindings_by_cid: dict[str, dict[str, Any]] = {}
    for s in spans:
        for b in s.get("evidence_bindings", []):
            cid_k = b.get("claim_id")
            if cid_k and cid_k not in bindings_by_cid:
                bindings_by_cid[cid_k] = b
    ledger_c01_failures: list[str] = []
    for row in ledger_rows:
        if (row.get("record_type") or "claim").strip().lower() not in {"", "claim"}:
            continue
        if not _row_is_reportable_claim(row):
            continue
        cid_k = (row.get("claim_id") or "").strip()
        claim_text_k = (row.get("claim") or "").strip()
        if not cid_k or not claim_text_k:
            continue
        res = _ee.resolve_verified_snapshot(workspace, row, index=ev_index, strict=strict)
        rb = bindings_by_cid.get(cid_k)
        c01_semantic_codes: list[str] = []
        if res.integrity_status == "verified" and res.text is not None:
            c01_eval = _sg.assess_paraphrase_grounding(res.text, claim_text_k)
            c01_sup = _sg._map_paraphrase_to_support(c01_eval["status"])
            c01_semantic_codes = _sg._compound_rejection_codes(c01_eval)
        elif res.integrity_status in {"missing", "mismatch", "invalid"}:
            c01_sup = "not_evaluated"
        else:
            # legacy_unverified
            if strict:
                c01_sup = "not_evaluated"
            elif res.text is not None:
                c01_eval = _sg.assess_paraphrase_grounding(res.text, claim_text_k)
                c01_sup = _sg._map_paraphrase_to_support(c01_eval["status"])
            else:
                c01_sup = "not_evaluated"
        if strict and (res.integrity_status != "verified" or c01_sup != "supports"):
            ledger_c01_failures.append(f"C01_CLAIM_UNSUPPORTED:{cid_k}:{res.integrity_status}:{c01_sup}")
        extra_rc = [c for c in (rb.get("reason_codes", []) if rb else []) if c == _ee.REASON_COMPOUND_CLAIM_UNSUPPORTED]
        gb_bindings.append(res.to_binding_dict(support_status=c01_sup, extra_reasons=extra_rc + c01_semantic_codes))

    gb_path = workspace / "grounding-bindings.json"
    gb_digest: str | None = None
    if ledger_path.is_file():
        gb_sidecar = _ee.build_grounding_bindings_sidecar(workspace, ledger_path, gb_bindings)
        gb_json = json.dumps(gb_sidecar, indent=2, ensure_ascii=False) + "\n"
        try:
            gb_path.write_text(gb_json, encoding="utf-8")
            gb_digest = "sha256:" + hashlib.sha256(gb_json.encode("utf-8")).hexdigest()
        except OSError:
            pass

    err_list = list(errors or []) + ledger_c01_failures
    if uncovered == 0 and unsupported == 0 and (not strict or requires_review == 0) and not err_list:
        if strict and not all_snapshots_verified:
            status = "rejected"
            assurance_tier = "degraded"
            err_list.append("MISSING_CAPTURE_BINDING")
        elif has_legacy_unverified:
            status = "verified"
            assurance_tier = "degraded"
        else:
            status = "verified"
            assurance_tier = "strict_verified" if (strict and all_snapshots_verified) else "standard_verified"
    else:
        status = "rejected"
        assurance_tier = "degraded"

    export_spans = []
    for s in spans:
        if s.get("statement_type") == "factual" and not s.get("claim_ids"):
            continue
        export_spans.append(s)

    sidecar: dict[str, Any] = {
        "schema_version": REPORT_CLAIMS_SCHEMA_VERSION,
        "report_path": rel_report_path,
        "report_digest": report_digest,
        "algorithm": REPORT_CLAIMS_SCHEMA_STRICT_ID if strict else REPORT_CLAIMS_SCHEMA_ID,
        "created_at": _utc_now(),
        "generator": _get_generator_metadata(),
        "metadata": {
            "workspace_root": str(workspace),
            "ledger_path": rel_ledger_path,
            **(
                {
                    "grounding_bindings_path": "grounding-bindings.json",
                    "grounding_bindings_digest": gb_digest,
                }
                if gb_digest
                else {}
            ),
            "total_report_characters": len(content),
            "total_report_lines": len(content.splitlines()),
        },
        "spans": export_spans,
        "review_decision": {
            "status": status,
            "uncovered_factual_spans_count": uncovered,
            "unsupported_claims_count": unsupported,
            "requires_review_count": requires_review,
            "reasons": err_list,
            "reviewed_at": _utc_now(),
            "assurance_tier": assurance_tier,
        },
    }

    if jsonschema is not None and REPORT_CLAIMS_SCHEMA_PATH.is_file():
        try:
            schema_obj = json.loads(REPORT_CLAIMS_SCHEMA_PATH.read_text(encoding="utf-8"))
            validator = jsonschema.Draft202012Validator(schema_obj)
            validator.validate(sidecar)
        except Exception:
            pass

    sidecar_json = json.dumps(sidecar, indent=2, ensure_ascii=False)
    out_sidecars = []
    if report_path.name == "report.md":
        out_sidecars.append(workspace / "report-claims.json")
    out_sidecars.append(report_path.parent / (report_path.stem + ".claims.json"))
    if report_path.parent != workspace:
        out_sidecars.append(report_path.parent / "report-claims.json")

    for sc_path in out_sidecars:
        try:
            sc_path.parent.mkdir(parents=True, exist_ok=True)
            sc_path.write_text(sidecar_json, encoding="utf-8")
        except OSError:
            pass

    return sidecar


def validate_report_claims_sidecar(
    workspace: Path,
    report_path: Path,
    content: str,
) -> list[str]:
    """Validate report-claims.json sidecar against report markdown."""
    errors: list[str] = []
    candidates = [
        report_path.parent / (report_path.stem + ".claims.json"),
        report_path.parent / (report_path.name + ".claims.json"),
        workspace / "report-claims.json",
        report_path.parent / "report-claims.json",
    ]
    sidecar: dict[str, Any] | None = None
    my_rep_name = report_path.name
    try:
        my_rel_path = report_path.resolve().relative_to(workspace.resolve()).as_posix()
    except ValueError:
        my_rel_path = my_rep_name

    for cand in candidates:
        if cand.is_file():
            try:
                data = json.loads(cand.read_text(encoding="utf-8"))
                sc_rep = data.get("report_path", "").replace("\\", "/")
                if sc_rep and sc_rep in (my_rel_path, my_rep_name):
                    sidecar = data
                    break
                elif not sc_rep:
                    sidecar = data
                    break
            except Exception:
                continue

    if sidecar is None:
        return []

    # 1. Cryptographic binding check (D18)
    actual_digest = f"sha256:{hashlib.sha256(content.encode('utf-8')).hexdigest()}"
    declared_digest = sidecar.get("report_digest")
    if declared_digest != actual_digest:
        errors.append(
            f"STALE_SIDECAR: sidecar report_digest {declared_digest} does not match "
            f"report content digest {actual_digest}"
        )

    # 2. Schema validation
    if jsonschema is not None and REPORT_CLAIMS_SCHEMA_PATH.is_file():
        try:
            schema_obj = json.loads(REPORT_CLAIMS_SCHEMA_PATH.read_text(encoding="utf-8"))
            validator = jsonschema.Draft202012Validator(schema_obj)
            for err in validator.iter_errors(sidecar):
                errors.append(f"sidecar schema error: {err.message}")
        except Exception as exc:
            errors.append(f"sidecar schema validation failed: {exc}")

    # 3. Decision status check
    decision = sidecar.get("review_decision") or {}
    if decision.get("status") != "verified":
        errors.append(f"sidecar review status is {decision.get('status')}")
    if decision.get("uncovered_factual_spans_count", 0) > 0:
        errors.append(
            f"sidecar has {decision.get('uncovered_factual_spans_count')} uncovered factual spans"
        )
    if decision.get("unsupported_claims_count", 0) > 0:
        errors.append(
            f"sidecar has {decision.get('unsupported_claims_count')} unsupported claims"
        )

    # 4. Span completeness and statement classification audit (D17)
    sidecar_spans = sidecar.get("spans") or []
    sidecar_span_texts = {
        re.sub(r"\s+", " ", s.get("text", "")).strip(): s.get("statement_type")
        for s in sidecar_spans
    }
    ledger_path = workspace / "evidence-ledger.csv"
    rows = _load_ledger(ledger_path) if ledger_path.is_file() else []
    extracted_spans, _ = parse_report_spans(content, workspace, rows, strict=False)
    for es in extracted_spans:
        if es.get("statement_type") == "factual":
            es_clean = re.sub(r"\s+", " ", es.get("text", "")).strip()
            sc_type = sidecar_span_texts.get(es_clean)
            if sc_type is None:
                errors.append(
                    f"SIDECAR_INTEGRITY_FAILURE (line {es.get('line_number')}): "
                    f"factual span omitted from sidecar: {es_clean[:60]}"
                )
            elif sc_type in {"non_factual", "instructional"}:
                errors.append(
                    f"SIDECAR_INTEGRITY_FAILURE (line {es.get('line_number')}): "
                    f"factual span misclassified as {sc_type} in sidecar: {es_clean[:60]}"
                )

    return errors


def cmd_lint(args: argparse.Namespace) -> int:
    """Check workspace for missing/unused claims and broken refs.

    Factual ``record_type=claim`` rows must appear as ``[ref:claim_id]`` in the
    narrative. ``process`` and ``blocker`` rows are exempt from coverage.
    ``--strict`` (used by release gates) treats unreferenced claims as errors.
    ``--allow-unreferenced`` is a manual escape hatch that never runs in gates.
    """
    import re

    workspace = Path(args.workspace).resolve()
    if not workspace.is_dir():
        print(f"error: workspace not found: {workspace}", file=sys.stderr)
        return 1

    errors: list[str] = []
    warnings: list[str] = []
    allow_unref = getattr(args, "allow_unreferenced", False)
    explicit_report = getattr(args, "report", None)

    ledger_path = workspace / "evidence-ledger.csv"
    if explicit_report:
        try:
            report_file = _path_in_workspace(
                workspace, explicit_report, label="lint report path"
            )
        except ValueError as exc:
            errors.append(str(exc))
            report_file = None
        if report_file is None or not report_file.is_file():
            errors.append(f"exact report path not found: {explicit_report}")
            report_file = None
    else:
        candidates = [
            workspace / "research-output" / "report.md",
            workspace / "report.md",
            workspace / "report.draft.md",
        ]
        report_file = next((p for p in candidates if p.is_file()), None)

    claim_ids: set[str] = set()
    lead_ids: set[str] = set()
    process_blocker_ids: set[str] = set()
    seen_ids: set[str] = set()
    policy_rows: list[dict[str, str]] = []
    if ledger_path.is_file():
        try:
            from evidence_ledger import validate_ledger

            if validate_ledger(ledger_path) != 0:
                errors.append("evidence ledger failed schema/policy validation")
        except (ImportError, OSError, UnicodeError) as exc:
            errors.append(f"could not validate evidence ledger: {exc}")
        rows = _load_ledger(ledger_path)
        for row in rows:
            cid = (row.get("claim_id", "") or "").strip()
            if not cid:
                continue
            if cid in seen_ids:
                errors.append(f"duplicate claim_id in ledger: {cid}")
            seen_ids.add(cid)
            rtype = (row.get("record_type") or "claim").strip().lower() or "claim"
            if rtype in {"process", "blocker"}:
                process_blocker_ids.add(cid)
            elif rtype == "lead":
                lead_ids.add(cid)
            elif rtype == "claim":
                if _row_is_reportable_claim(row):
                    claim_ids.add(cid)
            if any(
                (row.get(key) or "").strip()
                for key in (
                    "policy_tier",
                    "source_access_class",
                    "reporting_disposition",
                    "data_sensitivity",
                )
            ) or rtype == "lead":
                policy_rows.append(row)
    else:
        warnings.append("no evidence-ledger.csv found in workspace")

    referenced_claims: set[str] = set()
    spans: list[dict[str, Any]] = []
    if report_file is not None:
        content = report_file.read_text(encoding="utf-8")
        for hit in _has_placeholder(content):
            errors.append(f"report still contains placeholder: {hit!r}")
        narrative, marker_errors = _authored_narrative(content)
        errors.extend(marker_errors)

        # R02: Stale sidecar check (D18)
        if not getattr(args, "regenerate_sidecar", False):
            sidecar_errs = validate_report_claims_sidecar(workspace, report_file, content)
            errors.extend(sidecar_errs)

        # R02: Bidirectional report span extraction and claim verification (D12, D13, D14, D15, D16, D17, D19)
        spans, span_errors = parse_report_spans(
            content,
            workspace,
            rows if ledger_path.is_file() else [],
            strict=getattr(args, "strict", False),
        )
        errors.extend(span_errors)

        refs = re.findall(r"\[ref:([^\]]+)\]", narrative)
        referenced_claims = {r.strip() for r in refs if r.strip()}

        refs_by_section: dict[str, set[str]] = {}
        current_section = "preamble"
        for line in narrative.splitlines():
            heading = re.match(r"^##\s+(.+?)\s*$", line)
            if heading:
                current_section = re.sub(
                    r"[^a-z0-9]+", " ", heading.group(1).lower()
                ).strip()
                refs_by_section.setdefault(current_section, set())
            for ref in re.findall(r"\[ref:([^\]]+)\]", line):
                refs_by_section.setdefault(current_section, set()).add(ref.strip())

        def section_refs(*required_terms: str) -> set[str]:
            found: set[str] = set()
            for heading, section_ids in refs_by_section.items():
                if all(term in heading for term in required_terms):
                    found.update(section_ids)
            return found

        main_section_ids = section_refs("main", "findings")
        lead_section_ids = section_refs("non official", "lead") | section_refs(
            "unverified", "lead"
        )
        blocked_section_ids = section_refs("blocked", "prohibited")
        contradiction_section_ids = section_refs("contradiction", "unknown")
        non_lead_section_ids = set().union(
            *(
                section_ids
                for heading, section_ids in refs_by_section.items()
                if not (
                    "lead" in heading
                    and ("non official" in heading or "unverified" in heading)
                )
            ),
            set(),
        )
        non_blocked_section_ids = set().union(
            *(
                section_ids
                for heading, section_ids in refs_by_section.items()
                if not ("blocked" in heading and "prohibited" in heading)
            ),
            set(),
        )

        investigative = any(
            (row.get("policy_tier") or "").strip().upper() in {"R1", "R2", "R3", "R4"}
            for row in policy_rows
        )
        if investigative:
            required_sections = {
                "Main findings": main_section_ids,
                "Non-official / unverified leads": lead_section_ids,
                "Blocked / prohibited sources": blocked_section_ids,
                "Contradictions and unknowns": contradiction_section_ids,
            }
            normalized_headings = set(refs_by_section)
            section_presence = {
                "Main findings": any("main" in h and "findings" in h for h in normalized_headings),
                "Non-official / unverified leads": any(
                    "lead" in h and ("non official" in h or "unverified" in h)
                    for h in normalized_headings
                ),
                "Blocked / prohibited sources": any(
                    "blocked" in h and "prohibited" in h for h in normalized_headings
                ),
                "Contradictions and unknowns": any(
                    "contradiction" in h and "unknown" in h for h in normalized_headings
                ),
            }
            for label in required_sections:
                if not section_presence[label]:
                    errors.append(f"investigative report missing required section: {label}")

        for row in policy_rows:
            cid = (row.get("claim_id") or "").strip()
            if not cid:
                continue
            rtype = (row.get("record_type") or "claim").strip().lower() or "claim"
            reporting = (row.get("reporting_disposition") or "").strip().lower()
            source_access = (row.get("source_access_class") or "").strip().lower()
            sensitivity = (row.get("data_sensitivity") or "").strip().lower()
            if rtype == "lead" or reporting == "non_official_unverified_leads":
                if cid in referenced_claims and (
                    cid not in lead_section_ids or cid in non_lead_section_ids
                ):
                    errors.append(f"lead referenced outside non-official lead section: {cid}")
            if reporting == "main_findings" and investigative:
                if cid in referenced_claims and cid not in main_section_ids:
                    errors.append(f"main finding referenced outside Main findings: {cid}")
            if (
                reporting in {"blocked_prohibited_sources", "prohibited"}
                or source_access == "prohibited_secret"
                or sensitivity in {"secret", "minor"}
            ) and cid in referenced_claims:
                if (
                    cid not in blocked_section_ids
                    or cid in non_blocked_section_ids
                    or reporting == "prohibited"
                ):
                    errors.append(f"prohibited evidence referenced in report: {cid}")
            if reporting in {"redacted", "excluded"} and cid in referenced_claims:
                errors.append(f"non-reportable evidence referenced in report: {cid}")
            contradiction = (row.get("contradiction") or "").strip().lower()
            if contradiction in {"direct", "unresolved"} and cid in referenced_claims:
                if cid not in contradiction_section_ids:
                    errors.append(
                        f"unresolved contradiction missing from contradiction section: {cid}"
                    )

        missing = referenced_claims - seen_ids
        for cid in sorted(missing):
            errors.append(f"claim referenced in report but not in ledger: {cid}")
    else:
        if claim_ids:
            errors.append("no report found for claim coverage")

    unreferenced = claim_ids - referenced_claims
    if unreferenced:
        msg_base = "ledger claim not referenced in report"
        for cid in sorted(unreferenced):
            if allow_unref:
                warnings.append(f"{msg_base} (allowed by --allow-unreferenced): {cid}")
            else:
                errors.append(f"{msg_base}: {cid}")

    if allow_unref:
        print(
            "warning: --allow-unreferenced is a manual override; "
            "release gates never use this flag",
            file=sys.stderr,
        )

    if warnings:
        for w in warnings:
            print(f"  warning: {w}", file=sys.stderr)
    if errors:
        print(f"FAIL: {len(errors)} lint error(s):", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        return 1

    # R02: On successful lint, generate or refresh sidecars unless --verify-only is set
    if report_file is not None and ledger_path.is_file():
        if getattr(args, "verify_only", False):
            # Read-only consumer verification: never overwrite existing sidecars
            import execution_evidence as _ee

            gb_path = workspace / "grounding-bindings.json"
            gb_errs = _ee.verify_grounding_bindings_sidecar(
                workspace, gb_path, ledger_path, strict=getattr(args, "strict", False)
            )
            if gb_errs:
                print(f"FAIL: strict verify-only grounding-bindings check failed: {gb_errs[:3]}", file=sys.stderr)
                return 1
        else:
            sidecar = generate_report_claims_sidecar(
                workspace, report_file, rows, spans, strict=getattr(args, "strict", False), errors=errors
            )
            if getattr(args, "strict", False) and sidecar.get("review_decision", {}).get("status") == "rejected":
                reasons = sidecar.get("review_decision", {}).get("reasons", [])
                print(f"FAIL: strict lint rejected by sidecar: {reasons}", file=sys.stderr)
                return 1

    print(
        f"OK: workspace lint passed "
        f"({len(claim_ids)} claims, {len(process_blocker_ids)} process/blocker, "
        f"{len(referenced_claims)} referenced)."
    )
    return 0


def _default_template() -> str:
    """Fallback template if templates/report-template.md is missing."""
    return """# {{title}}

Generated: {{date}}

## Executive Summary

<!-- Replace with synthesis of key findings -->

{{sections}}

## References

<!-- Auto-generated from evidence ledger -->

## Caveats and Limitations

<!-- Document limitations, blocked sources, confidence gaps -->
"""


# ---------------------------------------------------------------------------
# Self-test
# ---------------------------------------------------------------------------


def cmd_self_test(_args: argparse.Namespace) -> int:
    """Offline self-test with synthetic workspace."""
    errors: list[str] = []
    original_ledger_key = os.environ.get("D_RESEARCH_LEDGER_KEY")
    test_key = "test-key-for-self-test-only-32chars!"

    import contextlib as _selftest_contextlib
    import io as _selftest_io

    def run_render_captured(
        namespace: argparse.Namespace,
    ) -> tuple[int, str, bool]:
        captured = _selftest_io.StringIO()
        raised_system_exit = False
        with _selftest_contextlib.redirect_stderr(captured):
            try:
                rc = cmd_render(namespace)
            except SystemExit as exc:
                raised_system_exit = True
                rc = int(exc.code) if isinstance(exc.code, int) else 1
        return rc, captured.getvalue(), raised_system_exit

    with tempfile.TemporaryDirectory() as tmpdir:
        ws = Path(tmpdir) / "test-workspace"
        ws.mkdir()

        # Create synthetic plan
        plan = {
            "slug": "test-research",
            "title": "Test Research Report",
            "tasks": [
                {"id": "T1", "title": "Literature Review"},
                {"id": "T2", "title": "Data Collection"},
                {"id": "T3", "title": "Analysis"},
            ],
        }
        (ws / "research-plan.json").write_text(
            json.dumps(plan, indent=2), encoding="utf-8"
        )

        # Create synthetic ledger (19-column schema)
        fields = [
            "claim_id", "claim", "sub_question", "source_title", "source_url",
            "source_type", "date_published", "date_accessed", "access_method",
            "evidence", "quote_or_anchor", "contradiction", "confidence", "notes",
            "archive_url", "content_hash", "snapshot_status", "verifiability",
            "verifiability_note",
        ]
        # Create snapshots for self-test
        ev_dir = ws / "evidence"
        ev_dir.mkdir(parents=True, exist_ok=True)
        (ev_dir / "C001.txt").write_bytes(b"Test claim one\n")
        (ev_dir / "C002.txt").write_bytes(b"Test claim two\n")
        h1 = "sha256:" + hashlib.sha256(b"Test claim one\n").hexdigest()
        h2 = "sha256:" + hashlib.sha256(b"Test claim two\n").hexdigest()
        (ws / "activity-log.json").write_text(json.dumps([
            {"activity_id": "act-a", "branch_id": "documentary", "question_ids": ["Q1"], "action_type": "navigate", "outcome": "success", "started_at": "2026-05-18T00:00:00Z", "finished_at": "2026-05-18T00:00:01Z", "final_url": "https://example.com/a", "output_capture_ids": ["cap-a"]},
            {"activity_id": "act-b", "branch_id": "documentary", "question_ids": ["Q1"], "action_type": "navigate", "outcome": "success", "started_at": "2026-05-18T00:00:02Z", "finished_at": "2026-05-18T00:00:03Z", "final_url": "https://example.com/b", "output_capture_ids": ["cap-b"]},
        ]), encoding="utf-8")
        (ws / "capture-records.json").write_text(json.dumps([
            {"capture_id": "cap-a", "source_id": "src-a", "activity_id": "act-a", "branch_id": "documentary", "source_url": "https://example.com/a", "final_url": "https://example.com/a", "raw_text_ref": "evidence/C001.txt", "bytes_hash": h1, "byte_length": len(b"Test claim one\n")},
            {"capture_id": "cap-b", "source_id": "src-b", "activity_id": "act-b", "branch_id": "documentary", "source_url": "https://example.com/b", "final_url": "https://example.com/b", "raw_text_ref": "evidence/C002.txt", "bytes_hash": h2, "byte_length": len(b"Test claim two\n")},
        ]), encoding="utf-8")

        ledger_rows = [
            {
                "claim_id": "C001", "claim": "Test claim one",
                "sub_question": "", "source_title": "Source A",
                "source_url": "https://example.com/a", "source_type": "primary",
                "date_published": "2024", "date_accessed": "2026-05-18",
                "access_method": "browser", "evidence": "Test claim one",
                "quote_or_anchor": "Test claim one", "contradiction": "none",
                "confidence": "high", "notes": "",
                "archive_url": "", "content_hash": h1, "snapshot_status": "intact",
                "verifiability": "", "verifiability_note": "",
            },
            {
                "claim_id": "C002", "claim": "Test claim two",
                "sub_question": "", "source_title": "Source B",
                "source_url": "https://example.com/b", "source_type": "secondary",
                "date_published": "2023", "date_accessed": "2026-05-18",
                "access_method": "api_fetch", "evidence": "Test claim two",
                "quote_or_anchor": "Test claim two", "contradiction": "none",
                "confidence": "medium", "notes": "",
                "archive_url": "", "content_hash": h2, "snapshot_status": "intact",
                "verifiability": "", "verifiability_note": "",
            },
        ]
        ledger_path = ws / "evidence-ledger.csv"
        with ledger_path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            for row in ledger_rows:
                writer.writerow(row)

        # Signature-required rendering must gate before parsing any other
        # report input. A malformed plan makes regressions in this ordering
        # observable without relying only on the final return code.
        preflight_ws = Path(tmpdir) / "signature-preflight"
        preflight_ws.mkdir()
        (preflight_ws / "research-plan.json").write_text("{", encoding="utf-8")
        preflight_out = preflight_ws / "must-not-exist.md"
        preflight_ns = argparse.Namespace(
            workspace=str(preflight_ws),
            out=str(preflight_out),
            style="apa",
            require_signature=True,
        )

        rc, stderr_text, raised = run_render_captured(preflight_ns)
        if rc == 0 or "requires evidence-ledger.csv" not in stderr_text:
            errors.append("required-signature preflight did not reject missing ledger")
        if raised:
            errors.append("missing-ledger preflight parsed another report input")

        preflight_ledger = preflight_ws / "evidence-ledger.csv"
        shutil.copyfile(ledger_path, preflight_ledger)
        rc, stderr_text, raised = run_render_captured(preflight_ns)
        if rc == 0 or "no signature sidecar found" not in stderr_text:
            errors.append("required-signature preflight did not reject missing sidecar")
        if raised:
            errors.append("missing-sidecar preflight parsed another report input")

        os.environ["D_RESEARCH_LEDGER_KEY"] = test_key
        preflight_sidecar = Path(str(preflight_ledger) + ".hmac")
        preflight_sidecar.write_text(
            "d-research-skill/hmac-sha256/v1 " + ("0" * 64) + "\n",
            encoding="utf-8",
        )
        rc, stderr_text, raised = run_render_captured(preflight_ns)
        if rc == 0 or "signature verification FAILED" not in stderr_text:
            errors.append("required-signature preflight did not reject invalid HMAC")
        if raised:
            errors.append("invalid-HMAC preflight parsed another report input")
        if preflight_out.exists():
            errors.append("required-signature preflight wrote a report on failure")

        # Create screening log
        screening_path = ws / "screening-log.csv"
        with screening_path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["id", "title", "decision", "reason"])
            writer.writeheader()
            writer.writerow({"id": "S1", "title": "Paper A", "decision": "include", "reason": ""})
            writer.writerow({"id": "S2", "title": "Paper B", "decision": "exclude", "reason": "off-topic"})
            writer.writerow({"id": "S3", "title": "Paper C", "decision": "include", "reason": ""})

        # Test 1: init
        init_ns = argparse.Namespace(workspace=str(ws))
        rc = cmd_init(init_ns)
        if rc != 0:
            errors.append("init returned non-zero")
        elif not (ws / "report.draft.md").is_file():
            errors.append("init did not create report.draft.md")
        else:
            draft = (ws / "report.draft.md").read_text(encoding="utf-8")
            if "Test Research Report" not in draft:
                errors.append("init draft missing title from plan")
            if "Literature Review" not in draft:
                errors.append("init draft missing task section")

        # Replace draft with real narrative (no placeholders) + claim refs
        (ws / "report.draft.md").write_text(
            "# Test Research Report\n\n"
            "Generated: 2026-06-01T00:00:00Z\n\n"
            "## Executive Summary\n\n"
            "Test claim one [ref:C001]. Test claim two [ref:C002].\n\n"
            "## Literature Review\n\n"
            "Test claim one [ref:C001].\n\n"
            "## Data Collection\n\n"
            "Test claim two [ref:C002].\n\n"
            "## Analysis\n\n"
            "Inference: Analytical synthesis of findings.\n\n"
            "## Caveats and Limitations\n\n"
            "No material limitations for self-test.\n",
            encoding="utf-8",
        )

        # Test 2: render
        render_ns = argparse.Namespace(
            workspace=str(ws), out=None, style="apa", require_signature=False
        )
        rc = cmd_render(render_ns)
        if rc != 0:
            errors.append("render returned non-zero")
        elif not (ws / "report.md").is_file():
            errors.append("render did not create report.md")
        else:
            report = (ws / "report.md").read_text(encoding="utf-8")
            if "Test Research Report" not in report:
                errors.append("render report missing title")
            if "Evidence Summary" not in report:
                errors.append("render report missing evidence summary")
            if "Total claims: 2" not in report:
                errors.append("render report wrong claim count")
            if "Screening Summary" not in report:
                errors.append("render report missing screening summary")
            if "https://example.com/a" not in report:
                errors.append("render report missing source URL")
            if "<!-- Replace with" in report:
                errors.append("render overwrote narrative with placeholders")

        # Test 3: render with valid signature
        # Sign the ledger
        import importlib.util as _ilu
        _el_spec = _ilu.spec_from_file_location(
            "evidence_ledger",
            Path(__file__).resolve().parent / "evidence_ledger.py",
        )
        _el_mod = _ilu.module_from_spec(_el_spec)
        _el_spec.loader.exec_module(_el_mod)

        os.environ["D_RESEARCH_LEDGER_KEY"] = test_key
        import contextlib
        import io as _io
        with contextlib.redirect_stdout(_io.StringIO()):
            sign_rc = _el_mod.sign_ledger(ledger_path, "D_RESEARCH_LEDGER_KEY", None)
        if sign_rc != 0:
            errors.append("failed to sign ledger for self-test")
        else:
            # Render with valid signature should succeed
            render_signed_ns = argparse.Namespace(
                workspace=str(ws), out=str(ws / "report-signed.md"),
                style="apa", require_signature=True
            )
            old_stderr = sys.stderr
            sys.stderr = _io.StringIO()
            rc = cmd_render(render_signed_ns)
            sys.stderr = old_stderr
            if rc != 0:
                errors.append("render failed with valid signed ledger")

            # Test 3b: tamper ledger after signing, render should fail
            with ledger_path.open("a", encoding="utf-8") as f:
                f.write("TAMPERED,tampered claim,,,,,,,,,,,,,,,,,\n")
            render_tampered_ns = argparse.Namespace(
                workspace=str(ws), out=str(ws / "report-tampered.md"),
                style="apa", require_signature=False
            )
            old_stderr = sys.stderr
            sys.stderr = _io.StringIO()
            rc = cmd_render(render_tampered_ns)
            sys.stderr = old_stderr
            if rc == 0:
                errors.append("render should fail with tampered signed ledger")

        # Restore the caller's environment before unsigned-signature tests.
        if original_ledger_key is None:
            os.environ.pop("D_RESEARCH_LEDGER_KEY", None)
        else:
            os.environ["D_RESEARCH_LEDGER_KEY"] = original_ledger_key

        # Test 4: render with --require-signature but no signature (fresh ledger)
        # Recreate fresh unsigned ledger
        with ledger_path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            for row in ledger_rows:
                writer.writerow(row)
        # Remove .hmac sidecar
        hmac_sidecar = Path(str(ledger_path) + ".hmac")
        if hmac_sidecar.is_file():
            hmac_sidecar.unlink()

        render_sig_ns = argparse.Namespace(
            workspace=str(ws), out=str(ws / "report-sig.md"),
            style="apa", require_signature=True
        )
        old_stderr = sys.stderr
        sys.stderr = _io.StringIO()
        rc = cmd_render(render_sig_ns)
        sys.stderr = old_stderr
        if rc == 0:
            errors.append("render with --require-signature should fail without signature")

        # Test 4: lint requires claim coverage
        lint_ns = argparse.Namespace(
            workspace=str(ws), strict=True, allow_unreferenced=False
        )
        old_stderr = sys.stderr
        sys.stderr = _io.StringIO()
        rc = cmd_lint(lint_ns)
        sys.stderr = old_stderr
        if rc != 0:
            errors.append("lint returned non-zero on fully-referenced workspace")

        # Test 4b: unreferenced claim fails strict lint
        bare = (ws / "report.md").read_text(encoding="utf-8")
        (ws / "report.md").write_text(
            bare.replace("[ref:C002]", ""),
            encoding="utf-8",
        )
        old_stderr = sys.stderr
        sys.stderr = _io.StringIO()
        rc = cmd_lint(lint_ns)
        sys.stderr = old_stderr
        if rc == 0:
            errors.append("lint should fail when a claim is unreferenced")
        # restore full refs
        (ws / "report.md").write_text(bare, encoding="utf-8")

        # Test 5: lint with broken ref
        report_with_ref = (ws / "report.md").read_text(encoding="utf-8")
        report_with_ref += "\n[ref:MISSING_CLAIM]\n"
        (ws / "report.md").write_text(report_with_ref, encoding="utf-8")
        import io as _io2
        old_stderr = sys.stderr
        sys.stderr = _io2.StringIO()
        rc = cmd_lint(lint_ns)
        sys.stderr = old_stderr
        if rc == 0:
            errors.append("lint should fail when report references non-existent claim")

        # Test 6: list-styles
        import io as _io
        captured = _io.StringIO()
        old_stdout = sys.stdout
        sys.stdout = captured
        rc = cmd_list_styles(argparse.Namespace())
        sys.stdout = old_stdout
        if rc != 0:
            errors.append("list-styles returned non-zero")
        elif "apa" not in captured.getvalue():
            errors.append("list-styles missing apa")

        # Test 7: plan-derived report paths cannot escape the workspace.
        escape_ws = Path(tmpdir) / "escape-workspace"
        escape_ws.mkdir()
        (escape_ws / "report.draft.md").write_text(
            "# Safe narrative\n", encoding="utf-8"
        )
        outside_report = Path(tmpdir) / "escaped-report.md"
        escape_plan = {
            "schema_version": "2.0",
            "tasks": [
                {
                    "id": "S1",
                    "phase": "synthesis",
                    "outputs": ["../escaped-report.md"],
                }
            ],
        }
        (escape_ws / "research-plan.json").write_text(
            json.dumps(escape_plan), encoding="utf-8"
        )
        with contextlib.redirect_stderr(_io.StringIO()):
            rc = cmd_render(
                argparse.Namespace(
                    workspace=str(escape_ws),
                    out=None,
                    style="apa",
                    require_signature=False,
                )
            )
        if rc == 0 or outside_report.exists():
            errors.append("render allowed a plan output outside the workspace")

        # Test 8: plan-derived narrative inputs cannot read outside files.
        outside_input = Path(tmpdir) / "outside-secret.md"
        outside_input.write_text("EXTERNAL SECRET", encoding="utf-8")
        (escape_ws / "report.draft.md").unlink()
        escape_plan["tasks"][0]["inputs"] = ["../outside-secret.md"]
        escape_plan["tasks"][0]["outputs"] = ["research-output/report.md"]
        (escape_ws / "research-plan.json").write_text(
            json.dumps(escape_plan), encoding="utf-8"
        )
        with contextlib.redirect_stderr(_io.StringIO()):
            rc = cmd_render(
                argparse.Namespace(
                    workspace=str(escape_ws),
                    out=None,
                    style="apa",
                    require_signature=False,
                )
            )
        escaped_body = escape_ws / "research-output" / "report.md"
        if rc == 0 or escaped_body.exists():
            errors.append("render allowed a narrative input outside the workspace")

        # Test 9: lint's explicit report path is workspace-contained too.
        with contextlib.redirect_stderr(_io.StringIO()):
            rc = cmd_lint(
                argparse.Namespace(
                    workspace=str(escape_ws),
                    report=str(outside_input),
                    strict=True,
                    allow_unreferenced=False,
                )
            )
        if rc == 0:
            errors.append("lint accepted an explicit report outside the workspace")

        # Test 10: ledger metadata is inert in generated Markdown and HTML.
        hostile_rows = [
            {
                "record_type": "claim",
                "claim": (
                    "claim | <img src=x onerror=alert(1)>\n"
                    + GENERATED_EVIDENCE_END
                    + " SECRET_TOKEN_DO_NOT_LEAK"
                ),
                "source_title": '<script id="title-xss">alert(2)</script>',
                "source_url": "https://example.com/<svg/onload=alert(3)>",
                "confidence": '<img src=x onerror="alert(4)">',
            },
            {
                "record_type": "claim",
                "claim": "invalid URL scheme",
                "source_title": "Unsafe link",
                "source_url": "javascript:alert(5)",
                "confidence": "high",
            },
            {
                "record_type": "claim",
                "claim": "credential URL",
                "source_title": "Credential-bearing source",
                "source_url": "https://user:pass@example.com/private",
                "confidence": "low",
            },
        ]
        hostile_md = "\n".join(
            [*_build_evidence_block(hostile_rows), *_build_references_block(hostile_rows)]
        )
        if hostile_md.count(GENERATED_EVIDENCE_END) != 1:
            errors.append("ledger metadata injected a generated-block marker")
        for active_fragment in ("<script", "<img", "<svg", "javascript:", "user:pass"):
            if active_fragment.lower() in hostile_md.lower():
                errors.append(f"generated Markdown contains active fragment {active_fragment!r}")
        if "REDACTED" not in hostile_md or "SECRET_TOKEN_DO_NOT_LEAK" in hostile_md:
            errors.append("generated Markdown did not redact known secret material")
        if "[invalid URL omitted]" not in hostile_md:
            errors.append("generated Markdown did not omit an unsafe source URL")
        if _has_pandoc():
            hostile_md_path = Path(tmpdir) / "hostile-generated.md"
            hostile_html_path = Path(tmpdir) / "hostile-generated.html"
            hostile_md_path.write_text(hostile_md, encoding="utf-8")
            pandoc_result = subprocess.run(
                [
                    "pandoc",
                    str(hostile_md_path),
                    "--standalone",
                    "-o",
                    str(hostile_html_path),
                ],
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
            if pandoc_result.returncode != 0:
                errors.append("pandoc failed hostile generated-metadata regression")
            else:
                hostile_html = hostile_html_path.read_text(encoding="utf-8")
                active_html = re.search(
                    r"(?is)<(?:script|img|svg)\b[^>]*(?:on\w+\s*=)?",
                    hostile_html,
                )
                if active_html:
                    errors.append(
                        "generated ledger metadata produced an active HTML element: "
                        f"{active_html.group(0)!r}"
                    )

        # Test 11: investigative claims and leads stay in separate sections.
        partition_ws = Path(tmpdir) / "partition-workspace"
        partition_ws.mkdir()
        (partition_ws / "evidence").mkdir(exist_ok=True)
        (partition_ws / "evidence/C100.txt").write_bytes(b"Verified public finding.\n")
        h100 = "sha256:" + hashlib.sha256(b"Verified public finding.\n").hexdigest()
        (partition_ws / "activity-log.json").write_text(json.dumps([
            {"activity_id": "act-100", "branch_id": "documentary", "question_ids": ["Q1"], "action_type": "navigate", "outcome": "success", "started_at": "2026-05-18T00:00:00Z", "finished_at": "2026-05-18T00:00:01Z", "final_url": "https://example.com/official", "output_capture_ids": ["cap-100"]},
        ]), encoding="utf-8")
        (partition_ws / "capture-records.json").write_text(json.dumps([
            {"capture_id": "cap-100", "source_id": "src-100", "activity_id": "act-100", "branch_id": "documentary", "source_url": "https://example.com/official", "final_url": "https://example.com/official", "raw_text_ref": "evidence/C100.txt", "bytes_hash": h100, "byte_length": len(b"Verified public finding.\n")},
        ]), encoding="utf-8")

        partition_ledger = partition_ws / "evidence-ledger.csv"
        partition_rows = [
            {
                "claim_id": "C100",
                "claim": "verified public finding",
                "source_title": "Official source",
                "source_url": "https://example.com/official",
                "source_type": "official",
                "access_method": "fetch",
                "evidence": "verified",
                "quote_or_anchor": "Verified public finding.",
                "contradiction": "none",
                "confidence": "high",
                "record_type": "claim",
                "content_hash": h100,
                "snapshot_status": "intact",
                "source_access_class": "standard_public",
                "subject_class": "organization",
                "purpose_category": "general_research",
                "policy_tier": "R1",
                "data_sensitivity": "public",
                "discovery_disposition": "evidence",
                "reporting_disposition": "main_findings",
                "redaction_class": "none",
            },
            {
                "claim_id": "L100",
                "claim": "unverified community lead",
                "source_title": "Community source",
                "source_url": "https://example.com/community",
                "source_type": "community",
                "access_method": "fetch",
                "evidence": "lead only",
                "contradiction": "none",
                "confidence": "low",
                "record_type": "lead",
                "source_access_class": "standard_public",
                "subject_class": "organization",
                "purpose_category": "general_research",
                "policy_tier": "R1",
                "speaker_identity": "pseudonymous",
                "speaker_relationship": "commentary",
                "content_origin": "original",
                "lineage_id": "lineage:community-100",
                "data_sensitivity": "public",
                "discovery_disposition": "lead_only",
                "reporting_disposition": "non_official_unverified_leads",
                "redaction_class": "none",
            },
            {
                "claim_id": "E100",
                "claim": "excluded item that must not render",
                "source_title": "Excluded source",
                "source_url": "https://example.com/excluded",
                "source_type": "secondary",
                "access_method": "fetch",
                "evidence": "excluded",
                "contradiction": "none",
                "confidence": "low",
                "record_type": "claim",
                "source_access_class": "standard_public",
                "subject_class": "organization",
                "purpose_category": "general_research",
                "policy_tier": "R1",
                "data_sensitivity": "public",
                "discovery_disposition": "discarded",
                "reporting_disposition": "excluded",
                "redaction_class": "none",
            },
        ]
        with partition_ledger.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=_el_mod.FIELDS)
            writer.writeheader()
            writer.writerows(partition_rows)
        valid_partition_report = (
            "# Investigative report\n\n"
            "## Main findings\n\nVerified public finding. [ref:C100]\n\n"
            "## Non-official / unverified leads\n\nLead. [ref:L100]\n\n"
            "## Blocked / prohibited sources\n\nNone.\n\n"
            "## Contradictions and unknowns\n\nNone.\n"
        )
        (partition_ws / "report.md").write_text(
            valid_partition_report, encoding="utf-8"
        )
        partition_lint = argparse.Namespace(
            workspace=str(partition_ws),
            report=None,
            strict=True,
            allow_unreferenced=False,
        )
        with contextlib.redirect_stdout(_io.StringIO()), contextlib.redirect_stderr(
            _io.StringIO()
        ):
            partition_rc = cmd_lint(partition_lint)
        if partition_rc != 0:
            errors.append("valid investigative section partition failed lint")
        if any("E100" in line for line in _build_evidence_block(partition_rows)):
            errors.append("excluded claim leaked into generated Evidence Summary")
        (partition_ws / "report.md").write_text(
            "# Investigative report\n\n"
            "## Main findings\n\nVerified. [ref:C100] Lead. [ref:L100]\n\n"
            "## Non-official / unverified leads\n\nLead. [ref:L100]\n\n"
            "## Blocked / prohibited sources\n\nNone.\n\n"
            "## Contradictions and unknowns\n\nNone.\n",
            encoding="utf-8",
        )
        with contextlib.redirect_stdout(_io.StringIO()), contextlib.redirect_stderr(
            _io.StringIO()
        ):
            partition_bad_rc = cmd_lint(partition_lint)
        if partition_bad_rc == 0:
            errors.append("lead referenced outside lead section passed lint")
        (partition_ws / "report.md").write_text(
            valid_partition_report.replace(
                "Verified public finding. [ref:C100]", "Verified. [ref:C100] Excluded. [ref:E100]"
            ),
            encoding="utf-8",
        )
        with contextlib.redirect_stdout(_io.StringIO()), contextlib.redirect_stderr(
            _io.StringIO()
        ):
            excluded_bad_rc = cmd_lint(partition_lint)
        if excluded_bad_rc == 0:
            errors.append("excluded claim reference passed lint")

    if errors:
        print("report_render self-test FAILED:", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        return 1

    print("report_render self-test ok")
    return 0


# ---------------------------------------------------------------------------
# Main / argparse
# ---------------------------------------------------------------------------


def main() -> int:
    p = argparse.ArgumentParser(
        prog="report_render.py",
        description="Final report generator for research workspaces.",
    )
    sub = p.add_subparsers(dest="cmd", required=True)

    # init
    init_p = sub.add_parser("init", help="Write report.draft.md skeleton.")
    init_p.add_argument("--workspace", required=True, help="Research workspace directory.")

    # render
    render_p = sub.add_parser("render", help="Produce final report.md.")
    render_p.add_argument("--workspace", required=True, help="Research workspace directory.")
    render_p.add_argument("--style", default="apa", help="Citation style (default: apa).")
    render_p.add_argument("--out", default=None, help="Output path (default: workspace/report.md).")
    render_p.add_argument("--require-signature", action="store_true", default=False,
                          help="Preflight: require a ledger and valid HMAC sidecar.")

    # to-pdf
    pdf_p = sub.add_parser("to-pdf", help="Convert markdown to PDF via pandoc.")
    pdf_p.add_argument("--in", dest="input", required=True, help="Input markdown file.")
    pdf_p.add_argument("--out", required=True, help="Output PDF path.")

    # to-docx
    docx_p = sub.add_parser("to-docx", help="Convert markdown to DOCX via pandoc.")
    docx_p.add_argument("--in", dest="input", required=True, help="Input markdown file.")
    docx_p.add_argument("--out", required=True, help="Output DOCX path.")

    # to-html
    html_p = sub.add_parser("to-html", help="Convert markdown to HTML via pandoc.")
    html_p.add_argument("--in", dest="input", required=True, help="Input markdown file.")
    html_p.add_argument("--out", required=True, help="Output HTML path.")

    # list-styles
    sub.add_parser("list-styles", help="List available citation styles.")

    # lint
    lint_p = sub.add_parser("lint", help="Check workspace for issues.")
    lint_p.add_argument("--workspace", required=True, help="Research workspace directory.")
    lint_p.add_argument(
        "--strict",
        action="store_true",
        default=False,
        help="Fail when any record_type=claim is unreferenced (release gate default).",
    )
    lint_p.add_argument(
        "--allow-unreferenced",
        action="store_true",
        default=False,
        help="Manual override: warn instead of fail on unreferenced claims. Never used by release gates.",
    )
    lint_p.add_argument(
        "--report",
        default=None,
        help="Exact report path to lint (required by release gates; no fallback).",
    )
    lint_p.add_argument(
        "--regenerate-sidecar",
        action="store_true",
        default=False,
        help="Regenerate report-claims.json sidecar instead of failing on stale sidecar.",
    )
    lint_p.add_argument(
        "--verify-only",
        action="store_true",
        default=False,
        help="Read-only consumer verification: verify existing sidecars without writing or overwriting them.",
    )

    # self-test
    sub.add_parser("self-test", help="Run offline self-tests.")

    args = p.parse_args()

    if args.cmd == "init":
        return cmd_init(args)
    if args.cmd == "render":
        return cmd_render(args)
    if args.cmd == "to-pdf":
        return cmd_to_pdf(args)
    if args.cmd == "to-docx":
        return cmd_to_docx(args)
    if args.cmd == "to-html":
        return cmd_to_html(args)
    if args.cmd == "list-styles":
        return cmd_list_styles(args)
    if args.cmd == "lint":
        return cmd_lint(args)
    if args.cmd == "self-test":
        return cmd_self_test(args)

    p.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
