# Results at a glance

One page. Every headline number with its source artifact and reproduction command.

## The structural ceiling

Transcript-only policies are provably capped at `0.500` temporal aliasing accuracy on balanced alias pairs. Paired separation is provably `0.000`. Formal argument in [`paper/temporal_aliasing.md`](paper/temporal_aliasing.md).

## Hard suite, held-out test split

| System | TAA | 95% CI (bootstrap) | Paired separation |
| --- | ---: | --- | ---: |
| Transcript majority | `0.300` | `[0.217, 0.383]` | `0.000` |
| Transcript naive Bayes | `0.467` | `[0.383, 0.550]` | `0.000` |
| Transcript oracle upper bound | `0.500` | n/a (theoretical) | `0.000` |
| Rule harness (stream-aware) | `1.000` | `[1.000, 1.000]` | `1.000` |
| Field-lookup table (stream-aware) | `1.000` | `[1.000, 1.000]` | `1.000` |
| Tiny GRU (seeds 3/7/11) | `1.000 ± 0.0000` | `[1.000, 1.000]` | `1.000 ± 0.0000` |
| Tiny Transformer (seed 7) | `1.000` | `[1.000, 1.000]` | `1.000` |

Paired permutation tests against transcript majority for every stream-aware method: `p = 0.0000` (10,000 resamples, seed 7; consistent with `p < 1e-4`).

Source: [`reports/hard_scorecard.json`](reports/hard_scorecard.json), [`reports/hard_sweep.json`](reports/hard_sweep.json), [`reports/transformer_hard_scorecard.json`](reports/transformer_hard_scorecard.json), [`reports/statistical_tests.json`](reports/statistical_tests.json).

Reproduce:
```bash
uv run python -m nanoim.eval --suite hard --data data/hard.jsonl --checkpoint runs/hard/full/seed_7/best.pt --out /tmp/hard.json
uv run python -m nanoim.experiments.statistical_tests --out /tmp/stats.json
```

## Transcript-only LLM baselines

Seven modern open-weights LLMs, given only the flattened transcript and asked for the next action. Parser uses `max_tokens=2048` with a `reasoning`-field fallback for chain-of-thought models. Zero parse failures across 840 LLM calls; every prediction is sourced from a real model output.

| Model | Family | TAA | Paired separation | n |
| --- | --- | ---: | ---: | ---: |
| Phi-4 14B | Microsoft | `0.133` | **`0.000`** | 120 |
| Llama 3.2 3B | Meta | `0.208` | **`0.000`** | 120 |
| Qwen3 4B | Alibaba | `0.133` | **`0.000`** | 120 |
| Qwen3 14B MLX | Alibaba | `0.158` | **`0.000`** | 120 |
| Qwen3 30B-A3B MLX | Alibaba | `0.183` | **`0.000`** | 120 |
| Gemma 4 26B | Google | `0.208` | **`0.000`** | 120 |
| GLM-4.7 Flash (reasoning, 2026) | Zhipu AI | `0.117` | **`0.000`** | 120 |

**420 alias pairs evaluated, 420/420 with paired separation = `0.000`.** On balanced alias pairs, capacity, family, and chain-of-thought cannot recover information that is absent from the transcript; the empirical sweep is consistent with that structural limit across seven modern LLMs. Per-model JSON in [`reports/llm_baseline_*.json`](reports/); aggregate in [`reports/llm_baseline_summary.json`](reports/llm_baseline_summary.json).

## Noisy counterbalanced suite, held-out test split

| System | TAA | Paired separation |
| --- | ---: | ---: |
| Transcript majority | `0.400` | `0.000` |
| Transcript naive Bayes | `0.4625` | `0.000` |
| Transcript oracle upper bound | `0.500` | `0.000` |
| Rule harness | `1.000` | `1.000` |
| Field-lookup table | `1.000` | `1.000` |
| Tiny GRU (seeds 3/7/11) | `1.000 ± 0.0000` | `1.000 ± 0.0000` |
| No-timing ablation (GRU) | `0.650 ± 0.0000` | `0.300 ± 0.0000` |

Source: [`reports/noisy_scorecard.json`](reports/noisy_scorecard.json), [`reports/noisy_sweep.json`](reports/noisy_sweep.json).

## Destructive controls (negative validation)

The release verifier asserts these drops. If they ever fall below threshold, the release fails.

| Control | TAA drop (noisy GRU) | TAA drop (hard Transformer) |
| --- | ---: | ---: |
| Timing scrambled | `-0.6000` | (not enforced on hard; tested on noisy) |
| Stream mismatch | `-0.6813` | `-0.6750` |
| Label permutation | `-0.8033` | `-0.8462` |

