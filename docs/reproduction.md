# Reproducing nanoIM

## Environment

The project uses `uv` and runs without paid API keys.

```bash
uv lock --check
uv sync --dev --frozen
```

The recorded local release run used Python 3.12.10, PyTorch 2.12.0, macOS 26.5, Apple M4 Max, 48 GB RAM, and MPS acceleration.

## Required Command Surface

```bash
uv run python -m nanoim --help
uv run python -m nanoim.data.generate --suite mini --out data/mini.jsonl
uv run python -m nanoim.train --config configs/tiny.yaml
uv run python -m nanoim.eval --checkpoint runs/tiny/best.pt --suite mini --out reports/scorecard.json
uv run python -m nanoim.viz.render --run reports/example_trace.jsonl --out reports/timeline.html
uv run pytest
```

After `source .venv/bin/activate`, the same commands work with bare `python`.

## Release Evidence

```bash
uv run python -m nanoim.data.generate --suite mini --out data/mini.jsonl
uv run python -m nanoim.data.generate --suite hard --out data/hard.jsonl
uv run python -m nanoim.data.generate --suite noisy --seed 7 --out data/noisy.jsonl
uv run python -m nanoim.data.pilot --from-events data/pilot_events.jsonl --events data/pilot_events.jsonl --out data/pilot.jsonl
uv run python -m nanoim.train --config configs/tiny.yaml
uv run python -m nanoim.eval --checkpoint runs/tiny/best.pt --suite mini --out reports/scorecard.json
uv run python -m nanoim.eval --baseline transcript --suite mini --out reports/transcript_scorecard.json
uv run python -m nanoim.eval --baseline rule --suite mini --out reports/rule_scorecard.json
uv run python -m nanoim.train --config configs/hard.yaml
uv run python -m nanoim.eval --checkpoint runs/hard/full/seed_7/best.pt --suite hard --data data/hard.jsonl --out reports/hard_scorecard.json
uv run python -m nanoim.eval --baseline transcript --suite hard --data data/hard.jsonl --out reports/hard_transcript_scorecard.json
uv run python -m nanoim.eval --baseline transcript_nb --suite hard --data data/hard.jsonl --out reports/hard_transcript_nb_scorecard.json
uv run python -m nanoim.eval --baseline rule --suite hard --data data/hard.jsonl --out reports/hard_rule_scorecard.json
uv run python -m nanoim.train --config configs/transformer_hard.yaml
uv run python -m nanoim.eval --checkpoint runs/transformer/hard/seed_7/best.pt --suite hard --data data/hard.jsonl --out reports/transformer_hard_scorecard.json
uv run python -m nanoim.controls --data data/hard.jsonl --checkpoint runs/transformer/hard/seed_7/best.pt --suite hard --out reports/transformer_hard_controls.json
uv run python -m nanoim.train --config configs/noisy.yaml
uv run python -m nanoim.eval --checkpoint runs/noisy/full/seed_7/best.pt --suite noisy --data data/noisy.jsonl --out reports/noisy_scorecard.json
uv run python -m nanoim.eval --baseline transcript --suite noisy --data data/noisy.jsonl --out reports/noisy_transcript_scorecard.json
uv run python -m nanoim.eval --baseline transcript_nb --suite noisy --data data/noisy.jsonl --out reports/noisy_transcript_nb_scorecard.json
uv run python -m nanoim.eval --baseline rule --suite noisy --data data/noisy.jsonl --out reports/noisy_rule_scorecard.json
uv run python -m nanoim.eval --checkpoint runs/hard/full/seed_7/best.pt --suite pilot --data data/pilot.jsonl --eval-split all --out reports/pilot_scorecard.json
uv run python -m nanoim.eval --baseline rule --suite pilot --data data/pilot.jsonl --eval-split all --out reports/pilot_rule_scorecard.json
uv run python -m nanoim.experiments.sweep --suite hard --seeds 3,7,11 --ablations 'full;small_model;no_audio;no_visual;no_background;no_policy;no_timing' --data-seed 7 --out reports/hard_sweep.json
uv run python -m nanoim.experiments.sweep --suite noisy --seeds 3,7,11 --ablations 'full;no_timing;no_audio;no_visual;no_background;no_policy' --data-seed 7 --out reports/noisy_sweep.json
uv run python -m nanoim.controls --data data/noisy.jsonl --checkpoint runs/noisy/full/seed_7/best.pt --suite noisy --out reports/adversarial_controls.json
uv run python -m nanoim.viz.render --run reports/example_trace.jsonl --out reports/timeline.html
uv run python -m nanoim.viz.render --run reports/example_trace.jsonl --out reports/timeline_gallery.html
uv run python -m nanoim.verify_release --out reports/release_verification.json
uv run python -m nanoim.data.human_protocol --out reports/human_event_protocol_audit.json
uv run python -m nanoim.hf_export --out dist/huggingface --manifest-out reports/huggingface_release_manifest.json
uv run python -m nanoim.hf_validate --bundle dist/huggingface --manifest reports/huggingface_release_manifest.json --out reports/huggingface_offline_validation.json
uv run python -m nanoim.security_audit --out reports/security_audit.json
uv run python -m nanoim.audit_release --out reports/audit_release.json
uv run python -m nanoim.grade_release --out reports/release_grade.json
uv run python -m nanoim.reviewer_gauntlet --out reports/simulated_reviewer_gauntlet.json --markdown-out reports/simulated_reviewer_gauntlet.md
uv run python -m nanoim.world_class --reports-dir reports --fresh-clone
uv run python -m nanoim.repro --out reports/reproducibility.json
uv run python -m nanoim.frontier_judge --out reports/frontier_judgement.json --markdown-out reports/frontier_judgement.md
uv run python -m nanoim.release_bundle --out dist/release/nanoim-0.1.0 --manifest-out reports/release_bundle_manifest.json
```

