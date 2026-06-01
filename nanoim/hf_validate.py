"""Offline validation for the generated Hugging Face publication bundle."""

from __future__ import annotations

import argparse
from collections import defaultdict
from collections.abc import Iterable
import json
from pathlib import Path
from typing import Any

import yaml

from nanoim.eval import MicroTurnCheckpointPredictor, build_scorecard
from nanoim.repro import sha256_file
from nanoim.schema import Example, read_jsonl


EXPECTED_REPOS = {
    "dataset": "jlov7/nanoim-symbolic",
    "model": "jlov7/nanoim-microturn-tiny",
    "space": "jlov7/nanoim-temporal-aliasing-gallery",
}

EXPECTED_MODEL_INDEX = {
    "nanoim-microturn-tiny-gru-mini": "checkpoints/tiny/best.pt",
    "nanoim-microturn-tiny-gru-hard": "checkpoints/hard/best.pt",
    "nanoim-microturn-tiny-gru-noisy": "checkpoints/noisy/best.pt",
    "nanoim-microturn-tiny-transformer-hard": "checkpoints/transformer_hard/best.pt",
}

NOISY_REPLAY_THRESHOLDS = {
    "min_temporal_aliasing_accuracy": 0.98,
    "min_paired_separation_rate": 0.97,
    "max_transcript_oracle_temporal_aliasing_accuracy": 0.50,
}


def _read_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"{path} is not a JSON object")
    return value


def _frontmatter(path: Path) -> dict[str, Any]:
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError(f"{path} does not start with YAML frontmatter")
    end = next((index for index, line in enumerate(lines[1:], start=1) if line.strip() == "---"), None)
    if end is None:
        raise ValueError(f"{path} frontmatter is not closed")
    value = yaml.safe_load("\n".join(lines[1:end])) or {}
    if not isinstance(value, dict):
        raise ValueError(f"{path} frontmatter is not a mapping")
    return value


def _check(name: str, passed: bool, detail: str) -> dict[str, Any]:
    return {"name": name, "pass": passed, "detail": detail}


def _repo_files(repo: Path, *, exclude: Iterable[str] = ()) -> set[str]:
    return {
        path.relative_to(repo).as_posix()
        for path in repo.rglob("*")
        if path.is_file() and path.name not in exclude
    }


def _validate_sha256sums(repo: Path) -> tuple[bool, str]:
    sums_path = repo / "SHA256SUMS"
    if not sums_path.exists():
        return False, "missing SHA256SUMS"
    declared: dict[str, str] = {}
    for line in sums_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        digest, _, raw_path = line.partition("  ")
        declared[raw_path] = digest
    expected_files = _repo_files(repo, exclude={"SHA256SUMS"})
    if set(declared) != expected_files:
        missing = sorted(expected_files - set(declared))
        extra = sorted(set(declared) - expected_files)
        return False, f"missing={missing[:10]}, extra={extra[:10]}"
    mismatches = [
        path
        for path, digest in declared.items()
        if sha256_file(repo / path) != digest
    ]
    return not mismatches, f"files={len(expected_files)}, mismatches={mismatches[:10]}"


def _validate_repo_manifest(repo: Path, repo_type: str) -> tuple[bool, str]:
    manifest_path = repo / "MANIFEST.json"
    if not manifest_path.exists():
        return False, "missing MANIFEST.json"
    manifest = _read_json(manifest_path)
    files = manifest.get("files")
    if manifest.get("repo_type") != repo_type or not isinstance(files, list):
        return False, f"repo_type={manifest.get('repo_type')}, files_type={type(files).__name__}"
    declared: dict[str, dict[str, Any]] = {}
    for item in files:
        if isinstance(item, dict):
            raw_path = item.get("path")
            if isinstance(raw_path, str):
                declared[raw_path] = item
    expected_files = _repo_files(repo, exclude={"MANIFEST.json", "SHA256SUMS"})
    if set(declared) != expected_files:
        missing = sorted(expected_files - set(declared))
        extra = sorted(set(declared) - expected_files)
        return False, f"missing={missing[:10]}, extra={extra[:10]}"
    mismatches = [
        path
        for path, item in declared.items()
        if item.get("sha256") != sha256_file(repo / path)
    ]
    return not mismatches, f"files={len(expected_files)}, mismatches={mismatches[:10]}"


