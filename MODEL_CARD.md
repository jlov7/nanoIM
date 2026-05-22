# nanoIM Model Card

## Model Families

| Model | Checkpoint | Purpose |
| --- | --- | --- |
| `microturn_tiny_gru` | `runs/tiny/best.pt`, `runs/hard/full/seed_7/best.pt`, `runs/noisy/full/seed_7/best.pt` | Tiny recurrent micro-turn policy trained from scratch. |
| `microturn_tiny_transformer` | `runs/transformer/hard/seed_7/best.pt` | Tiny causal Transformer comparator trained from scratch. |

Both model families use stream embeddings, text-delta embeddings, normalized time fields, and an action head. They supervise critical actions and per-timestep action trajectories.

## Intended Use

- Controlled symbolic experiments on temporal aliasing.
- Educational inspection of a small train/eval loop.
- Architecture comparisons within the nanoIM substrate.

## Metrics

Canonical metrics are in `reports/release_grade.json` and `reports/release_verification.json`.

Headline results:

- Hard GRU TAA: `0.95`, delta versus transcript oracle `+0.45`.
- Noisy GRU TAA: `0.9625`, delta versus transcript oracle `+0.4625`.
- Hard Transformer TAA: `0.95`, delta versus transcript oracle `+0.45`.
- Transcript paired separation: `0.00`.

## Safety And Loading

Evaluation loads checkpoints with `torch.load(..., weights_only=True)`. The committed checkpoints are local research artifacts, not secure model distribution infrastructure.

## Limitations

The models are symbolic micro-turn policies. They do not perform ASR, TTS, video perception, tool execution, planning, or natural language generation. They are not suitable for production assistant deployment.

The pilot transfer score is intentionally reported as weak: the hard-suite checkpoint reaches pilot TAA `0.50`. The pilot importer demonstrates ingestion shape, not out-of-distribution realtime generalization.
