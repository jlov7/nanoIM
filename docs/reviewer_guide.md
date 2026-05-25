# Reviewer Guide

This guide is for a skeptical researcher cloning nanoIM for the first time.

## Fast Path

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
- symbolic release judgement reports `symbolic_release_ready=true` at or above the elite bar. The JSON key `frontier_ready` is a legacy alias, not a world-class claim.
- simulated reviewer gauntlet reports `status=pass_with_external_limits`, `answered_or_documented_score=100/100`, and a lower resolved score because outside-evidence scenarios remain unsatisfied.
- world-class critical-acclaim sidecar reports `world_class_ready=false` (`70.00/100` in the committed packet); this is expected until `human_corpus_ready=true` consented natural data, human-event transfer, hosted CI, public HF validation, and actual external review exist.
- external review validation reports `status=fail` until a real reviewer or independent replicator packet passes `docs/external_review_protocol.md`.

## What To Inspect First

1. `paper/temporal_aliasing.md`: formal toy argument.
2. `nanoim/features.py`: transcript-only boundary.
3. `tests/test_aliasing.py`: anti-leakage assertions.
4. `reports/timeline_gallery.html`: qualitative paired examples.
5. `reports/release_verification.json`: machine-readable scientific gate.
6. `reports/unseen_seed_stress.json`: fresh noisy seeds that were not used for the committed checkpoint.
7. `reports/failure_report.md`: preserved failures and interpretation.
8. `HOSTILE_REVIEW.md` and `AUTHOR_RESPONSE.md`: strongest objections and responses.
9. `FRONTIER_REVIEW_RUBRIC.md` and `reports/frontier_judgement.md`: the symbolic-release score and stricter world-class sidecar.
10. `CLAIM_LEDGER.md` and `docs/lab_review_packet.md`: quotable claims, exact evidence, and a short path for busy lab reviewers.
11. `docs/independent_reviewer_packet.md` and `reports/independent_review_packet.json`: replication packet for a skeptical external reviewer.
12. `docs/simulated_reviewer_gauntlet.md` and `reports/simulated_reviewer_gauntlet.md`: deterministic hostile-review simulation and prepared responses.
13. `docs/huggingface_release.md` and `docs/release_engineering.md`: the Hub and release-bundle path.
14. `docs/human_event_corpus_protocol.md` and `reports/human_event_protocol_audit.json`: the safe path from symbolic evidence to future consented event logs.

## Claims That Should Survive Review

- Transcript-only paired separation is `0.00`.
- Transcript oracle upper bound is `0.50` on balanced alias pairs.
- Micro-turn models beat transcript-only by `+0.50` TAA against the transcript oracle on the current hard, noisy, and Transformer scorecards.
- The noisy checkpoint keeps minimum TAA `0.99375` on fresh generator seeds `13/99/123` while the transcript upper bound stays `0.50`.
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