def _alias_contract(examples: list[Example]) -> tuple[bool, str]:
    grouped: dict[str, list[Example]] = defaultdict(list)
    for example in examples:
        grouped[example.pair_id].append(example)
    bad: list[str] = []
    for pair_id, pair in grouped.items():
        transcripts = {example.flattened_transcript for example in pair}
        targets = {example.target_action for example in pair}
        if len(pair) != 2 or len(transcripts) != 1 or len(targets) < 2:
            bad.append(pair_id)
    return not bad, f"pairs={len(grouped)}, bad_pairs={bad[:10]}"


def _validate_dataset_configs(dataset_dir: Path) -> tuple[bool, str, dict[str, Any]]:
    card = _frontmatter(dataset_dir / "README.md")
    configs = card.get("configs")
    if not isinstance(configs, list):
        return False, "README configs is not a list", {}
    expected_splits = {
        "mini": {"train", "validation", "test"},
        "hard": {"train", "validation", "test"},
        "noisy": {"train", "validation", "test"},
        "pilot": {"test"},
    }
    summary: dict[str, Any] = {}
    failures: list[str] = []
    for config in configs:
        if not isinstance(config, dict):
            failures.append("non-object config")
            continue
        name = str(config.get("config_name", ""))
        data_files = config.get("data_files")
        if name not in expected_splits or not isinstance(data_files, list):
            failures.append(f"{name}: invalid config")
            continue
        seen_splits: set[str] = set()
        rows = 0
        pairs = 0
        split_counts: dict[str, int] = {}
        for item in data_files:
            if not isinstance(item, dict):
                failures.append(f"{name}: non-object data file")
                continue
            split = str(item.get("split", ""))
            raw_path = str(item.get("path", ""))
            seen_splits.add(split)
            path = dataset_dir / raw_path
            if not path.exists():
                failures.append(f"{name}/{split}: missing {raw_path}")
                continue
            examples = read_jsonl(path)
            rows += len(examples)
            pairs += len({example.pair_id for example in examples})
            split_counts[split] = len(examples)
            expected_example_split = "val" if split == "validation" else split
            if any(example.split != expected_example_split for example in examples):
                failures.append(f"{name}/{split}: example split mismatch")
            ok, detail = _alias_contract(examples)
            if not ok:
                failures.append(f"{name}/{split}: {detail}")
        if seen_splits != expected_splits[name]:
            failures.append(f"{name}: splits={sorted(seen_splits)}")
        summary[name] = {"rows": rows, "pairs": pairs, "splits": split_counts}
    return not failures, f"configs={sorted(summary)}, failures={failures[:10]}", summary


def _validate_release_manifest(bundle: Path, manifest_path: Path) -> tuple[bool, str]:
    if not manifest_path.exists():
        return False, f"missing {manifest_path}"
    manifest = _read_json(manifest_path)
    repos = manifest.get("repos")
    files = manifest.get("files")
    if not isinstance(repos, dict) or not isinstance(files, list):
        return False, "manifest missing repos/files"
    repo_ids = {name: repos.get(name, {}).get("repo_id") for name in EXPECTED_REPOS}
    if repo_ids != EXPECTED_REPOS:
        return False, f"repo_ids={repo_ids}"
    declared: dict[str, dict[str, Any]] = {}
    for item in files:
        if isinstance(item, dict):
            raw_path = item.get("path")
            if isinstance(raw_path, str):
                declared[raw_path] = item
    expected_files = _repo_files(bundle)
    if set(declared) != expected_files:
        missing = sorted(expected_files - set(declared))
        extra = sorted(set(declared) - expected_files)
        return False, f"missing={missing[:10]}, extra={extra[:10]}"
    mismatches = [
        path
        for path, item in declared.items()
        if item.get("sha256") != sha256_file(bundle / path)
    ]
    return not mismatches, f"files={len(expected_files)}, mismatches={mismatches[:10]}"


