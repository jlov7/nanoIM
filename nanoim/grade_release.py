"""Score nanoIM release readiness from committed evidence artifacts."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import sys
from typing import Any

from nanoim.repro import DEFAULT_ARTIFACTS, sha256_file


@dataclass(frozen=True)
class SectionGrade:
    score: int
    max_score: int
    checks: list[str]


def _read_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise AssertionError(f"missing artifact: {path}")
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise AssertionError(f"artifact is not an object: {path}")
    return value


def _metric(path: Path, name: str) -> float:
    value = _read_json(path).get("metrics", {}).get(name)
    if not isinstance(value, int | float):
        raise AssertionError(f"missing numeric metric {name} in {path}")
    return float(value)


def _text(path: Path) -> str:
    if not path.exists():
        raise AssertionError(f"missing artifact: {path}")
    return path.read_text(encoding="utf-8")


def _has_all(text: str, needles: tuple[str, ...]) -> bool:
    lowered = text.lower()
    return all(needle.lower() in lowered for needle in needles)


def grade(root: Path) -> dict[str, Any]:
    release = _read_json(root / "reports/release_verification.json")
    hard = _read_json(root / "reports/hard_scorecard.json")
    noisy = _read_json(root / "reports/noisy_scorecard.json")
    transformer = _read_json(root / "reports/transformer_hard_scorecard.json")
    hard_sweep = _read_json(root / "reports/hard_sweep.json")
    noisy_sweep = _read_json(root / "reports/noisy_sweep.json")
    audit = _read_json(root / "reports/audit_release.json")
    security = _read_json(root / "reports/security_audit.json")
    hf_manifest = _read_json(root / "reports/huggingface_release_manifest.json")
    hf_offline = _read_json(root / "reports/huggingface_offline_validation.json")
    repro = _read_json(root / "reports/reproducibility.json")
    manifest_entries = {
        item.get("path"): item
        for item in repro.get("artifacts", [])
        if isinstance(item, dict) and isinstance(item.get("path"), str)
    }
    artifact_hashes_current = True
    artifact_hash_failures: list[dict[str, str]] = []
    for raw_path in DEFAULT_ARTIFACTS:
        artifact_path = root / raw_path
        entry = manifest_entries.get(raw_path)
        if not artifact_path.exists() or not entry or not entry.get("exists"):
            artifact_hash_failures.append(
                {
                    "path": raw_path,
                    "reason": "missing_file_or_manifest_entry",
                }
            )
            artifact_hashes_current = False
            break
        actual_sha = sha256_file(artifact_path)
        if entry.get("sha256") != actual_sha:
            artifact_hash_failures.append(
                {
                    "path": raw_path,
                    "reason": "sha256_mismatch",
                    "manifest_sha256": str(entry.get("sha256")),
                    "actual_sha256": actual_sha,
                }
            )
            artifact_hashes_current = False
            break

    required_files = (
        "README.md",
        "assets/readme/nanoim-hero.svg",
        "assets/readme/release-badges.svg",
        "assets/readme/proof-spine.svg",
        "LICENSE",
        "CITATION.cff",
        "DATASET_CARD.md",
        "MODEL_CARD.md",
        "NANOIM_FRONTIER_RELEASE_SPEC.md",
        "SOURCE_MAP.md",
        "RELATED_WORK_MAP.md",
        "paper/temporal_aliasing.md",
        "paper/the_interaction_bottleneck.md",
        "reports/scorecard.md",
        "reports/failure_report.md",
        "reports/release_summary.md",
        "docs/reproduction.md",
        "docs/schema.md",
        "docs/reviewer_guide.md",
        "docs/huggingface_release.md",
        "docs/release_engineering.md",
        "docs/launch_post_draft.md",
        "docs/launch_packet.md",
        "HOSTILE_REVIEW.md",
        "AUTHOR_RESPONSE.md",
        ".hfignore",
        ".github/dependabot.yml",
        ".github/workflows/security.yml",
        ".github/workflows/release.yml",
        "hf/README.md",
        "hf/dataset/README.md",
        "hf/model/README.md",
        "hf/space/README.md",
        "hf/space/index.html",
        "reports/timeline.html",
        "reports/timeline_gallery.html",
        "reports/reproduction_transcript.md",
        "reports/audit_release.json",
        "reports/huggingface_release_manifest.json",
        "reports/huggingface_offline_validation.json",
        "reports/security_audit.json",
    )
    missing = [path for path in required_files if not (root / path).exists()]

    hard_taa = _metric(root / "reports/hard_scorecard.json", "temporal_aliasing_accuracy")
    noisy_taa = _metric(root / "reports/noisy_scorecard.json", "temporal_aliasing_accuracy")
    hard_delta = _metric(root / "reports/hard_scorecard.json", "delta_vs_transcript_oracle")
    noisy_delta = _metric(root / "reports/noisy_scorecard.json", "delta_vs_transcript_oracle")
    transformer_taa = _metric(root / "reports/transformer_hard_scorecard.json", "temporal_aliasing_accuracy")
    transformer_delta = _metric(root / "reports/transformer_hard_scorecard.json", "delta_vs_transcript_oracle")
    transcript_pair_sep = release["transcript_baselines"]["hard"]["paired_separation_rate"]
    noisy_timing_drop = release["noisy_timing_ablation"]["timing_drop"]
    control_timing_drop = release["adversarial_controls"]["timing_scrambled_taa_drop"]
    control_stream_drop = release["adversarial_controls"]["stream_mismatch_taa_drop"]
    control_label_drop = release["adversarial_controls"]["label_permutation_taa_drop"]
    transformer_control_stream_drop = release["transformer_hard_controls"]["stream_mismatch_taa_drop"]
    transformer_control_label_drop = release["transformer_hard_controls"]["label_permutation_taa_drop"]
    pilot_pairs = release["pilot_contract"]["pairs"]
    pilot_transfer_taa = release["pilot_checkpoint_transfer"]["temporal_aliasing_accuracy"]
    hard_sweep_taa = hard_sweep["summary"]["full"]["temporal_aliasing_accuracy"]["mean"]
    hard_small_taa = hard_sweep["summary"]["small_model"]["temporal_aliasing_accuracy"]["mean"]
    noisy_sweep_taa = noisy_sweep["summary"]["full"]["temporal_aliasing_accuracy"]["mean"]

    paper = _text(root / "paper/the_interaction_bottleneck.md")
    temporal_note = _text(root / "paper/temporal_aliasing.md")
    readme = _text(root / "README.md")
    hostile_review = _text(root / "HOSTILE_REVIEW.md") if (root / "HOSTILE_REVIEW.md").exists() else ""
    author_response = _text(root / "AUTHOR_RESPONSE.md") if (root / "AUTHOR_RESPONSE.md").exists() else ""
    dataset_card = _text(root / "DATASET_CARD.md") if (root / "DATASET_CARD.md").exists() else ""
    model_card = _text(root / "MODEL_CARD.md") if (root / "MODEL_CARD.md").exists() else ""
    timeline = root / "reports/timeline.html"
    trace = root / "reports/example_trace.jsonl"

    grades: dict[str, SectionGrade] = {
        "scientific_spine": SectionGrade(
            20
            if release.get("status") == "pass"
            and transcript_pair_sep == 0
            and pilot_pairs >= 2
            and _has_all(temporal_note, ("flattening function", "Proposition", "balanced alias"))
            else 0,
            20,
            [
                "release verifier passes",
                "transcript pair separation is exactly zero",
                "instrumented pilot alias contract is present",
                "formal temporal-aliasing note states the balanced-pair bound",
            ],
        ),
        "anti_leakage_rigor": SectionGrade(
            15
            if release["alias_contract"]["hard"]["pairs"] >= 100
            and release["alias_contract"]["noisy"]["pairs"] >= 100
            and release["noisy_shortcut_audit"]["purity"] <= release["thresholds"]["max_noisy_categorical_purity"]
            else 0,
            15,
            [
                "hard/noisy alias contracts regenerate from source",
                "transcript baseline pair separation remains zero",
                "noisy critical categorical shortcut purity stays below threshold",
            ],
        ),
        "empirical_result": SectionGrade(
            20
            if hard_taa >= 0.90
            and noisy_taa >= 0.85
            and transformer_taa >= 0.90
            and hard_delta >= 0.35
            and noisy_delta >= 0.30
            and transformer_delta >= 0.35
            else 0,
            20,
            [
                f"hard TAA={hard_taa:.4f}, delta_vs_oracle={hard_delta:.4f}",
                f"noisy TAA={noisy_taa:.4f}, delta_vs_oracle={noisy_delta:.4f}",
                f"transformer hard TAA={transformer_taa:.4f}, delta_vs_oracle={transformer_delta:.4f}",
            ],
        ),
        "ablations_robustness": SectionGrade(
            10
            if hard_sweep_taa >= 0.94
            and hard_small_taa >= 0.80
            and noisy_sweep_taa >= 0.90
            and noisy_timing_drop >= 0.20
            and control_timing_drop >= 0.40
            and control_stream_drop >= 0.40
            and control_label_drop >= 0.50
            and transformer_control_stream_drop >= 0.40
            and transformer_control_label_drop >= 0.50
            else 0,
            10,
            [
                f"hard full sweep TAA mean={hard_sweep_taa:.4f}",
                f"hard small-model TAA mean={hard_small_taa:.4f}",
                f"noisy full sweep TAA mean={noisy_sweep_taa:.4f}",
                f"noisy no-timing drop={noisy_timing_drop:.4f}",
                f"adversarial drops: timing={control_timing_drop:.4f}, stream={control_stream_drop:.4f}, label={control_label_drop:.4f}",
                f"transformer control drops: stream={transformer_control_stream_drop:.4f}, label={transformer_control_label_drop:.4f}",
            ],
        ),
        "code_reproducibility": SectionGrade(
            10
            if not missing
            and artifact_hashes_current
            and audit.get("status") == "pass"
            and security.get("status") == "pass"
            and "dataset" in hf_manifest.get("repos", {})
            and "model" in hf_manifest.get("repos", {})
            and "space" in hf_manifest.get("repos", {})
            and hf_offline.get("status") == "pass"
            and (root / "configs/noisy.yaml").exists()
            and (root / "configs/transformer_hard.yaml").exists()
            else 0,
            10,
            [
                "canonical artifacts exist",
                "reproducibility manifest hashes all canonical evidence",
                "public release audit passes",
                "release-security audit passes",
                "Hugging Face dataset/model/space bundle manifest exists",
                "Hugging Face offline validation passes",
                "tiny/hard/noisy/transformer configs are committed",
            ],
        ),
        "visual_proof": SectionGrade(
            10
            if timeline.exists()
            and timeline.stat().st_size > 1024
            and trace.exists()
            and "predicted_action" in trace.read_text(encoding="utf-8")
            else 0,
            10,
            [
                "timeline HTML exists and is non-trivial",
                "example trace contains target and prediction fields",
            ],
        ),
        "paper_quality": SectionGrade(
            10
            if _has_all(
                paper,
                (
                    "Abstract",
                    "Temporal Aliasing",
                    "Models and Baselines",
                    "Experiments",
                    "Ablations",
                    "Limitations",
                    "Reproducibility Checklist",
                ),
            )
            else 0,
            10,
            ["paper contains the expected research sections"],
        ),
        "readme_launch_readiness": SectionGrade(
            5
            if _has_all(
                readme,
                (
                    "Chat collapses time. nanoIM restores it.",
                    "Quickstart",
                    "One-Minute Result",
                    "assets/readme/nanoim-hero.svg",
                    "assets/readme/release-badges.svg",
                    "assets/readme/proof-spine.svg",
                    "Hugging Face",
                    "Personal Work Disclaimer",
                ),
            )
            and _has_all(hostile_review, ("synthetic", "leakage", "baseline"))
            and _has_all(author_response, ("fix", "limitation", "evidence"))
            and _has_all(dataset_card, ("Anti-Leakage", "Out Of Scope", "Limitations"))
            and _has_all(model_card, ("Intended Use", "Safety", "Limitations"))
            else 0,
            5,
            [
                "README has thesis, quickstart, headline results, visuals, and disclaimer",
                "hostile review and author response are present",
                "dataset and model cards are scoped",
            ],
        ),
    }

    score = sum(section.score for section in grades.values())
    max_score = sum(section.max_score for section in grades.values())
    ready = score >= 92 and release.get("status") == "pass" and not missing
    return {
        "ready": ready,
        "score": score,
        "max_score": max_score,
        "missing_artifacts": missing,
        "artifact_hash_failures": artifact_hash_failures,
        "headline_metrics": {
            "hard_temporal_aliasing_accuracy": hard_taa,
            "hard_delta_vs_transcript_oracle": hard_delta,
            "noisy_temporal_aliasing_accuracy": noisy_taa,
            "noisy_delta_vs_transcript_oracle": noisy_delta,
            "transformer_hard_temporal_aliasing_accuracy": transformer_taa,
            "transformer_hard_delta_vs_transcript_oracle": transformer_delta,
            "hard_sequence_action_accuracy": hard["metrics"]["sequence_action_accuracy"],
            "noisy_sequence_action_accuracy": noisy["metrics"]["sequence_action_accuracy"],
            "transformer_sequence_action_accuracy": transformer["metrics"]["sequence_action_accuracy"],
            "noisy_timing_drop": noisy_timing_drop,
            "adversarial_timing_scrambled_taa_drop": control_timing_drop,
            "adversarial_stream_mismatch_taa_drop": control_stream_drop,
            "adversarial_label_permutation_taa_drop": control_label_drop,
            "transformer_stream_mismatch_taa_drop": transformer_control_stream_drop,
            "transformer_label_permutation_taa_drop": transformer_control_label_drop,
            "hard_small_model_temporal_aliasing_accuracy": hard_small_taa,
            "pilot_alias_pairs": pilot_pairs,
            "pilot_checkpoint_transfer_temporal_aliasing_accuracy": pilot_transfer_taa,
        },
        "sections": {
            name: {
                "score": section.score,
                "max_score": section.max_score,
                "checks": section.checks,
            }
            for name, section in grades.items()
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Grade nanoIM release readiness from local evidence artifacts.")
    parser.add_argument("--root", default=".", help="Repository root.")
    parser.add_argument("--out", default="reports/release_grade.json")
    parser.add_argument("--fail-under", type=int, default=92)
    args = parser.parse_args()
    try:
        result = grade(Path(args.root))
    except AssertionError as exc:
        print(f"release grade failed: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
    output = Path(args.out)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2, sort_keys=True))
    if result["score"] < args.fail_under or not result["ready"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
