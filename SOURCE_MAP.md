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

## Package And CLI

- Top-level help: `nanoim/__main__.py`
- Schema and JSONL helpers: `nanoim/schema.py`
- Constants/action space: `nanoim/constants.py`
- Generator CLI: `nanoim/data/generate.py`
- Eval CLI: `nanoim/eval.py`
- Train CLI: `nanoim/train.py`
- Visualization CLI: `nanoim/viz/render.py`
- Sweep runner: `nanoim/experiments/sweep.py`
- Release verifier: `nanoim/verify_release.py`
- Release grader: `nanoim/grade_release.py`
- Reproducibility manifest writer: `nanoim/repro.py`

## Data Suites

- Mini data: `data/mini.jsonl`
- Hard data: `data/hard.jsonl`
- Noisy data: `data/noisy.jsonl`
- Generator source of truth: `nanoim/data/generate.py`

The release verifier reads the committed hard/noisy data files and checks exact deterministic parity with the generator, so artifact corruption cannot pass silently.

## Models And Baselines

- Transcript/rule baselines: `nanoim/baselines.py`
- Transcript-only feature boundary: `nanoim/features.py`
- MicroTurn Tiny model: `nanoim/model.py`
- Training loop and checkpoint format: `nanoim/train.py`
- Configs: `configs/tiny.yaml`, `configs/hard.yaml`, `configs/noisy.yaml`
- Canonical checkpoints:
  - `runs/tiny/best.pt`
  - `runs/hard/full/seed_7/best.pt`
  - `runs/noisy/full/seed_7/best.pt`

## Metrics And Evidence

- Mini scorecard: `reports/scorecard.json`
- Hard scorecard: `reports/hard_scorecard.json`
- Noisy scorecard: `reports/noisy_scorecard.json`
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
- Release verification: `reports/release_verification.json`
- Release grade: `reports/release_grade.json`
- Artifact hashes: `reports/reproducibility.json`

## Visual Proof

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

## CI

- GitHub Actions workflow: `.github/workflows/ci.yml`

CI regenerates data, runs tests, trains/evaluates seed-7 models, regenerates transcript/rule baselines, reruns multi-seed sweeps, renders timelines, verifies release evidence, refreshes reproducibility hashes, and grades the release.

## Clean Reproduction

- Reproduction guide: `docs/reproduction.md`
- Launch post draft: `docs/launch_post_draft.md`
- README quickstart: `README.md`

The clean-shell path uses `uv run python ...`; after activating `.venv`, the spec's bare `python -m ...` commands work.
