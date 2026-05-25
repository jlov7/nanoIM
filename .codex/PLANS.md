## Purpose / Big Picture

nanoIM should demonstrate a narrow scientific claim: when two time-aligned interaction streams flatten to the same final transcript but require different actions, transcript-only systems cannot separate the pair, while a model with native micro-turn features can. The repository should be small enough to inspect like nanoGPT, but complete enough to generate data, train from scratch, evaluate baselines, render qualitative traces, and support a public launch.

Success means every required command in `NANOIM_SPEC.md` works, anti-leakage tests pass, machine-readable scorecards show the transcript baseline's structural ceiling, and the README/paper report the result without overclaiming.

## Progress

- [x] Read project instructions and spec.
- [x] Create `GOAL_RUN_LOG.md`.
- [x] Create `RELATED_WORK_MAP.md`.
- [x] Create `paper/temporal_aliasing.md`.
- [x] Create Python package and CLI entry points.
- [x] Implement generator for at least 10 temporal-aliasing task families.
- [x] Add anti-leakage and generator tests.
- [x] Implement transcript-only and rule-harness baselines.
- [x] Implement tiny micro-turn model and training loop.
- [x] Implement eval scorecards with required metrics.
- [x] Implement timeline HTML renderer.
- [x] Create README and `paper/the_interaction_bottleneck.md`.
- [x] Run required commands and update final evidence.
- [x] Add per-timestep sequence supervision so the trained model predicts action trajectories, not only the final critical action.
- [x] Replace proxy-only latency claims with machine-readable trajectory metrics: action latency, premature action rate, trajectory accuracy, interruption stop latency.
- [x] Add a seeded noisy suite with distractor visual/background/policy/audio events while preserving alias-pair transcript equality.
- [x] Refresh scorecards, visualizer traces, reproducibility manifest, README, and paper around hard + noisy evidence.
- [x] Run final tests, local CI-equivalent commands, and adversarial review before declaring release candidate status.
- [x] Add a frontier-lab judgement rubric and command that scores the repo against elite-review criteria rather than only release-contract compliance.
- [x] Add a public-grade README first impression: badges, animated SVG, diagrams, evidence map, review path, and personal-work disclaimer.
- [x] Commit and push to a private GitHub repo after local gates pass.
- [x] Add package metadata, explicit package discovery, and `nanoim` console script so `uv build` produces sdist/wheel artifacts.
- [x] Harden CI with pinned actions, read-only permissions, lockfile check, frozen uv sync, and package build.
- [x] Replace dynamic README badge services with a committed local release-badge SVG.
- [x] Separate symbolic frontier readiness from natural human-event external validity in `nanoim.frontier_judge`.
- [x] Add Hugging Face dataset/model/static Space templates, deterministic HF export, security audit, release bundle, Dependabot, and security/release workflows.
- [x] Add first strict world-class sidecar evidence reports.
- [x] Replace the still-too-generous world-class score with a harsher critical-acclaim audit that penalizes missing natural data, public replication, and positive transfer/generalization.
- [x] Add an external-review validator, split simulated-review scoring, fail release bundles on missing evidence, and reorder CI so final hashes follow world-class sidecar generation.
- [x] Harden hosted-CI evidence with expected job-shape checks and GitHub failure-annotation capture.
- [x] Add benchmark-aligned checkpoint selection and retrain hard/noisy/Transformer checkpoints to ceiling-level held-out alias performance.
- [x] Add unseen-generator-seed stress evidence and export it through release/HF/repro artifacts.
- [x] Add offline Hugging Face bundle validation with alias-contract, checksum, metadata, static Space, and checkpoint-replay checks.
- [x] Add deterministic release-bundle mode via `SOURCE_DATE_EPOCH`.
- [x] Repair fresh-clone replay ordering so the disposable checkout validates HF export before sidecar judgement.
- [x] Regenerate HF-offline validation, fresh-clone replay, deterministic bundle, and final local gates.
- [ ] Push hardened release and verify hosted CI after final local gates.

## Surprises & Discoveries

- Date: 2026-05-21
  Discovery: The repo initially contained only `AGENTS.md` and `NANOIM_SPEC.md`.
  Impact: This is a full build, not a modification of an existing package.

- Date: 2026-05-21
  Discovery: `python` is not on PATH in the active shell, while `python3` and `uv` are available.
  Impact: Verification will prefer `uv run python ...` unless a project-local environment exposes `python`.

- Date: 2026-05-21
  Discovery: Concurrent work added train/model/viz files while the data/eval slice was being implemented.
  Impact: The data serializer now writes both `turns` and `timesteps` so generated examples remain compatible across modules without editing the unowned train/viz code.

- Date: 2026-05-21
  Discovery: The local machine has Apple M4 Max hardware with 48 GB RAM and MPS available.
  Impact: Training used MPS while the project remains CPU-runnable.

