# Reproduction Transcript

This file records the public release command path in human-readable form. Machine-readable artifacts live in `reports/*.json`; exact hashes live in `reports/reproducibility.json`.

## Environment

- Python: `3.12.10` in the project virtual environment.
- PyTorch: `2.12.0`.
- Hardware for recorded local training: Apple M4 Max MacBook Pro, 48 GB RAM, MPS available.

## Extension Commands

```bash
PATH="$PWD/.venv/bin:$PATH" python -m nanoim.data.pilot --from-events data/pilot_events.jsonl --events data/pilot_events.jsonl --out data/pilot.jsonl
PATH="$PWD/.venv/bin:$PATH" python -m nanoim.train --config configs/transformer_hard.yaml
PATH="$PWD/.venv/bin:$PATH" python -m nanoim.eval --checkpoint runs/transformer/hard/seed_7/best.pt --suite hard --data data/hard.jsonl --out reports/transformer_hard_scorecard.json
PATH="$PWD/.venv/bin:$PATH" python -m nanoim.controls --data data/hard.jsonl --checkpoint runs/transformer/hard/seed_7/best.pt --suite hard --out reports/transformer_hard_controls.json
PATH="$PWD/.venv/bin:$PATH" python -m nanoim.eval --checkpoint runs/hard/full/seed_7/best.pt --suite pilot --data data/pilot.jsonl --eval-split all --out reports/pilot_scorecard.json
PATH="$PWD/.venv/bin:$PATH" python -m nanoim.eval --baseline rule --suite pilot --data data/pilot.jsonl --eval-split all --out reports/pilot_rule_scorecard.json
PATH="$PWD/.venv/bin:$PATH" python -m nanoim.controls --data data/noisy.jsonl --checkpoint runs/noisy/full/seed_7/best.pt --suite noisy --out reports/adversarial_controls.json
```

## Observed Extension Outputs

- Pilot importer wrote 9 raw events and 4 converted examples.
- Transformer hard scorecard: TAA `1.00`, paired separation `1.00`, delta versus transcript oracle `+0.50`.
- Transformer controls: stream-mismatch drop `0.6750`, label-permutation drop `0.8462`.
- Pilot hard-checkpoint transfer: TAA `0.50`.
- Pilot rule harness: TAA `1.00`.
- Adversarial controls: timing-scrambled drop `0.6000`, stream-mismatch drop `0.6813`, label-permutation drop `0.8033`.
- Unseen noisy generator seeds `13/99/123`: minimum TAA `0.99375`, minimum paired separation `0.9875`, transcript upper bound `0.50`.

## Final Gates

The final verification pass for this release should include:

```bash
PATH="$PWD/.venv/bin:$PATH" pytest
PATH="$PWD/.venv/bin:$PATH" python -m nanoim.verify_release --out reports/release_verification.json
PATH="$PWD/.venv/bin:$PATH" python -m nanoim.audit_release --out reports/audit_release.json
PATH="$PWD/.venv/bin:$PATH" python -m nanoim.world_class --reports-dir reports --fresh-clone
PATH="$PWD/.venv/bin:$PATH" python -m nanoim.repro --out reports/reproducibility.json
PATH="$PWD/.venv/bin:$PATH" python -m nanoim.grade_release --out reports/release_grade.json
PATH="$PWD/.venv/bin:$PATH" python -m nanoim.frontier_judge --out reports/frontier_judgement.json --markdown-out reports/frontier_judgement.md
PATH="$PWD/.venv/bin:$PATH" python -m nanoim.release_bundle --out dist/release/nanoim-0.1.0 --manifest-out reports/release_bundle_manifest.json
```
