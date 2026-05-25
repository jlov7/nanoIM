"""Reproducibility hash utilities for nanoIM artifacts."""

from __future__ import annotations

import argparse
from datetime import UTC, datetime
import hashlib
import json
import platform
from pathlib import Path
import subprocess
import sys


DEFAULT_ARTIFACTS = (
    "pyproject.toml",
    "uv.lock",
    ".gitignore",
    ".hfignore",
    ".github/dependabot.yml",
    ".github/workflows/ci.yml",
    ".github/workflows/security.yml",
    ".github/workflows/release.yml",
    "LICENSE",
    "CITATION.cff",
    "DATASET_CARD.md",
    "MODEL_CARD.md",
    "FRONTIER_REVIEW_RUBRIC.md",
    "CLAIM_LEDGER.md",
    "GOAL_RUN_LOG.md",
    "README.md",
    "assets/readme/nanoim-hero.svg",
    "assets/readme/release-badges.svg",
    "assets/readme/proof-spine.svg",
    "NANOIM_FRONTIER_RELEASE_SPEC.md",
    "SOURCE_MAP.md",
    "RELATED_WORK_MAP.md",
    "NANOIM_SPEC.md",
    "HOSTILE_REVIEW.md",
    "AUTHOR_RESPONSE.md",
    "paper/temporal_aliasing.md",
    "paper/the_interaction_bottleneck.md",
    "docs/reproduction.md",
    "docs/schema.md",
    "docs/reviewer_guide.md",
    "docs/independent_reviewer_packet.md",
    "docs/external_review_protocol.md",
    "docs/simulated_reviewer_gauntlet.md",
    "docs/world_class_100_definition.md",
    "docs/lab_review_packet.md",
    "docs/human_event_corpus_protocol.md",
    "docs/launch_post_draft.md",
    "docs/launch_packet.md",
    "docs/huggingface_release.md",
    "docs/release_engineering.md",
    "hf/README.md",
    "hf/dataset/README.md",
    "hf/model/README.md",
    "hf/space/README.md",
    "hf/space/index.html",
    "nanoim/__init__.py",
    "nanoim/__main__.py",
    "nanoim/ablations.py",
    "nanoim/audit_release.py",
    "nanoim/baselines.py",
    "nanoim/constants.py",
    "nanoim/controls.py",
    "nanoim/data/generate.py",
    "nanoim/data/human_protocol.py",
    "nanoim/data/pilot.py",
    "nanoim/eval.py",
    "nanoim/evidence_audit.py",
    "nanoim/external_review.py",
    "nanoim/experiments/sweep.py",
    "nanoim/features.py",
    "nanoim/frontier_judge.py",
    "nanoim/grade_release.py",
    "nanoim/hf_export.py",
    "nanoim/hf_public_validation.py",
    "nanoim/hf_validate.py",
    "nanoim/model.py",
    "nanoim/release_bundle.py",
    "nanoim/repro.py",
    "nanoim/reviewer_gauntlet.py",
    "nanoim/schema.py",
    "nanoim/security_audit.py",
    "nanoim/train.py",
    "nanoim/verify_release.py",
    "nanoim/viz/render.py",
    "nanoim/world_class.py",
    "tests/test_ablations.py",
    "tests/test_aliasing.py",
    "tests/test_audit_release.py",
    "tests/test_eval_metrics.py",
    "tests/test_evidence_audit.py",
    "tests/test_external_review.py",
    "tests/test_frontier_judge.py",
    "tests/test_human_protocol.py",
    "tests/test_hf_export.py",
    "tests/test_pilot_controls.py",
    "tests/test_release_bundle.py",
    "tests/test_release_grade.py",
    "tests/test_reviewer_gauntlet.py",
    "tests/test_security_audit.py",
    "tests/test_training_smoke.py",
    "tests/test_visualizer.py",
    "tests/test_world_class.py",
    "configs/tiny.yaml",
    "configs/hard.yaml",
    "configs/noisy.yaml",
    "configs/transformer_hard.yaml",
    "data/mini.jsonl",
    "data/hard.jsonl",
    "data/noisy.jsonl",
    "data/pilot_events.jsonl",
    "data/pilot.jsonl",
    "reports/scorecard.json",
    "reports/transcript_scorecard.json",
    "reports/rule_scorecard.json",
    "reports/hard_scorecard.json",
    "reports/hard_transcript_scorecard.json",
    "reports/hard_transcript_nb_scorecard.json",
    "reports/hard_rule_scorecard.json",
    "reports/hard_sweep.json",
    "reports/noisy_scorecard.json",
    "reports/noisy_transcript_scorecard.json",
    "reports/noisy_transcript_nb_scorecard.json",
    "reports/noisy_rule_scorecard.json",
    "reports/noisy_sweep.json",
    "reports/transformer_hard_scorecard.json",
    "reports/pilot_scorecard.json",
    "reports/pilot_rule_scorecard.json",
    "reports/adversarial_controls.json",
    "reports/transformer_hard_controls.json",
    "reports/scorecard.md",
    "reports/failure_report.md",
    "reports/release_summary.md",
    "reports/reproduction_transcript.md",
    "reports/example_trace.jsonl",
    "reports/timeline.html",
    "reports/timeline_gallery.html",
    "reports/release_verification.json",
    "reports/audit_release.json",
    "reports/human_event_protocol_audit.json",
    "reports/huggingface_release_manifest.json",
    "reports/huggingface_offline_validation.json",
    "reports/evidence_audit.json",
    "reports/security_audit.json",
    "reports/bootstrap_confidence_intervals.json",
    "reports/causal_counterfactual_controls.json",
    "reports/field_oracle_scorecard.json",
    "reports/unseen_seed_stress.json",
    "reports/nuisance_invariance_controls.json",
    "reports/critical_acclaim_audit.json",
    "reports/fresh_clone_reproduction.json",
    "reports/huggingface_public_validation.json",
    "reports/hosted_ci_status.json",
    "reports/independent_review_packet.json",
    "reports/external_review_validation.json",
    "reports/leave_one_family_out.json",
    "reports/simulated_reviewer_gauntlet.json",
    "reports/simulated_reviewer_gauntlet.md",
    "runs/tiny/best.pt",
    "runs/tiny/train_metrics.json",
    "runs/hard/full/seed_7/best.pt",
    "runs/hard/full/seed_7/train_metrics.json",
    "runs/noisy/full/seed_7/best.pt",
    "runs/noisy/full/seed_7/train_metrics.json",
    "runs/transformer/hard/seed_7/best.pt",
    "runs/transformer/hard/seed_7/train_metrics.json",
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_manifest(paths: tuple[str, ...]) -> dict[str, object]:
    artifacts = []
    for raw_path in paths:
        path = Path(raw_path)
        if not path.exists():
            artifacts.append({"path": raw_path, "exists": False})
            continue
        artifacts.append(
            {
                "path": raw_path,
                "exists": True,
                "bytes": path.stat().st_size,
                "sha256": sha256_file(path),
            }
        )
    return {
        "generated_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "environment": environment_metadata(),
        "artifacts": artifacts,
    }


def _run_text(args: list[str]) -> str:
    try:
        return subprocess.check_output(args, text=True, stderr=subprocess.DEVNULL).strip()
    except (FileNotFoundError, subprocess.CalledProcessError):
        return "unavailable"


def environment_metadata() -> dict[str, object]:
    try:
        import torch

        torch_info: dict[str, object] = {
            "version": torch.__version__,
            "cuda_available": torch.cuda.is_available(),
            "mps_available": torch.backends.mps.is_available(),
        }
    except Exception as exc:  # pragma: no cover - defensive metadata only
        torch_info = {"error": repr(exc)}

    return {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "uv": _run_text(["uv", "--version"]),
        "torch": torch_info,
        "note": "The manifest hashes release artifacts and records runtime metadata. Git status is intentionally not embedded because committed manifest files otherwise self-invalidate.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Write SHA-256 hashes for nanoIM release artifacts.")
    parser.add_argument("--out", default="reports/reproducibility.json")
    parser.add_argument("paths", nargs="*", help="Optional artifact paths. Defaults to canonical release evidence.")
    args = parser.parse_args()
    paths = tuple(args.paths) if args.paths else DEFAULT_ARTIFACTS
    manifest = build_manifest(paths)
    output = Path(args.out)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"wrote reproducibility manifest to {output}")


if __name__ == "__main__":
    main()
