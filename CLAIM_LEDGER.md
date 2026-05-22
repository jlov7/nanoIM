# nanoIM Claim Ledger

This ledger keeps public claims tied to concrete evidence. It is designed so a skeptical reviewer can quote nanoIM without accidentally overclaiming.

| Public Claim | Evidence | Reproduction Command | Reviewer Attack | Status |
| --- | --- | --- | --- | --- |
| Final transcripts can alias interaction states that require different actions. | `paper/temporal_aliasing.md`; `tests/test_aliasing.py`; hard/noisy alias contracts in `reports/release_verification.json`. | `uv run pytest tests/test_aliasing.py` | The transcript-only view might contain hidden identifiers or event labels. | Anti-leakage tests and release gates pass. |
| Transcript-only baselines cannot separate balanced alias pairs. | `reports/hard_transcript_scorecard.json`; `reports/noisy_transcript_scorecard.json`; `reports/release_verification.json`. | `uv run python -m nanoim.verify_release --out reports/release_verification.json` | A stronger transcript classifier might recover the labels. | Transcript majority, naive Bayes, and oracle evidence are reported; oracle TAA remains `0.50`, paired separation remains `0.00`. |
| Micro-turn models materially beat transcript-only baselines. | `reports/hard_scorecard.json`; `reports/noisy_scorecard.json`; `reports/transformer_hard_scorecard.json`. | `uv run python -m nanoim.grade_release --out reports/release_grade.json` | The result might be a single-seed accident. | Hard/noisy multi-seed sweeps are gated; GRU and Transformer both clear the +40pp oracle-delta bar. |
| Timing can be decisive in the controlled construction. | `reports/noisy_sweep.json`; `reports/adversarial_controls.json`. | `uv run python -m nanoim.controls --data data/noisy.jsonl --checkpoint runs/noisy/full/seed_7/best.pt --suite noisy --out reports/adversarial_controls.json` | Timing might be decorative or unused. | No-timing noisy TAA drops to `0.650`; timing scrambling drops noisy TAA by `0.5625`. |
| The release is inspectable and reproducible. | `SOURCE_MAP.md`; `docs/reproduction.md`; `reports/reproducibility.json`; `.github/workflows/ci.yml`; `pyproject.toml`. | `uv run python -m nanoim.repro --out reports/reproducibility.json` | The repo might be a one-off local demo. | Canonical artifacts are hashed; CI checks the lockfile, installs from the frozen lock, builds the package, and runs generation, training, eval, controls, verification, security audit, HF export, audit, grading, bundle creation, and symbolic release judgement. |
| The public story is intentionally scoped. | `HOSTILE_REVIEW.md`; `AUTHOR_RESPONSE.md`; `DATASET_CARD.md`; `MODEL_CARD.md`; `docs/lab_review_packet.md`. | `uv run python -m nanoim.audit_release --out reports/audit_release.json` | The repo might imply real audio/video competence. | The pilot is explicitly an importer/proof-of-shape artifact; weak checkpoint transfer is reported, not hidden. |
| The artifact has a local Hugging Face publication path. | `hf/`; `docs/huggingface_release.md`; `reports/huggingface_release_manifest.json`. | `uv run python -m nanoim.hf_export --out dist/huggingface --manifest-out reports/huggingface_release_manifest.json` | A Hub upload could accidentally overclaim or leak local artifacts. | HF cards are scoped; `.hfignore` hygiene is checked; no upload is automated by the repo. |
| The artifact passes the symbolic release judgement inside the symbolic scope. | `FRONTIER_REVIEW_RUBRIC.md`; `reports/frontier_judgement.json`; `reports/frontier_judgement.md`. | `uv run python -m nanoim.frontier_judge --out reports/frontier_judgement.json --markdown-out reports/frontier_judgement.md` | A local score could be vanity grading. | The judge exposes misses, hard blockers, residual risks, and a separate external-validity sidecar for absent natural human-event data. |
| The path to real event data is specified but not claimed. | `docs/human_event_corpus_protocol.md`; `reports/human_event_protocol_audit.json`. | `uv run python -m nanoim.data.human_protocol --out reports/human_event_protocol_audit.json` | The repo might blur symbolic proof with real-world validation. | The protocol audit passes while explicitly reporting `corpus_present=false` until consented data exists. |

## Claims Not Made

- nanoIM does not claim natural audio/video understanding.
- nanoIM does not claim production dialogue quality.
- nanoIM does not claim frontier-model parity.
- nanoIM does not claim human-subject behavioral results.
- nanoIM does not claim the pilot checkpoint generalizes out of distribution.
