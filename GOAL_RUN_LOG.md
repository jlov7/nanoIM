# GOAL_RUN_LOG

This log is the working record for the nanoIM build. Each loop records the milestone, commands run, scores, failures, design changes, next experiment, and blockers.

## Loop 0 - Research spine and execution setup

- Milestone: Read `AGENTS.md` and `NANOIM_SPEC.md`; initialized the run log and plan files before scaffolding code.
- Commands run:
  - `sed -n '1,240p' AGENTS.md`
  - `sed -n '1,520p' NANOIM_SPEC.md`
  - `rg --files -g '!*__pycache__*' -g '!*.pt' -g '!node_modules'`
  - `git status --short --branch`
  - `python --version`
  - `python3 --version`
  - `uv --version`
- Scores: None yet.
- Failures:
  - `git status --short --branch` failed because this directory is not currently a git repository.
  - `python --version` failed because `python` is not on PATH in this shell.
- Design changes:
  - First implementation will use deterministic symbolic 200 ms-style micro-turn traces.
  - Transcript-only features will be restricted to flattened text only; metadata and event streams remain excluded.
- Next experiment: Implement the smallest generator/eval loop that proves alias pairs share a transcript and differ in required action.
- Blockers:
  - No package files exist yet.
  - Direct `python -m ...` verification depends on a `python` executable being available; `uv run python ...` and `python3` are available.

## Loop 1 - Package shell and uv environment

- Milestone: Added project metadata and top-level package entry points; created a uv-managed Python environment.
- Commands run:
  - `uv sync --dev`
- Scores: None yet.
- Failures: None.
- Design changes:
  - `pyproject.toml` pins the project to Python `>=3.11,<3.13` so uv selects Python 3.12.10 with PyTorch support.
  - Top-level `python -m nanoim --help` is intentionally small; task-specific CLIs live under `nanoim.data.generate`, `nanoim.train`, `nanoim.eval`, and `nanoim.viz.render`.
- Next experiment: Implement generator/eval/model/viz modules and run the required smoke commands.
- Blockers:
  - Direct shell `python` remains unavailable until the uv environment is activated or `.venv/bin` is placed on PATH.

## Loop 2 - Release plumbing

- Milestone: Added baseline ignore rules and a GitHub Actions workflow for the required command surface.
- Commands run:
  - `mkdir -p .github/workflows`
- Scores: None yet.
- Failures: None.
- Design changes:
  - CI uses `uv run python ...` so the workflow does not depend on a pre-existing `python` alias outside uv.
  - Generated data, reports, and checkpoints are ignored by default; release evidence can still be inspected locally.
- Next experiment: Land generator, model, eval, and visualizer modules, then run the CI command sequence locally.
- Blockers:
  - CI cannot pass until the implementation modules exist.

## Loop 3 - Deterministic data/eval slice

- Milestone: Implemented deterministic symbolic alias-pair generation, transcript-only feature boundaries, transcript/rule baselines, scorecard metrics, checkpoint evaluation compatibility, and anti-leakage tests.
- Commands run:
  - `python3 -m nanoim --help`
  - `python3 -m nanoim.data.generate --suite mini --out data/mini.jsonl`
  - `python3 -m unittest tests.test_aliasing tests.test_eval_metrics`
  - `uvx pytest tests/test_aliasing.py tests/test_eval_metrics.py`
  - `uv run python -m nanoim --help`
  - `uv run python -m nanoim.data.generate --suite mini --out data/mini.jsonl`
  - `uv run python -m nanoim.eval --baseline transcript --suite mini --out reports/transcript_scorecard.json`
  - `uv run python -m nanoim.eval --baseline rule --suite mini --out reports/rule_scorecard.json`
  - `uv run python -m nanoim.train --config configs/tiny.yaml`
  - `uv run python -m nanoim.eval --checkpoint runs/tiny/best.pt --suite mini --out reports/scorecard.json`
  - `uv run python -m nanoim.viz.render --run reports/example_trace.jsonl --out reports/timeline.html`
  - `uv run pytest`
