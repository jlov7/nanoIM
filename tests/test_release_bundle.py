from __future__ import annotations

import json
from pathlib import Path

from nanoim.release_bundle import EVIDENCE_FILES, build_release_bundle, build_sbom


def test_release_bundle_writes_sbom_and_checksums(tmp_path: Path) -> None:
    root = tmp_path / "root"
    root.mkdir()
    (root / "dist").mkdir()
    (root / "dist/nanoim-0.1.0.tar.gz").write_text("sdist", encoding="utf-8")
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
    assert (out / "dist/nanoim-0.1.0.tar.gz").exists()
    assert (out / "sbom.cdx.json").exists()
    assert (out / "SHA256SUMS").exists()
    assert any(file["path"] == "sbom.cdx.json" for file in manifest["files"])

    sbom = json.loads((out / "sbom.cdx.json").read_text(encoding="utf-8"))
    assert sbom["serialNumber"].startswith("urn:uuid:")
    assert sbom["components"][0]["purl"] == "pkg:pypi/torch@2.12.0"


def test_sbom_is_cyclonedx_shaped() -> None:
    sbom = build_sbom(Path("."))

    assert sbom["bomFormat"] == "CycloneDX"
    assert sbom["specVersion"] == "1.5"
    assert sbom["metadata"]["component"]["name"] == "nanoim"
    assert any(component["name"] == "torch" for component in sbom["components"])
