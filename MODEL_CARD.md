# nanoIM Model Card

## Model Families

| Model | Checkpoint | Purpose |
| --- | --- | --- |
| `microturn_tiny_gru` | `runs/tiny/best.pt`, `runs/hard/full/seed_7/best.pt`, `runs/noisy/full/seed_7/best.pt` | Tiny recurrent micro-turn policy trained from scratch. |
| `microturn_tiny_transformer` | `runs/transformer/hard/seed_7/best.pt` | Tiny causal Transformer comparator trained from scratch. |

Both model families use stream embeddings, text-delta embeddings, normalized time fields, and an action head. They supervise critical actions and per-timestep action trajectories.

## Parameter Counts

| Checkpoint | Parameters | Suite |
| --- | ---: | --- |
| `runs/tiny/best.pt` | 19,288 | mini (GRU) |
| `runs/hard/full/seed_7/best.pt` | 65,604 | hard (GRU) |
| `runs/hard/small_model/seed_7/best.pt` | 17,688 | hard small-model ablation (GRU) |
| `runs/noisy/full/seed_7/best.pt` | 115,256 | noisy (GRU) |
| `runs/transformer/hard/seed_7/best.pt` | 257,988 | hard (Transformer) |

Counts include every learned parameter in the checkpoint state dict. The largest model is the Transformer comparator at ~258K parameters; all others are under 120K. Reproduce with `python -c "import torch; sum(t.numel() for t in torch.load('runs/.../best.pt', map_location='cpu', weights_only=True).values())"`.

## Intended Use

- Controlled symbolic experiments on temporal aliasing.
- Educational inspection of a small train/eval loop.
- Architecture comparisons within the nanoIM substrate.

## Metrics

Canonical metrics are in `reports/release_verification.json` and the per-suite scorecards under `reports/`.

Headline results:

- Hard GRU TAA: `1.00`, delta versus transcript oracle `+0.50`.
- Noisy GRU TAA: `1.00`, delta versus transcript oracle `+0.50`.
- Hard Transformer TAA: `1.00`, delta versus transcript oracle `+0.50`.
- Rule harness and field-lookup table also reach `1.00` (the result is about the representation, not model superiority).
- Transcript paired separation: `0.00`.

## Safety And Loading

Evaluation loads checkpoints with `torch.load(..., weights_only=True)`. The committed checkpoints are local research checkpoints.

The Hugging Face model export rewrites source-tree checkpoint locations to `checkpoints/tiny/best.pt`, `checkpoints/hard/best.pt`, `checkpoints/noisy/best.pt`, and `checkpoints/transformer_hard/best.pt`, and includes per-repo `MANIFEST.json` plus `SHA256SUMS` for provenance checks before loading.

## Limitations

The models are symbolic micro-turn policies. They do not perform ASR, TTS, video perception, tool execution, planning, or natural language generation. They are not suitable for production assistant deployment.

The pilot transfer score is intentionally reported as weak: the hard-suite checkpoint reaches pilot TAA `0.50`. The pilot importer demonstrates ingestion shape, not out-of-distribution realtime generalization.