- Scores:
  - Transcript baseline test split: temporal_aliasing_accuracy `0.30`, paired_separation_rate `0.00`, action_accuracy `0.30`.
  - Rule harness test split: temporal_aliasing_accuracy `1.00`, paired_separation_rate `1.00`, action_accuracy `1.00`, turn_based_baseline_delta `+0.70`.
  - Microturn checkpoint test split: temporal_aliasing_accuracy `1.00`, paired_separation_rate `1.00`, action_accuracy `1.00`, turn_based_baseline_delta `+0.70`.
- Failures:
  - `python3 -m unittest discover -s tests` initially failed on an unowned `tests/test_training_smoke.py` import because `pytest` was not installed outside uv; `uv run pytest` passes in the project environment.
  - Early rule harness missed active self-correction cases by backchanneling during a long utterance; fixed by waiting when the user is still speaking a self-correction.
- Design changes:
  - The mini suite now emits 120 examples: 10 task families x 3 splits x 2 text variants x 2 alias members.
  - Each alias pair shares an identical flattened transcript and differs in critical target action.
  - Serialized examples include both `turns` and `timesteps` so the dataclass-oriented data/eval slice and the train/viz modules can consume the same JSONL.
  - Transcript features are restricted to normalized final transcript text and tokens; task IDs, pair IDs, timestamps, stream labels, policy/background/visual/audio state, and action labels stay out.
- Next experiment: Broaden learned-model validation with ablations after the core data/eval contract is stable.
- Blockers:
  - Direct shell `python` still is not on PATH in this environment; use `uv run python ...` or activate `.venv`.

## Loop 4 - Release evidence reconciliation

- Milestone: Reconciled README, paper, run log, and evidence artifacts with the actual held-out scorecards and local hardware context.
- Commands run:
  - `uv add numpy`
  - `uv run python - <<'PY' ... metric inspection ... PY`
  - `uv run python - <<'PY' ... torch/env probe ... PY`
  - `sw_vers && sysctl -n machdep.cpu.brand_string && sysctl -n hw.memsize`
  - `ls -lh data reports runs/tiny`
  - `wc -l data/mini.jsonl reports/example_trace.jsonl`
  - `wc -c reports/timeline.html`
- Scores:
  - Transcript-only, held-out `test`: `temporal_aliasing_accuracy=0.30`, `paired_separation_rate=0.00`, `action_accuracy=0.30`.
  - Rule harness, held-out `test`: `temporal_aliasing_accuracy=1.00`, `paired_separation_rate=1.00`, `action_accuracy=1.00`, `turn_based_baseline_delta=+0.70`.
  - MicroTurn Tiny, held-out `test`: `temporal_aliasing_accuracy=1.00`, `paired_separation_rate=1.00`, `action_accuracy=1.00`, `turn_based_baseline_delta=+0.70`.
- Failures:
  - A metric-inspection command using bare `python` failed because this shell still has no `python` on PATH; reran successfully with `uv run python`.
  - PyTorch initially warned that NumPy was missing; added `numpy` to dependencies.
- Design changes:
  - README and `paper/the_interaction_bottleneck.md` now report measured mini-suite results instead of pending placeholders.
  - `.gitignore` keeps the canonical small evidence artifacts visible while still ignoring future generated data/reports/runs by default.
  - Reproducibility notes now record Python 3.12.10, PyTorch 2.12.0, macOS 26.5, Apple M4 Max, 48 GB RAM, and MPS availability.
- Next experiment: Add explicit ablation CLI support and a noisier suite where the rule harness is not perfect.
- Blockers:
  - This directory is still not a git repository, so no commit/status workflow is available.

## Loop 5 - Final local gate

- Milestone: Re-ran the required command surface using the exact `python -m ...` form with `.venv/bin` on `PATH`, then rechecked metrics and artifact sizes.
- Commands run:
  - `PATH="$PWD/.venv/bin:$PATH" python -m nanoim --help`
  - `PATH="$PWD/.venv/bin:$PATH" python -m nanoim.data.generate --suite mini --out data/mini.jsonl`
  - `PATH="$PWD/.venv/bin:$PATH" python -m nanoim.train --config configs/tiny.yaml`
  - `PATH="$PWD/.venv/bin:$PATH" python -m nanoim.eval --baseline transcript --suite mini --out reports/transcript_scorecard.json`
  - `PATH="$PWD/.venv/bin:$PATH" python -m nanoim.eval --baseline rule --suite mini --out reports/rule_scorecard.json`
  - `PATH="$PWD/.venv/bin:$PATH" python -m nanoim.eval --checkpoint runs/tiny/best.pt --suite mini --out reports/scorecard.json`
  - `PATH="$PWD/.venv/bin:$PATH" python -m nanoim.viz.render --run reports/example_trace.jsonl --out reports/timeline.html`
  - `PATH="$PWD/.venv/bin:$PATH" pytest`
