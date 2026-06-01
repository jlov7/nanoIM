# Author Response

## 1. Synthetic and symbolic data

Accepted. nanoIM claims a controlled representation result, not natural audio/video competence. The README and paper state this scope boundary explicitly, and the launch line is framed around temporal aliasing rather than production assistant quality.

## 2. Label leakage risk

Fixed with anti-leakage tests and release gates. Transcript-only features are final transcript text only. Tests assert identical transcript features within alias pairs, different micro-turn features, no event-marker strings, no metadata poisoning, and train/test transcript separation for the harder suites.

## 3. Weak transcript baseline risk

Fixed by adding transcript majority, transcript naive Bayes, and a transcript oracle upper bound. The transcript-majority 95% bootstrap CI on per-example correctness is `[0.217, 0.383]` over the 120 hard-suite test examples; the stream-aware methods sit at `[1.000, 1.000]`. Paired permutation tests against transcript majority give `p = 0.0000` (consistent with `p < 1e-4`) for every stream-aware method. The oracle can choose the best single action for an identical transcript but still cannot separate both members of balanced alias pairs. Its TAA remains `0.50`; paired separation remains `0.00`.

The transcript-only structural cap is also tested against seven modern open-weights LLMs (Phi-4 14B, Llama 3.2 3B, Qwen3 4B/14B/30B-A3B-MoE, Gemma 4 26B, GLM-4.7 Flash). All 420 alias pairs have paired separation `0.000`, with zero parse failures across 840 model calls. The point is not that LLMs are bad; the point is that the transcript representation cannot exceed the structural ceiling regardless of which policy reads from it.

## 4. Template memorization risk

Stated precisely rather than waved away. Train/val/test use different transcript wordings, so a transcript-only model cannot win by memorizing text templates, and the anti-leakage gates hold. But the streams that decide the action are identical across splits; only the filler wording differs. The held-out `test` split therefore measures within-distribution reproduction plus robustness to decoy noise, not generalization to novel interaction structure. Generalization to unseen task families is tested separately as a leave-one-family-out sweep: across seeds 3/7/11 the invariant rule harness transfers at TAA `1.000`, the field-lookup table collapses to TAA `0.300`, the retrained tiny GRU averages TAA `0.344` and the retrained tiny Transformer averages TAA `0.256` (both below the transcript-majority baseline of `0.300`). The more expressive Transformer collapses further than the GRU: more capacity means more family-specific overfitting, not more generalization. The learned model honestly does not generalize across families; the representation does. See `reports/lofo_sweep.json`.

## 5. Rule-harness concern

The hardened rule harness now reaches `1.00` TAA on both hard and noisy, matching the learned model, and a memorized field-lookup table over the stream fields also reaches `1.00`. That is the point. The result is about the transcript representation's `0.50` structural ceiling, not about the neural model out-competing symbolic methods. Any policy with the preserved micro-turn streams can separate the pairs; transcript-only policies provably cannot. The trained model is an existence proof that the signal is learnable from scratch, not a champion. `reports/hard_field_lookup_scorecard.json` and `reports/noisy_field_lookup_scorecard.json` record the lookup-table result; reproduce with `uv run python -m nanoim.eval --baseline field_lookup`.

## 6. Timing ablation concern

Fixed with the noisy suite. It contains timing-only alias cases and counterbalanced decoys. Removing timing drops noisy multi-seed TAA from `1.000` to `0.650`; the release verifier enforces this drop.

## 7. Trajectory concern

Fixed with per-timestep sequence supervision and causal trajectory evaluation. Scorecards now report sequence accuracy, target-onset latency, premature action rate, missed target rate, stop latency, and tool-resume latency.

## 8. Overclaiming risk

Bounded in README, related work, paper, hostile review, and launch draft. The project says: this is a small symbolic lab showing a structural transcript bottleneck, not a deployed realtime multimodal model. The key limitation is explicit, and the evidence is restricted to the controlled symbolic suites.

## 9. Second model-family concern

Fixed by adding a tiny causal Transformer path to `nanoim/model.py`, training it from scratch with `configs/transformer_hard.yaml`, saving `runs/transformer/hard/seed_7/best.pt`, and gating `reports/transformer_hard_scorecard.json` in the release verifier. It reaches hard-suite TAA `1.00` and delta versus transcript oracle `+0.50`. Its stream and label corruption controls are gated separately in `reports/transformer_hard_controls.json`.

## 10. Pilot-overclaim concern

Accepted and bounded. The pilot importer is explicitly described as scripted local events with measured timing. It proves the ingestion and alias-contract shape, not natural audio/video generalization. The synthetic-trained hard checkpoint reaches only TAA `0.50` on the pilot examples; that is recorded as a limitation while the rule harness verifies the event semantics.

## 11. Negative-control concern

Fixed with release-gated destructive controls. On noisy seed 7, scrambling timing drops TAA by `0.6000`, mismatching critical streams drops TAA by `0.6813`, and permuting held-out labels drops TAA by `0.8033`. On the hard Transformer checkpoint, stream mismatch drops TAA by `0.6750` and label permutation drops TAA by `0.8462`. `nanoim.verify_release` fails if these drops fall below threshold.
