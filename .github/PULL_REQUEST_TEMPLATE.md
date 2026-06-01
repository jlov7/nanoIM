# Pull request

## What changes

A short description of what this PR does and why.

## What claim or behaviour is changing

If this PR adjusts a claim in the README, a scorecard, a paper section, or a release gate, name it explicitly here. Quote the before/after if relevant.

## Local gate

- [ ] `uv sync --dev` succeeds.
- [ ] `uv run pytest` is green.
- [ ] `uv run python -m nanoim.verify_release --out /tmp/check_v.json` reports `status=pass`.
- [ ] `uv run python -m nanoim.security_audit --out /tmp/check_s.json` reports `status=pass`.
- [ ] If committed evidence (`reports/*.json`, `runs/*/best.pt`, `assets/`) changed, the reproducibility manifest has been regenerated.

## Risk / honest limitations

What might break with this change, or what limit of the work this change reveals. Frontier reviewers will look here first.

## References

Issue numbers, prior PRs, related work, or scorecard fields this change touches.
