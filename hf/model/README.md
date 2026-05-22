---
library_name: pytorch
license: mit
tags:
- pytorch
- temporal-aliasing
- interaction-modeling
- symbolic
- from-scratch
- reproducibility
datasets:
- jlov7/nanoim-symbolic
model-index:
- name: nanoim-microturn-tiny-gru-hard
  results:
  - task:
      type: text-classification
      name: Symbolic micro-turn action classification
    dataset:
      type: jlov7/nanoim-symbolic
      name: nanoIM hard
      split: test
    metrics:
    - type: accuracy
      name: temporal_aliasing_accuracy
      value: 0.95
    - type: accuracy
      name: paired_separation_rate
      value: 0.9
- name: nanoim-microturn-tiny-gru-noisy
  results:
  - task:
      type: text-classification
      name: Symbolic micro-turn action classification
    dataset:
      type: jlov7/nanoim-symbolic
      name: nanoIM noisy
      split: test
    metrics:
    - type: accuracy
      name: temporal_aliasing_accuracy
      value: 0.9625
    - type: accuracy
      name: paired_separation_rate
      value: 0.925
---

# nanoIM MicroTurn Tiny Models

This model repository package contains tiny from-scratch PyTorch checkpoints for the `nanoIM` symbolic temporal-aliasing lab.

## What Is Included

| Path | Description |
| --- | --- |
| `checkpoints/tiny/best.pt` | Mini-suite GRU checkpoint. |
| `checkpoints/hard/best.pt` | Hard-suite GRU checkpoint. |
| `checkpoints/noisy/best.pt` | Noisy-suite GRU checkpoint. |
| `checkpoints/transformer_hard/best.pt` | Hard-suite tiny Transformer checkpoint. |
| `configs/*.yaml` | Training configs used to produce the checkpoints. |
| `reports/*.json` | Scorecards, sweeps, controls, and release verification evidence. |

## Intended Use

Use these checkpoints to reproduce nanoIM scorecards and inspect how a native micro-turn representation separates alias pairs that a transcript-only baseline cannot separate.

The models consume symbolic micro-turn features. They are not text generators, not chat models, and not production assistants.

## Loading

The nanoIM evaluator loads checkpoints with `torch.load(..., weights_only=True)`. From the source repository:

```bash
uv run python -m nanoim.eval --checkpoint runs/noisy/full/seed_7/best.pt --suite noisy --data data/noisy.jsonl --out reports/noisy_scorecard.json
```

## Evaluation Summary

| Model | Suite | TAA | Delta vs transcript oracle |
| --- | --- | ---: | ---: |
| MicroTurn Tiny GRU | hard | `0.95` | `+0.45` |
| MicroTurn Tiny GRU | noisy | `0.9625` | `+0.4625` |
| MicroTurn Tiny Transformer | hard | `0.95` | `+0.45` |

Transcript-only paired separation remains `0.00` on the hard and noisy suites.

## Limitations

The checkpoints prove a controlled symbolic representation result. They do not perform ASR, TTS, visual perception, natural language generation, tool execution, or realtime dialogue management.
