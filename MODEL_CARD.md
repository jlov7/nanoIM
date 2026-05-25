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

- Hard GRU TAA: `1.00`, delta versus transcript oracle `+0.50`.
- Noisy GRU TAA: `1.00`, delta versus transcript oracle `+0.50`.
- Hard Transformer TAA: `1.00`, delta versus transcript oracle `+0.50`.
- Unseen noisy seeds `13/99/123`: minimum TAA `0.99375`, transcript upper bound `0.50`.
- Transcript paired separation: `0.00`.

## Safety And Loading

Evaluation loads checkpoints with `torch.load(..., weights_only=True)`. The committed checkpoints are local research artifacts, not secure model distribution infrastructure.

The Hugging Face model export rewrites source-tree checkpoint locations to `checkpoints/tiny/best.pt`, `checkpoints/hard/best.pt`, `checkpoints/noisy/best.pt`, and `checkpoints/transformer_hard/best.pt`, and includes per-repo `MANIFEST.json` plus `SHA256SUMS` for provenance checks before loading.

## Limitations

The models are symbolic micro-turn policies. They do not perform ASR, TTS, video perception, tool execution, planning, or natural language generation. They are not suitable for production assistant deployment.

The pilot transfer score is intentionally reported as weak: the hard-suite checkpoint reaches pilot TAA `0.50`. The pilot importer demonstrates ingestion shape, not out-of-distribution realtime generalization.
