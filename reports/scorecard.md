# nanoIM Release Scorecard

Canonical evidence is machine-readable in `reports/*.json`. This page is the human-facing summary.

## Headline Result

| Suite | Transcript majority TAA | Transcript oracle TAA | Micro-turn TAA | Paired separation | Delta vs oracle |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mini | `0.30` | `0.50` | `1.00` | `1.00` | `+0.50` |
| Hard, seed 7 | `0.30` | `0.50` | `0.95` | `0.90` | `+0.45` |
| Hard, seeds 3/7/11 | n/a | `0.50` | `0.956 +/- 0.0079` | `0.911 +/- 0.0157` | `+0.456 +/- 0.0079` |
| Hard Transformer, seed 7 | `0.30` | `0.50` | `0.95` | `0.90` | `+0.45` |
| Noisy, seed 7 | `0.40` | `0.50` | `0.9625` | `0.925` | `+0.4625` |
| Noisy, seeds 3/7/11 | n/a | `0.50` | `0.946 +/- 0.0128` | `0.892 +/- 0.0257` | `+0.446 +/- 0.0128` |
| Pilot rule harness | `0.25` | `0.25` | `1.00` | `1.00` | `+0.75` |

TAA means `temporal_aliasing_accuracy`: held-out accuracy on examples whose paired partner has the same flattened transcript and a different correct action.

## Structural Claim

The transcript-only pair separation rate is `0.00` for both hard and noisy suites. That is the intended structural ceiling: within a balanced alias pair, both examples expose the same transcript feature, so a transcript-only policy cannot correctly separate both members without leaked side information.

## Trajectory Quality

| Suite | Sequence action accuracy | Premature action rate | Missed target rate | Target onset latency |
| --- | ---: | ---: | ---: | ---: |
| Hard, seed 7 | `0.9947` | `0.0000` | `0.0595` | `11.9 ms` |
| Noisy, seed 7 | `0.9950` | `0.0313` | `0.0521` | `10.4 ms` |

The model is not only choosing the final critical action; it is also supervised and evaluated across the per-timestep action trajectory.

## Ablation Evidence

The hard suite validates state-stream aliasing and includes a smaller-model ablation: halving the hard-suite model capacity still reaches `0.950` temporal-aliasing accuracy and `0.900` paired separation. The noisy suite adds timing-only aliases and counterbalanced decoys. Removing timing in noisy retraining drops temporal-aliasing accuracy from `0.946` to `0.650`, while the full model remains well above the transcript oracle bound.

## Second Model Family

The tiny Transformer comparator reaches hard-suite temporal-aliasing accuracy `0.95`, paired separation `0.90`, and delta versus transcript oracle `+0.45`. This does not prove architecture generality, but it reduces the risk that the result is a GRU-specific artifact.

## Adversarial Controls

| Control | TAA | Drop from base |
| --- | ---: | ---: |
| Base noisy checkpoint | `0.9625` | n/a |
| Timing scrambled | `0.4000` | `0.5625` |
| Stream mismatch | `0.3375` | `0.6250` |
| Label permutation | `0.2131` | `0.7494` |

These controls deliberately break the intended signal. The release verifier fails if the destructive controls do not cause large drops.

The Transformer hard checkpoint is also checked with destructive stream and label controls. Stream mismatch drops TAA by `0.6417`; label permutation drops TAA by `0.7673`. Timing scrambling is not required to drop the hard suite because timing is tested directly by the noisy no-timing ablation and noisy timing-scramble control.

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
