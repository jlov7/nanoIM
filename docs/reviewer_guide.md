# Reviewer Guide

This guide is for a skeptical researcher cloning nanoIM for the first time. It tells you how to attack the central claim using only committed, runnable artifacts.

## The Claim Under Attack

A transcript-only model cannot exceed `0.50` accuracy on balanced alias pairs (two examples with identical flattened transcripts but different correct actions), while a micro-turn model that sees timing and stream structure can. If you can break that separation with leakage, a memorized shortcut, or a fragile-seed effect, the claim fails.

## Fast Path

The commands below refresh committed artifact paths. For no-diff smoke runs, use alternate outputs such as `--out /tmp/release_verification.json`.

```bash
uv sync --dev
uv run pytest
uv build
uv run python -m nanoim.package_audit --out reports/package_audit.json
uv run python -m nanoim.verify_release --out reports/release_verification.json
uv run python -m nanoim.security_audit --out reports/security_audit.json
uv run python -m nanoim.hf_export --out dist/huggingface --manifest-out reports/huggingface_release_manifest.json
uv run python -m nanoim.hf_validate --bundle dist/huggingface --manifest reports/huggingface_release_manifest.json --out reports/huggingface_offline_validation.json
uv run python -m nanoim.repro --out reports/reproducibility.json
```

Expected result:

- tests pass;
- the release verifier reports `status=pass` (transcript oracle bound `0.50`, controls drop as expected);
- the release-security audit reports `status=pass`;
- the package artifact audit reports `status=pass`;
- the offline Hub validator reports `status=pass`.

The release verifier is an assertion that the scientific result still holds. It is not a self-grading score.

## How To Attack The Claim

1. **Data determinism.** Regenerate the suites and confirm they are byte-identical to the committed files; `nanoim.verify_release` checks generator/data parity, so a tampered data file fails loudly.

   ```bash
   uv run python -m nanoim.data.generate --suite hard --out /tmp/hard.jsonl
   diff <(sort data/hard.jsonl) <(sort /tmp/hard.jsonl)
   ```

2. **Anti-leakage tests.** Read `tests/test_aliasing.py`: it asserts that paired examples flatten to identical transcripts, so a transcript-only model is information-theoretically capped at `0.50`. Try to find a feature in `nanoim/features.py` that leaks timing or stream identity into the transcript view.

3. **Transcript oracle bound.** Run the transcript baselines and confirm they sit at the `0.50` ceiling, not above it:

   ```bash
   uv run python -m nanoim.eval --baseline transcript --suite hard --data data/hard.jsonl --out /tmp/hard_transcript.json
   uv run python -m nanoim.eval --baseline transcript_nb --suite hard --data data/hard.jsonl --out /tmp/hard_transcript_nb.json
   ```

4. **Field-lookup oracle.** The `field_lookup` baseline reads the answer field directly from structured state. It shows how far a non-transcript shortcut can go and confirms the micro-turn model is not just exploiting a trivially lookup-able field rather than timing:

   ```bash
   uv run python -m nanoim.eval --baseline field_lookup --suite hard --data data/hard.jsonl --out reports/hard_field_lookup_scorecard.json
   uv run python -m nanoim.eval --baseline field_lookup --suite noisy --data data/noisy.jsonl --out reports/noisy_field_lookup_scorecard.json
   ```

5. **Destructive controls.** `nanoim.controls` runs negative controls (timing scramble, stream mismatch, label permutation). If the model's edge survives these, the signal is fake. Confirm `reports/adversarial_controls.json` and `reports/transformer_hard_controls.json` show the expected collapse.

6. **Ablation sweeps.** `reports/hard_sweep.json` and `reports/noisy_sweep.json` cover seeds `3/7/11` across `no_timing`, `no_audio`, `no_visual`, `no_background`, `no_policy`, and `small_model`. Removing timing should crush accuracy; if it does not, timing is not the load-bearing signal.

7. **Second model family.** `reports/transformer_hard_scorecard.json` shows the separation reproduces under a tiny Transformer, not just the GRU.

## What To Inspect First

1. `paper/temporal_aliasing.md`: the formal toy argument.
2. `nanoim/features.py`: the transcript-only boundary.
3. `tests/test_aliasing.py`: anti-leakage assertions.
4. `reports/timeline_gallery.html`: qualitative paired examples.
5. `reports/release_verification.json`: machine-readable scientific gate.
6. `reports/failure_report.md`: preserved failures and interpretation.
7. `HOSTILE_REVIEW.md` and `AUTHOR_RESPONSE.md`: strongest objections and responses.
8. `CLAIM_LEDGER.md`: quotable claims mapped to exact evidence.
9. `docs/huggingface_release.md` and `docs/release_engineering.md`: the Hub and release-bundle path.
10. `docs/human_event_corpus_protocol.md` and `reports/human_event_protocol_audit.json`: the safe path from symbolic evidence to future consented event logs, including candidate-example alias-contract checks.

## Claims That Should Survive Review

- Transcript-only paired separation is `0.00`.
- The transcript oracle upper bound is `0.50` on balanced alias pairs.
- Micro-turn models beat transcript-only by `+0.50` TAA against the transcript oracle on the current hard, noisy, and Transformer scorecards.
- The rule harness and field-lookup table also reach `1.00`: the claim is about the representation, not model superiority.
- Noisy timing ablation and timing-scramble controls show timing can be decisive in the controlled construction.
- Pilot import is an ingestion-contract artifact, not a real audio/video benchmark.

## Claims Not Made

- Real speech or video understanding.
- Production dialogue quality.
- Parity with large models.
- Generalization to natural multimodal interaction.
- Human-subject conclusions.

## Extension Points

- Replace symbolic streams with real event logs while preserving alias-pair construction.
- Add non-symbolic audio/video encoders behind the same schema.
- Add more model families while keeping transcript-only leakage tests unchanged.
- Build a held-out human-event pilot as a separate dataset release.
