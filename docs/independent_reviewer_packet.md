# Independent Reviewer Packet

This packet is for a skeptical external reviewer. It is not an endorsement and not a claim that independent review has already happened.

## Review Question

Does nanoIM isolate a real temporal-aliasing failure mode of transcript-only interaction models, and does the released evidence support only that scoped claim?

## Minimal Reproduction

```bash
uv sync --dev
uv run pytest
uv run python -m nanoim.reviewer_gauntlet --out reports/simulated_reviewer_gauntlet.json --markdown-out reports/simulated_reviewer_gauntlet.md
uv run python -m nanoim.world_class --reports-dir reports --fresh-clone
uv run python -m nanoim.frontier_judge --out reports/frontier_judgement.json --markdown-out reports/frontier_judgement.md
```

The external-review validator is expected to fail until an outside packet exists:

```bash
uv run python -m nanoim.external_review --out reports/external_review_validation.json
```

## Evidence To Inspect

- `paper/temporal_aliasing.md`
- `nanoim/features.py`
- `tests/test_aliasing.py`
- `reports/field_oracle_scorecard.json`
- `reports/bootstrap_confidence_intervals.json`
- `reports/causal_counterfactual_controls.json`
- `reports/leave_one_family_out.json`
- `reports/simulated_reviewer_gauntlet.md`
- `docs/external_review_protocol.md`
- `reports/external_review_validation.json`
- `reports/timeline_gallery.html`
- `HOSTILE_REVIEW.md`
- `AUTHOR_RESPONSE.md`
- `CLAIM_LEDGER.md`

## Attacks To Try

- Add `pair_id`, `task_family`, timestamps, event labels, or targets to transcript features and verify tests fail.
- Shuffle critical timing or non-transcript stream fields and verify controls degrade or flip model behavior.
- Hold out a whole task family and verify the current report preserves weak transfer instead of hiding it.
- Rerun from a fresh clone and compare `reports/frontier_judgement.json` with the committed score.
- Check that `reports/simulated_reviewer_gauntlet.json` says `cannot_satisfy_external_review=true`.
- Confirm that a simulated or internal packet cannot make `reports/external_review_validation.json` pass.
- Challenge every launch claim against `CLAIM_LEDGER.md`.

## Non-Repo Blockers

- No consented natural human-event corpus is committed.
- No human-event transfer scorecard is claimed.
- Hosted CI depends on the GitHub account being able to start jobs.
- Public Hugging Face validation requires real public Hub URLs.
- Actual independent approval requires a reviewer outside this repository.
