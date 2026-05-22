# Author Response

## 1. Synthetic and symbolic data

Accepted. nanoIM claims a controlled representation result, not natural audio/video competence. The README and paper state this scope boundary explicitly, and the launch line is framed around temporal aliasing rather than production assistant quality.

## 2. Label leakage risk

Fixed with anti-leakage tests and release gates. Transcript-only features are final transcript text only. Tests assert identical transcript features within alias pairs, different micro-turn features, no event-marker strings, no metadata poisoning, and train/test transcript separation for the harder suites.

## 3. Weak transcript baseline risk

Fixed by adding transcript majority, transcript naive Bayes, and a transcript oracle upper bound. The oracle can choose the best single action for an identical transcript but still cannot separate both members of balanced alias pairs. Its TAA remains `0.50`; paired separation remains `0.00`.

## 4. Template memorization risk

Reduced by hard/noisy train-test transcript separation and multi-seed evidence. The release does not claim all memorization risk is eliminated in the abstract; it claims the held-out alias contracts and anti-leakage gates are strong enough for the symbolic result.

## 5. Rule-harness concern

Addressed by keeping the rule harness as a first-class baseline. On the hard suite it reaches `0.75` TAA while the learned model reaches `0.95`. On the noisy suite it reaches `0.65` while the learned model reaches `0.9625`.

## 6. Timing ablation concern

Fixed with the noisy suite. It contains timing-only alias cases and counterbalanced decoys. Removing timing drops noisy multi-seed TAA from `0.946` to `0.650`; the release verifier enforces this drop.

## 7. Trajectory concern

Fixed with per-timestep sequence supervision and causal trajectory evaluation. Scorecards now report sequence accuracy, target-onset latency, premature action rate, missed target rate, stop latency, and tool-resume latency.

## 8. Overclaiming risk

Bounded in README, related work, paper, hostile review, and launch draft. The project says: this is a small symbolic lab showing a structural transcript bottleneck, not a deployed realtime multimodal model. The key limitation is explicit, and the evidence is restricted to the controlled symbolic suites.

## 9. Second model-family concern

Fixed by adding a tiny causal Transformer path to `nanoim/model.py`, training it from scratch with `configs/transformer_hard.yaml`, saving `runs/transformer/hard/seed_7/best.pt`, and gating `reports/transformer_hard_scorecard.json` in the release verifier. It reaches hard-suite TAA `0.95` and delta versus transcript oracle `+0.45`. Its stream and label corruption controls are gated separately in `reports/transformer_hard_controls.json`.

## 10. Pilot-overclaim concern

Accepted and bounded. The pilot importer is explicitly described as scripted local events with measured timing. It proves the ingestion and alias-contract shape, not natural audio/video generalization. The synthetic-trained hard checkpoint reaches only TAA `0.50` on the pilot examples; that is recorded as a limitation while the rule harness verifies the event semantics.

## 11. Negative-control concern

Fixed with release-gated destructive controls. On noisy seed 7, scrambling timing drops TAA by `0.5625`, mismatching critical streams drops TAA by `0.6250`, and permuting held-out labels drops TAA by `0.7494`. On the hard Transformer checkpoint, stream mismatch drops TAA by `0.6417` and label permutation drops TAA by `0.7673`. `nanoim.verify_release` fails if these drops fall below threshold.
