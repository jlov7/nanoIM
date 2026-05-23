# Hugging Face Release Kit

nanoIM ships a local Hugging Face publication kit so the dataset, checkpoints, and visual proof surface can be reviewed before any upload. The command is deterministic and performs no network writes.

```bash
uv run python -m nanoim.hf_export --out dist/huggingface --manifest-out reports/huggingface_release_manifest.json
```

The export creates three Hub-shaped directories:

| Directory | Hub type | Contents |
| --- | --- | --- |
| `dist/huggingface/dataset` | Dataset repo | `README.md` dataset card with configs for `mini`, `hard`, `noisy`, and `pilot`; committed JSONL data; schema; license; citation. |
| `dist/huggingface/model` | Model repo | `README.md` model card; tiny GRU and Transformer checkpoints; training configs; scorecards, sweeps, unseen-seed stress, bootstrap intervals, counterfactual controls, and field-oracle evidence. |
| `dist/huggingface/space` | Static Space | `README.md` Space card; `index.html`; timeline gallery; README visual assets. |

The templates live under `hf/`. They follow the shape documented by Hugging Face dataset cards, model cards, and Spaces configuration:

- Dataset cards: <https://huggingface.co/docs/hub/datasets-cards>
- Model cards: <https://huggingface.co/docs/hub/model-cards>
- Spaces configuration: <https://huggingface.co/docs/hub/spaces-config-reference>

## Claim Boundary

The Hub cards intentionally describe nanoIM as a controlled symbolic temporal-aliasing artifact. They do not claim natural audio/video understanding, human-subject validation, production dialogue quality, or frontier-model parity.

## Upload Procedure

Upload is intentionally not automated by nanoIM. A maintainer should inspect the generated directories, confirm the cards and manifests, then use Hugging Face tooling or the web UI with explicit account credentials outside the repo.

Minimum pre-upload checks:

```bash
uv lock --check
uv sync --dev --frozen
uv build
uv run python -m nanoim.hf_export --out dist/huggingface --manifest-out reports/huggingface_release_manifest.json
uv run python -m nanoim.security_audit --out reports/security_audit.json
uv run python -m nanoim.audit_release --out reports/audit_release.json
uv run python -m nanoim.grade_release --out reports/release_grade.json
```

Do not upload `.git/`, `.venv/`, `dist/`, private logs, or unredacted human-event data. The root `.hfignore` and generated per-repo `.hfignore` files encode that hygiene rule.
