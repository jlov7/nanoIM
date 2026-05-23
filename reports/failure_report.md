# nanoIM Failure Report

The current headline hard, noisy, and Transformer seed-7 scorecards have no held-out critical-action failures. This report still records where failures remain: ablations, pilot transfer, and the external-validity boundary.

## Hard Suite

Hard seed-7 has `0` held-out failures out of `120` test examples. The hard multi-seed full sweep is also at `1.000 +/- 0.0000` TAA and `1.000 +/- 0.0000` paired separation.

The remaining hard-suite weakness is exposed by ablations, not the full model. Removing audio lowers multi-seed TAA to `0.847`, and halving model capacity still works but is no longer perfect: `0.983 +/- 0.0236` TAA.

Interpretation: the full benchmark-aligned checkpoint now solves the controlled hard suite, while ablations continue to show which streams carry the decisive variables.

## Noisy Suite

Noisy seed-7 has `0` held-out critical-action failures out of `160` test examples. The noisy multi-seed full sweep is `1.000 +/- 0.0000` TAA, with sequence action accuracy `0.9997 +/- 0.0004`.

The noisy suite still exposes timing reliance cleanly: the no-timing ablation drops to `0.650` TAA and `0.300` paired separation, with missed target rate rising to `0.344`.

Unseen generator seeds remain strong but not perfectly saturated:

- seed `13`: TAA `1.000`, paired separation `1.000`;
- seed `99`: TAA `1.000`, paired separation `1.000`;
- seed `123`: TAA `0.99375`, paired separation `0.9875`.

## What This Means

The current full-model scorecards are saturated inside the symbolic suites, so the honest failure story moves to stress tests and scope limits. Transcript-only pair separation remains `0.00`, destructive controls still collapse performance, and the world-class sidecar still fails until natural human-event evidence, hosted CI, public HF validation, and actual external review exist.

## Follow-Up Experiment Class

The most useful next scientific extension is not another wrapper or dashboard. It is a richer symbolic-to-real bridge: keep the exact alias-pair contracts, then replace selected symbolic streams with real timing features from audio, cursor, screen, or tool-event traces.
