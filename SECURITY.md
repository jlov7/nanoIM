# Security policy

## What nanoIM is and isn't

nanoIM is a small research lab. It trains tiny PyTorch models from scratch on symbolic micro-turn data and ships reproducibility evidence. It is not a production service, it does not handle user data, it does not run any network service, and it does not use any paid APIs or hosted models.

The realistic security surface is therefore narrow:

- Loading committed PyTorch checkpoints under `runs/` and inside the Hugging Face model export.
- Reading committed JSON, JSONL, and YAML configuration files.
- Optional execution of the Hugging Face release bundle on a maintainer machine.

## Supply-chain hygiene

- All checkpoints are loaded with `torch.load(..., weights_only=True)`.
- The release bundle is built with deterministic SHA-256 manifests per generated repo (`MANIFEST.json` plus `SHA256SUMS`). A `nanoim.security_audit` gate runs on every release.
- Every committed canonical artifact is hashed in `reports/reproducibility.json`. A reviewer can verify byte-for-byte that what they cloned matches what the maintainer published.
- CI workflows pin third-party action SHAs.
- The lockfile is checked in CI (`uv lock --check`).

## Reporting a vulnerability

If you find a security issue, please report it privately first. Email the maintainer through the Hugging Face profile linked from the dataset and model cards, or open a GitHub security advisory on the repository. Please include:

- The commit SHA or release tag where you found the issue.
- A minimal reproducer if possible.
- The impact (what an attacker could do).

I will acknowledge receipt within seven days and aim to publish a fix or written disclosure within 30 days. If you do not hear back, please open a public issue tagged `security`.

## Out of scope

- General PyTorch-ecosystem issues that already have upstream advisories.
- The well-known `reportPrivateImportUsage` pyright noise for `torch.tensor` and friends. This is suppressed in `pyproject.toml` because the names are part of the public PyTorch API; it is not a security issue.
- Issues that require running attacker-controlled YAML, JSONL, or checkpoint files against the lab. The threat model assumes the maintainer trusts their own committed artifacts.
