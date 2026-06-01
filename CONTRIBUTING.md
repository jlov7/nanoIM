# Contributing to nanoIM

Thank you for reading this. If you have not yet, the [FAQ](FAQ.md) answers the questions a curious-but-not-yet-attacking reader most often asks.  nanoIM is a small research artifact; the contributions that help most are the ones that try to break the central claim or extend the evidence honestly.

## What I'm interested in

In rough priority order:

1. **A leak in the anti-leakage tests.** `tests/test_aliasing.py` asserts that paired examples flatten to identical transcripts, that transcript features encode no metadata or event labels, that `t_ms` is monotonic, and that `dt_ms` is the canonical frame cadence. If you can construct a transcript feature that breaks any of these assertions, that is the most valuable possible finding.
2. **A hole in the destructive controls.** `reports/adversarial_controls.json` and `reports/transformer_hard_controls.json` show large TAA drops under timing scrambling, stream mismatch, and label permutation. If you can produce a model or baseline whose edge survives one of these controls without going through the streams, please show me.
3. **A reproduction failure.** Clone the repo, run `uv sync --dev` then `uv run pytest`, then run the Quickstart end to end. If anything fails or any cited number is off by more than rounding, file an issue with the commit SHA and your environment.
4. **A correctness issue in the formal argument.** Read `paper/temporal_aliasing.md`. If the proof has a gap, point it out. The argument is small enough to audit fully.
5. **A new task family.** The repo ships ten symbolic interaction families. Adding one that produces alias pairs with a different decisive variable would extend the evidence. The path is `nanoim/data/generate.py` plus a corresponding entry in `nanoim/constants.TASK_FAMILIES`.

## What I'm not looking for

- Cosmetic changes to the prose without a substantive issue.
- Renaming variables or restructuring code without a correctness or readability reason that is itself argued.
- Adding bigger models, hosted-API inference, or external datasets without first opening an issue. nanoIM is intentionally small and offline. If the contribution turns it into something else, that should be a separate project.
- Performance tuning of code paths that already meet their wall-clock target (training is seconds to minutes per run by design).

## How to propose a change

1. Open an issue first if the change is more than a few lines. State the claim you are trying to test or the bug you are trying to fix, and propose the smallest experiment or patch that would settle it.
2. For a code change, write the failing test first when feasible. The repo follows TDD where it is practical.
3. Run the full local gate before opening a pull request:
   ```bash
   uv sync --dev
   uv run pytest
   uv run python -m nanoim.verify_release --out /tmp/check_v.json
   uv run python -m nanoim.security_audit --out /tmp/check_s.json
   uv run python -m nanoim.repro --out /tmp/check_r.json
   ```
4. If your change affects committed evidence (scorecards, sweeps, manifests), regenerate the affected artifacts and include the manifest update in the same commit.
5. Use conventional commit messages in the imperative mood, scoped where helpful: `fix(release):`, `feat(lofo):`, `docs:`, etc.

## Style

- Python 3.11 or 3.12.
- `uv` for everything package-related. No `pip`, no `conda`, no `poetry`.
- Pyright clean. The project pins `[tool.pyright]` in `pyproject.toml` to suppress only the well-known PyTorch stub noise.
- Tests run with `pytest`.
- The repo's existing line-length convention is long lines, not 88-character rewraps. Match what is around the code you change.

## Code of conduct

Be polite and direct. The whole point of this project is to be argued with on the merits.
