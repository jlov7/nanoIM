from __future__ import annotations

from pathlib import Path

from nanoim.hf_export import build_hf_release


def test_hf_export_builds_dataset_model_and_space(tmp_path: Path) -> None:
    out = tmp_path / "hf"
    manifest_path = tmp_path / "manifest.json"

    manifest = build_hf_release(Path("."), out, manifest_path)

    assert manifest_path.exists()
    assert set(manifest["repos"]) == {"dataset", "model", "space"}
    assert "does not claim natural audio/video" in manifest["claim_boundary"]

    assert (out / "dataset/README.md").read_text(encoding="utf-8").startswith("---")
    assert (out / "dataset/data/noisy.jsonl").exists()
    assert (out / "model/checkpoints/noisy/best.pt").exists()
    assert (out / "model/reports/unseen_seed_stress.json").exists()
    assert (out / "model/reports/bootstrap_confidence_intervals.json").exists()
    assert "library_name: pytorch" in (out / "model/README.md").read_text(encoding="utf-8")
    assert (out / "space/index.html").exists()
    assert "sdk: static" in (out / "space/README.md").read_text(encoding="utf-8")
    assert (out / "space/timeline_gallery.html").exists()
