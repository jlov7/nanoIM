# Hugging Face Release Kit

nanoIM ships a local Hugging Face publication kit so the dataset, checkpoints, and visual proof surface can be reviewed before any upload. The command is deterministic and performs no network writes.

```bash
uv run python -m nanoim.hf_export --out dist/huggingface --manifest-out reports/huggingface_release_manifest.json
uv run python -m nanoim.hf_validate --bundle dist/huggingface --manifest reports/huggingface_release_manifest.json --out reports/huggingface_offline_validation.json
```

The export creates three Hub-shaped directories:

| Directory | Hub type | Contents |
| --- | --- | --- |
| `dist/huggingface/dataset` | Dataset repo | `README.md` dataset card with configs for `mini`, `hard`, `noisy`, and `pilot`; aggregate JSONL files; native `train`/`validation`/`test` split files; schema; license; citation; `MANIFEST.json`; `SHA256SUMS`. |
| `dist/huggingface/model` | Model repo | `README.md` model card; tiny GRU and Transformer checkpoints; training configs; scorecards, multi-seed sweeps, adversarial controls, calibration audit, and field-lookup baseline evidence; `MANIFEST.json`; `SHA256SUMS`. |
| `dist/huggingface/space` | Static Space | `README.md` Space card; `index.html`; timeline gallery; README visual assets; `MANIFEST.json`; `SHA256SUMS`. |

The templates live under `hf/`. They follow the shape documented by Hugging Face dataset cards, model cards, and Spaces configuration:

- Dataset cards: <https://huggingface.co/docs/hub/datasets-cards>
- Model cards: <https://huggingface.co/docs/hub/model-cards>
- Spaces configuration: <https://huggingface.co/docs/hub/spaces-config-reference>

## Claim Boundary

The Hub cards intentionally describe nanoIM as a controlled symbolic temporal-aliasing artifact. They do not claim natural audio/video understanding, human-subject validation, production dialogue quality, or frontier-model parity.

## Upload Procedure

Upload is intentionally not automated by nanoIM. A maintainer should inspect the generated directories, confirm the cards and manifests, then use Hugging Face tooling or the web UI with explicit account credentials outside the repo.

The release bundle copies only files listed in `reports/huggingface_release_manifest.json`; extra ignored files under `dist/huggingface` are treated as a release-bundle error. This prevents stale local export files from silently entering the public packet.

Before upload, `nanoim.hf_validate` performs an offline Hub contract check. It parses dataset/model/Space YAML frontmatter, verifies all declared dataset split paths load, checks alias-pair equality inside exported split files, validates every per-repo `MANIFEST.json` and `SHA256SUMS`, confirms the generated repo IDs match the cards, verifies that the model card covers every exported checkpoint, and replays the exported noisy checkpoint against the exported noisy dataset. The noisy-checkpoint replay gate is near-perfect rather than exact (`TAA >= 0.98`, paired separation `>= 0.97`) and applies to the committed release checkpoint. Full CI separately retrains models for reproduction coverage, then restores the committed release-packet inputs before export so the publication bundle is not determined by runner-level checkpoint jitter. This is still not public Hub validation; it only proves the local bundle is internally consistent before a maintainer uploads it.

Minimum pre-upload checks:

```bash
uv lock --check
uv sync --dev --frozen
uv build
uv run python -m nanoim.package_audit --out reports/package_audit.json
uv run python -m nanoim.calibration --checkpoint runs/noisy/full/seed_7/best.pt --suite noisy --data data/noisy.jsonl --out reports/calibration_audit.json
uv run python -m nanoim.hf_export --out dist/huggingface --manifest-out reports/huggingface_release_manifest.json
uv run python -m nanoim.hf_validate --bundle dist/huggingface --manifest reports/huggingface_release_manifest.json --out reports/huggingface_offline_validation.json
uv run python -m nanoim.security_audit --out reports/security_audit.json
```

Do not upload `.git/`, `.venv/`, `dist/`, private logs, or unredacted human-event data. The root `.hfignore` and generated per-repo `.hfignore` files encode that hygiene rule.