Source: [`reports/adversarial_controls.json`](reports/adversarial_controls.json), [`reports/transformer_hard_controls.json`](reports/transformer_hard_controls.json).

## Leave-one-family-out generalization (mean across 10 held-out families x 3 seeds)

Hard suite:

| Method | Mean TAA | Mean paired separation |
| --- | ---: | ---: |
| Rule harness (invariant) | `1.000` | `1.000` |
| Tiny GRU | `0.344` | `0.156` |
| Tiny Transformer | `0.256` | `0.011` |
| Field-lookup table | `0.300` | `0.000` |
| Transcript majority | `0.300` | n/a |

Noisy suite:

| Method | Mean TAA | Mean paired separation |
| --- | ---: | ---: |
| Rule harness (invariant) | `1.000` | `1.000` |
| Tiny GRU | `0.429` | `0.075` |
| Tiny Transformer | `0.317` | `0.033` |
| Field-lookup table | `0.400` | `0.000` |
| Transcript majority | `0.400` | n/a |

On both suites, both trained architectures underperform the transcript-majority baseline. The Transformer collapses further than the GRU on both. The invariant rule harness is the baseline that generalizes; the trained model honestly does not. Source: [`reports/lofo_sweep.json`](reports/lofo_sweep.json), [`reports/lofo_sweep_noisy.json`](reports/lofo_sweep_noisy.json). Reproduce: `uv run python -m nanoim.experiments.lofo --suite hard --out reports/lofo_sweep.json` and `uv run python -m nanoim.experiments.lofo --suite noisy --data data/noisy.jsonl --out reports/lofo_sweep_noisy.json`.

## Input-field importance (inference-time occlusion)

Same trained checkpoints. Each input field is blanked at inference; the TAA drop measures how much the model consults that field at decision time.

| Field blanked | GRU TAA drop | Transformer TAA drop |
| --- | ---: | ---: |
| `user_audio_state` | `-0.350` | `-0.400` |
| `visual_event` | `-0.183` | `-0.200` |
| `background_event` | `-0.100` | `-0.100` |
| `t_ms` / `dt_ms` | `-0.050` | `-0.050` |
| `model_audio_state` | `-0.050` | `-0.050` |
| `policy_event` | `-0.050` | `-0.050` |

Both architectures agree on the ranking. Source: [`reports/occlusion_analysis.json`](reports/occlusion_analysis.json).

## Calibration (noisy seed 7 checkpoint)

| Metric | Value | Threshold | Within bound? |
| --- | ---: | ---: | --- |
| Accuracy | `1.000` | >= 0.99 | yes |
| Expected calibration error | `0.0251` | <= 0.10 | yes |
| Brier score | `0.0074` | <= 0.03 | yes |
| Negative log-likelihood | `0.0275` | <= 0.20 | yes |

Source: [`reports/calibration_audit.json`](reports/calibration_audit.json). Gated by `verify_release`.

## Parameter counts

| Checkpoint | Parameters |
| --- | ---: |
| `runs/tiny/best.pt` (mini, GRU) | 19,288 |
| `runs/hard/small_model/seed_7/best.pt` (GRU) | 17,688 |
| `runs/hard/full/seed_7/best.pt` (GRU) | 65,604 |
| `runs/noisy/full/seed_7/best.pt` (GRU) | 115,256 |
| `runs/transformer/hard/seed_7/best.pt` (Transformer) | 257,988 |

## Reproducibility

| Artifact | Coverage |
| --- | --- |
| `reports/reproducibility.json` | SHA-256 over every canonical source, evidence, checkpoint, asset, doc, and config (137 paths). |
| `dist/huggingface/{dataset,model,space}/MANIFEST.json` | Per-repo file inventory with SHA-256 plus a `SHA256SUMS` file. |
| `dist/huggingface/{dataset,model,space}/SHA256SUMS` | Sums-format checksum file consumable by `shasum -a 256 -c`. |
| `reports/release_bundle_manifest.json` | Top-level bundle manifest hashing every shipped file. |

## What this is not

- Not natural audio, video, or speech understanding.
- Not a chatbot or production dialogue system.
- Not a generalization claim for the learned model across families (the LOFO numbers above say so explicitly).
- Not a frontier-model-parity claim. The point is a small-from-scratch existence proof; the rule harness and field-lookup table are the strong baselines.
- Not yet validated on consented natural human-event data. The scripted local-event pilot demonstrates ingestion shape only.
