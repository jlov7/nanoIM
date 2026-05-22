# Hostile Review

This is the strongest critique a skeptical frontier-lab reviewer should raise before taking nanoIM seriously.

## 1. The data is synthetic and symbolic.

The first release does not prove that a model can handle real speech, real video, real cursor activity, or real user latency. It proves a representation claim in a controlled symbolic substrate.

## 2. The generator could leak labels or create leakage.

If target actions, pair IDs, task families, event labels, timestamps, or marker tokens leak into the transcript baseline, the core result is invalid.

## 3. The transcript baseline might be too weak.

A majority baseline can be a strawman. A serious release needs a stronger transcript-only comparison and an oracle bound over identical transcripts.

## 4. The model might memorize templates.

If the train and test split share exact text templates, a tiny model could learn template labels instead of interaction states.

## 5. The rule harness might solve everything.

If handcrafted rules reach the same score as the learned model, the release is more a rules demo than an interaction-model lab.

## 6. Timing might be decorative.

If no-timing ablations retain the headline result, the project does not yet prove the temporal part of temporal aliasing.

## 7. Per-timestep behavior could be wrong even if the final action is right.

An interaction model should not only get the final critical label. It should avoid premature speech, missed interruptions, and badly timed tool-result resumption.

## 8. The paper might overclaim.

The result is symbolic and controlled. Any claim of production dialogue competence, natural multimodal intelligence, or frontier-model parity would be unsupported.

## 9. A second model family might be token credibility.

Adding a Transformer only matters if it is trained from scratch, evaluated on the same held-out alias contract, and wired into release gates. Otherwise it is a cosmetic architecture toggle.

## 10. The pilot could be misleading.

A scripted local event trace is not a real conversational dataset. If the README frames it as real-world validation, the release overclaims.

## 11. Negative controls could be decorative.

Adversarial controls are only useful if they break the intended information channel and the release fails when the drops disappear. Otherwise they are just extra JSON files.
