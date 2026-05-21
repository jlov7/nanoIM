# nanoIM Release Summary

## Thesis

Chat collapses time. nanoIM restores it.

## What Ships

- Deterministic symbolic micro-turn data generation for `mini`, `hard`, and `noisy` suites.
- Ten required task families covering yield, hesitation, interruption, self-correction, backchanneling, clarification, visual cues, approval boundaries, async tools, and background result integration.
- Transcript-only majority and naive Bayes baselines, a rule harness, and a tiny GRU micro-turn model trained from scratch.
- Per-timestep sequence supervision and trajectory metrics.
- Anti-leakage tests proving alias pairs share transcripts and do not leak metadata or event labels into transcript features.
- Multi-seed sweeps and ablations, including a noisy timing-removal drop.
- Smaller-model ablation showing the hard suite remains learnable with halved model capacity.
- Self-contained timeline HTML showing paired same-transcript examples with different timing and different correct actions.
- Release verification, release grading, and reproducibility hashes.

## Release Verdict

The local release gate passes and the release grader reports `ready=true`, `100/100`. The headline evidence is:

- hard suite: micro-turn TAA `0.95`, transcript oracle TAA `0.50`;
- noisy suite: micro-turn TAA `0.9625`, transcript oracle TAA `0.50`;
- hard small-model ablation: multi-seed TAA `0.950`;
- noisy no-timing ablation: TAA drops to `0.650`;
- transcript paired separation: `0.00`.

## Scope Boundary

nanoIM is a symbolic interaction-model lab. It does not claim production conversational intelligence, ASR, TTS, real video understanding, or frontier-model parity.
