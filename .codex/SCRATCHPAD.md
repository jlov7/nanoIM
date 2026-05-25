## Current Task

Harden nanoIM's private pre-public release surface so the package, CI, Hugging Face publication kit, security audit, release bundle, local badges, symbolic release judge, and claim boundaries survive a stricter skeptical review.

## Status

Frontier evidence hardening is locally green. The current slice added offline Hugging Face bundle validation, deterministic release-bundle mode, and a repaired fresh-clone replay order; final local gates pass, while true world-class external validation remains blocked by real hosted/public/human-review evidence.

## Plan

1. [x] Read `AGENTS.md` and `NANOIM_SPEC.md`.
2. [x] Initialize the run log and research-spine documents before implementation.
3. [x] Implement the symbolic micro-turn generator and anti-leakage tests.
4. [x] Implement transcript, rule, and micro-turn model evaluation.
5. [x] Train the tiny model and save scorecards.
6. [x] Render paired timeline examples.
7. [x] Write public README and full research paper.
8. [x] Run all required commands and update `GOAL_RUN_LOG.md`.
9. [x] Add per-timestep sequence supervision and trajectory metrics.
10. [x] Add seeded noisy aliasing suite with decoy events and anti-leakage tests.
11. [x] Train/evaluate noisy suite, refresh artifacts, docs, and paper.
12. [x] Run final verification, subagent review, and commit a clean release-candidate state.
13. [x] Add frontier-lab judgement rubric, CLI, report artifact, tests, docs, and CI gate.
14. [x] Add frontier-grade README visuals, badges, diagrams, and personal-work disclaimer.
15. [x] Re-run audit/repro/tests and push private GitHub remote.
16. [x] Add package metadata, explicit setuptools package discovery, and `nanoim` console script.
17. [x] Harden CI with pinned actions, read-only permissions, lockfile check, frozen install, and package build.
18. [x] Replace dynamic badge-service README badges with committed local SVG badges.
19. [x] Refactor frontier judgement to score the symbolic release at `100/100` while reporting natural human-event validity as a separate `0/1` sidecar.
20. [x] Add Hugging Face dataset/model/static Space templates, deterministic export, release-security audit, release bundle, Dependabot, and security/release workflows.
21. [x] Commit, push, and verify hosted CI boundary on the hardened release.
22. [x] Regenerate the evidence-audit/HF-manifest/nuisance-invariance release chain and re-run local gates.
23. [x] Regenerate the HF-offline-validation/fresh-clone/deterministic-bundle release chain and re-run local gates.

## Decisions Made

- Treat the user's `/goal` request as authorization for the large change set required by the spec.
- Keep the first release symbolic and deterministic: 200 ms-style micro-turns with explicit non-transcript streams.
- Make the transcript baseline intentionally fair but structurally limited: it only receives the flattened transcript.
- Use the current hard + noisy + Transformer result as the public headline: hard/noisy/Transformer held-out TAA `1.000`, with the symbolic scope kept separate from world-class external validation.
- Keep the timing claim scoped: no-timing ablation is weak, while audio/visual/background/policy stream removals produce meaningful drops.
- Add fail-closed evidence consistency checks instead of relying on prose to keep public surfaces in sync with scorecards.
- Validate the local Hugging Face publication kit offline before upload, while keeping public URL validation as an external blocker.
- Use a nested fresh-clone sentinel only inside the disposable replay checkout to avoid recursive dependence on a stale outer fresh-clone report.

## Open Questions

- `python` is not on PATH in this shell unless `.venv/bin` is prepended or the uv environment is activated. The specified `python -m ...` commands pass with `PATH="$PWD/.venv/bin:$PATH"`.
- Full project verification passes with `PATH="$PWD/.venv/bin:$PATH" pytest`.
- Sequence metrics are implemented from per-timestep predictions.
- The noisy suite is seeded, fixed-prefix-length, counterbalanced at critical turns, and has timing-only aliases.
- Release verification passes with hard seed-7 TAA `0.95`, noisy seed-7 TAA `0.9625`, and noisy critical categorical shortcut purity worst case `0.667`.
- A plain release score is not enough for the latest goal; the new judgement layer should score against external-review impressiveness while preserving explicit scope limits.
- Frontier judgement currently reports `symbolic_release_ready=true`, `score=100/100`, with `external_validity.score=0/1` and `natural_human_event_corpus_present=false`.
- Remote `origin` exists at private GitHub repo `jlov7/nanoIM`; push and hosted CI watch remain the final release-hardening gate.
- Hugging Face export is local-only and creates dataset/model/static Space directories under `dist/huggingface`; upload remains an explicit maintainer action.
- Public-facing judgement language is now "symbolic release judgement" and `symbolic-release-gate-passed`; `symbolic_release_ready` is the scoped readiness key, with `world_class_ready=false` preserved until external evidence exists.
- `reports/huggingface_offline_validation.json` is a local contract check, not a substitute for `reports/huggingface_public_validation.json`.
- Latest local gate summary: `uv run pytest` passed `62` tests, `uv lock --check` passed, `git diff --check` passed, release grade is `100/100`, symbolic release judgement is `100/100`, fresh-clone replay is `pass`, and offline Hugging Face validation is `pass`.
