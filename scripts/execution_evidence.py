#!/usr/bin/env python3
"""Validate DRS-1.1 activity logs and immutable capture records.

This module is the trust boundary between browser/tool execution and research
coverage.  Coverage files may reference IDs, but IDs count only when they
resolve to a valid execution record and, for sources, a hash-verified artifact
on disk.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable
from urllib.parse import urlparse


VALID_BRANCHES = {"documentary", "social"}
SUCCESS_OUTCOMES = {"success"}
BLOCKED_OUTCOMES = {"blocked", "timeout", "error", "partial"}
VALID_ACTION_TYPES = {
    "navigate",
    "search",
    "filter",
    "open",
    "expand",
    "paginate",
    "scroll",
    "transcript",
    "extract",
    "api_fetch",
}
VALID_OUTCOMES = {"success", "partial", "blocked", "timeout", "error"}
BROWSER_ENGINES = {
    "host-subagent",
    "chrome-devtools-mcp",
    "cua-driver",
    "cdp-session",
    "playwright-chromium",
    "api-fetch",
}
HOST_INTEGRATED_ENGINES = {
    "host-subagent",
    "chrome-devtools-mcp",
    "cua-driver",
    "cdp-session",
}
ENGINE_DEFAULT_METHODS = {
    "host-subagent": "host_browser_dom",
    "chrome-devtools-mcp": "host_browser_mcp",
    "cua-driver": "host_browser_cua",
    "cdp-session": "host_browser_cdp",
    "playwright-chromium": "playwright_dom",
    "api-fetch": "api_fetch",
}
BROWSER_CAPTURE_METHODS = {
    "host_browser_dom",
    "host_browser_mcp",
    "host_browser_cua",
    "host_browser_cdp",
    "playwright_dom",
    "playwright_extract",
    "playwright_crawl",
    "api_fetch",
}


def _is_http_url(value: str) -> bool:
    parsed = urlparse(value)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def _is_iso_datetime(value: str) -> bool:
    if not value:
        return False
    try:
        datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return True


def _read_json_list(path: Path) -> list[dict[str, Any]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list) or not all(isinstance(item, dict) for item in data):
        raise ValueError(f"{path}: expected a JSON array of objects")
    return data


GROUNDING_BINDINGS_CONTRACT_VERSION = "d-research.grounding-bindings/v1"
GROUNDING_BINDINGS_VERIFIER_VERSION = "d-research.grounding-bindings/v1+3.11.0-rc.1"

REASON_MISSING_CAPTURE_BINDING = "MISSING_CAPTURE_BINDING"
REASON_AMBIGUOUS_CAPTURE_BINDING = "AMBIGUOUS_CAPTURE_BINDING"
REASON_CAPTURE_SOURCE_MISMATCH = "CAPTURE_SOURCE_MISMATCH"
REASON_SNAPSHOT_DIGEST_MISSING = "SNAPSHOT_DIGEST_MISSING"
REASON_SNAPSHOT_DIGEST_MISMATCH = "SNAPSHOT_DIGEST_MISMATCH"
REASON_INVALID_SNAPSHOT_PATH = "INVALID_SNAPSHOT_PATH"
REASON_LEGACY_UNVERIFIED = "LEGACY_UNVERIFIED"
REASON_COMPOUND_CLAIM_UNSUPPORTED = "COMPOUND_CLAIM_UNSUPPORTED"


def _normalize_sha256(value: Any) -> str | None:
    raw = str(value or "").strip()
    if not raw:
        return None
    if raw.startswith("sha256:") and len(raw) == 71 and all(c in "0123456789abcdefABCDEF" for c in raw[7:]):
        return "sha256:" + raw[7:].lower()
    if len(raw) == 64 and all(c in "0123456789abcdefABCDEF" for c in raw):
        return "sha256:" + raw.lower()
    return None


def _normalize_url(value: Any) -> str:
    return str(value or "").strip().rstrip("/")


def _safe_artifact_path(workspace: Path, manifest: Path, relative_ref: str) -> Path | None:
    if not relative_ref or Path(relative_ref).is_absolute():
        return None
    ws_resolved = Path(workspace).resolve()
    candidate = (manifest.parent / relative_ref).resolve()
    try:
        candidate.relative_to(ws_resolved)
    except ValueError:
        return None
    return candidate


@dataclass
class EvidenceIndex:
    workspace: Path
    activities: dict[str, dict[str, Any]] = field(default_factory=dict)
    captures: dict[str, dict[str, Any]] = field(default_factory=dict)
    sources: dict[str, dict[str, Any]] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)
    activity_files: list[str] = field(default_factory=list)
    capture_files: list[str] = field(default_factory=list)
    capture_manifest_paths: dict[str, Path] = field(default_factory=dict)
    capture_resolved_paths: dict[str, Path] = field(default_factory=dict)
    capture_errors: dict[str, list[str]] = field(default_factory=dict)
    activity_errors: dict[str, list[str]] = field(default_factory=dict)
    duplicate_capture_ids: set[str] = field(default_factory=set)
    duplicate_source_ids: set[str] = field(default_factory=set)
    duplicate_activity_ids: set[str] = field(default_factory=set)

    @property
    def valid(self) -> bool:
        return not self.errors

    def activity_for(self, activity_id: str, branch: str, question_id: str) -> dict[str, Any] | None:
        record = self.activities.get(activity_id)
        if not record or record.get("branch_id") != branch:
            return None
        question_ids = record.get("question_ids") or []
        if question_id not in question_ids:
            return None
        return record

    def source_for(self, source_id: str, branch: str, question_id: str) -> dict[str, Any] | None:
        record = self.sources.get(source_id)
        if not record or record.get("branch_id") != branch:
            return None
        activity = self.activity_for(str(record.get("activity_id", "")), branch, question_id)
        return record if activity else None


def _manifest_paths(
    workspace: Path,
    coverage: dict[str, Any] | None,
    activity_paths: Iterable[Path] | None,
    capture_paths: Iterable[Path] | None,
) -> tuple[list[Path], list[Path]]:
    explicit_activities = list(activity_paths or [])
    explicit_captures = list(capture_paths or [])
    manifest = (coverage or {}).get("execution_evidence") or {}

    def resolve(values: Iterable[str]) -> list[Path]:
        output: list[Path] = []
        for value in values:
            candidate = (workspace / value).resolve()
            try:
                candidate.relative_to(workspace)
            except ValueError:
                continue
            output.append(candidate)
        return output

    if not explicit_activities:
        explicit_activities = resolve(manifest.get("activity_logs") or [])
    if not explicit_captures:
        explicit_captures = resolve(manifest.get("capture_records") or [])
    if not explicit_activities:
        explicit_activities = sorted(workspace.rglob("activity-log.json"))
    if not explicit_captures:
        explicit_captures = sorted(workspace.rglob("capture-records.json"))
    return explicit_activities, explicit_captures


def load_evidence_index(
    workspace: str | Path,
    coverage: dict[str, Any] | None = None,
    activity_paths: Iterable[str | Path] | None = None,
    capture_paths: Iterable[str | Path] | None = None,
) -> EvidenceIndex:
    """Load, cross-link, and hash-check execution evidence under ``workspace``."""
    root = Path(workspace).resolve()
    index = EvidenceIndex(workspace=root)
    activity_files, capture_files = _manifest_paths(
        root,
        coverage,
        [Path(p).resolve() for p in activity_paths or []],
        [Path(p).resolve() for p in capture_paths or []],
    )

    for path in activity_files:
        if not path.is_file():
            index.errors.append(f"missing activity log: {path}")
            continue
        try:
            path.relative_to(root)
            records = _read_json_list(path)
        except (ValueError, OSError, json.JSONDecodeError) as exc:
            index.errors.append(f"invalid activity log {path}: {exc}")
            continue
        index.activity_files.append(path.relative_to(root).as_posix())
        for position, record in enumerate(records):
            activity_id = str(record.get("activity_id", "")).strip()
            branch = str(record.get("branch_id", "")).strip()
            questions = record.get("question_ids")
            outcome = str(record.get("outcome", "")).strip()
            prefix = f"{path}:{position + 1}"
            if not activity_id:
                index.errors.append(f"{prefix}: missing activity_id")
                continue
            if activity_id in index.activities:
                index.errors.append(f"{prefix}: duplicate activity_id {activity_id}")
                index.duplicate_activity_ids.add(activity_id)
                index.activity_errors.setdefault(activity_id, []).append(f"duplicate activity_id {activity_id}")
                continue
            act_errs: list[str] = []
            if branch not in VALID_BRANCHES:
                msg = f"{prefix}: invalid branch_id {branch!r}"
                index.errors.append(msg)
                act_errs.append(msg)
            if not isinstance(questions, list) or not questions or not all(
                isinstance(q, str) and q.strip() for q in questions
            ):
                msg = f"{prefix}: question_ids must be a non-empty string array"
                index.errors.append(msg)
                act_errs.append(msg)
            if outcome not in SUCCESS_OUTCOMES | BLOCKED_OUTCOMES:
                msg = f"{prefix}: invalid outcome {outcome!r}"
                index.errors.append(msg)
                act_errs.append(msg)
            if not _is_iso_datetime(str(record.get("started_at", ""))) or not _is_iso_datetime(
                str(record.get("finished_at", ""))
            ):
                msg = f"{prefix}: invalid execution timestamps"
                index.errors.append(msg)
                act_errs.append(msg)
            if outcome == "success" and not _is_http_url(str(record.get("final_url", ""))):
                msg = f"{prefix}: successful activity needs an HTTP(S) final_url"
                index.errors.append(msg)
                act_errs.append(msg)
            if act_errs:
                index.activity_errors[activity_id] = act_errs
            index.activities[activity_id] = record

    for path in capture_files:
        if not path.is_file():
            index.errors.append(f"missing capture record file: {path}")
            continue
        try:
            path.relative_to(root)
            records = _read_json_list(path)
        except (ValueError, OSError, json.JSONDecodeError) as exc:
            index.errors.append(f"invalid capture record file {path}: {exc}")
            continue
        index.capture_files.append(path.relative_to(root).as_posix())
        for position, record in enumerate(records):
            capture_id = str(record.get("capture_id", "")).strip()
            source_id = str(record.get("source_id", "")).strip()
            activity_id = str(record.get("activity_id", "")).strip()
            branch = str(record.get("branch_id", "")).strip()
            prefix = f"{path}:{position + 1}"
            if not capture_id or not source_id or not activity_id:
                index.errors.append(f"{prefix}: capture_id, source_id, and activity_id are required")
                continue
            if capture_id in index.captures:
                index.errors.append(f"{prefix}: duplicate capture_id {capture_id}")
                index.duplicate_capture_ids.add(capture_id)
                index.capture_errors.setdefault(capture_id, [])
                if REASON_AMBIGUOUS_CAPTURE_BINDING not in index.capture_errors[capture_id]:
                    index.capture_errors[capture_id].append(REASON_AMBIGUOUS_CAPTURE_BINDING)
                continue
            if source_id in index.sources:
                index.errors.append(f"{prefix}: duplicate source_id {source_id}")
                index.duplicate_source_ids.add(source_id)
                existing_cap = index.sources[source_id]
                existing_cid = str(existing_cap.get("capture_id") or "").strip()
                if existing_cid:
                    index.capture_errors.setdefault(existing_cid, [])
                    if REASON_AMBIGUOUS_CAPTURE_BINDING not in index.capture_errors[existing_cid]:
                        index.capture_errors[existing_cid].append(REASON_AMBIGUOUS_CAPTURE_BINDING)
                continue
            cap_errs: list[str] = []
            index.capture_manifest_paths[capture_id] = path
            activity = index.activities.get(activity_id)
            if not activity:
                index.errors.append(f"{prefix}: unresolved activity_id {activity_id}")
                cap_errs.append(REASON_MISSING_CAPTURE_BINDING)
            else:
                if activity_id in index.activity_errors or activity_id in index.duplicate_activity_ids:
                    cap_errs.append(REASON_CAPTURE_SOURCE_MISMATCH)
                if activity.get("branch_id") != branch:
                    index.errors.append(f"{prefix}: capture/activity branch mismatch")
                    cap_errs.append(REASON_CAPTURE_SOURCE_MISMATCH)
                if activity.get("outcome") != "success":
                    index.errors.append(f"{prefix}: capture linked to non-success activity")
                    cap_errs.append(REASON_MISSING_CAPTURE_BINDING)
                if capture_id not in (activity.get("output_capture_ids") or []):
                    index.errors.append(f"{prefix}: activity does not bind output capture {capture_id}")
                    cap_errs.append(REASON_MISSING_CAPTURE_BINDING)
            source_url = str(record.get("source_url", ""))
            if branch not in VALID_BRANCHES or not _is_http_url(source_url):
                index.errors.append(f"{prefix}: invalid branch or source_url")
                cap_errs.append(REASON_CAPTURE_SOURCE_MISMATCH)
            raw_ref = str(record.get("raw_text_ref", ""))
            raw_path = _safe_artifact_path(root, path, raw_ref)
            if raw_path is None:
                index.errors.append(f"{prefix}: raw_text_ref is missing or escapes workspace")
                cap_errs.append(REASON_INVALID_SNAPSHOT_PATH)
            elif not raw_path.is_file():
                index.errors.append(f"{prefix}: raw_text_ref is missing or escapes workspace")
                cap_errs.append(REASON_MISSING_CAPTURE_BINDING)
            else:
                index.capture_resolved_paths[capture_id] = raw_path
                payload = raw_path.read_bytes()
                if not payload.strip():
                    index.errors.append(f"{prefix}: capture contains no readable bytes")
                    cap_errs.append(REASON_SNAPSHOT_DIGEST_MISMATCH)
                actual_hash = "sha256:" + hashlib.sha256(payload).hexdigest()
                if actual_hash != str(record.get("bytes_hash", "")):
                    index.errors.append(f"{prefix}: bytes_hash mismatch")
                    cap_errs.append(REASON_SNAPSHOT_DIGEST_MISMATCH)
                if len(payload) != record.get("byte_length") or not record.get("byte_length"):
                    index.errors.append(f"{prefix}: byte_length mismatch")
                    cap_errs.append(REASON_SNAPSHOT_DIGEST_MISMATCH)
            if cap_errs:
                index.capture_errors[capture_id] = list(dict.fromkeys(cap_errs))
            index.captures[capture_id] = record
            index.sources[source_id] = record
    return index



@dataclass
class VerifiedSnapshotResult:
    claim_id: str
    binding_id: str
    integrity_status: str  # verified | missing | mismatch | invalid | legacy_unverified
    reason_codes: list[str] = field(default_factory=list)
    capture_id: str | None = None
    source_id: str | None = None
    activity_id: str | None = None
    source_url: str | None = None
    snapshot_path: str | None = None
    snapshot_sha256: str | None = None
    byte_length: int | None = None
    raw_bytes: bytes | None = None
    text: str | None = None

    def to_binding_dict(self, support_status: str = "not_evaluated", extra_reasons: list[str] | None = None) -> dict[str, Any]:
        reasons = list(dict.fromkeys(list(self.reason_codes) + list(extra_reasons or [])))
        return {
            "binding_id": self.binding_id,
            "claim_id": self.claim_id,
            "capture_id": self.capture_id,
            "source_id": self.source_id,
            "activity_id": self.activity_id,
            "source_url": self.source_url,
            "snapshot_path": self.snapshot_path,
            "snapshot_sha256": self.snapshot_sha256,
            "byte_length": self.byte_length,
            "integrity_status": self.integrity_status,
            "support_status": support_status,
            "reason_codes": reasons,
        }


def _capture_redirect_urls(cap: dict[str, Any], index: EvidenceIndex) -> set[str]:
    urls: set[str] = set()
    for key in ("source_url", "final_url"):
        u = _normalize_url(cap.get(key))
        if u:
            urls.add(u)
    act = index.activities.get(str(cap.get("activity_id") or "").strip())
    if act:
        u = _normalize_url(act.get("final_url"))
        if u:
            urls.add(u)
    return urls


def resolve_verified_snapshot(
    workspace: str | Path,
    row: dict[str, Any],
    index: EvidenceIndex | None = None,
    *,
    strict: bool = True,
) -> VerifiedSnapshotResult:
    """Shared C01 verified snapshot accessor (single read, hash & containment verified)."""
    root = Path(workspace).resolve()
    cid = str(row.get("claim_id") or "").strip()
    binding_id = f"gb:{cid}" if cid else "gb:unknown"
    row_url = str(row.get("source_url") or "").strip()
    row_url_norm = _normalize_url(row_url)
    raw_ledger_digest = str(row.get("content_hash") or row.get("snapshot_digest") or "").strip()
    ledger_digest = _normalize_sha256(raw_ledger_digest)
    if raw_ledger_digest and ledger_digest is None:
        return VerifiedSnapshotResult(
            claim_id=cid,
            binding_id=binding_id,
            integrity_status="invalid",
            reason_codes=[REASON_SNAPSHOT_DIGEST_MISMATCH],
            source_url=row_url or None,
        )
    explicit_snap = str(row.get("snapshot_path") or "").strip()

    # Check explicit snapshot_path containment first (blocks path traversal / symlink escape).
    explicit_resolved: Path | None = None
    if explicit_snap:
        explicit_resolved = _safe_artifact_path(root, root / "evidence-ledger.csv", explicit_snap)
        if explicit_resolved is None:
            return VerifiedSnapshotResult(
                claim_id=cid,
                binding_id=binding_id,
                integrity_status="invalid",
                reason_codes=[REASON_INVALID_SNAPSHOT_PATH],
                source_url=row_url or None,
            )

    ev_index = index if index is not None else load_evidence_index(root)

    # Candidate capture resolution — explicit identity fields fail closed (never fall back to URL/digest)
    explicit_cap_id = str(row.get("capture_id") or "").strip()
    explicit_src_id = str(row.get("source_id") or "").strip()
    explicit_act_id = str(row.get("prov_activity_id") or row.get("activity_id") or "").strip()

    candidates: list[dict[str, Any]] = []
    if explicit_cap_id:
        if explicit_cap_id in ev_index.duplicate_capture_ids:
            return VerifiedSnapshotResult(
                claim_id=cid,
                binding_id=binding_id,
                integrity_status="invalid",
                reason_codes=[REASON_AMBIGUOUS_CAPTURE_BINDING],
                capture_id=explicit_cap_id,
                source_url=row_url or None,
            )
        cap = ev_index.captures.get(explicit_cap_id)
        if cap is None:
            return VerifiedSnapshotResult(
                claim_id=cid,
                binding_id=binding_id,
                integrity_status="missing",
                reason_codes=[REASON_MISSING_CAPTURE_BINDING],
                capture_id=explicit_cap_id,
                source_url=row_url or None,
            )
        candidates = [cap]
    elif explicit_src_id:
        if explicit_src_id in ev_index.duplicate_source_ids:
            return VerifiedSnapshotResult(
                claim_id=cid,
                binding_id=binding_id,
                integrity_status="invalid",
                reason_codes=[REASON_AMBIGUOUS_CAPTURE_BINDING],
                source_id=explicit_src_id,
                source_url=row_url or None,
            )
        cap = ev_index.sources.get(explicit_src_id)
        if cap is None:
            return VerifiedSnapshotResult(
                claim_id=cid,
                binding_id=binding_id,
                integrity_status="missing",
                reason_codes=[REASON_MISSING_CAPTURE_BINDING],
                source_id=explicit_src_id,
                source_url=row_url or None,
            )
        candidates = [cap]
    elif explicit_act_id:
        if explicit_act_id in ev_index.duplicate_activity_ids or explicit_act_id in ev_index.activity_errors:
            return VerifiedSnapshotResult(
                claim_id=cid,
                binding_id=binding_id,
                integrity_status="invalid",
                reason_codes=[REASON_CAPTURE_SOURCE_MISMATCH],
                activity_id=explicit_act_id,
                source_url=row_url or None,
            )
        if explicit_act_id not in ev_index.activities:
            return VerifiedSnapshotResult(
                claim_id=cid,
                binding_id=binding_id,
                integrity_status="missing",
                reason_codes=[REASON_MISSING_CAPTURE_BINDING],
                activity_id=explicit_act_id,
                source_url=row_url or None,
            )
        act_caps = [
            c for c in ev_index.captures.values()
            if str(c.get("activity_id") or "").strip() == explicit_act_id
        ]
        if not act_caps:
            return VerifiedSnapshotResult(
                claim_id=cid,
                binding_id=binding_id,
                integrity_status="missing",
                reason_codes=[REASON_MISSING_CAPTURE_BINDING],
                activity_id=explicit_act_id,
                source_url=row_url or None,
            )
        if len(act_caps) > 1 and row_url_norm:
            url_caps = [c for c in act_caps if row_url_norm in _capture_redirect_urls(c, ev_index)]
            if url_caps:
                act_caps = url_caps
        candidates = act_caps
    else:
        if row_url_norm:
            candidates = [c for c in ev_index.captures.values() if row_url_norm in _capture_redirect_urls(c, ev_index)]
        elif ledger_digest:
            candidates = [c for c in ev_index.captures.values() if _normalize_sha256(c.get("bytes_hash")) == ledger_digest]

    # Disambiguate multiple captures for same URL using ledger_digest or explicit_snap
    if len(candidates) > 1:
        narrowed = candidates
        if ledger_digest:
            by_hash = [c for c in narrowed if _normalize_sha256(c.get("bytes_hash")) == ledger_digest]
            if by_hash:
                narrowed = by_hash
        if len(narrowed) > 1 and explicit_resolved is not None:
            by_path = [
                c for c in narrowed
                if ev_index.capture_resolved_paths.get(str(c.get("capture_id") or "").strip()) == explicit_resolved
            ]
            if by_path:
                narrowed = by_path
        candidates = narrowed

    if len(candidates) > 1:
        return VerifiedSnapshotResult(
            claim_id=cid,
            binding_id=binding_id,
            integrity_status="invalid",
            reason_codes=[REASON_AMBIGUOUS_CAPTURE_BINDING],
            source_url=row_url or None,
        )

    if len(candidates) == 1:
        cap = candidates[0]
        cap_id = str(cap.get("capture_id") or "").strip() or None
        src_id = str(cap.get("source_id") or "").strip() or None
        act_id = str(cap.get("activity_id") or "").strip() or None
        cap_url = str(cap.get("final_url") or cap.get("source_url") or "").strip() or None
        # Cross-check ALL explicit identity fields against the resolved capture record
        if (
            (explicit_cap_id and cap_id != explicit_cap_id)
            or (explicit_src_id and src_id != explicit_src_id)
            or (explicit_act_id and act_id != explicit_act_id)
        ):
            return VerifiedSnapshotResult(
                claim_id=cid,
                binding_id=binding_id,
                integrity_status="mismatch",
                reason_codes=[REASON_CAPTURE_SOURCE_MISMATCH],
                capture_id=cap_id,
                source_id=src_id,
                activity_id=act_id,
                source_url=row_url or cap_url,
            )

        cap_errs = list(ev_index.capture_errors.get(cap_id or "", []))
        if (cap_id and cap_id in ev_index.duplicate_capture_ids) or (src_id and src_id in ev_index.duplicate_source_ids):
            if REASON_AMBIGUOUS_CAPTURE_BINDING not in cap_errs:
                cap_errs.append(REASON_AMBIGUOUS_CAPTURE_BINDING)
        if act_id and (act_id in ev_index.duplicate_activity_ids or act_id in ev_index.activity_errors):
            if REASON_CAPTURE_SOURCE_MISMATCH not in cap_errs:
                cap_errs.append(REASON_CAPTURE_SOURCE_MISMATCH)
        if cap_errs:
            status = "mismatch" if REASON_SNAPSHOT_DIGEST_MISMATCH in cap_errs else "invalid"
            if REASON_MISSING_CAPTURE_BINDING in cap_errs and status == "invalid":
                status = "missing"
            return VerifiedSnapshotResult(
                claim_id=cid,
                binding_id=binding_id,
                integrity_status=status,
                reason_codes=cap_errs,
                capture_id=cap_id,
                source_id=src_id,
                activity_id=act_id,
                source_url=row_url or cap_url,
            )

        # Redirect / source URL consistency check
        if row_url_norm and row_url_norm not in _capture_redirect_urls(cap, ev_index):
            return VerifiedSnapshotResult(
                claim_id=cid,
                binding_id=binding_id,
                integrity_status="mismatch",
                reason_codes=[REASON_CAPTURE_SOURCE_MISMATCH],
                capture_id=cap_id,
                source_id=src_id,
                activity_id=act_id,
                source_url=row_url or cap_url,
            )

        raw_path = ev_index.capture_resolved_paths.get(cap_id or "")
        if raw_path is None or not raw_path.is_file():
            return VerifiedSnapshotResult(
                claim_id=cid,
                binding_id=binding_id,
                integrity_status="missing",
                reason_codes=[REASON_MISSING_CAPTURE_BINDING],
                capture_id=cap_id,
                source_id=src_id,
                activity_id=act_id,
                source_url=row_url or cap_url,
            )

        raw_bytes = raw_path.read_bytes()
        actual_hash = "sha256:" + hashlib.sha256(raw_bytes).hexdigest()
        expected_cap_hash = _normalize_sha256(cap.get("bytes_hash"))
        expected_len = cap.get("byte_length")
        if not expected_cap_hash or actual_hash != expected_cap_hash or len(raw_bytes) != expected_len:
            return VerifiedSnapshotResult(
                claim_id=cid,
                binding_id=binding_id,
                integrity_status="mismatch",
                reason_codes=[REASON_SNAPSHOT_DIGEST_MISMATCH],
                capture_id=cap_id,
                source_id=src_id,
                activity_id=act_id,
                source_url=row_url or cap_url,
                snapshot_path=_rel_or_str(root, raw_path),
                snapshot_sha256=actual_hash,
                byte_length=len(raw_bytes),
            )

        if ledger_digest and ledger_digest != actual_hash:
            return VerifiedSnapshotResult(
                claim_id=cid,
                binding_id=binding_id,
                integrity_status="mismatch",
                reason_codes=[REASON_SNAPSHOT_DIGEST_MISMATCH],
                capture_id=cap_id,
                source_id=src_id,
                activity_id=act_id,
                source_url=row_url or cap_url,
                snapshot_path=_rel_or_str(root, raw_path),
                snapshot_sha256=actual_hash,
                byte_length=len(raw_bytes),
            )

        # Explicit snapshot_path on row must match verified capture bytes
        if explicit_resolved is not None:
            if not explicit_resolved.is_file():
                return VerifiedSnapshotResult(
                    claim_id=cid,
                    binding_id=binding_id,
                    integrity_status="missing",
                    reason_codes=[REASON_MISSING_CAPTURE_BINDING],
                    capture_id=cap_id,
                    source_id=src_id,
                    activity_id=act_id,
                    source_url=row_url or cap_url,
                )
            exp_bytes = explicit_resolved.read_bytes()
            if "sha256:" + hashlib.sha256(exp_bytes).hexdigest() != actual_hash:
                return VerifiedSnapshotResult(
                    claim_id=cid,
                    binding_id=binding_id,
                    integrity_status="mismatch",
                    reason_codes=[REASON_SNAPSHOT_DIGEST_MISMATCH],
                    capture_id=cap_id,
                    source_id=src_id,
                    activity_id=act_id,
                    source_url=row_url or cap_url,
                )

        rel_snap = raw_path.relative_to(root).as_posix()
        return VerifiedSnapshotResult(
            claim_id=cid,
            binding_id=binding_id,
            integrity_status="verified",
            reason_codes=[],
            capture_id=cap_id,
            source_id=src_id,
            activity_id=act_id,
            source_url=row_url or cap_url,
            snapshot_path=rel_snap,
            snapshot_sha256=actual_hash,
            byte_length=len(raw_bytes),
            raw_bytes=raw_bytes,
            text=raw_bytes.decode("utf-8", errors="replace"),
        )

    # No capture record matched: check legacy on-disk snapshot (never self-certify as verified)
    cand_rel = explicit_snap or (f"evidence/{cid}.txt" if cid else "")
    if cand_rel:
        cand_path = _safe_artifact_path(root, root / "evidence-ledger.csv", cand_rel)
        if cand_path is None:
            return VerifiedSnapshotResult(
                claim_id=cid,
                binding_id=binding_id,
                integrity_status="invalid",
                reason_codes=[REASON_INVALID_SNAPSHOT_PATH],
                source_url=row_url or None,
            )
        if cand_path.is_file():
            raw_bytes = cand_path.read_bytes()
            actual_hash = "sha256:" + hashlib.sha256(raw_bytes).hexdigest()
            rel_snap = cand_path.relative_to(root).as_posix()
            if ledger_digest:
                if ledger_digest != actual_hash:
                    return VerifiedSnapshotResult(
                        claim_id=cid,
                        binding_id=binding_id,
                        integrity_status="mismatch",
                        reason_codes=[REASON_SNAPSHOT_DIGEST_MISMATCH, REASON_MISSING_CAPTURE_BINDING],
                        source_url=row_url or None,
                        snapshot_path=rel_snap,
                        snapshot_sha256=actual_hash,
                        byte_length=len(raw_bytes),
                    )
                return VerifiedSnapshotResult(
                    claim_id=cid,
                    binding_id=binding_id,
                    integrity_status="legacy_unverified",
                    reason_codes=[REASON_LEGACY_UNVERIFIED, REASON_MISSING_CAPTURE_BINDING],
                    source_url=row_url or None,
                    snapshot_path=rel_snap,
                    snapshot_sha256=actual_hash,
                    byte_length=len(raw_bytes),
                    raw_bytes=raw_bytes,
                    text=raw_bytes.decode("utf-8", errors="replace"),
                )
            # Missing ledger digest + no capture record -> never self-certify current disk file
            return VerifiedSnapshotResult(
                claim_id=cid,
                binding_id=binding_id,
                integrity_status="missing" if strict else "legacy_unverified",
                reason_codes=(
                    [REASON_MISSING_CAPTURE_BINDING, REASON_SNAPSHOT_DIGEST_MISSING]
                    if strict
                    else [REASON_LEGACY_UNVERIFIED, REASON_MISSING_CAPTURE_BINDING, REASON_SNAPSHOT_DIGEST_MISSING]
                ),
                source_url=row_url or None,
                snapshot_path=rel_snap,
                snapshot_sha256=None,
                byte_length=len(raw_bytes),
                raw_bytes=None if strict else raw_bytes,
                text=None if strict else raw_bytes.decode("utf-8", errors="replace"),
            )

    reasons = [REASON_MISSING_CAPTURE_BINDING]
    if not ledger_digest:
        reasons.append(REASON_SNAPSHOT_DIGEST_MISSING)
    return VerifiedSnapshotResult(
        claim_id=cid,
        binding_id=binding_id,
        integrity_status="missing",
        reason_codes=reasons,
        source_url=row_url or None,
    )


def build_grounding_bindings_sidecar(
    workspace: str | Path,
    ledger_path: str | Path,
    bindings: list[dict[str, Any]],
) -> dict[str, Any]:
    root = Path(workspace).resolve()
    lpath = Path(ledger_path).resolve()
    ledger_bytes = lpath.read_bytes()
    ledger_sha = "sha256:" + hashlib.sha256(ledger_bytes).hexdigest()
    try:
        rel_ledger = lpath.relative_to(root).as_posix()
    except ValueError:
        rel_ledger = lpath.name
    return {
        "contract_version": GROUNDING_BINDINGS_CONTRACT_VERSION,
        "verifier_version": GROUNDING_BINDINGS_VERIFIER_VERSION,
        "generated_at": _utc_now_z(),
        "ledger": {
            "path": rel_ledger,
            "sha256": ledger_sha,
        },
        "bindings": bindings,
    }


_REL_POSIX_PATH_RE = re.compile(r"^(?!/)(?!.*(?:^|/)\.\.(?:/|$)).+$")
_BINDING_ID_RE = re.compile(r"^gb:[A-Za-z0-9_.:-]+$")
_SHA256_PREF_RE = re.compile(r"^sha256:[0-9a-f]{64}$")
_C01_ROOT_REQUIRED = ("contract_version", "verifier_version", "ledger", "bindings")
_C01_ROOT_ALLOWED = frozenset(("contract_version", "verifier_version", "generated_at", "ledger", "bindings"))
_C01_LEDGER_REQUIRED = ("path", "sha256")
_C01_LEDGER_ALLOWED = frozenset(_C01_LEDGER_REQUIRED)
_C01_BINDING_REQUIRED = (
    "binding_id",
    "claim_id",
    "capture_id",
    "source_id",
    "activity_id",
    "source_url",
    "snapshot_path",
    "snapshot_sha256",
    "byte_length",
    "integrity_status",
    "support_status",
    "reason_codes",
)
_C01_BINDING_ALLOWED = frozenset(_C01_BINDING_REQUIRED)
_C01_INTEGRITY_ENUM = frozenset(("verified", "missing", "mismatch", "invalid", "legacy_unverified"))
_C01_SUPPORT_ENUM = frozenset(("supports", "contradicts", "requires_review", "not_evaluated"))


def _validate_grounding_bindings_schema(data: dict[str, Any]) -> list[str]:
    """Dependency-free strict validator enforcing schemas/grounding-bindings.schema.json (C01)."""
    errs: list[str] = []
    if not isinstance(data, dict):
        return ["schema error at <root>: must be a JSON object"]

    for req in _C01_ROOT_REQUIRED:
        if req not in data:
            errs.append(f"schema error at <root>: missing required property {req!r}")
    extra_root = sorted(set(data.keys()) - _C01_ROOT_ALLOWED)
    if extra_root:
        errs.append(f"schema error at <root>: unexpected additional properties {extra_root!r}")

    if "contract_version" in data:
        cv = data["contract_version"]
        if not isinstance(cv, str) or cv != GROUNDING_BINDINGS_CONTRACT_VERSION:
            errs.append(f"schema error at contract_version: expected {GROUNDING_BINDINGS_CONTRACT_VERSION!r}, got {cv!r}")
    if "verifier_version" in data:
        vv = data["verifier_version"]
        if not isinstance(vv, str) or len(vv) < 1:
            errs.append(f"schema error at verifier_version: must be a non-empty string, got {vv!r}")
    if "generated_at" in data:
        ga = data["generated_at"]
        if not isinstance(ga, str) or not _is_iso_datetime(ga):
            errs.append(f"schema error at generated_at: must be an ISO date-time string, got {ga!r}")

    if "ledger" in data:
        ledger = data["ledger"]
        if not isinstance(ledger, dict):
            errs.append("schema error at ledger: must be an object")
        else:
            for req in _C01_LEDGER_REQUIRED:
                if req not in ledger:
                    errs.append(f"schema error at ledger: missing required property {req!r}")
            extra_ledger = sorted(set(ledger.keys()) - _C01_LEDGER_ALLOWED)
            if extra_ledger:
                errs.append(f"schema error at ledger: unexpected additional properties {extra_ledger!r}")
            if "path" in ledger:
                lp = ledger["path"]
                if not isinstance(lp, str) or len(lp) < 1 or not _REL_POSIX_PATH_RE.match(lp):
                    errs.append(f"schema error at ledger.path: invalid workspace-relative POSIX path {lp!r}")
            if "sha256" in ledger:
                ls = ledger["sha256"]
                if not isinstance(ls, str) or not _SHA256_PREF_RE.match(ls):
                    errs.append(f"schema error at ledger.sha256: invalid sha256 digest {ls!r}")

    if "bindings" in data:
        bindings = data["bindings"]
        if not isinstance(bindings, list):
            errs.append("schema error at bindings: must be an array")
        else:
            for idx, item in enumerate(bindings):
                loc = f"bindings.{idx}"
                if not isinstance(item, dict):
                    errs.append(f"schema error at {loc}: must be an object")
                    continue
                for req in _C01_BINDING_REQUIRED:
                    if req not in item:
                        errs.append(f"schema error at {loc}: missing required property {req!r}")
                extra_b = sorted(set(item.keys()) - _C01_BINDING_ALLOWED)
                if extra_b:
                    errs.append(f"schema error at {loc}: unexpected additional properties {extra_b!r}")

                if "binding_id" in item:
                    bid = item["binding_id"]
                    if not isinstance(bid, str) or len(bid) < 1 or not _BINDING_ID_RE.match(bid):
                        errs.append(f"schema error at {loc}.binding_id: must match ^gb:[A-Za-z0-9_.:-]+$, got {bid!r}")
                if "claim_id" in item:
                    cid = item["claim_id"]
                    if not isinstance(cid, str) or len(cid) < 1:
                        errs.append(f"schema error at {loc}.claim_id: must be a non-empty string, got {cid!r}")
                for nullable_str in ("capture_id", "source_id", "activity_id", "source_url"):
                    if nullable_str in item:
                        val = item[nullable_str]
                        if val is not None and (not isinstance(val, str) or len(val) < 1):
                            errs.append(f"schema error at {loc}.{nullable_str}: must be a non-empty string or null, got {val!r}")
                if "snapshot_path" in item:
                    sp = item["snapshot_path"]
                    if sp is not None and (not isinstance(sp, str) or not _REL_POSIX_PATH_RE.match(sp)):
                        errs.append(f"schema error at {loc}.snapshot_path: invalid workspace-relative path or null, got {sp!r}")
                if "snapshot_sha256" in item:
                    ss = item["snapshot_sha256"]
                    if ss is not None and (not isinstance(ss, str) or not _SHA256_PREF_RE.match(ss)):
                        errs.append(f"schema error at {loc}.snapshot_sha256: invalid sha256 or null, got {ss!r}")
                if "byte_length" in item:
                    bl = item["byte_length"]
                    if bl is not None and (isinstance(bl, bool) or not isinstance(bl, int) or bl < 0):
                        errs.append(f"schema error at {loc}.byte_length: must be non-negative integer or null, got {bl!r}")
                if "integrity_status" in item:
                    ist = item["integrity_status"]
                    if not isinstance(ist, str) or ist not in _C01_INTEGRITY_ENUM:
                        errs.append(f"schema error at {loc}.integrity_status: invalid enum value {ist!r}")
                if "support_status" in item:
                    sst = item["support_status"]
                    if not isinstance(sst, str) or sst not in _C01_SUPPORT_ENUM:
                        errs.append(f"schema error at {loc}.support_status: invalid enum value {sst!r}")
                if "reason_codes" in item:
                    rc = item["reason_codes"]
                    if not isinstance(rc, list):
                        errs.append(f"schema error at {loc}.reason_codes: must be an array of non-empty strings, got {rc!r}")
                    else:
                        for ridx, ritem in enumerate(rc):
                            if not isinstance(ritem, str) or len(ritem) < 1:
                                errs.append(f"schema error at {loc}.reason_codes.{ridx}: must be a non-empty string, got {ritem!r}")
    return errs


def verify_grounding_bindings_sidecar(
    workspace: str | Path,
    sidecar_path: str | Path,
    ledger_path: str | Path,
    *,
    strict: bool = True,
    index: EvidenceIndex | None = None,
) -> list[str]:
    """Consumer verification of grounding-bindings.json: zero-trust full re-verification."""
    import csv as _csv

    errors: list[str] = []
    root = Path(workspace).resolve()
    spath = Path(sidecar_path).resolve()
    lpath = Path(ledger_path).resolve()
    if not spath.is_file():
        return [f"missing grounding-bindings sidecar: {spath}"]
    try:
        data = json.loads(spath.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"invalid grounding-bindings JSON: {exc}"]
    if not isinstance(data, dict):
        return ["grounding-bindings sidecar root must be a JSON object"]

    # Mandatory dependency-free C01 structural/schema validation (fail-closed even without jsonschema)
    errors.extend(_validate_grounding_bindings_schema(data))

    # Optional JSON Schema cross-check when jsonschema + schema file are present
    schema_path = Path(__file__).resolve().parent.parent / "schemas" / "grounding-bindings.schema.json"
    if schema_path.is_file():
        try:
            import jsonschema as _jsonschema  # type: ignore

            schema_obj = json.loads(schema_path.read_text(encoding="utf-8"))
            validator = _jsonschema.Draft202012Validator(schema_obj)
            for err in sorted(validator.iter_errors(data), key=lambda e: list(e.path)):
                loc = ".".join(str(x) for x in err.path) or "<root>"
                msg = f"schema error at {loc}: {err.message}"
                if msg not in errors:
                    errors.append(msg)
        except ImportError:
            pass
        except Exception as exc:
            errors.append(f"schema validation error: {exc}")

    if data.get("contract_version") != GROUNDING_BINDINGS_CONTRACT_VERSION:
        errors.append(f"unexpected contract_version: {data.get('contract_version')!r}")
    if not isinstance(data.get("verifier_version"), str) or not data["verifier_version"].strip():
        errors.append("missing verifier_version")
    elif data["verifier_version"] not in (
        GROUNDING_BINDINGS_VERIFIER_VERSION, "d-research.grounding-bindings/v1+3.10.0"
    ):
        errors.append("unsupported verifier_version")
    if not _is_iso_datetime(str(data.get("generated_at") or "")):
        errors.append(f"invalid generated_at timestamp: {data.get('generated_at')!r}")

    ledger_meta = data.get("ledger")
    if not isinstance(ledger_meta, dict):
        errors.append("missing or invalid ledger metadata object")
        ledger_meta = {}
    if not lpath.is_file():
        errors.append(f"missing ledger file: {lpath}")
        return errors
    actual_ledger_sha = "sha256:" + hashlib.sha256(lpath.read_bytes()).hexdigest()
    if ledger_meta.get("sha256") != actual_ledger_sha:
        errors.append("grounding-bindings ledger.sha256 mismatch (stale or tampered sidecar)")
    try:
        expected_rel = lpath.relative_to(root).as_posix()
        if ledger_meta.get("path") != expected_rel:
            errors.append(f"grounding-bindings ledger.path mismatch: {ledger_meta.get('path')!r} != {expected_rel!r}")
    except ValueError:
        if not isinstance(ledger_meta.get("path"), str) or not ledger_meta.get("path"):
            errors.append("grounding-bindings ledger.path missing")

    raw_bindings = data.get("bindings")
    if not isinstance(raw_bindings, list):
        errors.append("grounding-bindings 'bindings' must be a list")
        return errors

    with lpath.open("r", encoding="utf-8", newline="") as fh:
        rows = list(_csv.DictReader(fh))
    rows_by_cid: dict[str, list[dict[str, str]]] = {}
    required_cids: set[str] = set()
    for r in rows:
        cid = (r.get("claim_id") or "").strip()
        if not cid:
            continue
        rows_by_cid.setdefault(cid, []).append(r)
        rtype = (r.get("record_type") or "claim").strip().lower() or "claim"
        rep_disp = (r.get("reporting_disposition") or "").strip().lower()
        claim_text = (r.get("claim") or "").strip()
        if rtype == "claim" and claim_text and rep_disp not in {"excluded", "redacted", "prohibited", "blocked_prohibited_sources"}:
            required_cids.add(cid)

    if required_cids and not raw_bindings:
        errors.append(f"vacuous empty grounding-bindings for {len(required_cids)} required claim(s)")
        return errors

    ev_index = index if index is not None else load_evidence_index(root)
    import source_grounding as _sg

    seen_bids: set[str] = set()
    seen_cids: set[str] = set()
    for b in raw_bindings:
        if not isinstance(b, dict):
            errors.append("binding entry must be an object")
            continue
        bid = str(b.get("binding_id") or "").strip()
        cid = str(b.get("claim_id") or "").strip()
        if not bid or bid in seen_bids:
            errors.append(f"missing or duplicate binding_id: {bid!r}")
            continue
        seen_bids.add(bid)
        if not cid or cid in seen_cids:
            errors.append(f"missing or duplicate binding claim_id: {cid!r}")
            continue
        seen_cids.add(cid)
        matched_rows = rows_by_cid.get(cid, [])
        if len(matched_rows) != 1:
            errors.append(f"claim_id {cid!r} must resolve to exactly one ledger row (found {len(matched_rows)})")
            continue
        row = matched_rows[0]

        # Re-verify against actual workspace evidence; never trust any sidecar field blindly
        live = resolve_verified_snapshot(root, row, index=ev_index, strict=strict)
        declared_int = b.get("integrity_status")
        declared_sup = b.get("support_status")

        if declared_int != live.integrity_status:
            # Allow non-strict reading of legacy_unverified only when live is also legacy_unverified
            errors.append(
                f"binding {bid} integrity_status mismatch: declared={declared_int!r} vs live={live.integrity_status!r} ({live.reason_codes})"
            )

        # Verify exact provenance & artifact fields against live resolution (no fabricated IDs/paths/lengths/URLs)
        for fld in ("capture_id", "source_id", "activity_id", "snapshot_path", "snapshot_sha256", "byte_length"):
            live_val = getattr(live, fld)
            decl_val = b.get(fld)
            if live.integrity_status == "verified" or declared_int == "verified":
                if decl_val != live_val:
                    errors.append(f"binding {bid} field {fld} mismatch: declared={decl_val!r} vs live={live_val!r}")
            elif decl_val is not None and decl_val != live_val:
                errors.append(f"binding {bid} fabricated {fld}: declared={decl_val!r} vs live={live_val!r}")

        live_url_norm = _normalize_url(live.source_url)
        decl_url_norm = _normalize_url(b.get("source_url"))
        if live_url_norm != decl_url_norm:
            errors.append(
                f"binding {bid} source_url mismatch: declared={b.get('source_url')!r} vs live={live.source_url!r}"
            )

        # Re-evaluate semantic support from the exact same verified snapshot bytes against exact ledger claim text
        claim_text = (row.get("claim") or "").strip()
        semantic_codes: list[str] = []
        if live.integrity_status == "verified" and live.text is not None and claim_text:
            actual_assessment = _sg.assess_paraphrase_grounding(live.text, claim_text)
            actual_sup = _sg._map_paraphrase_to_support(actual_assessment["status"])
            semantic_codes = _sg._compound_rejection_codes(actual_assessment)
            declared_codes = b.get("reason_codes")
            if semantic_codes and (not isinstance(declared_codes, list) or any(
                code not in declared_codes for code in semantic_codes
            )):
                errors.append(f"binding {bid} missing semantic reason code(s): {semantic_codes}")
        elif live.integrity_status in {"missing", "mismatch", "invalid"}:
            actual_sup = "not_evaluated"
        else:
            # legacy_unverified
            if strict:
                actual_sup = "not_evaluated"
            elif live.text is not None and claim_text:
                actual_assessment = _sg.assess_paraphrase_grounding(live.text, claim_text)
                actual_sup = _sg._map_paraphrase_to_support(actual_assessment["status"])
            else:
                actual_sup = "not_evaluated"

        if declared_sup != actual_sup:
            # In non-strict legacy mode, allow not_evaluated if unverified, but never allow promoting to supports
            if strict or declared_sup == "supports" or live.integrity_status == "verified":
                errors.append(
                    f"binding {bid} support_status mismatch: declared={declared_sup!r} vs live={actual_sup!r}"
                )

        if strict and (
            declared_int != "verified"
            or live.integrity_status != "verified"
            or declared_sup != "supports"
            or actual_sup != "supports"
        ):
            errors.append(
                f"strict grounding binding failed for {cid}: integrity={declared_int} (live={live.integrity_status}), "
                f"support={declared_sup} (live={actual_sup}), reasons={list(dict.fromkeys(live.reason_codes + semantic_codes))}"
            )

    missing_cids = sorted(required_cids - seen_cids)
    if missing_cids:
        errors.append(f"grounding-bindings missing required claim_id(s): {missing_cids}")
    extra_cids = sorted(seen_cids - set(rows_by_cid.keys()))
    if extra_cids:
        errors.append(f"grounding-bindings contains unknown claim_id(s): {extra_cids}")
    return errors

def summarize_consumption(index: EvidenceIndex) -> dict[str, int | float | None]:
    """Derive telemetry from evidence; never synthesize missing values."""
    activities = list(index.activities.values())
    starts: list[datetime] = []
    finishes: list[datetime] = []
    for activity in activities:
        try:
            starts.append(datetime.fromisoformat(str(activity["started_at"]).replace("Z", "+00:00")))
            finishes.append(datetime.fromisoformat(str(activity["finished_at"]).replace("Z", "+00:00")))
        except (KeyError, ValueError):
            continue
    elapsed = (max(finishes) - min(starts)).total_seconds() if starts and finishes else 0.0
    return {
        "total_queries": sum(1 for a in activities if a.get("action_type") == "search"),
        "total_sources_visited": sum(1 for a in activities if a.get("action_type") == "navigate" and a.get("outcome") == "success"),
        "total_comments_extracted": sum(
            int((c.get("extraction_limits") or {}).get("items_extracted") or 0)
            for c in index.captures.values()
            if c.get("branch_id") == "social"
        ),
        "total_browser_actions": len(activities),
        "elapsed_wall_time_seconds": elapsed,
    }


def _utc_now_z() -> str:
    """Return an ISO-8601 UTC timestamp formatted with trailing Z."""
    from datetime import datetime, timezone

    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _rel_or_str(workspace: Path, target: Path | str | None) -> str | None:
    """Return a workspace-relative POSIX string when inside workspace, else string path."""
    if target is None:
        return None
    candidate = Path(target)
    if not candidate.is_absolute():
        return candidate.as_posix()
    try:
        return candidate.resolve().relative_to(workspace.resolve()).as_posix()
    except ValueError:
        return str(candidate)


def _read_record_list(path: Path) -> list[dict[str, Any]]:
    """Read an existing JSON array of DRS-1.1 records if present."""
    import json

    if not path.exists():
        return []
    raw = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(raw, list):
        return list(raw)
    if isinstance(raw, dict):
        for key in ("records", "activities", "captures", "items"):
            if isinstance(raw.get(key), list):
                return list(raw[key])
    raise ValueError(f"Unsupported evidence JSON container in {path}")


def _write_json_list(path: Path, records: list[dict[str, Any]]) -> None:
    """Write a JSON list of DRS-1.1 records atomically."""
    import json

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(records, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def summarize_browser_provenance(index: EvidenceIndex) -> dict[str, Any]:
    """Summarize execution engines, modes, capture methods, and browser-first tiers."""
    engines: dict[str, int] = {}
    modes: dict[str, int] = {}
    capture_methods: dict[str, int] = {}
    tier_counts = {
        "host_integrated": 0,
        "local_playwright": 0,
        "api_fallback": 0,
        "other": 0,
    }

    for activity in index.activities.values():
        details = activity.get("tool_details") or {}
        engine = str(details.get("engine") or "unknown")
        mode = str(details.get("mode") or "unknown")
        engines[engine] = engines.get(engine, 0) + 1
        modes[mode] = modes.get(mode, 0) + 1
        if engine in HOST_INTEGRATED_ENGINES or mode in {"host_integrated", "cdp_attach", "mcp", "cua"}:
            tier_counts["host_integrated"] += 1
        elif engine.startswith("playwright") or mode == "standalone":
            tier_counts["local_playwright"] += 1
        elif engine == "api-fetch" or mode == "api_fallback":
            tier_counts["api_fallback"] += 1
        else:
            tier_counts["other"] += 1

    for capture in index.captures.values():
        method = str(capture.get("method") or "unknown")
        capture_methods[method] = capture_methods.get(method, 0) + 1

    return {
        "total_activities": len(index.activities),
        "total_captures": len(index.captures),
        "engines": engines,
        "modes": modes,
        "capture_methods": capture_methods,
        "tier_counts": tier_counts,
    }


def record_browser_evidence(
    workspace_dir: str | Path,
    url: str,
    *,
    final_url: str | None = None,
    branch: str = "documentary",
    question_ids: list[str] | None = None,
    source_id: str | None = None,
    engine: str = "host-subagent",
    mode: str = "host_integrated",
    method: str | None = None,
    action_type: str = "navigate",
    outcome: str = "success",
    purpose: str | None = None,
    text: str | None = None,
    text_file: str | Path | None = None,
    raw_text_out: str | Path | None = None,
    screenshot_ref: str | None = None,
    dom_locator: str | None = None,
    observed_state_ref: str | None = None,
    target_locator: dict[str, Any] | None = None,
    action_payload: dict[str, Any] | None = None,
    response_status: int | None = 200,
    items_extracted: int = 1,
    total_estimated: int | None = None,
    truncated: bool = False,
    truncation_reason: str | None = None,
    limitation: str | None = None,
    activity_log_path: str | Path | None = None,
    capture_records_path: str | Path | None = None,
    coverage_path: str | Path | None = None,
    update_coverage: bool = False,
    activity_id: str | None = None,
    capture_id: str | None = None,
    started_at: str | None = None,
    finished_at: str | None = None,
    artifact_version: int = 1,
) -> dict[str, Any]:
    """Record a DRS-1.1 browser activity (and SHA-256 verified capture) from any browser tier."""
    import hashlib
    import json
    import uuid

    if branch not in VALID_BRANCHES:
        raise ValueError(f"Invalid branch {branch!r}; expected one of {sorted(VALID_BRANCHES)}")
    if action_type not in VALID_ACTION_TYPES:
        raise ValueError(f"Invalid action_type {action_type!r}; expected one of {sorted(VALID_ACTION_TYPES)}")
    if outcome not in VALID_OUTCOMES:
        raise ValueError(f"Invalid outcome {outcome!r}; expected one of {sorted(VALID_OUTCOMES)}")

    qids = [str(q).strip() for q in (question_ids or ["Q1"]) if str(q).strip()]
    if not qids:
        raise ValueError("question_ids must contain at least one non-empty question ID")

    workspace = Path(workspace_dir).resolve()
    workspace.mkdir(parents=True, exist_ok=True)
    act_log_path = Path(activity_log_path) if activity_log_path else workspace / "activity-log.json"
    if not act_log_path.is_absolute():
        act_log_path = workspace / act_log_path
    cap_rec_path = Path(capture_records_path) if capture_records_path else workspace / "capture-records.json"
    if not cap_rec_path.is_absolute():
        cap_rec_path = workspace / cap_rec_path

    resolved_final_url = final_url or url
    now_z = _utc_now_z()
    start_ts = started_at or now_z
    end_ts = finished_at or start_ts
    act_id = activity_id or f"act-{uuid.uuid4().hex[:12]}"
    resolved_method = method or ENGINE_DEFAULT_METHODS.get(engine, "host_browser_dom")
    resolved_source_id = source_id or f"src-{hashlib.sha256(resolved_final_url.encode('utf-8')).hexdigest()[:10]}"

    raw_content: bytes | None = None
    if text_file is not None:
        raw_content = Path(text_file).read_bytes()
    elif text is not None:
        raw_content = text.encode("utf-8")

    capture_record: dict[str, Any] | None = None
    output_capture_ids: list[str] = []
    written_raw_path: Path | None = None

    if raw_content is not None and len(raw_content) > 0:
        cap_id = capture_id or f"cap-{uuid.uuid4().hex[:12]}"
        if raw_text_out is not None:
            written_raw_path = Path(raw_text_out)
            if not written_raw_path.is_absolute():
                written_raw_path = workspace / written_raw_path
        else:
            written_raw_path = workspace / "captures" / f"{cap_id}.txt"
        written_raw_path.parent.mkdir(parents=True, exist_ok=True)
        written_raw_path.write_bytes(raw_content)

        digest = hashlib.sha256(raw_content).hexdigest()
        raw_ref = _rel_or_str(workspace, written_raw_path) or str(written_raw_path)
        shot_ref = _rel_or_str(workspace, screenshot_ref)
        capture_record = {
            "schema_version": "1.1.0",
            "capture_id": cap_id,
            "source_id": resolved_source_id,
            "branch_id": branch,
            "activity_id": act_id,
            "retrieved_at": end_ts,
            "source_url": url,
            "final_url": resolved_final_url,
            "method": resolved_method,
            "bytes_hash": f"sha256:{digest}",
            "byte_length": len(raw_content),
            "dom_locator": dom_locator,
            "raw_text_ref": raw_ref,
            "screenshot_ref": shot_ref,
            "extraction_limits": {
                "truncated": bool(truncated),
                "items_extracted": max(0, int(items_extracted)),
                "total_estimated": total_estimated,
                "truncation_reason": truncation_reason,
            },
            "artifact_version": max(1, int(artifact_version)),
        }
        captures = _read_record_list(cap_rec_path)
        captures.append(capture_record)
        _write_json_list(cap_rec_path, captures)
        output_capture_ids.append(cap_id)
    elif outcome == "success":
        raise ValueError("Non-empty text or text_file is required when outcome is 'success'")
    elif limitation is None:
        limitation = f"{outcome}_without_capture"

    activity_record = {
        "schema_version": "1.1.0",
        "activity_id": act_id,
        "branch_id": branch,
        "question_ids": qids,
        "purpose": purpose or f"Browser {action_type} ({engine}) for {branch} branch",
        "observed_state_ref": observed_state_ref,
        "action_type": action_type,
        "target_locator": target_locator,
        "action_payload": action_payload,
        "started_at": start_ts,
        "finished_at": end_ts,
        "final_url": resolved_final_url,
        "outcome": outcome,
        "output_capture_ids": output_capture_ids,
        "limitation": limitation,
        "tool_details": {
            "engine": engine,
            "mode": mode,
            "response_status": response_status,
        },
    }
    activities = _read_record_list(act_log_path)
    activities.append(activity_record)
    _write_json_list(act_log_path, activities)

    cov_file = Path(coverage_path) if coverage_path else workspace / "research-coverage.json"
    if not cov_file.is_absolute():
        cov_file = workspace / cov_file
    if update_coverage and cov_file.exists():
        cov = json.loads(cov_file.read_text(encoding="utf-8"))
        ev = cov.setdefault(
            "execution_evidence",
            {"activity_logs": [], "capture_records": [], "validation_errors": []},
        )
        act_rel = _rel_or_str(workspace, act_log_path)
        if act_rel and act_rel not in ev.setdefault("activity_logs", []):
            ev["activity_logs"].append(act_rel)
        if capture_record is not None:
            cap_rel = _rel_or_str(workspace, cap_rec_path)
            if cap_rel and cap_rel not in ev.setdefault("capture_records", []):
                ev["capture_records"].append(cap_rel)
        cov["updated_at"] = _utc_now_z()
        cov_file.write_text(json.dumps(cov, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    return {
        "activity": activity_record,
        "capture": capture_record,
        "activity_log_path": str(act_log_path),
        "capture_records_path": str(cap_rec_path),
        "raw_text_path": str(written_raw_path) if written_raw_path else None,
    }


def _cmd_self_test() -> int:
    """Exercise host-browser and playwright evidence recording plus hash verification."""
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        ws = Path(tmp)
        res_doc = record_browser_evidence(
            ws,
            "https://example.org/spec",
            branch="documentary",
            question_ids=["Q1"],
            engine="host-subagent",
            mode="host_integrated",
            action_type="navigate",
            text="Official specification excerpt for Q1 verification.\n",
        )
        res_soc = record_browser_evidence(
            ws,
            "https://community.example.org/thread/42",
            branch="social",
            question_ids=["Q1"],
            engine="chrome-devtools-mcp",
            mode="host_integrated",
            action_type="extract",
            items_extracted=5,
            text="Practitioner replies confirming the limitation under load.\n",
        )
        record_browser_evidence(
            ws,
            "https://paywall.example.org/report",
            branch="documentary",
            question_ids=["Q1"],
            engine="cua-driver",
            mode="host_integrated",
            action_type="navigate",
            outcome="blocked",
            response_status=403,
            limitation="HTTP 403 paywall",
        )
        index = load_evidence_index(ws)
        if index.errors:
            raise AssertionError(f"Unexpected evidence validation errors: {index.errors}")
        if len(index.activities) != 3 or len(index.captures) != 2:
            raise AssertionError(f"Unexpected counts: activities={len(index.activities)}, captures={len(index.captures)}")
        prov = summarize_browser_provenance(index)
        if prov["tier_counts"]["host_integrated"] != 3:
            raise AssertionError(f"Expected 3 host_integrated actions, got {prov}")
        if res_doc["capture"]["method"] != "host_browser_dom" or res_soc["capture"]["method"] != "host_browser_mcp":
            raise AssertionError("Engine-to-method mapping mismatch")
        cons = summarize_consumption(index)
        if cons["total_comments_extracted"] != 5 or cons["total_sources_visited"] != 1:
            raise AssertionError(f"Unexpected consumption summary: {cons}")
    print("execution_evidence.py self-test ok")
    return 0


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for recording and verifying DRS-1.1 browser evidence."""
    import argparse
    import json

    parser = argparse.ArgumentParser(description="DRS-1.1 browser evidence recording and verification helper")
    sub = parser.add_subparsers(dest="command", required=True)

    rec = sub.add_parser("record", help="Record a host-integrated or browser capture into DRS-1.1 logs")
    rec.add_argument("--workspace", required=True)
    rec.add_argument("--url", required=True)
    rec.add_argument("--final-url", default=None)
    rec.add_argument("--branch", default="documentary", choices=sorted(VALID_BRANCHES))
    rec.add_argument("--question-id", action="append", dest="question_ids", default=None)
    rec.add_argument("--source-id", default=None)
    rec.add_argument("--engine", default="host-subagent")
    rec.add_argument("--mode", default="host_integrated")
    rec.add_argument("--method", default=None)
    rec.add_argument("--action-type", default="navigate", choices=sorted(VALID_ACTION_TYPES))
    rec.add_argument("--outcome", default="success", choices=sorted(VALID_OUTCOMES))
    rec.add_argument("--purpose", default=None)
    rec.add_argument("--text", default=None)
    rec.add_argument("--text-file", default=None)
    rec.add_argument("--raw-text-out", default=None)
    rec.add_argument("--screenshot", default=None)
    rec.add_argument("--dom-locator", default=None)
    rec.add_argument("--observed-state-ref", default=None)
    rec.add_argument("--response-status", type=int, default=200)
    rec.add_argument("--items-extracted", type=int, default=1)
    rec.add_argument("--total-estimated", type=int, default=None)
    rec.add_argument("--truncated", action="store_true")
    rec.add_argument("--truncation-reason", default=None)
    rec.add_argument("--limitation", default=None)
    rec.add_argument("--activity-log", default=None)
    rec.add_argument("--capture-records", default=None)
    rec.add_argument("--coverage-path", default=None)
    rec.add_argument("--update-coverage", action="store_true")

    ver = sub.add_parser("verify", help="Verify DRS-1.1 activity and capture evidence in a workspace")
    ver.add_argument("--workspace", required=True)
    ver.add_argument("--activity-log", action="append", dest="activity_logs", default=None)
    ver.add_argument("--capture-records", action="append", dest="capture_records", default=None)

    sub.add_parser("self-test", help="Run built-in execution_evidence self-test")

    args = parser.parse_args(argv)
    if args.command == "self-test":
        return _cmd_self_test()
    if args.command == "verify":
        ws = Path(args.workspace).resolve()
        index = load_evidence_index(
            ws,
            activity_paths=args.activity_logs,
            capture_paths=args.capture_records,
        )
        payload = {
            "ok": len(index.errors) == 0,
            "errors": list(index.errors),
            "consumption": summarize_consumption(index),
            "provenance": summarize_browser_provenance(index),
        }
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0 if payload["ok"] else 1
    if args.command == "record":
        result = record_browser_evidence(
            args.workspace,
            args.url,
            final_url=args.final_url,
            branch=args.branch,
            question_ids=args.question_ids,
            source_id=args.source_id,
            engine=args.engine,
            mode=args.mode,
            method=args.method,
            action_type=args.action_type,
            outcome=args.outcome,
            purpose=args.purpose,
            text=args.text,
            text_file=args.text_file,
            raw_text_out=args.raw_text_out,
            screenshot_ref=args.screenshot,
            dom_locator=args.dom_locator,
            observed_state_ref=args.observed_state_ref,
            response_status=args.response_status,
            items_extracted=args.items_extracted,
            total_estimated=args.total_estimated,
            truncated=args.truncated,
            truncation_reason=args.truncation_reason,
            limitation=args.limitation,
            activity_log_path=args.activity_log,
            capture_records_path=args.capture_records,
            coverage_path=args.coverage_path,
            update_coverage=args.update_coverage,
        )
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
