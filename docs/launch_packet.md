# nanoIM Launch Packet

## Thesis

Chat collapses time. nanoIM restores it.

nanoIM is a controlled symbolic lab for temporal aliasing. It does not claim natural speech/video competence. It claims that when two time-aligned interaction streams flatten to the same transcript but require different actions, transcript-only policies are structurally unable to separate the pair, while native micro-turn policies can.

## Evidence Map

| Evidence | Artifact |
| --- | --- |
| Formal aliasing argument | `paper/temporal_aliasing.md` |
| Research-style writeup | `paper/the_interaction_bottleneck.md` |
| Source-to-artifact map | `SOURCE_MAP.md` |
| Human scorecard | `reports/scorecard.md` |
| Machine scorecards | `reports/*.json` |
| Visual proof gallery | `reports/timeline_gallery.html` |
| Release verifier | `reports/release_verification.json` |
| Public artifact audit | `reports/audit_release.json` |
| Release grade | `reports/release_grade.json` |
| Symbolic release judgement and world-class sidecar | `reports/frontier_judgement.json`, `reports/frontier_judgement.md` |
| Reproducibility hashes | `reports/reproducibility.json` |
| Release-security audit | `reports/security_audit.json` |
| Hugging Face release kit | `reports/huggingface_release_manifest.json`, `reports/huggingface_offline_validation.json`, `docs/huggingface_release.md` |
| Dataset/model cards | `DATASET_CARD.md`, `MODEL_CARD.md` |
| Reviewer guide | `docs/reviewer_guide.md` |
| Simulated reviewer gauntlet | `reports/simulated_reviewer_gauntlet.md` |
| Unseen generator seed stress | `reports/unseen_seed_stress.json` |
| External review protocol | `docs/external_review_protocol.md`, `reports/external_review_validation.json` |

## Headline Numbers

| Result | Value |
| --- | ---: |
| Hard transcript oracle TAA | `0.50` |
| Hard GRU TAA, seed 7 | `1.00` |
| Hard GRU TAA, seeds 3/7/11 | `1.000 +/- 0.0000` |
| Hard Transformer TAA, seed 7 | `1.00` |
| Noisy transcript oracle TAA | `0.50` |
| Noisy GRU TAA, seed 7 | `1.000` |
| Noisy GRU TAA, seeds 3/7/11 | `1.000 +/- 0.0000` |
| Unseen noisy seeds 13/99/123 min TAA | `0.99375` |
| Noisy no-timing TAA | `0.650 +/- 0.0000` |
| Transcript paired separation | `0.00` |
| Symbolic release judgement | `100/100`, `symbolic_release_ready=true`; `frontier_ready` is a legacy alias |
| Simulated reviewer gauntlet | `pass_with_external_limits`; resolved score `69.47/100`; answered-or-documented score `100/100`; internal preparation only |
| World-class critical-acclaim sidecar | `70.00/100`, `world_class_ready=false` |
| External review validation | `status=fail` until a real external packet exists |

## Negative Controls

| Control | Drop |
| --- | ---: |
| Timing scrambled | `0.6000` |
| Critical stream mismatch | `0.6813` |
| Held-out label permutation | `0.8033` |
| Transformer critical stream mismatch | `0.6750` |
| Transformer held-out label permutation | `0.8462` |

These controls are release-gated. If timing or non-transcript stream information stops mattering, `python -m nanoim.verify_release` fails. The Transformer hard controls gate stream and label corruption, but not timing scrambling, because the hard suite is not the timing-sensitive suite.

## Pilot Boundary

`data/pilot_events.jsonl` is a scripted local event trace captured with measured wall-clock timing. Reproduction replays that committed event file by default so CI does not drift. `data/pilot.jsonl` converts those events into 2 alias pairs. The pilot demonstrates ingestion shape and alias-contract checking. It is not a natural audio/video dataset and not evidence of real-world dialogue generalization.

## Limitations

- nanoIM is a symbolic interaction-model lab, not a speech model, video model, or production assistant.
- The symbolic release judgement score is a harsh local proxy for evidence quality inside the declared scope; it cannot guarantee that any specific researcher will be impressed.
- The world-class critical-acclaim sidecar intentionally fails because the harsh bar treats consented natural data, human-event transfer, hosted CI, public Hugging Face validation, and actual external review as mandatory credibility gates. Repo-controllable stronger controls, positive invariant whole-family transfer, fresh-clone replay, simulated hostile-review preparation, and the reviewer packet are present, but they are not enough for a `95+/100` world-class claim.
- Hosted CI is configured on the private repository; public confidence still requires independent reviewers rerunning the commands after publication.

## Reviewer Path

1. Read `paper/temporal_aliasing.md`.
2. Run `uv sync --dev`.
3. Run `uv run pytest`.
4. Run `uv run python -m nanoim.verify_release --out reports/release_verification.json`.
5. Run `uv run python -m nanoim.hf_export --out dist/huggingface --manifest-out reports/huggingface_release_manifest.json`.
6. Run `uv run python -m nanoim.hf_validate --bundle dist/huggingface --manifest reports/huggingface_release_manifest.json --out reports/huggingface_offline_validation.json`.
7. Run `uv run python -m nanoim.security_audit --out reports/security_audit.json`.
8. Run `uv run python -m nanoim.audit_release --out reports/audit_release.json`.
9. Run `uv run python -m nanoim.reviewer_gauntlet --out reports/simulated_reviewer_gauntlet.json --markdown-out reports/simulated_reviewer_gauntlet.md`.
10. Run `uv run python -m nanoim.frontier_judge --out reports/frontier_judgement.json --markdown-out reports/frontier_judgement.md`.
11. Open `reports/timeline_gallery.html`.
12. Inspect `reports/adversarial_controls.json`.
12. Inspect `HOSTILE_REVIEW.md`, `AUTHOR_RESPONSE.md`, and `reports/simulated_reviewer_gauntlet.md`.
