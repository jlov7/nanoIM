# nanoIM Release Summary

## Thesis

Chat collapses time. Turn-based transcripts are a lossy serialization of real-time interaction: they discard timing, audio state, visual cues, policy boundaries, and asynchronous tool events. nanoIM proves this representational gap is structural rather than a modeling failure - any deterministic transcript-only policy is provably capped at temporal aliasing accuracy 0.500 on balanced alias pairs, with paired separation 0.000. Stream-aware methods clear the ceiling at 1.000.

## What Ships

- Deterministic symbolic micro-turn data generation for `mini`, `hard`, and `noisy` suites.
- Ten required task families covering yield, hesitation, interruption, self-correction, backchanneling, clarification, visual cues, approval boundaries, async tools, and background result integration.
- Transcript-only majority and naive Bayes baselines, a rule harness, and a tiny GRU micro-turn model trained from scratch.
- A tiny Transformer comparator trained from scratch on the same micro-turn representation.
- Per-timestep sequence supervision and trajectory metrics.
- Anti-leakage tests proving alias pairs share transcripts and do not leak metadata or event labels into transcript features.
- Multi-seed sweeps and ablations, including a noisy timing-removal drop.
- Adversarial negative controls for timing scrambling, stream mismatch, and label permutation.
- A scripted local event pilot importer with raw events and converted alias pairs.
- Smaller-model ablation showing the hard suite remains learnable with halved model capacity.
- Self-contained timeline HTML showing paired same-transcript examples with different timing and different correct actions.
- Release verification, release grading, and reproducibility hashes.
- Local Hugging Face dataset/model/static Space export templates and manifest.
- Release-security audit, SBOM/checksum bundle builder, and tag/manual release workflow.
- Public release metadata: license, citation, dataset card, model card, schema guide, reviewer guide, and public artifact audit.
- Claim ledger and lab-review packet for evidence-backed public recognition material.
- Human-event corpus protocol audit for the future consented real-event extension.

## Release Verdict

`nanoim.verify_release` passes (it asserts the scientific contract holds). The headline evidence is:

- hard suite: micro-turn TAA `1.00`, transcript oracle TAA `0.50`;
- hard suite Transformer: micro-turn TAA `1.00`, transcript oracle TAA `0.50`;
- noisy suite: micro-turn TAA `1.00`, transcript oracle TAA `0.50`;
- hard/noisy full multi-seed sweeps: TAA `1.000 +/- 0.0000`, paired separation `1.000 +/- 0.0000`;
- rule harness and field-lookup baselines: hard and noisy TAA `1.00` (the result is about the representation, not model superiority);
- hard small-model ablation: multi-seed TAA `0.983`;
- noisy no-timing ablation: TAA drops to `0.650`;
- adversarial controls: timing-scrambled TAA drop `0.6000`, stream-mismatch drop `0.6813`, label-permutation drop `0.8033`;
- Transformer controls: stream-mismatch drop `0.6750`, label-permutation drop `0.8462`;
- pilot importer: 9 raw local events converted into 2 alias pairs, with rule-harness TAA `1.00`;
- transcript paired separation: `0.00`.
- release-security audit: `status=pass`.
- Hugging Face bundle manifest: dataset/model/static Space package present, with model-card coverage for every exported checkpoint.
- Calibration audit: noisy checkpoint accuracy `1.000`, ECE `0.0251`, Brier `0.0074`, NLL `0.0275`.
- field-lookup baseline: hard and noisy TAA `1.000`, confirming the task is solvable by any stream-aware method once the streams are restored.
- reproducibility manifest: sha256 over every canonical source and evidence artifact.
- not included (and not claimed): a consented natural human-event corpus, published Hugging Face URLs, public artifact attestation while the repository remains private, or independent external review.

## Scope Boundary

nanoIM is a symbolic interaction-model lab. Its pilot artifact is scripted local event capture with measured timing, not natural audio/video data. It does not claim production conversational intelligence, ASR, TTS, real video understanding, or frontier-model parity.
