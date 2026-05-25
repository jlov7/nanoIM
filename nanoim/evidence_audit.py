"""Audit public claims against committed evidence artifacts.

This command is intentionally narrower than the release grader. It catches the
kind of stale public-surface drift that makes a research artifact look
hand-curated: old badge numbers, legacy readiness wording, missing HF metadata,
and provenance reports that silently point at stale commits.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
from typing import Any


STALE_PUBLIC_PATTERNS = (
    re.compile(r"94\.6%"),
    re.compile(r"94\.6 percent", re.IGNORECASE),
    re.compile(r"frontier_ready=true"),
    re.compile(r"world_class_ready=true"),
)

PUBLIC_SURFACES = (
    "README.md",
    "assets/readme/release-badges.svg",
    "NANOIM_FRONTIER_RELEASE_SPEC.md",
    "CLAIM_LEDGER.md",
    "docs/reviewer_guide.md",
    "docs/launch_packet.md",
    "docs/huggingface_release.md",
    "hf/dataset/README.md",
    "hf/model/README.md",
    "hf/space/README.md",
)


def _read_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"{path} is not a JSON object")
    return value


def _text(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.exists() else ""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _git_head(root: Path) -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
    except (FileNotFoundError, subprocess.CalledProcessError):
        return "unavailable"


def _check(name: str, passed: bool, evidence: str, *, severity: str = "error") -> dict[str, Any]:
    return {
        "name": name,
        "pass": passed,
        "severity": severity,
        "evidence": evidence,
    }


def _public_drift_hits(root: Path) -> list[str]:
    hits: list[str] = []
    for raw_path in PUBLIC_SURFACES:
        path = root / raw_path
        if not path.exists():
            hits.append(f"{raw_path}:missing")
            continue
        text = path.read_text(encoding="utf-8")
        for pattern in STALE_PUBLIC_PATTERNS:
            if pattern.search(text):
                hits.append(f"{raw_path}:{pattern.pattern}")
    return hits


def _artifact_digest(root: Path, path: str) -> dict[str, Any]:
    file_path = root / path
    if not file_path.exists():
        return {"path": path, "exists": False}
    return {
        "path": path,
        "exists": True,
        "bytes": file_path.stat().st_size,
        "sha256": _sha256(file_path),
    }


def audit(root: Path) -> dict[str, Any]:
    release_grade = _read_json(root / "reports/release_grade.json")
    frontier = _read_json(root / "reports/frontier_judgement.json")
    hosted_ci = _read_json(root / "reports/hosted_ci_status.json")
    hf_manifest = _read_json(root / "reports/huggingface_release_manifest.json")
    release_verification = _read_json(root / "reports/release_verification.json")
    current_head = _git_head(root)
    run_log = _text(root / "GOAL_RUN_LOG.md")
    readme = _text(root / "README.md")
    badge_svg = _text(root / "assets/readme/release-badges.svg")
    spec = _text(root / "NANOIM_FRONTIER_RELEASE_SPEC.md")
    hf_dataset = _text(root / "hf/dataset/README.md")
    hf_model = _text(root / "hf/model/README.md")
    hf_space = _text(root / "hf/space/README.md")

    headline = release_grade.get("headline_metrics", {})
    if not isinstance(headline, dict):
        headline = {}
    stale_hits = _public_drift_hits(root)
    hosted_head = str(hosted_ci.get("head_sha", ""))
    hosted_ci_matches_head = hosted_head == current_head
    hosted_ci_lag_explained = (
        hosted_ci.get("status") == "fail"
        and "billing" in run_log.lower()
        and "spending-limit" in run_log.lower()
        and "evidence-refresh pattern" in run_log.lower()
    )
    hf_repos = hf_manifest.get("repos", {})
    hf_files = hf_manifest.get("files", [])
    checks = [
        _check(
            "release_grade_headline_current",
            release_grade.get("ready") is True
            and release_grade.get("score") == 100
            and float(headline.get("hard_temporal_aliasing_accuracy", -1)) == 1.0
            and float(headline.get("noisy_temporal_aliasing_accuracy", -1)) == 1.0
            and float(headline.get("transformer_hard_temporal_aliasing_accuracy", -1)) == 1.0,
            (
                f"ready={release_grade.get('ready')}, score={release_grade.get('score')}, "
                f"hard={headline.get('hard_temporal_aliasing_accuracy')}, "
                f"noisy={headline.get('noisy_temporal_aliasing_accuracy')}, "
                f"transformer={headline.get('transformer_hard_temporal_aliasing_accuracy')}"
            ),
        ),
        _check(
            "public_surface_has_no_stale_headline_numbers",
            not stale_hits,
            f"hits={stale_hits[:20]}",
        ),
        _check(
            "readme_and_badges_match_current_metrics",
            "MicroTurn Tiny GRU | `1.000 +/- 0.0000`" in readme
            and "noisy TAA" in badge_svg
            and ">100%<" in badge_svg
            and "94.6" not in badge_svg,
            "README and committed badge SVG use current saturated noisy score.",
        ),
        _check(
            "frontier_spec_uses_scoped_readiness_key",
            "symbolic_release_ready=true" in spec and "frontier_ready=true" not in spec,
            "Stop condition must use scoped symbolic_release_ready wording.",
        ),
        _check(
            "hosted_ci_provenance_is_explicit",
            hosted_ci_matches_head or hosted_ci_lag_explained,
            (
                f"current_head={current_head}, hosted_ci_head_sha={hosted_head}, "
                f"matches_head={hosted_ci_matches_head}, lag_explained={hosted_ci_lag_explained}"
            ),
            severity="warning" if hosted_ci_lag_explained else "error",
        ),
        _check(
            "symbolic_and_world_class_keys_are_separated",
            frontier.get("symbolic_release_ready") is True and frontier.get("world_class_ready") is False,
            (
                f"symbolic_release_ready={frontier.get('symbolic_release_ready')}, "
                f"world_class_ready={frontier.get('world_class_ready')}"
            ),
        ),
        _check(
            "hf_bundle_has_three_repo_types",
            isinstance(hf_repos, dict)
            and {"dataset", "model", "space"}.issubset(set(hf_repos))
            and len(hf_files) >= 30,
            f"repos={sorted(hf_repos) if isinstance(hf_repos, dict) else hf_repos}, files={len(hf_files) if isinstance(hf_files, list) else 'invalid'}",
        ),
        _check(
            "hf_cards_have_discovery_metadata",
            all(
                term in hf_dataset
                for term in ("pretty_name:", "license: mit", "configs:", "data/noisy.jsonl")
            )
            and all(term in hf_model for term in ("library_name: pytorch", "model-index:", "datasets:"))
            and all(term in hf_space for term in ("sdk: static", "app_file: index.html", "title:")),
            "Dataset/model/Space templates include Hub YAML metadata required for discovery.",
        ),
        _check(
            "release_verifier_and_claim_boundary_present",
            release_verification.get("status") == "pass"
            and "does not claim natural audio/video" in str(hf_manifest.get("claim_boundary", "")),
            f"release_verification.status={release_verification.get('status')}",
        ),
    ]
    hard_failures = [check for check in checks if not check["pass"] and check["severity"] == "error"]
    warnings = [check for check in checks if not check["pass"] and check["severity"] == "warning"]
    artifacts = [
        _artifact_digest(root, path)
        for path in (
            "README.md",
            "assets/readme/release-badges.svg",
        )
    ]
    return {
        "audit_format_version": 1,
        "status": "pass" if not hard_failures else "fail",
        "current_head": current_head,
        "hosted_ci_head_sha": hosted_head,
        "hosted_ci_provenance": {
            "matches_current_head": hosted_ci_matches_head,
            "lag_explained": hosted_ci_lag_explained,
            "note": (
                "Hosted CI evidence can only inspect an already-pushed SHA. A later evidence-only commit must "
                "be live-checked separately until the GitHub billing/spending-limit blocker is cleared."
            ),
        },
        "checks": checks,
        "warnings": warnings,
        "failures": hard_failures,
        "claim_artifacts": artifacts,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit nanoIM public claims against committed evidence.")
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--out", type=Path, default=Path("reports/evidence_audit.json"))
    args = parser.parse_args()
    result = audit(args.root)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2, sort_keys=True))
    if result["status"] != "pass":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
