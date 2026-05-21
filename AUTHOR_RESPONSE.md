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
