"""Create checksummed release bundles and a small SBOM for nanoIM."""

from __future__ import annotations

import argparse
from datetime import UTC, datetime
import json
from pathlib import Path
import shutil
import tomllib
import uuid

from nanoim import __version__
from nanoim.repro import sha256_file


EVIDENCE_FILES = (
    "README.md",
    "LICENSE",
    "CITATION.cff",
    "DATASET_CARD.md",
    "MODEL_CARD.md",
    "CLAIM_LEDGER.md",
    "FRONTIER_REVIEW_RUBRIC.md",
    "docs/independent_reviewer_packet.md",
    "docs/external_review_protocol.md",
    "docs/simulated_reviewer_gauntlet.md",
    "docs/world_class_100_definition.md",
    "reports/release_verification.json",
    "reports/audit_release.json",
    "reports/release_grade.json",
    "reports/frontier_judgement.json",
    "reports/frontier_judgement.md",
    "reports/human_event_protocol_audit.json",
    "reports/huggingface_release_manifest.json",
    "reports/security_audit.json",
    "reports/bootstrap_confidence_intervals.json",
    "reports/causal_counterfactual_controls.json",
    "reports/field_oracle_scorecard.json",
    "reports/unseen_seed_stress.json",
    "reports/critical_acclaim_audit.json",
    "reports/fresh_clone_reproduction.json",
    "reports/huggingface_public_validation.json",
    "reports/hosted_ci_status.json",
    "reports/independent_review_packet.json",
    "reports/external_review_validation.json",
    "reports/leave_one_family_out.json",
    "reports/simulated_reviewer_gauntlet.json",
    "reports/simulated_reviewer_gauntlet.md",
    "reports/reproducibility.json",
    "reports/timeline_gallery.html",
)


def _uv_packages(lock_path: Path) -> list[dict[str, str]]:
    lock = tomllib.loads(lock_path.read_text(encoding="utf-8"))
    packages = []
    for package in lock.get("package", []):
        if not isinstance(package, dict):
            continue
        name = package.get("name")
        version = package.get("version")
        source = package.get("source", {})
        if isinstance(name, str) and isinstance(version, str):
            purl = f"pkg:pypi/{name}@{version}"
            packages.append(
                {
                    "type": "library",
                    "name": name,
                    "version": version,
                    "purl": purl,
                    "bom-ref": purl,
                    "scope": "required",
                    "publisher": str(source.get("registry", "unknown")) if isinstance(source, dict) else "unknown",
                }
            )
    return sorted(packages, key=lambda item: item["name"])


def build_sbom(root: Path) -> dict[str, object]:
    timestamp = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    serial = uuid.uuid5(uuid.NAMESPACE_URL, f"https://github.com/jlov7/nanoIM@{__version__}")
    return {
        "bomFormat": "CycloneDX",
        "specVersion": "1.5",
        "serialNumber": f"urn:uuid:{serial}",
        "version": 1,
        "metadata": {
            "timestamp": timestamp,
            "component": {
                "type": "application",
                "name": "nanoim",
                "version": __version__,
                "purl": f"pkg:pypi/nanoim@{__version__}",
            },
            "tools": [
                {
                    "vendor": "nanoIM",
                    "name": "nanoim.release_bundle",
                    "version": __version__,
                }
            ],
        },
        "components": _uv_packages(root / "uv.lock"),
    }


def _copy_existing(root: Path, out: Path, paths: tuple[str, ...]) -> list[Path]:
    copied = []
    missing = []
    for raw_path in paths:
        src = root / raw_path
        if not src.exists():
            missing.append(raw_path)
            continue
        dst = out / raw_path
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        copied.append(dst)
    if missing:
        raise FileNotFoundError(f"release evidence missing: {', '.join(missing)}")
    return copied


def _write_sha256sums(out: Path, files: list[Path]) -> Path:
    lines = []
    for file_path in sorted(files):
        if file_path.name == "SHA256SUMS" or not file_path.is_file():
            continue
        lines.append(f"{sha256_file(file_path)}  {file_path.relative_to(out).as_posix()}")
    sums = out / "SHA256SUMS"
    sums.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return sums


def build_release_bundle(root: Path, out: Path, manifest_out: Path) -> dict[str, object]:
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True, exist_ok=True)
    package_dir = out / "dist"
    package_dir.mkdir(parents=True, exist_ok=True)
    package_files = sorted((root / "dist").glob("nanoim-*"))
    if not package_files:
        raise FileNotFoundError("no package artifacts found under dist/; run `uv build` first")
    copied: list[Path] = []
    for package in package_files:
        dst = package_dir / package.name
        shutil.copy2(package, dst)
        copied.append(dst)

    sbom_path = out / "sbom.cdx.json"
    sbom_path.write_text(json.dumps(build_sbom(root), indent=2, sort_keys=True) + "\n", encoding="utf-8")
    copied.append(sbom_path)
    copied.extend(_copy_existing(root, out, EVIDENCE_FILES))
    hf_dir = root / "dist/huggingface"
    if hf_dir.exists():
        for file_path in hf_dir.rglob("*"):
            if file_path.is_file():
                dst = out / "huggingface" / file_path.relative_to(hf_dir)
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(file_path, dst)
                copied.append(dst)
    sums_path = _write_sha256sums(out, copied)
    copied.append(sums_path)
    manifest = {
        "generated_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "version": __version__,
        "out": out.as_posix(),
        "files": [
            {
                "path": file_path.relative_to(out).as_posix(),
                "bytes": file_path.stat().st_size,
                "sha256": sha256_file(file_path),
            }
            for file_path in sorted({path for path in copied if path.is_file()})
        ],
    }
    manifest_out.parent.mkdir(parents=True, exist_ok=True)
    manifest_out.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description="Build a checksummed nanoIM release evidence bundle.")
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--out", type=Path, default=Path(f"dist/release/nanoim-{__version__}"))
    parser.add_argument("--manifest-out", type=Path, default=Path("reports/release_bundle_manifest.json"))
    args = parser.parse_args()
    manifest = build_release_bundle(args.root, args.out, args.manifest_out)
    print(json.dumps(manifest, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
