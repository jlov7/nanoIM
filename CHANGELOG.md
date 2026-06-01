# Changelog

All notable changes to nanoIM are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project uses [semantic versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.6] - 2026-06-01

Maintenance release to mint the project's first Zenodo DOI via the GitHub-Zenodo integration. No code, evidence, data, or methodology changes from `v0.1.5`.

### Added
- Citable Zenodo DOI for stable academic reference.

## [0.1.5] - 2026-06-01

Patch release for hosted-CI publication-bundle determinism after a `v0.1.4` main run exposed runner-level checkpoint jitter.

### Changed
- Regenerated the release evidence against package version `0.1.5`.
- Full CI still retrains and evaluates the research path, but restores committed release-packet checkpoints and scorecard reports before Hugging Face export/validation.

### Fixed
- The hosted CI publication-bundle validator now checks the exact committed release packet instead of a stochastic freshly retrained checkpoint from that runner.

## [0.1.4] - 2026-06-01

Patch release for final public-readiness wording after the `v0.1.3` hosted gates passed.

### Changed
- Regenerated the release evidence against package version `0.1.4`.
- Updated public release summaries to treat hosted CI on the published tag as a required gate rather than an unmet gap.

### Fixed
- Removed stale hosted-CI nonclaims from the README and release reports so the source packet matches the GitHub workflow evidence.

## [0.1.3] - 2026-06-01

Patch release for hosted-CI Hugging Face validation parity after `v0.1.2` exposed retrained-checkpoint replay jitter on Linux.

### Changed
- Regenerated the release evidence against package version `0.1.3`.
- The Hugging Face offline validator now reports explicit replay thresholds for the exported noisy checkpoint instead of requiring exact `1.000` replay metrics from freshly retrained CI checkpoints.

### Fixed
- Full hosted CI can validate a freshly retrained noisy checkpoint that remains near-perfect (`TAA >= 0.98`, paired separation `>= 0.97`) while the committed release checkpoint keeps the stricter published scorecard evidence.

## [0.1.2] - 2026-06-01

Patch release for hosted-CI parity after the `v0.1.1` candidate exposed a stale pilot-rule evidence gate.

### Changed
- Regenerated the release evidence against package version `0.1.2`.
- Updated CI release-bundle paths to derive from the package version instead of a hard-coded directory.
- Release provenance attestation now runs only when GitHub supports it for the repository visibility; private runs skip that public-only step.

### Fixed
- The rule harness now separates regenerated pilot `screen_region_change` alias pairs consistently with the committed verifier threshold.

## [0.1.1] - 2026-06-01

Patch release for final public-readiness hardening after adversarial audit.

### Changed
- Re-ran and committed the seven-model LLM transcript-only sweep with non-empty raw responses, zero parse failures, and zero paired separation across 420 alias pairs.
- Softened public LLM wording from "frontier" to "modern open-weights" and fixed stale model-count, offline, type-checking, and artifact-count claims.
- Refreshed package, reproducibility, and release-bundle evidence manifests against the corrected release state.
- Made the tag release workflow build the checksummed release bundle from the package version instead of a hard-coded release directory.

### Fixed
- `uv run pyright` now checks the package surface cleanly, matching the README and changelog claim.
- The LLM baseline CLI default now matches the committed sweeps (`--max-tokens 2048`) and no longer converts empty model responses into `WAIT`.

## [0.1.0] - 2026-05-31

Initial release candidate for the temporal-aliasing bottleneck artifact.

### Added
- Formal aliasing argument in `paper/temporal_aliasing.md` and the longer companion paper in `paper/the_interaction_bottleneck.md`.
- Deterministic micro-turn generator across ten task families: yield detection, hesitation handling, barge-in recovery, user self-correction, backchannel timing, clarification timing, visual cue trigger, approval interruption, async tool weaving, background result integration.
- Three suites: `mini` (quickstart), `hard` (state-stream aliasing), `noisy` (counterbalanced + timing-only).
- Four baselines: transcript majority, transcript naive Bayes, rule harness, field-lookup table.
- Two from-scratch tiny architectures: GRU (19K-115K parameters depending on suite) and causal Transformer (258K parameters).
- Anti-leakage gates in `tests/test_aliasing.py`: paired transcripts must be identical, transcript features must encode no metadata or event labels, `t_ms` is monotonic, `dt_ms` is the canonical frame cadence.
- Multi-seed sweeps (seeds 3/7/11) for hard and noisy suites with per-input ablations.
- Adversarial destructive controls: timing scramble, stream mismatch, label permutation.
- Calibration audit with ECE, Brier, NLL, accuracy and threshold gates.
- Leave-one-family-out (LOFO) generalization sweep across both architectures (`reports/lofo_sweep.json`): rule harness mean TAA 1.000, GRU 0.344, Transformer 0.256, field-lookup 0.300, transcript majority 0.300.
- Bootstrap 95% confidence intervals and paired permutation tests on per-example correctness (`reports/statistical_tests.json`).
- Inference-time input-field occlusion analysis (`reports/occlusion_analysis.json`): `user_audio_state` is the most load-bearing field for both architectures.
- Scripted local-event pilot importer with raw events and converted alias pairs.
- Smaller-model ablation showing the hard suite remains learnable at halved capacity.
- Self-contained timeline gallery showing paired same-transcript examples with different timing.
- Release verification, security audit, release bundle builder.
- Reproducibility manifest hashing every canonical artifact (`reports/reproducibility.json`).
- Hugging Face dataset, model, and static Space export kit with offline validation.
- Walkthrough notebook (`notebooks/walkthrough.ipynb`) that loads one alias pair, shows the transcripts are identical, runs three policies, reproduces the scorecard numbers in two minutes.
- Single comparison plot (`assets/readme/transcript-ceiling.svg`) showing TAA vs paired-separation for every method on one chart.
- Pyright type-checks clean on the `nanoim/` package (`0 errors, 0 warnings`), with `[tool.pyright]` config in `pyproject.toml` to silence the well-known PyTorch stub noise. The test suite has a handful of `Sized` / `Iterator` annotations that pyright flags but they do not affect the package surface.

### Known limitations
- The substrate is symbolic. No natural audio, video, ASR, TTS, planning, or tool execution.
- Train, validation, and test splits use disjoint transcript wordings but the discriminative streams are shared. The held-out test split measures within-distribution reproduction plus robustness to decoy noise, not generalization to novel interaction structure.
- The trained model does not generalize across families: in LOFO it averages TAA 0.344 (GRU) and 0.256 (Transformer), both below the transcript-majority floor of 0.300. The invariant rule harness is the baseline that generalizes.
- No consented natural human-event corpus yet. The pilot importer demonstrates ingestion shape using scripted local events with measured wall-clock timing.

[Unreleased]: https://github.com/jlov7/nanoIM/compare/v0.1.5...HEAD
[0.1.5]: https://github.com/jlov7/nanoIM/compare/v0.1.4...v0.1.5
[0.1.4]: https://github.com/jlov7/nanoIM/compare/v0.1.3...v0.1.4
[0.1.3]: https://github.com/jlov7/nanoIM/compare/v0.1.2...v0.1.3
[0.1.2]: https://github.com/jlov7/nanoIM/compare/v0.1.1...v0.1.2
[0.1.1]: https://github.com/jlov7/nanoIM/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/jlov7/nanoIM/releases/tag/v0.1.0
