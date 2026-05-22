# Reviewer Guide

This guide is for a skeptical researcher cloning nanoIM for the first time.

## Fast Path

```bash
uv sync --dev
uv run pytest
uv build
uv run python -m nanoim.verify_release --out reports/release_verification.json
uv run python -m nanoim.hf_export --out dist/huggingface --manifest-out reports/huggingface_release_manifest.json
uv run python -m nanoim.security_audit --out reports/security_audit.json
uv run python -m nanoim.audit_release --out reports/audit_release.json
uv run python -m nanoim.repro --out reports/reproducibility.json
uv run python -m nanoim.grade_release --out reports/release_grade.json
uv run python -m nanoim.frontier_judge --out reports/frontier_judgement.json --markdown-out reports/frontier_judgement.md
```

These commands refresh committed artifact paths. For no-diff smoke runs, use alternate outputs such as `--out /tmp/release_verification.json`.

Expected result:

- tests pass;
- release verifier reports `status=pass`;
- release-security audit reports `status=pass`;
- release audit reports `status=pass`;
- release grader reports `ready=true`.
- symbolic release judgement reports `frontier_ready=true` at or above the elite bar.
- world-class scrutiny sidecar reports `world_class_ready=false`; this is expected until external-validation artifacts exist.

## What To Inspect First

1. `paper/temporal_aliasing.md`: formal toy argument.
2. `nanoim/features.py`: transcript-only boundary.
3. `tests/test_aliasing.py`: anti-leakage assertions.
4. `reports/timeline_gallery.html`: qualitative paired examples.
5. `reports/release_verification.json`: machine-readable scientific gate.
6. `reports/failure_report.md`: preserved failures and interpretation.
7. `HOSTILE_REVIEW.md` and `AUTHOR_RESPONSE.md`: strongest objections and responses.
8. `FRONTIER_REVIEW_RUBRIC.md` and `reports/frontier_judgement.md`: the symbolic-release score and stricter world-class sidecar.
9. `CLAIM_LEDGER.md` and `docs/lab_review_packet.md`: quotable claims, exact evidence, and a short path for busy lab reviewers.
10. `docs/huggingface_release.md` and `docs/release_engineering.md`: the Hub and release-bundle path.
11. `docs/human_event_corpus_protocol.md` and `reports/human_event_protocol_audit.json`: the safe path from symbolic evidence to future consented event logs.

## Claims That Should Survive Review

- Transcript-only paired separation is `0.00`.
- Transcript oracle upper bound is `0.50` on balanced alias pairs.
- Micro-turn models beat transcript-only by more than `+0.40` TAA on the hard and noisy suites.
- Noisy timing ablation and timing-scramble controls show timing can be decisive in the controlled construction.
- Pilot import is an ingestion-contract artifact, not a real audio/video benchmark.

## Claims Not Made

- Real speech or video understanding.
- Production dialogue quality.
- Frontier-model parity.
- Generalization to natural multimodal interaction.
- Human-subject conclusions.

## Extension Points

- Replace symbolic streams with real event logs while preserving alias-pair construction.
- Add non-symbolic audio/video encoders behind the same schema.
- Add more model families while keeping transcript-only leakage tests unchanged.
- Build a held-out human-event pilot as a separate dataset release.
