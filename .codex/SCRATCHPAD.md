## Current Task

Upgrade nanoIM's public-facing README and GitHub launch surface so the first impression matches the release evidence: polished visuals, badges, diagrams, reviewer paths, honest boundaries, and employer-independent disclaimer.

## Status

README launch-surface work implemented locally. Gate stack is green: audit pass, release grade 100/100, frontier judgement 99/100, pytest 35 passed. Next step is commit and private GitHub push.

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
15. [ ] Re-run audit/repro/tests and push private GitHub remote.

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
- There is no configured git remote. `gh` is authenticated as `jlov7`, and `jlov7/nanoIM` does not currently exist, so the private repo can be created after the README commit.
