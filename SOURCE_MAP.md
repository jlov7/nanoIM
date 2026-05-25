# SOURCE_MAP

This map ties the frontier release contract to concrete files, commands, and evidence. It is meant for reviewers who want to audit nanoIM without first reading the entire tree.

## Release Contract

- Primary contract: `NANOIM_FRONTIER_RELEASE_SPEC.md`
- Project spec: `NANOIM_SPEC.md`
- Agent/workflow constraints: `AGENTS.md`
- Working evidence log: `GOAL_RUN_LOG.md`

## Scientific Spine

- Formal aliasing note: `paper/temporal_aliasing.md`
- Research-style paper: `paper/the_interaction_bottleneck.md`
- Related work map: `RELATED_WORK_MAP.md`
- Hostile review: `HOSTILE_REVIEW.md`
- Author response: `AUTHOR_RESPONSE.md`
- Dataset card: `DATASET_CARD.md`
- Model card: `MODEL_CARD.md`
- Claim ledger: `CLAIM_LEDGER.md`
- Citation metadata: `CITATION.cff`
- License: `LICENSE`
- Schema guide: `docs/schema.md`
- Reviewer guide: `docs/reviewer_guide.md`
- Lab review packet: `docs/lab_review_packet.md`
- Human event corpus protocol: `docs/human_event_corpus_protocol.md`
- External review protocol: `docs/external_review_protocol.md`
- Simulated reviewer gauntlet protocol: `docs/simulated_reviewer_gauntlet.md`
- World-class 100/100 definition: `docs/world_class_100_definition.md`
- Hugging Face release guide: `docs/huggingface_release.md`
- Release engineering guide: `docs/release_engineering.md`

## Package And CLI

- Top-level help: `nanoim/__main__.py`
- Schema and JSONL helpers: `nanoim/schema.py`
- Constants/action space: `nanoim/constants.py`
- Generator CLI: `nanoim/data/generate.py`
- Human event protocol CLI: `nanoim/data/human_protocol.py`
- Evaluation CLI: `nanoim/eval.py`
- Training CLI: `nanoim/train.py`
- Pilot importer CLI: `nanoim/data/pilot.py`
- Adversarial controls CLI: `nanoim/controls.py`
- Visualization CLI: `nanoim/viz/render.py`
- Sweep runner: `nanoim/experiments/sweep.py`
- Release verifier: `nanoim/verify_release.py`
- Release grader: `nanoim/grade_release.py`
- Public-release auditor: `nanoim/audit_release.py`
- Public-claim evidence auditor: `nanoim/evidence_audit.py`
- Release-security auditor: `nanoim/security_audit.py`
- Hugging Face export builder: `nanoim/hf_export.py`
- Hugging Face offline validator: `nanoim/hf_validate.py`
- Hugging Face public URL validator: `nanoim/hf_public_validation.py`
- Release bundle builder: `nanoim/release_bundle.py`
- Symbolic release judge: `nanoim/frontier_judge.py`
- World-class scrutiny sidecar generator: `nanoim/world_class.py`
- External review validator: `nanoim/external_review.py`
- Simulated reviewer gauntlet: `nanoim/reviewer_gauntlet.py`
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

- Transcript/rule baselines: `nanoim/baselines.py`
- Transcript-only feature boundary: `nanoim/features.py`
- MicroTurn Tiny GRU and tiny Transformer models: `nanoim/model.py`
- Training loop and checkpoint format: `nanoim/train.py`
- Configs: `configs/tiny.yaml`, `configs/hard.yaml`, `configs/noisy.yaml`, `configs/transformer_hard.yaml`
- Canonical checkpoints:
  - `runs/tiny/best.pt`
  - `runs/hard/full/seed_7/best.pt`
  - `runs/noisy/full/seed_7/best.pt`
  - `runs/transformer/hard/seed_7/best.pt`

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
- Release audit: `reports/audit_release.json`
- Release grade: `reports/release_grade.json`
- Release-security audit: `reports/security_audit.json`
- Public-claim evidence audit: `reports/evidence_audit.json`
- Hugging Face export manifest: `reports/huggingface_release_manifest.json`
- Hugging Face offline validation: `reports/huggingface_offline_validation.json`
- Release bundle manifest: `reports/release_bundle_manifest.json`
- Symbolic release judgement: `reports/frontier_judgement.json`, `reports/frontier_judgement.md`
- Critical-acclaim sidecar: `reports/critical_acclaim_audit.json`
- World-class supporting reports: `reports/field_oracle_scorecard.json`, `reports/bootstrap_confidence_intervals.json`, `reports/causal_counterfactual_controls.json`, `reports/leave_one_family_out.json`, `reports/unseen_seed_stress.json`, `reports/nuisance_invariance_controls.json`, `reports/fresh_clone_reproduction.json`, `reports/hosted_ci_status.json` (expected hosted checks and GitHub failure annotations), `reports/huggingface_public_validation.json`, `reports/independent_review_packet.json`, `reports/external_review_validation.json`, `reports/simulated_reviewer_gauntlet.json`, `reports/simulated_reviewer_gauntlet.md`
- Human event protocol audit: `reports/human_event_protocol_audit.json`
- Frontier review rubric: `FRONTIER_REVIEW_RUBRIC.md`
- Artifact hashes: `reports/reproducibility.json`

