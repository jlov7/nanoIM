# nanoIM Lab Review Packet

This packet is the short path for an elite reviewer who wants to know whether nanoIM is worth attention.

## One-Sentence Claim

Chat collapses time. nanoIM restores it: paired interactions can share the same final transcript while requiring different actions, so transcript-only models structurally cannot separate them, while native micro-turn models can.

## Ten-Minute Review Path

```bash
uv sync --dev
uv run pytest
uv build
uv run python -m nanoim.verify_release --out reports/release_verification.json
uv run python -m nanoim.hf_export --out dist/huggingface --manifest-out reports/huggingface_release_manifest.json
uv run python -m nanoim.hf_validate --bundle dist/huggingface --manifest reports/huggingface_release_manifest.json --out reports/huggingface_offline_validation.json
uv run python -m nanoim.security_audit --out reports/security_audit.json
uv run python -m nanoim.audit_release --out reports/audit_release.json
uv run python -m nanoim.reviewer_gauntlet --out reports/simulated_reviewer_gauntlet.json --markdown-out reports/simulated_reviewer_gauntlet.md
uv run python -m nanoim.world_class --reports-dir reports --fresh-clone
uv run python -m nanoim.grade_release --out reports/release_grade.json
uv run python -m nanoim.frontier_judge --out reports/frontier_judgement.json --markdown-out reports/frontier_judgement.md
```

These commands refresh committed artifact paths. For no-diff smoke runs, write to `/tmp` with the same `--out` flags.

Then inspect:

- `paper/temporal_aliasing.md`
- `CLAIM_LEDGER.md`
- `reports/timeline_gallery.html`
- `reports/frontier_judgement.md`
- `reports/huggingface_release_manifest.json`
- `reports/huggingface_offline_validation.json`
- `docs/release_engineering.md`
- `docs/independent_reviewer_packet.md`
- `reports/simulated_reviewer_gauntlet.md`
- `docs/human_event_corpus_protocol.md`
- `HOSTILE_REVIEW.md`
- `AUTHOR_RESPONSE.md`

## What Is Unusually Strong

- The thesis is falsifiable as paired examples with identical transcript features and different target actions.
- The transcript-only boundary is tiny and test-enforced.
- The baseline story includes transcript majority, naive Bayes, and oracle behavior, not only a weak straw baseline.
- The micro-turn result is reproduced by both GRU and Transformer models trained from scratch.
- The release includes negative controls that break timing, stream alignment, and labels.
- The repo preserves failure cases and limitations instead of hiding them.

## Exact Headline Numbers

| Evidence | Value |
| --- | ---: |
| Hard GRU TAA, seed 7 | `1.00` |
| Hard GRU TAA, seeds 3/7/11 mean | `1.000 +/- 0.0000` |
| Hard Transformer TAA, seed 7 | `1.00` |
| Noisy GRU TAA, seed 7 | `1.000` |
| Noisy GRU TAA, seeds 3/7/11 mean | `1.000 +/- 0.0000` |
| Unseen noisy seeds 13/99/123 min TAA | `0.99375` |
| Hard/noisy transcript oracle TAA | `0.50` |
| Noisy timing-scramble drop | `0.6000` |
| Noisy stream-mismatch drop | `0.6813` |
| Noisy label-permutation drop | `0.8033` |
| Symbolic release judgement | `100/100`, `symbolic_release_ready=true`; `frontier_ready` is a legacy alias |
| Simulated reviewer gauntlet | `pass_with_external_limits`, resolved score `69.47/100`, answered-or-documented score `100/100`, cannot satisfy external-review gate |
| World-class critical-acclaim sidecar | `70.00/100`, `world_class_ready=false` |
| External review validation | `status=fail`; see `docs/external_review_protocol.md` |
| External validity sidecar | `0/1`, `natural_human_event_corpus_present=false` |

## How To Attack It

1. Try to leak task IDs, pair IDs, timestamps, or target labels into `nanoim.features.transcript_features`.
2. Rerun `pytest`; anti-leakage tests should fail.
3. Scramble timing or critical streams with `nanoim.controls`; the release gates should fail if the model no longer depends on those channels.
4. Remove the scope language around the pilot; `nanoim.audit_release` should fail.
5. Alter canonical evidence without regenerating hashes; `nanoim.grade_release` or `nanoim.frontier_judge` should fail.

## What Would Be The Next Paper-Grade Extension

The next serious release is not another dashboard or wrapper. It is a small natural event-log corpus that preserves the same alias-pair construction while replacing selected symbolic fields with measured audio, cursor, screen, tool, or policy events.

That extension should be a separate dataset release with consent, privacy review, and a new model-transfer section. It should not be retroactively implied by this symbolic release.

The protocol for that extension is already committed in `docs/human_event_corpus_protocol.md` and audited by `python -m nanoim.data.human_protocol --out reports/human_event_protocol_audit.json`.