## Reading the Evidence

- `reports/release_verification.json`: pass/fail scientific gate.
- `reports/audit_release.json`: public artifact audit for metadata, cards, docs, and claim hygiene.
- `reports/security_audit.json`: local release-security scan for tokens, forbidden tracked paths, file-size policy, Hub hygiene, and workflow metadata.
- `reports/huggingface_release_manifest.json`: manifest for the local Hugging Face dataset/model/static Space export.
- `reports/huggingface_offline_validation.json`: offline Hub contract validation for cards, manifests, checksums, split loading, alias-pair equality, and exported checkpoint replay.
- `reports/release_bundle_manifest.json`: manifest for the checksummed package/evidence bundle.
- `reports/release_grade.json`: 100-point release-readiness score.
- `reports/simulated_reviewer_gauntlet.json` and `reports/simulated_reviewer_gauntlet.md`: deterministic hostile-review simulation; internal preparation only.
- `reports/frontier_judgement.json` and `reports/frontier_judgement.md`: harsher symbolic-release proxy score.
- `reports/unseen_seed_stress.json`: fresh noisy generator seeds `13/99/123`, with minimum TAA `0.99375` and transcript upper bound `0.50`.
- `reports/external_review_validation.json`: failing external-review gate until a real outside review packet exists.
- `reports/reproducibility.json`: SHA-256 hashes for canonical artifacts.
- `reports/timeline.html`: self-contained qualitative proof gallery.
- `reports/failure_report.md`: preserved model failures and interpretation.
- `reports/transformer_hard_scorecard.json`: second model-family comparator.
- `reports/adversarial_controls.json`: negative controls for timing, stream mismatch, and label permutation.
- `reports/transformer_hard_controls.json`: Transformer stream/label negative controls.
- `data/pilot_events.jsonl` and `data/pilot.jsonl`: scripted local event pilot and converted alias pairs.
- `DATASET_CARD.md`, `MODEL_CARD.md`, `docs/schema.md`, and `docs/reviewer_guide.md`: reviewer-facing release context.
- `docs/huggingface_release.md` and `docs/release_engineering.md`: Hub and package-release instructions.

## Generated Artifacts Policy

The committed data, scorecards, checkpoints, timeline HTML, and release reports are intentional evidence, not accidental generated clutter. They let reviewers inspect the exact release claim without retraining first. `nanoim.repro` hashes the canonical evidence files, while `.gitignore` keeps non-canonical reruns and build products out of commits.

To capture fresh live timings instead of replaying the committed pilot events, run:

```bash
uv run python -m nanoim.data.pilot --capture-live --events data/pilot_events.jsonl --out data/pilot.jsonl
```

Fresh capture intentionally changes `t_ms`; use the replay command for release reproduction.
