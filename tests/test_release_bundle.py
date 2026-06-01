from __future__ import annotations

import json
from pathlib import Path

import pytest

from nanoim import __version__
from nanoim.release_bundle import EVIDENCE_FILES, build_release_bundle, build_sbom


def test_release_bundle_writes_sbom_and_checksums(tmp_path: Path) -> None:
    root = tmp_path / "root"
    root.mkdir()
    (root / "dist").mkdir()
    (root / f"dist/nanoim-{__version__}-py3-none-any.whl").write_text("wheel", encoding="utf-8")
    (root / f"dist/nanoim-{__version__}.tar.gz").write_text("sdist", encoding="utf-8")
    (root / "uv.lock").write_text(
        '\n'.join(
            (
                "version = 1",
                'requires-python = ">=3.11"',
                "",
                "[[package]]",
                'name = "torch"',
                'version = "2.12.0"',
                'source = { registry = "https://pypi.org/simple" }',
                "",
            )
        ),
        encoding="utf-8",
    )
    for raw_path in EVIDENCE_FILES:
        path = root / raw_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"fixture for {raw_path}\n", encoding="utf-8")
    out = tmp_path / "bundle"
    manifest_out = tmp_path / "bundle_manifest.json"

    manifest = build_release_bundle(root, out, manifest_out)

    assert manifest_out.exists()
    assert (out / f"dist/nanoim-{__version__}-py3-none-any.whl").exists()
    assert (out / f"dist/nanoim-{__version__}.tar.gz").exists()
    assert (out / "sbom.cdx.json").exists()
    assert (out / "SHA256SUMS").exists()
    assert any(file["path"] == "sbom.cdx.json" for file in manifest["files"])

    sbom = json.loads((out / "sbom.cdx.json").read_text(encoding="utf-8"))
    assert sbom["serialNumber"].startswith("urn:uuid:")
    assert sbom["components"][0]["purl"] == "pkg:pypi/torch@2.12.0"


def test_release_bundle_is_deterministic_with_source_date_epoch(tmp_path: Path, monkeypatch) -> None:
    root = tmp_path / "root"
    root.mkdir()
    (root / "dist").mkdir()
    (root / f"dist/nanoim-{__version__}-py3-none-any.whl").write_text("wheel", encoding="utf-8")
    (root / f"dist/nanoim-{__version__}.tar.gz").write_text("sdist", encoding="utf-8")
    (root / "uv.lock").write_text(
        '\n'.join(
            (
                "version = 1",
                'requires-python = ">=3.11"',
                "",
                "[[package]]",
                'name = "torch"',
                'version = "2.12.0"',
                'source = { registry = "https://pypi.org/simple" }',
                "",
            )
        ),
        encoding="utf-8",
    )
    for raw_path in EVIDENCE_FILES:
        path = root / raw_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"fixture for {raw_path}\n", encoding="utf-8")
    monkeypatch.setenv("SOURCE_DATE_EPOCH", "0")

    first = build_release_bundle(root, tmp_path / "bundle-a", tmp_path / "manifest-a.json")
    second = build_release_bundle(root, tmp_path / "bundle-b", tmp_path / "manifest-b.json")

    assert (tmp_path / "bundle-a/SHA256SUMS").read_text(encoding="utf-8") == (
        tmp_path / "bundle-b/SHA256SUMS"
    ).read_text(encoding="utf-8")
    assert first == second
    assert first["generated_at"] == "1970-01-01T00:00:00Z"
    assert first["bundle_root"] == "."


def test_release_bundle_rejects_stale_package_artifacts(tmp_path: Path) -> None:
    root = tmp_path / "root"
    root.mkdir()
    (root / "dist").mkdir()
    (root / "dist/nanoim-0.1.0.tar.gz").write_text("stale sdist", encoding="utf-8")
    (root / "uv.lock").write_text("version = 1\n", encoding="utf-8")
    for raw_path in EVIDENCE_FILES:
        path = root / raw_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"fixture for {raw_path}\n", encoding="utf-8")

    with pytest.raises(FileNotFoundError, match=f"nanoim {__version__}"):
        build_release_bundle(root, tmp_path / "bundle", tmp_path / "manifest.json")


def test_sbom_is_cyclonedx_shaped() -> None:
    sbom = build_sbom(Path("."))

    assert sbom["bomFormat"] == "CycloneDX"
    assert sbom["specVersion"] == "1.5"
    assert sbom["metadata"]["component"]["name"] == "nanoim"
    assert any(component["name"] == "torch" for component in sbom["components"])
