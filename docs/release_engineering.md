# Release Engineering

nanoIM's release surface is designed for skeptical cloning rather than casual demo polish. The release path produces package artifacts, Hugging Face-ready directories, a security audit, an SBOM, checksums, and a local evidence bundle.

## Local Bundle

```bash
uv lock --check
uv sync --dev --frozen
uv build
uv run python -m nanoim.hf_export --out dist/huggingface --manifest-out reports/huggingface_release_manifest.json
uv run python -m nanoim.hf_validate --bundle dist/huggingface --manifest reports/huggingface_release_manifest.json --out reports/huggingface_offline_validation.json
uv run python -m nanoim.security_audit --out reports/security_audit.json
uv run python -m nanoim.audit_release --out reports/audit_release.json
uv run python -m nanoim.grade_release --out reports/release_grade.json
uv run python -m nanoim.reviewer_gauntlet --out reports/simulated_reviewer_gauntlet.json --markdown-out reports/simulated_reviewer_gauntlet.md
uv run python -m nanoim.world_class --reports-dir reports --fresh-clone
uv run python -m nanoim.repro --out reports/reproducibility.json
uv run python -m nanoim.frontier_judge --out reports/frontier_judgement.json --markdown-out reports/frontier_judgement.md
uv run python -m nanoim.release_bundle --out dist/release/nanoim-0.1.0 --manifest-out reports/release_bundle_manifest.json
```

`dist/release/nanoim-0.1.0` contains:

- built source and wheel artifacts from `uv build`;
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

`.github/workflows/ci.yml` runs the full research path, then builds the Hugging Face bundle, runs `nanoim.security_audit`, refreshes the release audit, grades the release, runs the world-class scrutiny sidecar with fresh-clone replay, hashes canonical evidence after sidecar generation, runs the symbolic-release judgement, builds the checksummed release bundle, and uploads it as a workflow artifact.

The workflow also declares a separate `release-security-audit` job. `reports/hosted_ci_status.json` checks for both `test` and `release-security-audit`, verifies the workflow shape locally, and records GitHub check annotations for failed jobs. If GitHub refuses to start jobs because of account billing or spending limits, that external blocker is preserved in the report instead of being converted into a passing gate.

`.github/workflows/security.yml` is a shorter scheduled gate for lockfile drift, frozen installation, package build, and local release-security checks.

`.github/workflows/release.yml` is tag/manual only. It builds package artifacts, exports and offline-validates the Hugging Face bundle, regenerates the evidence reports copied into the bundle, runs the world-class scrutiny sidecar, stabilizes reproducibility hashes and symbolic judgement, creates the checksummed release bundle, and asks GitHub for build provenance attestation on package artifacts. It intentionally does not turn missing public Hugging Face URLs or missing external review into a passing world-class gate.

## Security Scope

`nanoim.security_audit` is intentionally local and conservative. It scans tracked and untracked-but-not-ignored files for common token patterns, refuses forbidden tracked paths such as `.venv` or `dist`, enforces a tracked-file size policy, and checks for Hub hygiene and security workflow metadata.

This is not a substitute for a third-party security review. It is a release hygiene gate that catches the mistakes most likely to damage trust in a public research artifact.
