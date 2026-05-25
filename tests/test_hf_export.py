from __future__ import annotations

from pathlib import Path

from nanoim.hf_export import build_hf_release
from nanoim.hf_validate import validate_hf_bundle


def test_hf_export_builds_dataset_model_and_space(tmp_path: Path) -> None:
    out = tmp_path / "hf"
    manifest_path = tmp_path / "manifest.json"

    manifest = build_hf_release(Path("."), out, manifest_path)

    assert manifest_path.exists()
    assert set(manifest["repos"]) == {"dataset", "model", "space"}
    assert "does not claim natural audio/video" in manifest["claim_boundary"]

    assert (out / "dataset/README.md").read_text(encoding="utf-8").startswith("---")
    assert (out / "dataset/data/noisy.jsonl").exists()
    assert (out / "dataset/data/noisy/train.jsonl").exists()
    assert (out / "dataset/data/noisy/validation.jsonl").exists()
    assert (out / "dataset/data/noisy/test.jsonl").exists()
    assert (out / "model/checkpoints/noisy/best.pt").exists()
    assert (out / "model/reports/unseen_seed_stress.json").exists()
    assert (out / "model/reports/bootstrap_confidence_intervals.json").exists()
    assert (out / "model/reports/nuisance_invariance_controls.json").exists()
    model_card = (out / "model/README.md").read_text(encoding="utf-8")
    assert "library_name: pytorch" in model_card
    assert "checkpoints/noisy/best.pt" in model_card
    assert (out / "space/index.html").exists()
    assert "sdk: static" in (out / "space/README.md").read_text(encoding="utf-8")
    assert (out / "space/timeline_gallery.html").exists()
    for repo in ("dataset", "model", "space"):
        assert (out / repo / "MANIFEST.json").exists()
        assert (out / repo / "SHA256SUMS").exists()
    manifest_paths = {entry["path"] for entry in manifest["files"]}
    assert "dataset/data/noisy/test.jsonl" in manifest_paths
    assert "model/MANIFEST.json" in manifest_paths
    assert manifest["repos"]["dataset"]["repo_id"] == "jlov7/nanoim-symbolic"

    validation = validate_hf_bundle(Path("."), out, manifest_path)

    assert validation["status"] == "pass"
    assert validation["replay_metrics"]["temporal_aliasing_accuracy"] >= 0.99
    assert validation["replay_metrics"]["transcript_oracle_temporal_aliasing_accuracy"] <= 0.5


def test_hf_offline_validation_catches_checksum_drift(tmp_path: Path) -> None:
    out = tmp_path / "hf"
    manifest_path = tmp_path / "manifest.json"
    build_hf_release(Path("."), out, manifest_path)
    readme = out / "dataset/README.md"
    readme.write_text(readme.read_text(encoding="utf-8") + "\nlocal drift\n", encoding="utf-8")

    validation = validate_hf_bundle(Path("."), out, manifest_path, replay=False)

    assert validation["status"] == "fail"
    failed_names = {check["name"] for check in validation["failures"]}
    assert "dataset_sha256sums_match_files" in failed_names
    assert "top_level_manifest_matches_export" in failed_names
