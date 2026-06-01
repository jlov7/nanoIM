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
    ".github/ISSUE_TEMPLATE/bug_report.yml",
    ".github/ISSUE_TEMPLATE/claim_challenge.yml",
    ".github/ISSUE_TEMPLATE/config.yml",
    ".github/PULL_REQUEST_TEMPLATE.md",
    "LICENSE",
    "SECURITY.md",
    "CONTRIBUTING.md",
    "CHANGELOG.md",
    "FAQ.md",
    "CODE_OF_CONDUCT.md",
    "RESULTS.md",
    "CITATION.cff",
    "DATASET_CARD.md",
    "MODEL_CARD.md",
    "CLAIM_LEDGER.md",
    "README.md",
    "assets/readme/nanoim-hero.svg",
    "assets/readme/transcript-ceiling.svg",
    "assets/readme/lofo-per-family.svg",
    "assets/readme/alias-pair-animation.svg",
    "SOURCE_MAP.md",
    "RELATED_WORK_MAP.md",
    "HOSTILE_REVIEW.md",
    "AUTHOR_RESPONSE.md",
    "paper/temporal_aliasing.md",
    "paper/the_interaction_bottleneck.md",
    "docs/reproduction.md",
    "docs/schema.md",
    "docs/reviewer_guide.md",
    "docs/human_event_corpus_protocol.md",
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
    "nanoim/baselines.py",
    "nanoim/calibration.py",
    "nanoim/constants.py",
    "nanoim/controls.py",
    "nanoim/data/generate.py",
    "nanoim/data/human_protocol.py",
    "nanoim/data/pilot.py",
    "nanoim/eval.py",
    "nanoim/experiments/lofo.py",
    "nanoim/experiments/statistical_tests.py",
    "nanoim/experiments/occlusion.py",
    "nanoim/experiments/llm_baseline.py",
    "nanoim/experiments/llm_baseline_summary.py",
    "nanoim/experiments/sweep.py",
    "nanoim/features.py",
    "nanoim/hf_export.py",
    "nanoim/hf_validate.py",
    "nanoim/model.py",
    "nanoim/package_audit.py",
    "nanoim/release_bundle.py",
    "nanoim/repro.py",
    "nanoim/schema.py",
    "nanoim/statistics.py",
    "nanoim/security_audit.py",
    "nanoim/train.py",
    "nanoim/verify_release.py",
    "nanoim/viz/render.py",
    "tests/test_ablations.py",
    "tests/test_aliasing.py",
    "tests/test_calibration.py",
    "tests/test_eval_metrics.py",
    "tests/test_human_protocol.py",
    "tests/test_hf_export.py",
    "tests/test_package_audit.py",
    "tests/test_pilot_controls.py",
    "tests/test_release_bundle.py",
    "tests/test_security_audit.py",
    "tests/test_statistics.py",
    "tests/test_occlusion_and_stats_modules.py",
    "tests/test_generator_invariants.py",
    "tests/test_training_smoke.py",
    "tests/test_verify_release.py",
    "tests/test_visualizer.py",
    "notebooks/walkthrough.ipynb",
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
    "reports/hard_field_lookup_scorecard.json",
    "reports/noisy_field_lookup_scorecard.json",
    "reports/noisy_sweep.json",
    "reports/lofo_sweep.json",
    "reports/lofo_sweep_noisy.json",
    "reports/statistical_tests.json",
    "reports/occlusion_analysis.json",
    "reports/llm_baseline_summary.json",
    "reports/llm_baseline_qwen3_4b.json",
    "reports/llm_baseline_qwen3_14b_mlx.json",
    "reports/llm_baseline_qwen3_30b_a3b_mlx.json",
    "reports/llm_baseline_llama3_2_3b.json",
    "reports/llm_baseline_gemma4_26b.json",
    "reports/llm_baseline_phi4_14b.json",
    "reports/llm_baseline_glm_4_7_flash.json",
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
    "reports/human_event_protocol_audit.json",
    "reports/huggingface_release_manifest.json",
    "reports/huggingface_offline_validation.json",
    "reports/security_audit.json",
    "reports/package_audit.json",
    "reports/calibration_audit.json",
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