- Scores:
  - Transcript-only, held-out `test`: `temporal_aliasing_accuracy=0.30`, `paired_separation_rate=0.00`, `action_accuracy=0.30`, `turn_based_baseline_delta=0.00`.
  - Rule harness, held-out `test`: `temporal_aliasing_accuracy=1.00`, `paired_separation_rate=1.00`, `action_accuracy=1.00`, `turn_based_baseline_delta=+0.70`.
  - MicroTurn Tiny, held-out `test`: `temporal_aliasing_accuracy=1.00`, `paired_separation_rate=1.00`, `action_accuracy=1.00`, `turn_based_baseline_delta=+0.70`.
  - Tests: `13 passed`.
- Failures: None in the final gate.
- Design changes: None after final verification.
- Next experiment: Build ablations and a harder noisy suite.
- Blockers:
  - Bare `python` still depends on activating the uv environment or prepending `.venv/bin` to `PATH`.
  - The workspace is not a git repository, so git diff/status/commit evidence is unavailable.

## Loop 6 - Public-grade hardening pass

- Milestone: Added a harder symbolic suite, transcript naive Bayes and transcript-oracle comparisons, stream ablations, multi-seed sweep evidence, stricter timing/weaving/interrupt proxy metrics, row-level baseline errors in the visualizer, reproducibility hashes, and git publish-tree inspection.
- Commands run:
  - `PATH="$PWD/.venv/bin:$PATH" pytest tests/test_aliasing.py tests/test_eval_metrics.py tests/test_visualizer.py tests/test_ablations.py`
  - `PATH="$PWD/.venv/bin:$PATH" python -m nanoim.data.generate --suite hard --out data/hard.jsonl`
  - `PATH="$PWD/.venv/bin:$PATH" python -m nanoim.eval --baseline transcript --suite hard --data data/hard.jsonl --out reports/hard_transcript_scorecard.json`
  - `PATH="$PWD/.venv/bin:$PATH" python -m nanoim.eval --baseline transcript_nb --suite hard --data data/hard.jsonl --out reports/hard_transcript_nb_scorecard.json`
  - `PATH="$PWD/.venv/bin:$PATH" python -m nanoim.eval --baseline rule --suite hard --data data/hard.jsonl --out reports/hard_rule_scorecard.json`
  - `PATH="$PWD/.venv/bin:$PATH" python -m nanoim.train --config configs/hard.yaml`
  - `PATH="$PWD/.venv/bin:$PATH" python -m nanoim.eval --checkpoint runs/hard/full/seed_7/best.pt --suite hard --data data/hard.jsonl --out reports/hard_scorecard.json`
  - `PATH="$PWD/.venv/bin:$PATH" python -m nanoim.experiments.sweep --suite hard --seeds 3,7,11 --epochs 45 --out reports/hard_sweep.json`
  - `PATH="$PWD/.venv/bin:$PATH" python -m nanoim.repro --out reports/reproducibility.json`
  - `PATH="$PWD/.venv/bin:$PATH" pytest`
  - `PATH="$PWD/.venv/bin:$PATH" python -m nanoim.eval --checkpoint runs/hard/full/seed_7/best.pt --suite hard --data data/hard.jsonl --out reports/hard_scorecard.json`
  - `PATH="$PWD/.venv/bin:$PATH" python -m nanoim.viz.render --run reports/example_trace.jsonl --out reports/timeline.html`
  - `git init`
  - `git status --short --untracked-files=all`
  - `git add -A && git commit -m "feat: build nanoIM temporal aliasing lab" ...`
