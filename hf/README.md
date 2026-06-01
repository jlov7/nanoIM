---
license: mit
tags:
- temporal-aliasing
- interaction-modeling
- symbolic-data
- pytorch
- reproducibility
---

# nanoIM Hugging Face Publication Kit

This directory contains source templates for the Hugging Face release bundle. The committed templates are intentionally separate from generated upload directories so reviewers can inspect the publication plan without depending on a token or network upload.

Build the local bundle with:

```bash
uv run python -m nanoim.hf_export --out dist/huggingface --manifest-out reports/huggingface_release_manifest.json
uv run python -m nanoim.hf_validate --bundle dist/huggingface --manifest reports/huggingface_release_manifest.json --out reports/huggingface_offline_validation.json
```

The command creates three Hub-ready directories:

| Directory | Intended Hub repo type | Contents |
| --- | --- | --- |
| `dataset/` | Dataset | YAML-frontmatter dataset card plus `data/*.jsonl` symbolic suites. |
| `model/` | Model | YAML-frontmatter model card plus checkpoints, configs, scorecards, and release verification evidence. |
| `space/` | Static Space | YAML-frontmatter Space card, static `index.html`, timeline gallery, and README assets. |

No upload is performed by the export or offline validation commands. Publication should happen only after reviewing `reports/huggingface_release_manifest.json`, `reports/huggingface_offline_validation.json`, and the symbolic/non-natural-data scope boundary.
