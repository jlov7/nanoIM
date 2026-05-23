# World-Class 100/100 Definition

This document defines the harsher bar for nanoIM as if the artifact were being judged by a skeptical frontier-lab researcher or world-class model builder.

The scoped symbolic release can be excellent without being world-class-ready. A true `100/100` requires more than local tests, polished docs, and synthetic evidence.

## True 100/100 Means

1. The formal temporal-aliasing theorem is executable and every data/eval path preserves the anti-leakage boundary.
2. The effect survives non-straw baselines, model families, seed sweeps, unseen generator seeds, confidence intervals, causal counterfactuals, and destructive controls.
3. Whole-family and template holdouts show positive transfer rather than only a preserved negative result.
4. A consented natural human-event corpus exists, with a transfer scorecard or an explicitly labeled negative result.
5. Hosted CI, fresh-clone reproduction, public Hugging Face validation, and release-bundle checksums all pass on the same published commit.
6. A simulated hostile-review gauntlet reaches `pass_with_external_limits` as internal preparation while explicitly saying it cannot substitute for external review.
7. An external reviewer or independent replicator has rerun the artifact and the repo records that review without implying endorsement.
8. Public writing remains precise: no claims of natural audio/video understanding, production dialogue quality, frontier-model parity, employer endorsement, or guaranteed recognition.

## Current Interpretation

The current repo is a strong controlled symbolic release, not a world-class external-validation artifact. The committed critical-acclaim sidecar scores it `70.00/100`: whole-family symbolic transfer is positive and the noisy checkpoint survives fresh unseen generator seeds, but the score remains capped because real external evidence is mandatory.

The remaining high-value evidence is not another local polish pass. It is:

- a `human_corpus_ready=true` consented event-log dataset;
- a human-event transfer scorecard;
- hosted CI green on the published commit, with `test` and `release-security-audit` both present and passing;
- public Hugging Face dataset/model/Space validation;
- actual independent review or replication.

`reports/hosted_ci_status.json` records the expected hosted checks and GitHub failure annotations. If CI is blocked by account billing or spending limits, the sidecar keeps that as an external blocker rather than treating it as a repository failure or a success.

The simulated reviewer gauntlet is useful preparation and currently reaches `pass_with_external_limits`, but it cannot move the external-review gate by itself.

## Why This Is Harsher

A frontier researcher would likely respect the tight symbolic construction but still ask whether it transfers, whether an independent party can reproduce it, whether public infrastructure is green, and whether the benchmark is more than a shaped synthetic task. This rubric gives real credit for local rigor while capping the score when those external questions are unanswered.
