"""Build Hugging Face-ready publication directories for nanoIM."""

from __future__ import annotations

import argparse
from datetime import UTC, datetime
import json
from pathlib import Path
import shutil
from typing import Iterable

from nanoim.repro import sha256_file


DATASET_FILES = (
    "data/mini.jsonl",
    "data/hard.jsonl",
    "data/noisy.jsonl",
    "data/pilot.jsonl",
    "data/pilot_events.jsonl",
    "docs/schema.md",
    "DATASET_CARD.md",
    "LICENSE",
    "CITATION.cff",
)

MODEL_FILES = (
    ("runs/tiny/best.pt", "checkpoints/tiny/best.pt"),
    ("runs/hard/full/seed_7/best.pt", "checkpoints/hard/best.pt"),
    ("runs/noisy/full/seed_7/best.pt", "checkpoints/noisy/best.pt"),
    ("runs/transformer/hard/seed_7/best.pt", "checkpoints/transformer_hard/best.pt"),
    ("configs/tiny.yaml", "configs/tiny.yaml"),
    ("configs/hard.yaml", "configs/hard.yaml"),
    ("configs/noisy.yaml", "configs/noisy.yaml"),
    ("configs/transformer_hard.yaml", "configs/transformer_hard.yaml"),
    ("reports/hard_scorecard.json", "reports/hard_scorecard.json"),
    ("reports/noisy_scorecard.json", "reports/noisy_scorecard.json"),
    ("reports/transformer_hard_scorecard.json", "reports/transformer_hard_scorecard.json"),
    ("reports/hard_sweep.json", "reports/hard_sweep.json"),
    ("reports/noisy_sweep.json", "reports/noisy_sweep.json"),
    ("reports/unseen_seed_stress.json", "reports/unseen_seed_stress.json"),
    ("reports/bootstrap_confidence_intervals.json", "reports/bootstrap_confidence_intervals.json"),
    ("reports/causal_counterfactual_controls.json", "reports/causal_counterfactual_controls.json"),
    ("reports/field_oracle_scorecard.json", "reports/field_oracle_scorecard.json"),
    ("reports/release_verification.json", "reports/release_verification.json"),
    ("MODEL_CARD.md", "MODEL_CARD.md"),
    ("LICENSE", "LICENSE"),
    ("CITATION.cff", "CITATION.cff"),
)

SPACE_FILES = (
    ("reports/timeline_gallery.html", "timeline_gallery.html"),
    ("assets/readme/nanoim-hero.svg", "assets/nanoim-hero.svg"),
    ("assets/readme/proof-spine.svg", "assets/proof-spine.svg"),
    ("assets/readme/release-badges.svg", "assets/release-badges.svg"),
    ("reports/release_summary.md", "release_summary.md"),
    ("LICENSE", "LICENSE"),
)


def _copy_file(src: Path, dst: Path) -> None:
    if not src.exists():
        raise FileNotFoundError(f"missing export input: {src}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)


def _copy_many(root: Path, out: Path, paths: Iterable[str | tuple[str, str]]) -> list[str]:
    copied: list[str] = []
    for item in paths:
        if isinstance(item, tuple):
            src_raw, dst_raw = item
        else:
            src_raw = dst_raw = item
        dst_path = out / dst_raw
        _copy_file(root / src_raw, dst_path)
        copied.append(dst_path.as_posix())
    return copied


def _write_hfignore(path: Path) -> None:
    path.write_text(
        "\n".join(
            (
                ".git/",
                ".venv/",
                ".pytest_cache/",
                "__pycache__/",
                "*.pyc",
                "dist/",
                "nanoim.egg-info/",
                ".codex/",
                "",
            )
        ),
        encoding="utf-8",
    )


def _manifest_for(root: Path, files: Iterable[Path]) -> list[dict[str, object]]:
    entries = []
    for file_path in sorted({path for path in files if path.is_file()}):
        relative = file_path.relative_to(root).as_posix()
        entries.append(
            {
                "path": relative,
                "bytes": file_path.stat().st_size,
                "sha256": sha256_file(file_path),
            }
        )
    return entries


def build_hf_release(root: Path, out: Path, manifest_out: Path) -> dict[str, object]:
    if out.exists():
        shutil.rmtree(out)
    dataset_dir = out / "dataset"
    model_dir = out / "model"
    space_dir = out / "space"
    for target in (dataset_dir, model_dir, space_dir):
        target.mkdir(parents=True, exist_ok=True)
        _write_hfignore(target / ".hfignore")

    _copy_file(root / "hf/dataset/README.md", dataset_dir / "README.md")
    _copy_file(root / "hf/model/README.md", model_dir / "README.md")
    _copy_file(root / "hf/space/README.md", space_dir / "README.md")
    _copy_file(root / "hf/space/index.html", space_dir / "index.html")
    _copy_many(root, dataset_dir, DATASET_FILES)
    _copy_many(root, model_dir, MODEL_FILES)
    _copy_many(root, space_dir, SPACE_FILES)

    bundle_files = [path for path in out.rglob("*") if path.is_file()]
    manifest = {
        "generated_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "scope": "Local Hugging Face publication bundle. No upload is performed by this command.",
        "repos": {
            "dataset": {
                "type": "dataset",
                "path": dataset_dir.as_posix(),
                "card": "README.md",
                "configs": ["mini", "hard", "noisy", "pilot"],
            },
            "model": {
                "type": "model",
                "path": model_dir.as_posix(),
                "card": "README.md",
                "library_name": "pytorch",
            },
            "space": {
                "type": "space",
                "path": space_dir.as_posix(),
                "card": "README.md",
                "sdk": "static",
                "app_file": "index.html",
            },
        },
        "claim_boundary": (
            "The bundle publishes a controlled symbolic temporal-aliasing artifact. It does not claim "
            "natural audio/video understanding or human-subject validation."
        ),
        "files": _manifest_for(out, bundle_files),
    }
    manifest_out.parent.mkdir(parents=True, exist_ok=True)
    manifest_out.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description="Build Hugging Face-ready nanoIM publication directories.")
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--out", type=Path, default=Path("dist/huggingface"))
    parser.add_argument("--manifest-out", type=Path, default=Path("reports/huggingface_release_manifest.json"))
    args = parser.parse_args()
    manifest = build_hf_release(args.root, args.out, args.manifest_out)
    print(json.dumps(manifest, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
