# AGENTS.md

## Mission

Build nanoIM as a small, serious, from-scratch interaction-model lab. The repository should be runnable, inspectable, educational, and empirical. Do not produce a shallow scaffold.

## Core Thesis

Chat collapses time. nanoIM restores it.

The central research claim is temporal aliasing: two time-aligned interactions can flatten to the same final transcript while requiring different model actions. A transcript-only model cannot distinguish them; a micro-turn model can.

## Work Style

- Plan before coding major changes.
- Make one focused improvement at a time.
- Run the relevant command after each meaningful change.
- Save machine-readable scorecards.
- Keep GOAL_RUN_LOG.md updated.
- Prefer simple, readable Python and PyTorch.
- Avoid unnecessary dependencies.
- Everything must run without paid API keys.
- Treat tests, evals, scorecards, and visual artifacts as first-class outputs.

## Required Commands

These should work by the end:

```bash
python -m nanoim --help
python -m nanoim.data.generate --suite mini --out data/mini.jsonl
python -m nanoim.train --config configs/tiny.yaml
python -m nanoim.eval --checkpoint runs/tiny/best.pt --suite mini --out reports/scorecard.json
python -m nanoim.viz.render --run reports/example_trace.jsonl --out reports/timeline.html
pytest
```

## Do-Not Rules

- Do not build a generic chatbot.
- Do not wrap a frontier API and call it the model.
- Do not fake results.
- Do not leak task ids, pair ids, labels, timestamps, or event labels into the transcript baseline.
- Do not stop merely because code runs.
- Do not bury weak results; analyze them.
- Do not overclaim.

## Done Means

- The generator creates temporal-aliasing paired examples.
- The transcript-only baseline is evaluated fairly.
- The micro-turn model trains from scratch.
- A scorecard shows whether the micro-turn representation beats transcript-only on held-out aliasing pairs.
- The visualizer shows same-transcript/different-timing examples.
- Tests and anti-leakage checks pass.
- README and paper explain the result clearly.