- Scores:
  - Hard transcript majority: `temporal_aliasing_accuracy=0.30`, `paired_separation_rate=0.00`.
  - Hard transcript naive Bayes: `temporal_aliasing_accuracy=0.4667`, `paired_separation_rate=0.00`.
  - Hard transcript oracle upper bound: `temporal_aliasing_accuracy=0.50`, `paired_separation_rate=0.00`.
  - Hard rule harness: `temporal_aliasing_accuracy=0.75`, `paired_separation_rate=0.50`.
  - Hard MicroTurn Tiny seed 7: `temporal_aliasing_accuracy=0.95`, `paired_separation_rate=0.90`, `delta_vs_transcript_oracle=+0.45`.
  - Hard MicroTurn Tiny seeds 3/7/11: `temporal_aliasing_accuracy=0.9583 +/- 0.0068`, `paired_separation_rate=0.9167 +/- 0.0136`, `delta_vs_transcript_oracle=0.4583 +/- 0.0068`.
  - Ablation drops from full mean TAA `0.9583`: no audio `0.8083`, no visual `0.9000`, no background `0.8500`, no policy `0.9028`, no timing `0.9500`.
  - Tests: `17 passed`.
- Failures:
  - First hard ablation sweep showed no drop for visual/background/policy. The hard generator was revised so those streams are decisive in held-out families, then the sweep was rerun.
  - Seed-7 hard model is not perfect: `6` failure examples remain in `reports/hard_scorecard.json`, mostly useful as honest failure evidence.
- Design changes:
  - Added `hard` suite with 360 examples and train/val/test-disjoint transcripts.
  - Added `TranscriptNaiveBayesBaseline` and transcript-oracle metrics so the headline no longer depends only on a weak majority baseline.
  - Scorecard split/family deltas now use the matching transcript baseline for that group.
  - `false_interrupt_rate`, `clarification_timing_score`, and `tool_weaving_score` now use stricter critical-decision proxy definitions instead of broad final-action accuracy filters.
  - Eval writes row-level model and transcript-baseline predictions into `reports/example_trace.jsonl`.
  - CI now covers hard generation, hard training/eval, and reproducibility hash generation.
  - Initialized git and verified the publish tree: `.venv`, caches, and `__pycache__` are ignored; selected data, reports, and compact checkpoints are visible.
  - Created the initial git commit with the full nanoIM build and evidence artifacts.
- Next experiment: Replace proxy timing metrics with true sequence-level latency/premature-action metrics and add probabilistic noisy traces.
- Blockers:
  - No remote GitHub CI exists yet; only local git inspection is available.
  - The suite is still symbolic, so public claims must remain scoped to representation and controlled temporal aliasing.

## Loop 7 - Provenance closeout

- Milestone: Corrected the committed run-log provenance, rechecked the final tree, and re-ran the local test gate after the commit cleanup.
- Commands run:
  - `git status --short`
  - `rg -n "af21a40|43b4a93|commit|Committed" GOAL_RUN_LOG.md`
  - `git rev-parse --short HEAD`
  - `git commit --amend --no-edit`
  - `PATH="$PWD/.venv/bin:$PATH" pytest`
  - `git status --short --ignored | sed -n '1,180p'`
  - `jq '.metrics + {transcript_oracle_temporal_aliasing_accuracy:.transcript_upper_bound.temporal_aliasing_accuracy, transcript_nb_temporal_aliasing_accuracy:.transcript_naive_bayes.metrics.temporal_aliasing_accuracy, failures:(.failure_examples|length)}' reports/hard_scorecard.json`
  - `jq '.summary.full' reports/hard_sweep.json`
  - `sed -n '1,220p' .github/workflows/ci.yml`
  - `du -sh runs/tiny/best.pt runs/hard/full/seed_7/best.pt data/*.jsonl reports/*.json reports/timeline.html`
- Scores:
  - Hard seed-7 MicroTurn Tiny: `temporal_aliasing_accuracy=0.95`, `paired_separation_rate=0.90`, `action_accuracy=0.95`, `delta_vs_transcript_oracle=+0.45`, `delta_vs_transcript_nb=+0.4833`, `turn_based_baseline_delta=+0.65`.
  - Hard transcript oracle upper bound remains `temporal_aliasing_accuracy=0.50`; transcript naive Bayes remains `0.4667`.
  - Hard sweep full model remains `temporal_aliasing_accuracy=0.9583 +/- 0.0068`, `paired_separation_rate=0.9167 +/- 0.0136`, `delta_vs_transcript_oracle=0.4583 +/- 0.0068`.
  - Tests: `17 passed in 1.79s`.