## Visual Proof

- README animated hero: `assets/readme/nanoim-hero.svg`
- README local release badges: `assets/readme/release-badges.svg`
- README proof spine diagram: `assets/readme/proof-spine.svg`
- Example trace: `reports/example_trace.jsonl`
- Timeline: `reports/timeline.html`
- Timeline gallery: `reports/timeline_gallery.html`
- Renderer: `nanoim/viz/render.py`

The gallery shows same flattened transcript, different micro-turn state, target action, model prediction, and transcript-baseline prediction.

## Tests

- Alias and anti-leakage tests: `tests/test_aliasing.py`
- Metric tests: `tests/test_eval_metrics.py`
- Training/model smoke tests: `tests/test_training_smoke.py`
- Ablation tests: `tests/test_ablations.py`
- Visualizer tests: `tests/test_visualizer.py`
- Release-grade artifact test: `tests/test_release_grade.py`
- Pilot/control tests: `tests/test_pilot_controls.py`
- Public-release audit test: `tests/test_audit_release.py`
- Frontier judgement test: `tests/test_frontier_judge.py`
- World-class sidecar test: `tests/test_world_class.py`
- Hugging Face export test: `tests/test_hf_export.py`
- Release bundle test: `tests/test_release_bundle.py`
- Release-security audit test: `tests/test_security_audit.py`
- Public-claim evidence audit test: `tests/test_evidence_audit.py`
- Simulated reviewer gauntlet test: `tests/test_reviewer_gauntlet.py`
- External review validator test: `tests/test_external_review.py`

## Hugging Face And Release Packaging

- HF templates: `hf/README.md`, `hf/dataset/README.md`, `hf/model/README.md`, `hf/space/README.md`, `hf/space/index.html`
- Root Hub hygiene: `.hfignore`
- Dependabot metadata: `.github/dependabot.yml`
- Security workflow: `.github/workflows/security.yml`
- Release workflow: `.github/workflows/release.yml`

`nanoim.hf_export` writes a local dataset/model/static Space package under `dist/huggingface`, including native Hub split files plus per-repo `MANIFEST.json` and `SHA256SUMS`, and records file hashes in `reports/huggingface_release_manifest.json`. `nanoim.hf_validate` performs an offline Hub contract check, including dataset split loading, checksum verification, card/repo-id consistency, and exported noisy-checkpoint replay. `nanoim.release_bundle` collects package artifacts, an SBOM, checksums, evidence reports, and only manifest-listed HF files into `dist/release/nanoim-0.1.0`.

## CI

- GitHub Actions workflow: `.github/workflows/ci.yml`
- Scheduled security workflow: `.github/workflows/security.yml`
- Tag/manual release workflow: `.github/workflows/release.yml`

CI checks lockfile drift, installs from the frozen uv lockfile, builds the package, regenerates data, runs tests, trains/evaluates seed-7 models, regenerates transcript/rule baselines, reruns multi-seed sweeps, renders timelines, verifies release evidence, builds the HF bundle, audits release-security and public metadata/docs, refreshes reproducibility hashes, grades the release, runs the world-class scrutiny sidecar, runs the symbolic release judgement rubric, audits public-claim consistency, builds the checksummed release bundle, and uploads the bundle as a CI artifact.
It also captures the pilot event trace, trains/evaluates the Transformer comparator, evaluates the pilot harness, and runs adversarial controls before the release verifier.

## Clean Reproduction

- Reproduction guide: `docs/reproduction.md`
- Launch post draft: `docs/launch_post_draft.md`
- Launch packet: `docs/launch_packet.md`
- Reviewer guide: `docs/reviewer_guide.md`
- Frontier review rubric: `FRONTIER_REVIEW_RUBRIC.md`
- README quickstart: `README.md`

The clean-shell path uses `uv run python ...`; after activating `.venv`, the spec's bare `python -m ...` commands work.