- Date: 2026-05-21
  Discovery: `reports/release_grade.json` proves the release contract, but it does not separately encode the user's "would this impress an elite frontier-lab reviewer?" bar.
  Impact: Add a distinct frontier judgement rubric and CLI so progress can be judged against harsher external-review criteria without diluting the normal release gate.

- Date: 2026-05-21
  Discovery: The current README is scientifically dense but lacks the visual first impression expected from a top-tier public launch.
  Impact: Add dedicated README assets, evidence badges, and audit checks so the repo presents like a polished research artifact without weakening the claims.

- Date: 2026-05-21
  Discovery: Dynamic README badges and private GitHub CI badges weaken the public/private transition, and package builds were not originally part of the release gate.
  Impact: Use committed local badge art for evidence claims, add build metadata, and gate `uv build` in CI.

- Date: 2026-05-22
  Discovery: Hugging Face/public-release readiness needs its own concrete artifacts, not only a polished README and self-grade.
  Impact: Add local HF cards/export, a release-security audit, SBOM/checksum bundle, and CI artifact upload while keeping upload credentials and recognition claims out of the repo.

## Decision Log

- Date: 2026-05-21
  Decision: Use symbolic 200 ms micro-turn traces for v0.
  Rationale: The spec prioritizes temporal aliasing and from-scratch trainability over real audio/video ingestion.
  Alternatives considered: real speech/video assets, API wrappers, external datasets.

- Date: 2026-05-21
  Decision: Keep example metadata out of model features and test that paired transcript features are identical.
  Rationale: The thesis fails if task IDs, pair IDs, timestamps, or event labels leak into the transcript baseline.
  Alternatives considered: richer transcript annotations, template IDs, explicit event tags.

- Date: 2026-05-21
  Decision: Use held-out split-specific transcript templates for the mini suite.
  Rationale: This preserves alias equality within each pair while preventing train/test exact transcript memorization where possible.
  Alternatives considered: one global transcript template per task family.

- Date: 2026-05-21
  Decision: Keep the frontier judgement separate from `nanoim.grade_release`.
  Rationale: Release readiness and elite-review impressiveness overlap but are not the same; a separate command can be stricter, more opinionated, and clearer about residual external-validity risk.
  Alternatives considered: inflating the existing release grader.

- Date: 2026-05-21
  Decision: Make README polish evidence-bound rather than decorative.
  Rationale: The top-level page should look elite, but every badge and headline number must resolve to committed scorecards or gates.
  Alternatives considered: a purely visual README rewrite with no audit integration.

- Date: 2026-05-21
  Decision: Move the absent natural human-event corpus out of the counted symbolic frontier score and into an explicit `external_validity` sidecar.
  Rationale: The symbolic release can be judged on its declared scope, while natural-data validity must remain visible and unclaimed until consented data exists.
  Alternatives considered: leaving the release at `99/100`, or claiming natural-data credit without a corpus.

- Date: 2026-05-22
  Decision: Rename public-facing judgement language to symbolic release judgement while preserving `frontier_ready` as a compatibility key.
  Rationale: The artifact can report evidence quality without implying that any specific frontier researcher will be impressed.
  Alternatives considered: keeping prestige-oriented verdict strings, or removing the judgement command entirely.

- Date: 2026-05-23
  Decision: Add a stricter critical-acclaim layer instead of raising the world-class score through local polish.
  Rationale: A true elite-lab/Karpathy-grade bar must penalize absent natural data, independent replication, public CI/HF validation, and positive transfer/generalization; a high local-only score is misleading.
  Alternatives considered: keeping the existing `79/100` sidecar and adding prose caveats.

- Date: 2026-05-23
  Decision: Treat `frontier_ready` as a legacy alias and make the simulated gauntlet report `pass_with_external_limits`.
  Rationale: Public machine-readable headlines must not let a reader quote internal symbolic or simulated-review success as world-class external validation.
  Alternatives considered: keeping `frontier_ready=true` and `adversarial_preparedness_score=100/100` as headline fields with prose caveats.

- Date: 2026-05-23
  Decision: Require hosted CI to expose both `test` and `release-security-audit`, and store GitHub failure annotations in the sidecar.
  Rationale: A failed hosted check is materially different from a job GitHub refused to start for account billing, and a public-grade report should preserve that distinction.
  Alternatives considered: treating every hosted failure as the same blocker.

- Date: 2026-05-23
  Decision: Select checkpoints by validation temporal-aliasing accuracy, then paired separation, then loss for the hard/noisy/Transformer benchmark configs.
  Rationale: The project is judged on alias-pair separation, so checkpoint selection should align with the benchmark rather than generic loss on a WAIT-heavy sequence distribution.
  Alternatives considered: keep loss-only checkpointing, or add class weighting before proving selector alignment was enough.

- Date: 2026-05-23
  Decision: Add a dedicated evidence-audit command and make release packaging depend on manifest-listed Hugging Face files.
  Rationale: A world-class review will punish stale badge numbers, untracked Hub artifacts, and readiness-key drift more harshly than missing decorative polish.
  Alternatives considered: documenting the checks manually in the README, or continuing to copy the whole ignored `dist/huggingface` tree into release bundles.