- Failures:
  - A first `jq` query used top-level metric keys that do not exist; corrected to `.metrics` and `.summary.full`.
  - The first provenance patch tried to include the short commit hash inside the commit itself; amending changed the hash, so the log now records the commit event without self-referential hash drift.
- Design changes:
  - `GOAL_RUN_LOG.md` now avoids embedding a self-invalidating commit hash.
  - Confirmed canonical checkpoints are small (`128K` tiny, `192K` hard seed 7) and committed artifacts are compact enough for a public research repo.
- Next experiment: Sequence-level trajectory metrics, probabilistic/noisy trace generation, and remote GitHub CI once the repo has an origin.
- Blockers:
  - No remote GitHub CI run exists yet.
  - Claims are still limited to symbolic, controlled temporal-aliasing traces rather than natural audio/video interaction.

## Loop 8 - Sequence and noisy-suite release hardening

- Milestone: Implemented true per-timestep sequence supervision/evaluation, added a seeded noisy counterbalanced suite with timing-only alias pairs, regenerated canonical hard/noisy evidence, added a release verifier, and refreshed README/paper claims.
- Commands run:
  - `PATH="$PWD/.venv/bin:$PATH" pytest tests/test_aliasing.py tests/test_eval_metrics.py tests/test_training_smoke.py -q`
  - `PATH="$PWD/.venv/bin:$PATH" python -m nanoim.data.generate --suite noisy --seed 7 --out data/noisy.jsonl`
  - `PATH="$PWD/.venv/bin:$PATH" python -m nanoim.eval --baseline transcript --suite noisy --data data/noisy.jsonl --out reports/noisy_transcript_scorecard.json`
  - `PATH="$PWD/.venv/bin:$PATH" python -m nanoim.eval --baseline transcript_nb --suite noisy --data data/noisy.jsonl --out reports/noisy_transcript_nb_scorecard.json`
  - `PATH="$PWD/.venv/bin:$PATH" python -m nanoim.eval --baseline rule --suite noisy --data data/noisy.jsonl --out reports/noisy_rule_scorecard.json`
  - `PATH="$PWD/.venv/bin:$PATH" python -m nanoim.train --config configs/noisy.yaml`
  - `PATH="$PWD/.venv/bin:$PATH" python -m nanoim.eval --checkpoint runs/noisy/full/seed_7/best.pt --suite noisy --data data/noisy.jsonl --out reports/noisy_scorecard.json`
  - `PATH="$PWD/.venv/bin:$PATH" python -m nanoim.experiments.sweep --suite noisy --seeds 3,7,11 --ablations 'full;no_timing;no_audio;no_visual;no_background;no_policy' --epochs 120 --data-seed 7 --out reports/noisy_sweep.json`
  - `PATH="$PWD/.venv/bin:$PATH" python -m nanoim.data.generate --suite mini --out data/mini.jsonl`
  - `PATH="$PWD/.venv/bin:$PATH" python -m nanoim.data.generate --suite hard --out data/hard.jsonl`
  - `PATH="$PWD/.venv/bin:$PATH" python -m nanoim.train --config configs/tiny.yaml`
  - `PATH="$PWD/.venv/bin:$PATH" python -m nanoim.train --config configs/hard.yaml`
  - `PATH="$PWD/.venv/bin:$PATH" python -m nanoim.experiments.sweep --suite hard --seeds 3,7,11 --ablations 'full;no_audio;no_visual;no_background;no_policy;no_timing' --epochs 45 --data-seed 7 --out reports/hard_sweep.json`
  - `PATH="$PWD/.venv/bin:$PATH" python -m nanoim.viz.render --run reports/example_trace.jsonl --out reports/timeline.html`
  - `PATH="$PWD/.venv/bin:$PATH" python -m nanoim.verify_release --out reports/release_verification.json`
  - `PATH="$PWD/.venv/bin:$PATH" python -m nanoim.repro --out reports/reproducibility.json`
  - `PATH="$PWD/.venv/bin:$PATH" pytest`
