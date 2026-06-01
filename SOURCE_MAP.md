# SOURCE_MAP

This map ties nanoIM's public claims to concrete files, commands, and committed evidence. It is meant for reviewers who want to audit the repository without first reading the entire tree.

## Scientific Spine

- Formal aliasing note: `paper/temporal_aliasing.md`
- Research-style paper: `paper/the_interaction_bottleneck.md`
- Related work map: `RELATED_WORK_MAP.md`
- Hostile review: `HOSTILE_REVIEW.md`
- Author response: `AUTHOR_RESPONSE.md`
- Claim ledger: `CLAIM_LEDGER.md`
- Dataset card: `DATASET_CARD.md`
- Model card: `MODEL_CARD.md`
- Citation metadata: `CITATION.cff`
- License: `LICENSE`
- Schema guide: `docs/schema.md`
- Reviewer guide: `docs/reviewer_guide.md`
- Reproduction guide: `docs/reproduction.md`
- Human event corpus protocol: `docs/human_event_corpus_protocol.md`
- Hugging Face release guide: `docs/huggingface_release.md`
- Release engineering guide: `docs/release_engineering.md`

## Package And CLI

- Top-level help: `nanoim/__main__.py`
- Schema and JSONL helpers: `nanoim/schema.py`
- Constants/action space: `nanoim/constants.py`
- Generator CLI: `nanoim/data/generate.py`
- Human event protocol and candidate alias-contract CLI: `nanoim/data/human_protocol.py`
- Pilot importer CLI: `nanoim/data/pilot.py`
- Evaluation CLI: `nanoim/eval.py`
- Training CLI: `nanoim/train.py`
- Adversarial controls CLI: `nanoim/controls.py`
- Ablation helpers: `nanoim/ablations.py`
- Visualization CLI: `nanoim/viz/render.py`
- Sweep runner: `nanoim/experiments/sweep.py`
- Release verifier: `nanoim/verify_release.py`
- Release-security auditor: `nanoim/security_audit.py`
- Package artifact auditor: `nanoim/package_audit.py`
- Calibration auditor: `nanoim/calibration.py`
- Hugging Face export builder: `nanoim/hf_export.py`
- Hugging Face offline validator: `nanoim/hf_validate.py`
- Release bundle builder: `nanoim/release_bundle.py`
- Reproducibility manifest writer: `nanoim/repro.py`

## Data Suites

- Mini data: `data/mini.jsonl`
- Hard data: `data/hard.jsonl`
- Noisy data: `data/noisy.jsonl`
- Pilot raw event trace: `data/pilot_events.jsonl`
- Pilot micro-turn examples: `data/pilot.jsonl`
- Generator source of truth: `nanoim/data/generate.py`

The release verifier reads the committed hard/noisy data files and checks exact deterministic parity with the generator, so artifact corruption cannot pass silently.
The pilot trace is intentionally separate: it is a scripted local event capture with measured wall-clock timing, used to prove the importer shape and alias contract without pretending to be a real audio/video dataset.

## Models And Baselines

- Transcript/rule/field-lookup baselines: `nanoim/baselines.py`
- Transcript-only feature boundary: `nanoim/features.py`
- MicroTurn Tiny GRU and tiny Transformer models: `nanoim/model.py`
- Training loop and checkpoint format: `nanoim/train.py`
- Configs: `configs/tiny.yaml`, `configs/hard.yaml`, `configs/noisy.yaml`, `configs/transformer_hard.yaml`
- Canonical checkpoints:
  - `runs/tiny/best.pt`
  - `runs/hard/full/seed_7/best.pt`
  - `runs/noisy/full/seed_7/best.pt`
  - `runs/transformer/hard/seed_7/best.pt`

The `field_lookup` baseline is an oracle that reads the answer field directly from the structured state; it bounds how much a transcript-blind shortcut can score and is reported in `reports/hard_field_lookup_scorecard.json` and `reports/noisy_field_lookup_scorecard.json`.

## Metrics And Evidence

- Mini scorecard: `reports/scorecard.json`
- Hard scorecard: `reports/hard_scorecard.json`
- Noisy scorecard: `reports/noisy_scorecard.json`
- Transformer hard scorecard: `reports/transformer_hard_scorecard.json`
- Pilot checkpoint-transfer scorecard: `reports/pilot_scorecard.json`
- Pilot rule-harness scorecard: `reports/pilot_rule_scorecard.json`
- Adversarial controls: `reports/adversarial_controls.json`
- Transformer hard controls: `reports/transformer_hard_controls.json`
- Transcript scorecards:
  - `reports/transcript_scorecard.json`
  - `reports/hard_transcript_scorecard.json`
  - `reports/hard_transcript_nb_scorecard.json`
  - `reports/noisy_transcript_scorecard.json`
  - `reports/noisy_transcript_nb_scorecard.json`
