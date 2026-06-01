"""Create checksummed release bundles and a small SBOM for nanoIM."""

from __future__ import annotations

import argparse
from datetime import UTC, datetime
import json
import os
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
    "reports/release_verification.json",
    "reports/human_event_protocol_audit.json",
    "reports/huggingface_release_manifest.json",
    "reports/security_audit.json",
    "reports/calibration_audit.json",
    "reports/huggingface_offline_validation.json",
    "reports/reproducibility.json",
    "reports/package_audit.json",
    "reports/timeline_gallery.html",
)


def _release_timestamp() -> str:
    raw_epoch = os.getenv("SOURCE_DATE_EPOCH")
    if raw_epoch is not None:
        return datetime.fromtimestamp(int(raw_epoch), UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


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
    timestamp = _release_timestamp()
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


def _copy_hf_manifest_files(root: Path, out: Path) -> list[Path]:
    manifest_path = root / "reports/huggingface_release_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    entries = manifest.get("files")
    if not isinstance(entries, list):
        raise ValueError("reports/huggingface_release_manifest.json is missing files[]")
    hf_root = root / "dist/huggingface"
    copied: list[Path] = []
    manifest_paths: set[Path] = set()
    for entry in entries:
        if not isinstance(entry, dict) or not isinstance(entry.get("path"), str):
            raise ValueError("invalid Hugging Face manifest file entry")
        relative = Path(str(entry["path"]))
        if relative.is_absolute() or ".." in relative.parts:
            raise ValueError(f"unsafe Hugging Face manifest path: {relative}")
        manifest_paths.add(relative)
        src = hf_root / relative
        if not src.exists():
            raise FileNotFoundError(f"HF manifest references missing file: {src}")
        expected_sha = str(entry.get("sha256", ""))
        actual_sha = sha256_file(src)
        if expected_sha and actual_sha != expected_sha:
            raise ValueError(f"HF manifest checksum mismatch for {relative}: {actual_sha} != {expected_sha}")
        dst = out / "huggingface" / relative
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        copied.append(dst)
    extra_files = {
        path.relative_to(hf_root)
        for path in hf_root.rglob("*")
        if path.is_file()
    } - manifest_paths
    if extra_files:
        formatted = ", ".join(path.as_posix() for path in sorted(extra_files))
        raise ValueError(f"HF export contains files absent from manifest: {formatted}")
    return copied


def _current_package_files(root: Path) -> list[Path]:
    dist = root / "dist"
    wheels = sorted(path for path in dist.glob(f"nanoim-{__version__}-*.whl") if path.is_file())
    sdist = dist / f"nanoim-{__version__}.tar.gz"
    if len(wheels) != 1 or not sdist.is_file():
        raise FileNotFoundError(
            f"no complete package artifacts for nanoim {__version__} under {dist}; run `uv build` first"
        )
    package_files = sorted([wheels[0], sdist])
    stale = sorted(path for path in dist.glob("nanoim-*") if path.is_file() and path not in package_files)
    if stale:
        formatted = ", ".join(path.name for path in stale)
        raise FileExistsError(f"stale package artifacts under {dist}: {formatted}")
    return package_files


def build_release_bundle(root: Path, out: Path, manifest_out: Path) -> dict[str, object]:
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True, exist_ok=True)
    package_dir = out / "dist"
    package_dir.mkdir(parents=True, exist_ok=True)
    package_files = _current_package_files(root)
    copied: list[Path] = []
    for package in package_files:
        dst = package_dir / package.name
        shutil.copy2(package, dst)
        copied.append(dst)

    sbom_path = out / "sbom.cdx.json"
    sbom_path.write_text(json.dumps(build_sbom(root), indent=2, sort_keys=True) + "\n", encoding="utf-8")
    copied.append(sbom_path)
    copied.extend(_copy_existing(root, out, EVIDENCE_FILES))
    if (root / "dist/huggingface").exists():
        copied.extend(_copy_hf_manifest_files(root, out))
    sums_path = _write_sha256sums(out, copied)
    copied.append(sums_path)
    manifest = {
        "generated_at": _release_timestamp(),
        "version": __version__,
        "bundle_root": ".",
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