def _validate_card_links(dataset_dir: Path, model_dir: Path, space_dir: Path) -> tuple[bool, str]:
    dataset_card = _frontmatter(dataset_dir / "README.md")
    model_card = _frontmatter(model_dir / "README.md")
    space_card = _frontmatter(space_dir / "README.md")
    model_text = (model_dir / "README.md").read_text(encoding="utf-8")
    space_text = (space_dir / "README.md").read_text(encoding="utf-8")
    checks = {
        "dataset_license": dataset_card.get("license") == "mit",
        "model_dataset_ref": EXPECTED_REPOS["dataset"] in model_card.get("datasets", []) and EXPECTED_REPOS["dataset"] in model_text,
        "space_dataset_ref": EXPECTED_REPOS["dataset"] in space_card.get("datasets", []) and EXPECTED_REPOS["dataset"] in space_text,
        "space_model_ref": EXPECTED_REPOS["model"] in space_card.get("models", []) and EXPECTED_REPOS["model"] in space_text,
        "space_static": space_card.get("sdk") == "static" and space_card.get("app_file") == "index.html",
    }
    return all(checks.values()), json.dumps(checks, sort_keys=True)


def _validate_model_index_coverage(model_dir: Path) -> tuple[bool, str]:
    card = _frontmatter(model_dir / "README.md")
    model_index = card.get("model-index")
    model_text = (model_dir / "README.md").read_text(encoding="utf-8")
    if not isinstance(model_index, list):
        return False, "model-index is not a list"
    entries: dict[str, dict[str, Any]] = {}
    for item in model_index:
        if isinstance(item, dict):
            raw_name = item.get("name")
            if isinstance(raw_name, str):
                entries[raw_name] = item
    missing_names = sorted(set(EXPECTED_MODEL_INDEX) - set(entries))
    extra_names = sorted(set(entries) - set(EXPECTED_MODEL_INDEX))
    missing_paths = [
        path
        for path in EXPECTED_MODEL_INDEX.values()
        if not (model_dir / path).exists() or path not in model_text
    ]
    missing_metrics: list[str] = []
    for name, item in entries.items():
        results = item.get("results")
        if not isinstance(results, list):
            missing_metrics.append(name)
            continue
        metric_names = {
            metric.get("name")
            for result in results
            if isinstance(result, dict)
            for metric in result.get("metrics", [])
            if isinstance(metric, dict)
        }
        if {"temporal_aliasing_accuracy", "paired_separation_rate"} - metric_names:
            missing_metrics.append(name)
    passed = not missing_names and not extra_names and not missing_paths and not missing_metrics
    return passed, json.dumps(
        {
            "entries": sorted(entries),
            "missing_names": missing_names,
            "extra_names": extra_names,
            "missing_paths": missing_paths,
            "missing_metrics": missing_metrics,
        },
        sort_keys=True,
    )


def _checkpoint_replay(bundle: Path) -> tuple[bool, str, dict[str, float]]:
    dataset_path = bundle / "dataset/data/noisy.jsonl"
    checkpoint_path = bundle / "model/checkpoints/noisy/best.pt"
    examples = read_jsonl(dataset_path)
    predictor = MicroTurnCheckpointPredictor(checkpoint_path)
    scorecard = build_scorecard(
        examples=examples,
        predictor=predictor,
        suite="noisy",
        baseline_name=predictor.name,
        eval_split="test",
    )
    metrics = scorecard["metrics"]
    replay = {
        "temporal_aliasing_accuracy": float(metrics["temporal_aliasing_accuracy"]),
        "paired_separation_rate": float(metrics["paired_separation_rate"]),
        "transcript_oracle_temporal_aliasing_accuracy": float(metrics["transcript_oracle_temporal_aliasing_accuracy"]),
        "delta_vs_transcript_oracle": float(metrics["delta_vs_transcript_oracle"]),
    }
    passed = (
        replay["temporal_aliasing_accuracy"] >= NOISY_REPLAY_THRESHOLDS["min_temporal_aliasing_accuracy"]
        and replay["paired_separation_rate"] >= NOISY_REPLAY_THRESHOLDS["min_paired_separation_rate"]
        and replay["transcript_oracle_temporal_aliasing_accuracy"]
        <= NOISY_REPLAY_THRESHOLDS["max_transcript_oracle_temporal_aliasing_accuracy"]
    )
    detail = {"metrics": replay, "thresholds": NOISY_REPLAY_THRESHOLDS}
    return passed, json.dumps(detail, sort_keys=True), replay


