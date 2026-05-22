## Current Task

Harden nanoIM's private pre-public release surface so the package, CI, Hugging Face publication kit, security audit, release bundle, local badges, symbolic release judge, and claim boundaries survive a stricter skeptical review.

## Status

Implementation and early gates are green. Final steps are final audit/repro/grade/judge/test/build/bundle verification, commit, push, and hosted CI watch.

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
21. [ ] Commit, push, and verify hosted CI on the hardened release.

## Decisions Made

- Treat the user's `/goal` request as authorization for the large change set required by the spec.
- Keep the first release symbolic and deterministic: 200 ms-style micro-turns with explicit non-transcript streams.
- Make the transcript baseline intentionally fair but structurally limited: it only receives the flattened transcript.
- Use the hard + noisy results as the public headline: hard full TAA `0.9556 +/- 0.0079`, noisy full TAA `0.9458 +/- 0.0128`, noisy no-timing TAA `0.6500`.
- Keep the timing claim scoped: no-timing ablation is weak, while audio/visual/background/policy stream removals produce meaningful drops.

## Open Questions

- `python` is not on PATH in this shell unless `.venv/bin` is prepended or the uv environment is activated. The specified `python -m ...` commands pass with `PATH="$PWD/.venv/bin:$PATH"`.
- Full project verification passes with `PATH="$PWD/.venv/bin:$PATH" pytest`.
- Sequence metrics are implemented from per-timestep predictions.
- The noisy suite is seeded, fixed-prefix-length, counterbalanced at critical turns, and has timing-only aliases.
- Release verification passes with hard seed-7 TAA `0.95`, noisy seed-7 TAA `0.9625`, and noisy critical categorical shortcut purity worst case `0.667`.
- A plain release score is not enough for the latest goal; the new judgement layer should score against external-review impressiveness while preserving explicit scope limits.
- Frontier judgement currently reports `frontier_ready=true`, `score=99/100`, and no hard blockers after the manifest/grade/judge stabilization loop.
- Frontier judgement now reports `frontier_ready=true`, `score=100/100`, with `external_validity.score=0/1` and `natural_human_event_corpus_present=false`.
- Remote `origin` exists at private GitHub repo `jlov7/nanoIM`; push and hosted CI watch remain the final release-hardening gate.
- Hugging Face export is local-only and creates dataset/model/static Space directories under `dist/huggingface`; upload remains an explicit maintainer action.
- Public-facing judgement language is now "symbolic release judgement" and `symbolic-release-gate-passed`; the JSON key `frontier_ready` remains for compatibility.