- Date: 2026-05-24
  Decision: Treat local Hugging Face readiness as an offline contract with replayed model evidence, not a prose upload checklist.
  Rationale: Public Hub publication should be blocked by missing real URLs, but the repo can still prove the exported dataset/model/Space bundle is internally coherent before upload.
  Alternatives considered: relying on `hf_export` alone, or weakening the public-Hub blocker before real URLs exist.

- Date: 2026-05-24
  Decision: Seed a nested fresh-clone sentinel only inside the disposable replay checkout.
  Rationale: The outer fresh-clone report is authoritative; the inner test run needs a non-recursive report so it can validate the current snapshot without depending on a stale previous outer report.
  Alternatives considered: recursively running fresh-clone inside fresh-clone, or excluding the fresh-clone assertion from pytest.

## Outcomes & Retrospective

- Completed: Deterministic mini and hard generators, anti-leakage tests, transcript majority/NB/oracle baselines, rule harness, tiny GRU training, checkpoint evaluation, required metric scorecards, hard multi-seed ablations, timeline rendering, README, paper, reproducibility hashes, and local git publish-tree inspection.
- Completed in current pass: per-timestep sequence loss, causal per-timestep evaluation, noisy fixed-prefix suite, timing-only aliases, critical-turn categorical shortcut release audit, release verification command, noisy sweep evidence, and docs/paper refresh.
- Completed in README pass: animated SVG hero, proof-spine graphic, evidence badges, stronger reviewer path, personal-work disclaimer, and audit/repro wiring for README assets.
- Completed in hardened release pass: package metadata and build gate, pinned/frozen CI, committed local badge strip, `100/100` symbolic frontier score, and explicit `0/1` external-validity sidecar for absent natural data.
- Completed in HF/release pass: Hub-ready dataset/model/static Space templates, deterministic HF export, release-security audit, SBOM/checksum release bundle, Dependabot, security/release workflows, CI bundle artifact upload, and scoped public judgement wording.
- Completed in hosted-CI hardening pass: expected hosted check validation, separate `release-security-audit` CI job, GitHub failure annotation capture, and docs explaining the billing-blocker boundary.
- Risks left: Public claims must distinguish controlled symbolic proof from real audio/video competence.
- Completed in benchmark-uplift pass: validation alias metrics during training, benchmark-aligned checkpoint selection, refreshed hard/noisy/Transformer checkpoints at `1.000` TAA, fresh noisy seed stress with min TAA `0.99375`, and docs/export updates for the stronger evidence.
- Completed in evidence-hardening pass: evidence-audit CLI, HF-native split exports, per-repo HF manifests/checksums, release-bundle manifest enforcement, and nuisance-invariance controls for non-critical shortcut dependence.
- Completed in current pass: offline HF bundle validation, deterministic release-bundle mode, fresh-clone replay ordering repair, final release bundle regeneration, full pytest, lock check, and diff hygiene.
- Follow-ups: The next scientific extension is a consented human-event corpus; hosted CI still needs an account billing/spending-limit fix before it can turn green on GitHub.

## Verification Evidence

- Commands run:
  - `sed -n '1,240p' AGENTS.md`
  - `sed -n '1,520p' NANOIM_SPEC.md`
  - `rg --files`
  - `python --version` failed because `python` is not on PATH.
  - `python3 --version` returned Python 3.14.5.
  - `uv --version` returned uv 0.11.15.
- Tests run:
  - `uv run pytest` passed 13 tests.
  - `uvx pytest tests/test_aliasing.py tests/test_eval_metrics.py` passed 9 tests.
  - `PATH="$PWD/.venv/bin:$PATH" pytest` passed 13 tests.
- Manual checks:
  - `reports/transcript_scorecard.json`: temporal_aliasing_accuracy `0.30`, paired_separation_rate `0.00`.
  - `reports/rule_scorecard.json`: temporal_aliasing_accuracy `1.00`, paired_separation_rate `1.00`, turn_based_baseline_delta `+0.70`.
  - `reports/scorecard.json`: microturn_tiny temporal_aliasing_accuracy `1.00`, paired_separation_rate `1.00`, turn_based_baseline_delta `+0.70`.
  - `reports/hard_sweep.json`: hard full temporal_aliasing_accuracy `0.9556 +/- 0.0079`, paired_separation_rate `0.9111 +/- 0.0157`, delta_vs_transcript_oracle `0.4556 +/- 0.0079`.
  - `reports/noisy_sweep.json`: noisy full temporal_aliasing_accuracy `0.9458 +/- 0.0128`, paired_separation_rate `0.8917 +/- 0.0257`, no_timing temporal_aliasing_accuracy `0.6500 +/- 0.0000`.
  - `reports/release_verification.json`: release gate status `pass`.
  - Runtime: Python 3.12.10, PyTorch 2.12.0, macOS 26.5, Apple M4 Max, 48 GB RAM, MPS available.