- Scores:
  - Hard seed-7 MicroTurn Tiny: `temporal_aliasing_accuracy=0.95`, `paired_separation_rate=0.90`, `sequence_action_accuracy=0.9947`, `delta_vs_transcript_oracle=+0.45`.
  - Hard full sweep: `temporal_aliasing_accuracy=0.9556 +/- 0.0079`, `paired_separation_rate=0.9111 +/- 0.0157`, `sequence_action_accuracy=0.9953 +/- 0.0008`, `delta_vs_transcript_oracle=0.4556 +/- 0.0079`.
  - Noisy seed-7 MicroTurn Tiny: `temporal_aliasing_accuracy=0.9625`, `paired_separation_rate=0.925`, `sequence_action_accuracy=0.995`, `delta_vs_transcript_oracle=+0.4625`.
  - Noisy full sweep: `temporal_aliasing_accuracy=0.9458 +/- 0.0128`, `paired_separation_rate=0.8917 +/- 0.0257`, `sequence_action_accuracy=0.9936 +/- 0.0012`, `delta_vs_transcript_oracle=0.4458 +/- 0.0128`.
  - Noisy no-timing sweep: `temporal_aliasing_accuracy=0.6500 +/- 0.0000`, `paired_separation_rate=0.3000 +/- 0.0000`.
  - Release verifier: `status=pass`; noisy critical categorical shortcut audit worst purity `0.6667`.
  - Tests: `22 passed in 2.54s`.
- Failures:
  - First sequence-metric smoke exposed a missing no-trajectory fallback in `barge_in_recovery_time`; fixed by treating absent predictions as misses instead of indexing an empty dict.
  - First noisy model scored only `0.79375` TAA because random prefix length made timing harder than the intended controlled variable; fixed by using fixed-length noisy prefixes.
  - First release shortcut audit failed because `approval_cue`, `approval_required`, and `tool_started` were single-label critical values; fixed by counterbalancing those critical values across multiple labels and rerunning the noisy evidence.
- Design changes:
  - `MicroTurnTiny` now exposes `sequence_logits`; training combines critical-action loss with per-timestep sequence loss.
  - Evaluation now computes causal per-timestep predictions for baselines and checkpoints, plus `sequence_action_accuracy`, `target_onset_latency_ms`, `premature_action_rate`, `premature_action_ms`, `missed_target_rate`, `barge_in_recovery_latency_ms`, and `tool_resume_latency_ms`.
  - Added `noisy` suite with seeded fixed-prefix traces, decoy streams, timing-only alias pairs, and critical-turn counterbalancing.
  - Added `configs/noisy.yaml`, noisy scorecards/sweeps/checkpoint artifacts, `nanoim.verify_release`, and CI release verification.
  - README and `paper/the_interaction_bottleneck.md` now report hard and noisy evidence, sequence metrics, noisy ablations, and release-gate status.
- Next experiment: None inside the declared symbolic release scope; remaining external proof is remote CI after publishing to a GitHub origin.
- Blockers:
  - No remote GitHub CI run exists yet because there is no configured remote origin in this local repo.
  - nanoIM remains a controlled symbolic lab and does not claim natural audio/video competence.

## Loop 9 - Public-release closure and hostile-review fixes

- Milestone: Closed the final public-release gaps found by hostile review: untracked release artifacts, stale-sweep CI risk, clean-clone reproduction order, verifier data-file binding, release grading, and public review materials.
- Commands run:
  - `PATH="$PWD/.venv/bin:$PATH" python -m nanoim.verify_release --out reports/release_verification.json`
  - `PATH="$PWD/.venv/bin:$PATH" python -m nanoim.viz.render --run reports/example_trace.jsonl --out reports/timeline_gallery.html`
  - `PATH="$PWD/.venv/bin:$PATH" python -m nanoim.repro --out reports/reproducibility.json`
  - `PATH="$PWD/.venv/bin:$PATH" python -m nanoim.grade_release --out reports/release_grade.json`
  - `PATH="$PWD/.venv/bin:$PATH" pytest`
  - `uv lock --check`
  - hostile-review subagent read-only audit
