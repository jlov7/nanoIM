# nanoIM Release Scorecard

Canonical evidence is machine-readable in `reports/*.json`. This page is the human-facing summary.

## Headline Result

| Suite | Transcript majority TAA | Transcript oracle TAA | Micro-turn TAA | Paired separation | Delta vs oracle |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mini | `0.30` | `0.50` | `1.00` | `1.00` | `+0.50` |
| Hard, seed 7 | `0.30` | `0.50` | `1.00` | `1.00` | `+0.50` |
| Hard, seeds 3/7/11 | n/a | `0.50` | `1.000 +/- 0.0000` | `1.000 +/- 0.0000` | `+0.500 +/- 0.0000` |
| Hard Transformer, seed 7 | `0.30` | `0.50` | `1.00` | `1.00` | `+0.50` |
| Noisy, seed 7 | `0.40` | `0.50` | `1.000` | `1.000` | `+0.500` |
| Noisy, seeds 3/7/11 | n/a | `0.50` | `1.000 +/- 0.0000` | `1.000 +/- 0.0000` | `+0.500 +/- 0.0000` |
| Unseen noisy seeds 13/99/123 | n/a | `0.50` | `min 0.99375` | `min 0.9875` | `min +0.49375` |
| Pilot rule harness | `0.25` | `0.25` | `1.00` | `1.00` | `+0.75` |

TAA means `temporal_aliasing_accuracy`: held-out accuracy on examples whose paired partner has the same flattened transcript and a different correct action.

## Structural Claim

The transcript-only pair separation rate is `0.00` for both hard and noisy suites. That is the intended structural ceiling: within a balanced alias pair, both examples expose the same transcript feature, so a transcript-only policy cannot correctly separate both members without leaked side information.

## Trajectory Quality

| Suite | Sequence action accuracy | Premature action rate | Missed target rate | Target onset latency |
| --- | ---: | ---: | ---: | ---: |
| Hard, seed 7 | `1.0000` | `0.0000` | `0.0000` | `0.0 ms` |
| Noisy, seed 7 | `0.9992` | `0.0104` | `0.0000` | `0.0 ms` |

The model is not only choosing the final critical action; it is also supervised and evaluated across the per-timestep action trajectory.

## Ablation Evidence

The hard suite validates state-stream aliasing and includes a smaller-model ablation: halving the hard-suite model capacity still reaches `0.983` temporal-aliasing accuracy and `0.967` paired separation. The noisy suite adds timing-only aliases and counterbalanced decoys. Removing timing in noisy retraining drops temporal-aliasing accuracy from `1.000` to `0.650`, while the full model remains well above the transcript oracle bound.

## Second Model Family

The tiny Transformer comparator reaches hard-suite temporal-aliasing accuracy `1.00`, paired separation `1.00`, and delta versus transcript oracle `+0.50`. This does not prove architecture generality, but it reduces the risk that the result is a GRU-specific artifact.

## Adversarial Controls

| Control | TAA | Drop from base |
| --- | ---: | ---: |
| Base noisy checkpoint | `1.0000` | n/a |
| Timing scrambled | `0.4000` | `0.6000` |
| Stream mismatch | `0.3188` | `0.6813` |
| Label permutation | `0.1967` | `0.8033` |

These controls deliberately break the intended signal. The release verifier fails if the destructive controls do not cause large drops.

The Transformer hard checkpoint is also checked with destructive stream and label controls. Stream mismatch drops TAA by `0.6750`; label permutation drops TAA by `0.8462`. Timing scrambling is not required to drop the hard suite because timing is tested directly by the noisy no-timing ablation and noisy timing-scramble control.

## Pilot Importer

`data/pilot_events.jsonl` contains 9 scripted local events with measured wall-clock timing, and `data/pilot.jsonl` converts them into 2 alias pairs. The pilot rule harness reaches TAA `1.00`; the synthetic-trained hard checkpoint reaches TAA `0.50`, which is reported as a limitation rather than a generalization claim.

## Release Gate

`reports/release_verification.json` reports `status=pass` and checks:

- hard and noisy alias contracts regenerate from source;
- transcript baselines have paired separation `0.00`;
- transcript oracle upper bound remains `0.50`;
- hard/noisy seed-7 scorecards exceed thresholds;
- hard/noisy multi-seed sweeps exceed thresholds;
- hard small-model ablation exceeds threshold;
- Transformer hard scorecard exceeds threshold;
- noisy no-timing ablation drops by at least `0.20`;
- adversarial timing, stream, and label controls cause large drops;
- pilot raw events and converted alias pairs pass the importer contract;
- noisy critical categorical shortcut purity stays below threshold;
- the timeline artifact exists.
