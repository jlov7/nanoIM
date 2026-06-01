# Release Engineering

nanoIM's release surface is built so a stranger can clone and verify. The release path produces package artifacts, Hugging Face-ready directories, a security audit, an SBOM, checksums, and a local evidence bundle.

## Local Bundle

```bash
uv lock --check
uv sync --dev --frozen
uv build
uv run python -m nanoim.package_audit --out reports/package_audit.json
uv run python -m nanoim.calibration --checkpoint runs/noisy/full/seed_7/best.pt --suite noisy --data data/noisy.jsonl --out reports/calibration_audit.json
uv run python -m nanoim.hf_export --out dist/huggingface --manifest-out reports/huggingface_release_manifest.json
uv run python -m nanoim.hf_validate --bundle dist/huggingface --manifest reports/huggingface_release_manifest.json --out reports/huggingface_offline_validation.json
uv run python -m nanoim.security_audit --out reports/security_audit.json
uv run python -m nanoim.repro --out reports/reproducibility.json
uv run python -m nanoim.release_bundle --out dist/release/nanoim-0.1.5 --manifest-out reports/release_bundle_manifest.json
```

`dist/release/nanoim-0.1.5` contains:

- built source and wheel artifacts from `uv build`;
- `reports/package_audit.json`, a package artifact audit for wheel/sdist metadata, console script entry point, required modules, license inclusion, private/generated-path hygiene, and isolated no-deps wheel install/CLI smoke;
- `reports/calibration_audit.json`, a held-out noisy-checkpoint confidence audit with ECE, Brier score, NLL, and confidence-bin evidence;
- `sbom.cdx.json`, a small CycloneDX-style SBOM derived from `uv.lock`;
- `SHA256SUMS` for all copied bundle files;
- the scoped evidence reports and cards needed for review;
- the generated Hugging Face dataset/model/Space package when present.

Set `SOURCE_DATE_EPOCH` to force deterministic SBOM and bundle-manifest timestamps:

```bash
SOURCE_DATE_EPOCH=0 uv run python -m nanoim.release_bundle --out /tmp/nanoim-bundle-a --manifest-out /tmp/manifest-a.json
SOURCE_DATE_EPOCH=0 uv run python -m nanoim.release_bundle --out /tmp/nanoim-bundle-b --manifest-out /tmp/manifest-b.json
diff -u /tmp/nanoim-bundle-a/SHA256SUMS /tmp/nanoim-bundle-b/SHA256SUMS
diff -u /tmp/manifest-a.json /tmp/manifest-b.json
```

## CI Gates

`.github/workflows/ci.yml` runs the full research path, builds and audits the package artifacts, retrains/evaluates the model path, and runs the release verifier to confirm the scientific result still holds. Before building the publication bundle, CI restores the committed release checkpoints and scorecard reports so the Hugging Face validator audits the exact release packet rather than a stochastic retrained checkpoint from that runner. It then runs the offline Hub validator, runs `nanoim.security_audit`, hashes canonical evidence, builds the checksummed release bundle, and uploads it as a workflow artifact.

`.github/workflows/security.yml` is a shorter scheduled gate for lockfile drift, frozen installation, package build, package artifact audit, and local release-security checks.

`.github/workflows/release.yml` is tag/manual only. It builds and audits package artifacts, exports and offline-validates the Hugging Face bundle, regenerates the evidence reports copied into the bundle, stabilizes reproducibility hashes, creates the checksummed release bundle, and asks GitHub for build provenance attestation on package artifacts when repository visibility supports it.

## Security Scope

`nanoim.security_audit` is intentionally local and conservative. It scans tracked and untracked-but-not-ignored files for common token patterns, refuses forbidden tracked paths such as `.venv` or `dist`, enforces a tracked-file size policy, and checks for Hub hygiene and security workflow metadata.

This is not a substitute for a third-party security review. It is a release hygiene gate that catches the mistakes most likely to damage trust in a public research artifact.
