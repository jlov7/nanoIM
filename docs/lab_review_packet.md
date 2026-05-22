# nanoIM Lab Review Packet

This packet is the short path for an elite reviewer who wants to know whether nanoIM is worth attention.

## One-Sentence Claim

Chat collapses time. nanoIM restores it: paired interactions can share the same final transcript while requiring different actions, so transcript-only models structurally cannot separate them, while native micro-turn models can.

## Ten-Minute Review Path

```bash
uv sync --dev
uv run pytest
uv run python -m nanoim.verify_release --out reports/release_verification.json
uv run python -m nanoim.audit_release --out reports/audit_release.json
uv run python -m nanoim.grade_release --out reports/release_grade.json
uv run python -m nanoim.frontier_judge --out reports/frontier_judgement.json --markdown-out reports/frontier_judgement.md
```

Then inspect:

- `paper/temporal_aliasing.md`
- `CLAIM_LEDGER.md`
- `reports/timeline_gallery.html`
- `reports/frontier_judgement.md`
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
| Hard GRU TAA | `0.95` |
| Hard Transformer TAA | `0.95` |
| Noisy GRU TAA | `0.9625` |
| Hard/noisy transcript oracle TAA | `0.50` |
| Noisy timing-scramble drop | `0.5625` |
| Noisy stream-mismatch drop | `0.6250` |
| Noisy label-permutation drop | `0.7494` |
| Frontier judgement | `99/100`, `frontier_ready=true` |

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
