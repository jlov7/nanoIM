"""Build Hugging Face-ready publication directories for nanoIM."""

from __future__ import annotations

import argparse
from datetime import UTC, datetime
import json
from pathlib import Path
import shutil
from typing import Iterable

from nanoim.repro import sha256_file
from nanoim.schema import example_to_dict, read_jsonl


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
    ("reports/nuisance_invariance_controls.json", "reports/nuisance_invariance_controls.json"),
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


def _write_dataset_splits(root: Path, dataset_dir: Path) -> list[str]:
    written: list[str] = []
    for suite in ("mini", "hard", "noisy", "pilot"):
        source = root / f"data/{suite}.jsonl"
        examples = read_jsonl(source)
        by_split = {
            "train": [example for example in examples if example.split == "train"],
            "validation": [example for example in examples if example.split == "val"],
            "test": [example for example in examples if example.split == "test"],
        }
        if suite == "pilot":
            by_split = {"test": examples}
        for split, split_examples in by_split.items():
            if not split_examples:
                continue
            path = dataset_dir / "data" / suite / f"{split}.jsonl"
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("w", encoding="utf-8") as handle:
                for example in split_examples:
                    handle.write(json.dumps(example_to_dict(example), sort_keys=True) + "\n")
            written.append(path.as_posix())
    return written


def _write_sha256sums(root: Path) -> Path:
    lines = []
    for file_path in sorted(path for path in root.rglob("*") if path.is_file() and path.name != "SHA256SUMS"):
        lines.append(f"{sha256_file(file_path)}  {file_path.relative_to(root).as_posix()}")
    path = root / "SHA256SUMS"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def _write_repo_manifest(root: Path, repo_type: str) -> Path:
    files = [
        {
            "path": path.relative_to(root).as_posix(),
            "bytes": path.stat().st_size,
            "sha256": sha256_file(path),
        }
        for path in sorted(root.rglob("*"))
        if path.is_file() and path.name not in {"MANIFEST.json", "SHA256SUMS"}
    ]
    manifest = {
        "generated_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "repo_type": repo_type,
        "scope": "Per-repository manifest for the local Hugging Face publication bundle.",
        "files": files,
    }
    path = root / "MANIFEST.json"
    path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path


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
    _write_dataset_splits(root, dataset_dir)
    _copy_many(root, model_dir, MODEL_FILES)
    _copy_many(root, space_dir, SPACE_FILES)
    for repo_dir, repo_type in (
        (dataset_dir, "dataset"),
        (model_dir, "model"),
        (space_dir, "space"),
    ):
        _write_repo_manifest(repo_dir, repo_type)
        _write_sha256sums(repo_dir)

    bundle_files = [path for path in out.rglob("*") if path.is_file()]
    manifest = {
        "generated_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "scope": "Local Hugging Face publication bundle. No upload is performed by this command.",
        "repos": {
            "dataset": {
                "type": "dataset",
                "repo_id": "jlov7/nanoim-symbolic",
                "path": dataset_dir.as_posix(),
                "card": "README.md",
                "configs": ["mini", "hard", "noisy", "pilot"],
            },
            "model": {
                "type": "model",
                "repo_id": "jlov7/nanoim-microturn-tiny",
                "path": model_dir.as_posix(),
                "card": "README.md",
                "library_name": "pytorch",
            },
            "space": {
                "type": "space",
                "repo_id": "jlov7/nanoim-temporal-aliasing-gallery",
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