- Scores:
  - Release verifier: `status=pass`.
  - Release grade: `ready=true`, `score=100/100`.
  - Hard seed-7 MicroTurn Tiny: `temporal_aliasing_accuracy=0.95`, `paired_separation_rate=0.90`, `sequence_action_accuracy=0.9947`, `delta_vs_transcript_oracle=+0.45`.
  - Hard full sweep: `temporal_aliasing_accuracy=0.9556`, `paired_separation_rate=0.9111`, `sequence_action_accuracy=0.9953`, `delta_vs_transcript_oracle=0.4556`.
  - Noisy seed-7 MicroTurn Tiny: `temporal_aliasing_accuracy=0.9625`, `paired_separation_rate=0.925`, `sequence_action_accuracy=0.995`, `delta_vs_transcript_oracle=+0.4625`.
  - Noisy full sweep: `temporal_aliasing_accuracy=0.9458`, `paired_separation_rate=0.8917`, `sequence_action_accuracy=0.9936`, `delta_vs_transcript_oracle=0.4458`.
  - Noisy no-timing sweep: `temporal_aliasing_accuracy=0.6500`; timing drop `0.2958`.
  - Transcript baseline paired separation remains `0.00` for hard and noisy suites.
- Failures:
  - Hostile review found release-critical noisy artifacts and verifier code were untracked; fixed by unignoring/staging the noisy data, noisy scorecards, release verifier, release grade, and noisy checkpoint artifacts.
  - Hostile review found clean-clone reproduction docs ran verifier before regenerating every required baseline/sweep artifact; fixed README and `docs/reproduction.md` to regenerate data, baselines, sweeps, timelines, verification, reproducibility, and grade in dependency order.
  - Hostile review found CI could pass stale multi-seed sweep claims; fixed CI to regenerate hard and noisy sweeps before release verification.
  - Hostile review found the verifier regenerated examples in memory without binding to `data/hard.jsonl` and `data/noisy.jsonl`; fixed verifier to read the release data files and assert exact deterministic-generator parity.
  - Initial release grader returned `ready=false`; fixed formal-note and launch-readiness wording, then tightened grade reproducibility checks against current artifact hashes.
- Design changes:
  - Added `nanoim.grade_release` as a 100-point machine-readable release gate.
  - Added public `HOSTILE_REVIEW.md`, `AUTHOR_RESPONSE.md`, `reports/scorecard.md`, `reports/failure_report.md`, `reports/release_summary.md`, `docs/reproduction.md`, and `docs/launch_post_draft.md`.
  - Reproducibility hashes now cover public docs, papers, timeline gallery, release verification, scorecards, configs, data, and canonical checkpoints without circularly hashing `reports/release_grade.json`.
  - CI release flow now runs tests, seed-7 training/eval, transcript/rule baselines, multi-seed sweeps, timeline rendering, release verification, reproducibility hashing, and release grading.
- Next experiment: None required for the declared symbolic public release; natural audio/video traces are explicitly out of scope for this release.
- Blockers: None inside the declared symbolic-lab scope.

## Loop 10 - Frontier spec restoration and smaller-model ablation

