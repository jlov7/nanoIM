from __future__ import annotations

import json
from pathlib import Path
import subprocess

from nanoim.external_review import validate_review_dir


def _valid_packet(head_sha: str) -> dict[str, object]:
    return {
        "schema_version": "nanoim.external_review.v1",
        "reviewer": {"name": "External Reviewer", "role": "research engineer"},
        "reviewer_is_internal": False,
        "simulated": False,
        "conflict_statement": "No employment, authorship, or financial conflict with this repository.",
        "commit_sha": head_sha,
        "commands_run": [
            "uv sync --dev",
            "uv run pytest",
            "uv run python -m nanoim.reviewer_gauntlet",
            "uv run python -m nanoim.world_class --reports-dir reports",
            "uv run python -m nanoim.frontier_judge --out reports/frontier_judgement.json --markdown-out reports/frontier_judgement.md",
        ],
        "artifacts_reviewed": [
            "reports/frontier_judgement.json",
            "reports/critical_acclaim_audit.json",
            "reports/simulated_reviewer_gauntlet.json",
            "CLAIM_LEDGER.md",
        ],
        "result": {
            "tests_passed": True,
            "symbolic_release_reproduced": True,
            "world_class_ready_observed": False,
            "verdict": "replicated_with_limits",
        },
    }


def test_committed_external_review_report_fails_without_real_packet() -> None:
    report = json.loads(Path("reports/external_review_validation.json").read_text(encoding="utf-8"))

    assert report["status"] == "fail"
    assert report["passing_packet_count"] == 0
    assert "No valid external review" in report["blockers"][0]
    assert "Simulated, internal" in report["scope"]


def test_external_review_validator_accepts_real_replication_packet(tmp_path: Path) -> None:
    head_sha = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    review_dir = tmp_path / "reviews"
    review_dir.mkdir()
    (review_dir / "review.json").write_text(json.dumps(_valid_packet(head_sha)), encoding="utf-8")

    report = validate_review_dir(Path("."), review_dir)

    assert report["status"] == "pass"
    assert report["passing_packet_count"] == 1


def test_external_review_validator_rejects_simulated_packet(tmp_path: Path) -> None:
    head_sha = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    review_dir = tmp_path / "reviews"
    review_dir.mkdir()
    packet = _valid_packet(head_sha)
    packet["simulated"] = True
    (review_dir / "review.json").write_text(json.dumps(packet), encoding="utf-8")

    report = validate_review_dir(Path("."), review_dir)

    assert report["status"] == "fail"
    assert report["passing_packet_count"] == 0
    assert any("simulated" in failure for failure in report["packets"][0]["failures"])