- Rule scorecards:
  - `reports/rule_scorecard.json`
  - `reports/hard_rule_scorecard.json`
  - `reports/noisy_rule_scorecard.json`
- Field-lookup oracle scorecards:
  - `reports/hard_field_lookup_scorecard.json`
  - `reports/noisy_field_lookup_scorecard.json`
- Multi-seed sweeps:
  - `reports/hard_sweep.json`
  - `reports/noisy_sweep.json`
- Hard small-model sweep scorecards:
  - `reports/hard_small_model_seed_3_scorecard.json`
  - `reports/hard_small_model_seed_7_scorecard.json`
  - `reports/hard_small_model_seed_11_scorecard.json`
- Human scorecard: `reports/scorecard.md`
- Failure report: `reports/failure_report.md`
- Release summary: `reports/release_summary.md`
- Reproduction transcript: `reports/reproduction_transcript.md`
- Release verification: `reports/release_verification.json`
- Release-security audit: `reports/security_audit.json`
- Package artifact audit: `reports/package_audit.json`
- Calibration audit: `reports/calibration_audit.json`
- Hugging Face export manifest: `reports/huggingface_release_manifest.json`
- Hugging Face offline validation: `reports/huggingface_offline_validation.json`
- Release bundle manifest: `reports/release_bundle_manifest.json`
- Human event protocol audit: `reports/human_event_protocol_audit.json`
- Artifact hashes: `reports/reproducibility.json`

## Visual Proof

- README animated hero: `assets/readme/nanoim-hero.svg`
- Example trace: `reports/example_trace.jsonl`
- Timeline: `reports/timeline.html`
- Timeline gallery: `reports/timeline_gallery.html`
- Renderer: `nanoim/viz/render.py`

The gallery shows the same flattened transcript, different micro-turn state, target action, model prediction, and transcript-baseline prediction.

## Tests

- Alias and anti-leakage tests: `tests/test_aliasing.py`
- Metric tests: `tests/test_eval_metrics.py`
- Training/model smoke tests: `tests/test_training_smoke.py`
- Ablation tests: `tests/test_ablations.py`
- Visualizer tests: `tests/test_visualizer.py`
- Pilot/control tests: `tests/test_pilot_controls.py`
- Hugging Face export test: `tests/test_hf_export.py`
- Package artifact audit test: `tests/test_package_audit.py`
- Calibration audit test: `tests/test_calibration.py`
- Release bundle test: `tests/test_release_bundle.py`
- Release-security audit test: `tests/test_security_audit.py`
- Human-event protocol test: `tests/test_human_protocol.py`

## Hugging Face And Release Packaging

- HF templates: `hf/README.md`, `hf/dataset/README.md`, `hf/model/README.md`, `hf/space/README.md`, `hf/space/index.html`
- Root Hub hygiene: `.hfignore`
- Dependabot metadata: `.github/dependabot.yml`
- Security workflow: `.github/workflows/security.yml`
- Release workflow: `.github/workflows/release.yml`

`nanoim.hf_export` writes a local dataset/model/static Space package under `dist/huggingface`, including native Hub split files plus per-repo `MANIFEST.json` and `SHA256SUMS`, and records file hashes in `reports/huggingface_release_manifest.json`. `nanoim.hf_validate` performs an offline Hub contract check, including dataset split loading, checksum verification, card/repo-id consistency, model-card checkpoint coverage, and exported noisy-checkpoint replay. `nanoim.release_bundle` collects package artifacts, an SBOM, checksums, evidence reports, and only manifest-listed HF files into `dist/release/nanoim-0.1.5`.

## CI

- GitHub Actions workflow: `.github/workflows/ci.yml`
- Scheduled security workflow: `.github/workflows/security.yml`
- Tag/manual release workflow: `.github/workflows/release.yml`

CI checks lockfile drift, installs from the frozen uv lockfile, builds and audits the package, regenerates data, runs tests, trains/evaluates seed-7 models, regenerates transcript/rule/field-lookup baselines, reruns multi-seed sweeps, renders timelines, verifies the scientific result, builds the HF bundle, runs the offline Hub validator, audits release security, refreshes reproducibility hashes, builds the checksummed release bundle, and uploads the bundle as a CI artifact.
It also captures the pilot event trace, trains/evaluates the Transformer comparator, evaluates the pilot harness, and runs adversarial controls before the release verifier.

## Clean Reproduction

- Reproduction guide: `docs/reproduction.md`
- Reviewer guide: `docs/reviewer_guide.md`
- README quickstart: `README.md`

The clean-shell path uses `uv run python ...`; after activating `.venv`, the bare `python -m ...` commands work.