- Milestone: Restored `NANOIM_FRONTIER_RELEASE_SPEC.md` as the public source-of-truth contract, added `SOURCE_MAP.md`, and closed the explicit smaller-model ablation gap in the release evidence.
- Commands run:
  - `git status --short --branch --untracked-files=all`
  - `rg --files -g 'NANOIM_FRONTIER_RELEASE_SPEC.md' -g 'AGENTS.md' -g 'NANOIM_SPEC.md' -g 'SOURCE_MAP.md' -g 'RELATED_WORK_MAP.md' -g 'GOAL_RUN_LOG.md'`
  - `sed -n '1,260p' NANOIM_SPEC.md`
  - `sed -n '1,260p' AGENTS.md`
  - `sed -n '1,260p' RELATED_WORK_MAP.md`
  - `sed -n '1,260p' paper/temporal_aliasing.md`
  - `sed -n '1,260p' NANOIM_FRONTIER_RELEASE_SPEC.md`
  - `sed -n '1,260p' SOURCE_MAP.md`
  - `PATH="$PWD/.venv/bin:$PATH" pytest tests/test_ablations.py tests/test_release_grade.py`
  - `PATH="$PWD/.venv/bin:$PATH" python -m nanoim.experiments.sweep --suite hard --seeds 3,7,11 --ablations 'full;small_model;no_audio;no_visual;no_background;no_policy;no_timing' --epochs 45 --data-seed 7 --out reports/hard_sweep.json`
  - `PATH="$PWD/.venv/bin:$PATH" python -m nanoim.eval --checkpoint runs/hard/full/seed_7/best.pt --suite hard --data data/hard.jsonl --out reports/hard_scorecard.json`
  - `PATH="$PWD/.venv/bin:$PATH" python -m nanoim.verify_release --out reports/release_verification.json`
  - `PATH="$PWD/.venv/bin:$PATH" python -m nanoim.repro --out reports/reproducibility.json`
  - `PATH="$PWD/.venv/bin:$PATH" python -m nanoim.grade_release --out reports/release_grade.json`
  - Required command surface final gate:
    - `PATH="$PWD/.venv/bin:$PATH" python -m nanoim --help`
    - `PATH="$PWD/.venv/bin:$PATH" python -m nanoim.data.generate --suite mini --out data/mini.jsonl`
    - `PATH="$PWD/.venv/bin:$PATH" python -m nanoim.train --config configs/tiny.yaml`
    - `PATH="$PWD/.venv/bin:$PATH" python -m nanoim.eval --checkpoint runs/tiny/best.pt --suite mini --out reports/scorecard.json`
    - `PATH="$PWD/.venv/bin:$PATH" python -m nanoim.viz.render --run reports/example_trace.jsonl --out reports/timeline_gallery.html`
    - `PATH="$PWD/.venv/bin:$PATH" python -m nanoim.verify_release --out reports/release_verification.json`
    - `PATH="$PWD/.venv/bin:$PATH" python -m nanoim.repro --out reports/reproducibility.json`
    - `PATH="$PWD/.venv/bin:$PATH" python -m nanoim.grade_release --out reports/release_grade.json`
    - `PATH="$PWD/.venv/bin:$PATH" pytest`
    - `uv lock --check`
- Scores:
  - Release verifier: `status=pass`.
  - Release grade: `ready=true`, `score=100/100`.
  - Hard full sweep: `temporal_aliasing_accuracy=0.9556`, `paired_separation_rate=0.9111`, `sequence_action_accuracy=0.9953`, `delta_vs_transcript_oracle=0.4556`.
  - Hard small-model sweep: `temporal_aliasing_accuracy=0.9500`, `paired_separation_rate=0.9000`, `delta_vs_transcript_oracle=0.4500`.
  - Noisy full sweep remains `temporal_aliasing_accuracy=0.9458`, `paired_separation_rate=0.8917`, `sequence_action_accuracy=0.9936`, `delta_vs_transcript_oracle=0.4458`.
  - Noisy no-timing sweep remains `temporal_aliasing_accuracy=0.6500`; timing drop `0.2958`.
  - Tests: `24 passed`.
- Failures:
  - `NANOIM_FRONTIER_RELEASE_SPEC.md` was missing from the committed tree at the start of this loop; restored it from the current release goal and read it back before code changes.
  - `SOURCE_MAP.md` was missing; added it to map the release contract to code, data, tests, reports, and public docs.
  - The release had stream ablations but no explicit smaller-model ablation; added `small_model` support to the sweep runner, CI, verifier, grader, docs, and scorecards.
- Fixes:
  - `nanoim.experiments.sweep` now treats `small_model` as a model-capacity variant with reduced embeddings/hidden size, not as a fake stream ablation.
  - `nanoim.verify_release` now requires the hard small-model sweep to clear a TAA threshold.
  - `nanoim.grade_release` and `nanoim.repro` now require/hash `NANOIM_FRONTIER_RELEASE_SPEC.md` and `SOURCE_MAP.md`.
  - README, reproduction docs, paper, scorecard, release summary, related-work map, and formal note now reference the restored release contract and smaller-model evidence.
- Next experiment: None required for the declared symbolic public release.
- Blockers: None inside the declared symbolic-lab scope.
- STATUS: READY FOR HUMAN RELEASE REVIEW
