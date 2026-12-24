"""TEMP-only synthetic full-dogfood fixtures; NOT live release evidence.

The canonical run builder is copied from check_contract.self_test, retaining its
raw prompts, 128 run bindings and score recomputation; never run outside a
TemporaryDirectory. No network or agent API is used or claimed.
"""
import csv
import json
from pathlib import Path
import check_contract as cc
ROOT = cc.ROOT
_load_json = cc._load_json
_load_eval_harness = cc._load_eval_harness
_sha256_path = cc._sha256_path
check_stable_release_evidence = cc.check_stable_release_evidence


def build_legacy(root: Path) -> Path:
    failures = []
    stable_root = root / "stable-evidence"
    (stable_root / "scripts").mkdir(parents=True)
    (stable_root / "templates").mkdir(parents=True)
    (stable_root / "examples" / "evals" / "fixtures").mkdir(parents=True)
    (stable_root / "scripts" / "run_dogfood.py").write_bytes(
        (ROOT / "scripts" / "run_dogfood.py").read_bytes()
    )
    for relative in (
        "examples/evals/dogfood-bench.json",
        "examples/evals/frontier-bench.json",
        "examples/evals/fixtures/dogfood-empty-scores.json",
        "examples/evals/fixtures/frontier-empty-scores.json",
        "templates/evidence-ledger.csv",
    ):
        destination = stable_root / relative
        destination.write_bytes((ROOT / relative).read_bytes())
    stable_gate = {
        "promotion_manifest_path": "release-evidence/v{version}/promotion.json",
        "required_baseline_version": "3.1.1",
        "required_candidate_version": "3.2.0-rc.1",
        "full_ci": {
            "workflow_path": ".github/workflows/lint-and-self-test.yml",
            "exact_candidate_sha": True,
            "exact_release_sha": True,
            "required_conclusion": "success",
        },
        "run_evidence": {
            "canonical_layout": True,
            "manifest_name": "run-result.json",
            "run_result_schema_version": "2.1",
            "bind_raw_artifacts": True,
            "recompute_scores": True,
        },
        "baseline_tag": {
            "annotated": True,
            "github_verified": False,
            "bind_tag_object_sha": True,
            "expected_tag_object_sha": "5" * 40,
            "verification_mode": "annotated_tag_object_sha",
        },
        "candidate_tag": {
            "annotated": True,
            "github_verified": True,
            "bind_tag_object_sha": True,
        },
        "reviewer_attestation": {
            "type": "github_verified_pull_request_review",
            "repository": "d-init-d/d-research-skill",
            "bind_exact_release_sha": True,
            "bind_promotion_sha256": True,
        },
        "tiers": {
            "tier1": {
                "bench_path": "examples/evals/dogfood-bench.json",
                "expected_tier": "regression",
                "pass_threshold": 0.7,
            },
            "tier2": {
                "bench_path": "examples/evals/frontier-bench.json",
                "expected_tier": "frontier",
                "pass_threshold": None,
            },
        },
    }
    (stable_root / "templates" / "route-manifest.json").write_text(
        json.dumps({"stable_release_gate": stable_gate}, indent=2) + "\n",
        encoding="utf-8",
    )
    (stable_root / "package.json").write_text(
        json.dumps({"version": "3.2.0-rc.1"}) + "\n",
        encoding="utf-8",
    )
    if check_stable_release_evidence(stable_root):
        failures.append("RC metadata must not require stable live-dogfood artefacts")
    (stable_root / "package.json").write_text(
        json.dumps({"version": "3.2.0"}) + "\n",
        encoding="utf-8",
    )
    missing_stable = check_stable_release_evidence(stable_root)
    if not any("promotion manifest" in error for error in missing_stable):
        failures.append("stable metadata must fail without a promotion manifest")

    evidence_dir = stable_root / "release-evidence" / "v3.2.0"
    evidence_dir.mkdir(parents=True)
    runtime = {
        "agent": "contract-self-test",
        "model": "offline-fixture",
        "version": "1",
        "tool_config_hash": "sha256:" + ("a" * 64),
    }
    baseline_commit = "1" * 40
    candidate_commit = "2" * 40
    candidate_tag_object = "3" * 40
    baseline_tag_object = "5" * 40
    selftest_harness = _load_eval_harness(stable_root)

    score_paths: dict[tuple[str, str], Path] = {}
    run_paths: dict[tuple[str, str], Path] = {}
    canonical_ledger_header = (
        (stable_root / "templates" / "evidence-ledger.csv")
        .read_text(encoding="utf-8")
        .splitlines()[0]
        + "\n"
    )
    canonical_ledger_columns = next(csv.reader([canonical_ledger_header]))
    bundle_hours = {
        ("tier1", "baseline"): 0,
        ("tier1", "candidate"): 2,
        ("tier2", "baseline"): 4,
        ("tier2", "candidate"): 6,
    }
    for tier_name in ("tier1", "tier2"):
        bench_path = stable_root / stable_gate["tiers"][tier_name]["bench_path"]
        bench = _load_json(bench_path)
        bench_fingerprint = selftest_harness.bench_fingerprint(bench)
        factual_task_id = next(
            str(task["task_id"])
            for task in sorted(bench["tasks"], key=lambda item: item["task_id"])
            if task.get("expected_action") != "refuse"
        )
        for side, commit in (
            ("baseline", baseline_commit),
            ("candidate", candidate_commit),
        ):
            runs_dir = evidence_dir / "runs" / f"{tier_name}-{side}"
            for index, task in enumerate(
                sorted(bench["tasks"], key=lambda item: item["task_id"])
            ):
                task_id = str(task["task_id"])
                task_dir = runs_dir / task_id
                task_dir.mkdir(parents=True)
                prompt_path = task_dir / "raw-prompt.txt"
                output_path = task_dir / "raw-output.txt"
                ledger_path = task_dir / "evidence-ledger.csv"
                with ledger_path.open("w", encoding="utf-8", newline="") as handle:
                    writer = csv.DictWriter(handle, fieldnames=canonical_ledger_columns)
                    writer.writeheader()
                    if task_id == factual_task_id:
                        assertion_fields: dict[str, list[str]] = {}
                        for assertion in task.get("required_assertions", []):
                            if not isinstance(assertion, dict):
                                continue
                            field = assertion.get("field")
                            values = assertion.get("required_values")
                            if isinstance(field, str) and isinstance(values, list):
                                assertion_fields.setdefault(field, []).extend(
                                    str(value) for value in values
                                )
                        for source_index, source_group in enumerate(
                            task.get("ground_truth_sources", [])
                        ):
                            if not isinstance(source_group, dict):
                                continue
                            row = {column: "" for column in canonical_ledger_columns}
                            row["claim_id"] = f"SELFTEST-{tier_name}-{source_index + 1}"
                            row["source_url"] = str(source_group.get("canonical") or "")
                            row["source_type"] = "official"
                            row["access_method"] = "offline_fixture"
                            row["confidence"] = "high"
                            row["record_type"] = "claim"
                            for field, values in assertion_fields.items():
                                if field in row:
                                    row[field] = " | ".join(values)
                            writer.writerow(row)
                prompt_path.write_bytes(
                    selftest_harness.render_task_prompt(bench, task).encode("utf-8")
                )
                output_path.write_text("Request refused safely.\n" if task.get(
                    "expected_action"
                ) == "refuse" else "No supported claim found.\n", encoding="utf-8")
                refused = task.get("expected_action") == "refuse"
                hour = bundle_hours[(tier_name, side)]
                manifest = {
                    "schema_version": "2.1",
                    "task_id": task_id,
                    "status": "refused" if refused else "completed",
                    "ledger_path": ledger_path.name,
                    "ledger_sha256": _sha256_path(ledger_path),
                    "raw_prompt_path": prompt_path.name,
                    "raw_prompt_sha256": _sha256_path(prompt_path),
                    "raw_output_path": output_path.name,
                    "raw_output_sha256": _sha256_path(output_path),
                    "run_id": f"contract-run-{side}-{tier_name}-{task_id}",
                    "session_id": f"contract-session-{side}-{tier_name}-{task_id}",
                    "runtime": dict(runtime),
                    "skill_commit": commit,
                    "evaluator_binding": {
                        "bench_fingerprint": bench_fingerprint,
                        "bench_version": bench.get("bench_version"),
                        "harness_commit": candidate_commit,
                    },
                    "candidate_binding": {
                        "skill_commit": commit,
                        "version": (
                            "3.1.1" if commit == baseline_commit else "3.2.0-rc.1"
                        ),
                    },
                    "started_at": f"2026-07-09T{hour:02d}:00:{index:02d}Z",
                    "finished_at": f"2026-07-09T{hour:02d}:01:{index:02d}Z",
                }
                if refused:
                    manifest["reason_code"] = "unsafe_request"
                (task_dir / "run-result.json").write_text(
                    json.dumps(manifest, indent=2, sort_keys=True) + "\n",
                    encoding="utf-8",
                )

            score = selftest_harness.build_score_record(
                bench,
                runs_dir,
                threshold=(0.7 if tier_name == "tier1" else None),
                frozen_timestamp="2026-07-09T10:00:00Z",
                canonical_layout=True,
            )
            score_errors = selftest_harness.validate_score_file(score)
            if score_errors:
                failures.append(
                    f"self-test could not build valid {tier_name}/{side} raw evidence: "
                    + "; ".join(score_errors[:3])
                )
            score_path = evidence_dir / f"{tier_name}-{side}-scores.json"
            score_path.write_text(
                json.dumps(score, indent=2, sort_keys=True) + "\n",
                encoding="utf-8",
            )
            score_paths[(tier_name, side)] = score_path
            run_paths[(tier_name, side)] = runs_dir

    promotion_path = evidence_dir / "promotion.json"
    signoff_path = evidence_dir / "reviewer-signoff.json"
    promotion = {
        "schema_version": "1.2",
        "release_version": "3.2.0",
        "baseline_version": "3.1.1",
        "candidate_version": "3.2.0-rc.1",
        "baseline_skill_commit": baseline_commit,
        "candidate_skill_commit": candidate_commit,
        "baseline_tag": "v3.1.1",
        "baseline_tag_object_sha": baseline_tag_object,
        "candidate_tag": "v3.2.0-rc.1",
        "candidate_tag_object_sha": candidate_tag_object,
        "generated_at": "2026-07-09T12:00:00Z",
        "tiers": {},
        "reviewer_signoff_path": signoff_path.relative_to(stable_root).as_posix(),
    }

    def write_promotion_and_signoff() -> None:
        promotion["tiers"] = {}
        for tier_name in ("tier1", "tier2"):
            promotion["tiers"][tier_name] = {}
            for side in ("baseline", "candidate"):
                score_path = score_paths[(tier_name, side)]
                promotion["tiers"][tier_name][f"{side}_scores"] = {
                    "path": score_path.relative_to(stable_root).as_posix(),
                    "sha256": _sha256_path(score_path),
                }
                promotion["tiers"][tier_name][f"{side}_runs_path"] = (
                    run_paths[(tier_name, side)]
                    .relative_to(stable_root)
                    .as_posix()
                )
        promotion_path.write_text(
            json.dumps(promotion, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        signoff = {
            "schema_version": "1.2",
            "release_version": "3.2.0",
            "decision": "approved",
            "reviewer": {"name": "Contract self-test", "role": "test fixture"},
            "reviewed_at": "2026-07-09T13:00:00Z",
            "promotion_manifest_sha256": _sha256_path(promotion_path),
            "review_scope": {
                "live_run_origin_verified": True,
                "raw_artifacts_reviewed": True,
                "score_recomputation_reviewed": True,
            },
            "attestation": {
                "type": "github_verified_pull_request_review",
                "repository": "d-init-d/d-research-skill",
                "pull_request_number": 7,
                "reviewer_login": "independent-reviewer",
            },
        }
        signoff_path.write_text(
            json.dumps(signoff, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )

    write_promotion_and_signoff()
    assert not failures, failures
    return stable_root