def validate_hf_bundle(root: Path, bundle: Path, manifest_path: Path, *, replay: bool = True) -> dict[str, Any]:
    dataset_dir = bundle / "dataset"
    model_dir = bundle / "model"
    space_dir = bundle / "space"
    checks: list[dict[str, Any]] = []
    checks.append(_check("repo_dirs_present", all(path.exists() for path in (dataset_dir, model_dir, space_dir)), str(bundle)))
    for repo_name, repo_dir in (("dataset", dataset_dir), ("model", model_dir), ("space", space_dir)):
        ok, detail = _validate_repo_manifest(repo_dir, repo_name) if repo_dir.exists() else (False, "missing repo dir")
        checks.append(_check(f"{repo_name}_manifest_matches_files", ok, detail))
        ok, detail = _validate_sha256sums(repo_dir) if repo_dir.exists() else (False, "missing repo dir")
        checks.append(_check(f"{repo_name}_sha256sums_match_files", ok, detail))

    ok, detail, dataset_summary = _validate_dataset_configs(dataset_dir) if dataset_dir.exists() else (False, "missing dataset repo", {})
    checks.append(_check("dataset_configs_load_and_preserve_alias_contract", ok, detail))
    ok, detail = _validate_card_links(dataset_dir, model_dir, space_dir) if all(
        path.exists() for path in (dataset_dir, model_dir, space_dir)
    ) else (False, "missing repo dir")
    checks.append(_check("cards_reference_expected_repo_ids", ok, detail))
    ok, detail = _validate_model_index_coverage(model_dir) if model_dir.exists() else (False, "missing model repo")
    checks.append(_check("model_card_covers_exported_checkpoints", ok, detail))
    checks.append(
        _check(
            "space_static_assets_present",
            (space_dir / "index.html").exists()
            and (space_dir / "timeline_gallery.html").exists()
            and "timeline_gallery.html" in (space_dir / "index.html").read_text(encoding="utf-8"),
            "index.html links timeline gallery",
        )
    )
    ok, detail = _validate_release_manifest(bundle, manifest_path)
    checks.append(_check("top_level_manifest_matches_export", ok, detail))

    replay_metrics: dict[str, float] = {}
    if replay:
        ok, detail, replay_metrics = _checkpoint_replay(bundle)
        checks.append(_check("exported_noisy_checkpoint_replays", ok, detail))
    else:
        checks.append(_check("exported_noisy_checkpoint_replays", True, "skipped"))

    failures = [check for check in checks if not check["pass"]]
    return {
        "status": "pass" if not failures else "fail",
        "scope": "Offline validation of the local Hugging Face dataset/model/static Space export. This is not public Hub URL validation.",
        "bundle": bundle.as_posix(),
        "manifest": manifest_path.as_posix(),
        "expected_repos": EXPECTED_REPOS,
        "dataset_summary": dataset_summary,
        "replay_metrics": replay_metrics,
        "checks": checks,
        "failures": failures,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate the local nanoIM Hugging Face export before upload.")
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--bundle", type=Path, default=Path("dist/huggingface"))
    parser.add_argument("--manifest", type=Path, default=Path("reports/huggingface_release_manifest.json"))
    parser.add_argument("--out", type=Path, default=Path("reports/huggingface_offline_validation.json"))
    parser.add_argument("--skip-replay", action="store_true", help="Skip exported checkpoint replay.")
    args = parser.parse_args()
    result = validate_hf_bundle(args.root, args.bundle, args.manifest, replay=not args.skip_replay)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2, sort_keys=True))
    if result["status"] != "pass":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
