# nanoIM Release Summary

## Thesis

Chat collapses time. nanoIM restores it.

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
- Symbolic release judgement rubric and machine-readable judgement report.
- Claim ledger and lab-review packet for evidence-backed public recognition material.
- Human-event corpus protocol audit for the future consented real-event extension.

## Release Verdict

The local release gate passes and the release grader reports `ready=true`, `100/100`. The headline evidence is:

- hard suite: micro-turn TAA `1.00`, transcript oracle TAA `0.50`;
- hard suite Transformer: micro-turn TAA `1.00`, transcript oracle TAA `0.50`;
- noisy suite: micro-turn TAA `1.00`, transcript oracle TAA `0.50`;
- hard/noisy full multi-seed sweeps: TAA `1.000 +/- 0.0000`, paired separation `1.000 +/- 0.0000`;
- unseen noisy generator seeds `13/99/123`: minimum micro-turn TAA `0.99375`, transcript upper bound `0.50`;
- hard small-model ablation: multi-seed TAA `0.983`;
- noisy no-timing ablation: TAA drops to `0.650`;
- adversarial controls: timing-scrambled TAA drop `0.6000`, stream-mismatch drop `0.6813`, label-permutation drop `0.8033`;
- Transformer controls: stream-mismatch drop `0.6750`, label-permutation drop `0.8462`;
- pilot importer: 9 raw local events converted into 2 alias pairs, with rule-harness TAA `1.00`;
- transcript paired separation: `0.00`.
- public release audit: `status=pass`.
- release-security audit: `status=pass`.
- Hugging Face bundle manifest: dataset/model/static Space package present.
- symbolic release judgement: `symbolic_release_ready=true`, `100/100`, no hard blockers; `frontier_ready` remains only a legacy JSON alias.
- simulated reviewer gauntlet: `status=pass_with_external_limits`, `adversarial_preparedness_score=69.47/100`, `answered_or_documented_score=100/100`, explicitly not an external-review substitute.
- world-class critical-acclaim sidecar: `world_class_ready=false`, `70.00/100`; repo-controllable scrutiny artifacts include bootstrap intervals, causal counterfactual controls, field-lookup baseline, positive invariant whole-family transfer with a preserved field-lookup negative control, unseen-seed stress, fresh-clone replay, simulated hostile-review preparation, and reviewer packet. Remaining hard blockers are a `human_corpus_ready=true` consented natural corpus, human-event transfer, hosted CI, public HF validation, and actual external review or independent replication.
- external review validation: `status=fail` until a real external reviewer or independent replicator packet passes `docs/external_review_protocol.md`.
- external-validity sidecar: `natural_human_event_corpus_present=false`, `0/1`; natural data is not claimed in this symbolic release.

## Scope Boundary

nanoIM is a symbolic interaction-model lab. Its pilot artifact is scripted local event capture with measured timing, not natural audio/video data. It does not claim production conversational intelligence, ASR, TTS, real video understanding, or frontier-model parity.
