# nanoIM Frontier Release Spec

## Source Of Truth

This file is the release contract for nanoIM.

nanoIM is a from-scratch, tiny interaction-model laboratory for studying temporal aliasing. It is not a chatbot, API wrapper, dashboard, generic benchmark, agent framework, or personal-memory project.

Public thesis:

> Chat collapses time. nanoIM restores it.

## Utopian Output

The best-case release should feel like nanoGPT for interaction models:

- small enough to read;
- runnable on a laptop;
- empirical rather than purely conceptual;
- visually inspectable;
- trainable from scratch without paid APIs;
- rigorous enough for a frontier researcher to clone, run, teach from, extend, and argue with.

The desired reaction is:

> This is small, but it isolates a real interaction-model abstraction. I can run it, teach from it, extend it, and argue with it.

## Scientific Spine

Define a flattening function `F` that maps a time-aligned interaction stream to the final transcript.

There exist streams `x1` and `x2` such that:

```text
F(x1) = F(x2)
correct_action(x1) != correct_action(x2)
```

A transcript-only model observing only `F(x)` cannot distinguish the pair. In a balanced two-member alias pair, even an optimal deterministic transcript-only policy must fail at least one member. A native micro-turn model can condition on timing, silence, overlap, interruption, visual events, policy events, and asynchronous tool results.

Every implementation detail must serve this claim.

## Required Build

1. Python package `nanoim` with clean CLI/help.
2. Generator: `python -m nanoim.data.generate --suite mini --out data/mini.jsonl`.
3. Symbolic 200 ms-style traces with `t_ms`, `dt_ms`, audio state, text delta, model state, visual event, background event, policy event, and target action.
4. At least ten task families:
   - yield detection
   - hesitation handling
   - barge-in recovery
   - self-correction
   - backchannel timing
   - clarification timing
   - visual cue trigger
   - approval interruption
   - async tool weaving
   - background result integration
5. Paired examples where flattened transcripts are identical but correct actions differ.
6. Baselines:
   - transcript majority/oracle behavior over flattened transcript groups;
   - transcript classifier;
   - rule harness;
   - microturn-native tiny model.
7. Tiny trainable from-scratch model with stream/time features and an action head.
8. Eval command: `python -m nanoim.eval --checkpoint runs/tiny/best.pt --suite mini --out reports/scorecard.json`.
9. Metrics:
   - `transcript_upper_bound`;
   - `temporal_aliasing_accuracy`;
   - `paired_separation_rate`;
   - `action_accuracy`;
   - `wait_vs_speak_accuracy`;
   - `false_interrupt_rate`;
   - `missed_interrupt_rate`;
   - `barge_in_recovery_time`;
   - `clarification_timing_score`;
   - `tool_weaving_score`;
   - `turn_based_baseline_delta`;
   - by-family and by-seed breakdowns.
10. Anti-leakage tests proving transcript-only features are identical within alias pairs and contain no pair/task/label/timing/event leakage.
11. Ablations:
   - no timing;
   - no visual;
   - no background/tool;
   - no policy;
   - smaller model;
   - template holdout.
12. HTML proof gallery: `python -m nanoim.viz.render --run reports/example_trace.jsonl --out reports/timeline_gallery.html`.
13. Research/public artifacts:
   - `SOURCE_MAP.md`;
   - `RELATED_WORK_MAP.md`;
   - `paper/temporal_aliasing.md`;
   - `paper/the_interaction_bottleneck.md`;
   - `docs/reproduction.md`;
   - `reports/scorecard.md`;
   - `reports/failure_report.md`;
   - `docs/launch_post_draft.md`;
   - `HOSTILE_REVIEW.md`;
   - `AUTHOR_RESPONSE.md`.
14. Release grader: `python -m nanoim.grade_release --out reports/release_grade.json`.

## Frontier Credibility Extensions

The public-grade release also ships these scrutiny-oriented extensions:

1. A second tiny model family, `architecture: transformer`, trained from scratch under `configs/transformer_hard.yaml`.
2. An instrumented local pilot importer: `python -m nanoim.data.pilot --from-events data/pilot_events.jsonl --events data/pilot_events.jsonl --out data/pilot.jsonl`.
3. Adversarial negative controls: `python -m nanoim.controls --data data/noisy.jsonl --checkpoint runs/noisy/full/seed_7/best.pt --suite noisy --out reports/adversarial_controls.json`.
4. Release gates that fail if Transformer evidence, pilot alias contracts, adversarial-control drops, or reproducibility hashes go missing.
5. A launch packet and reproduction transcript tying the machine-readable evidence to human-readable claims.
6. Public release metadata: `LICENSE`, `CITATION.cff`, `DATASET_CARD.md`, `MODEL_CARD.md`, `docs/schema.md`, and `docs/reviewer_guide.md`.
7. Public artifact audit: `python -m nanoim.audit_release --out reports/audit_release.json`.
8. Frontier-lab judgement rubric: `python -m nanoim.frontier_judge --out reports/frontier_judgement.json --markdown-out reports/frontier_judgement.md`.
9. Recognition packet: `CLAIM_LEDGER.md` and `docs/lab_review_packet.md`, both tied to machine-readable evidence.
10. Human-event bridge protocol: `docs/human_event_corpus_protocol.md` and `python -m nanoim.data.human_protocol --out reports/human_event_protocol_audit.json`.

The pilot importer must be described honestly. It is a scripted local event trace with measured wall-clock event timing. It is not evidence of real audio/video understanding.

## Hard Scientific Target

The micro-turn model should beat transcript-only by at least `+0.40` on held-out temporal-aliasing accuracy.

Minimum acceptable target:

- at least `+0.25` held-out temporal-aliasing accuracy over transcript-only;
- all anti-leakage tests pass;
- the result is reported honestly.

If the target is missed, the repository must produce a rigorous negative-result package with failure analysis and next experiments. It must not call the release ready.

## Release Grade

`reports/release_grade.json` must report `ready=true` with score at least `92/100` across:

- scientific spine;
- anti-leakage rigor;
- empirical result;
- ablations and robustness;
- code simplicity and reproducibility;
- visual proof;
- paper quality;
- README and launch readiness.

## Required Commands

The following command surface must work in the project environment:

```bash
python -m nanoim --help
python -m nanoim.data.generate --suite mini --out data/mini.jsonl
python -m nanoim.train --config configs/tiny.yaml
python -m nanoim.eval --checkpoint runs/tiny/best.pt --suite mini --out reports/scorecard.json
python -m nanoim.viz.render --run reports/example_trace.jsonl --out reports/timeline_gallery.html
python -m nanoim.data.pilot --from-events data/pilot_events.jsonl --events data/pilot_events.jsonl --out data/pilot.jsonl
python -m nanoim.controls --data data/noisy.jsonl --checkpoint runs/noisy/full/seed_7/best.pt --suite noisy --out reports/adversarial_controls.json
python -m nanoim.audit_release --out reports/audit_release.json
python -m nanoim.data.human_protocol --out reports/human_event_protocol_audit.json
python -m nanoim.grade_release --out reports/release_grade.json
python -m nanoim.frontier_judge --out reports/frontier_judgement.json --markdown-out reports/frontier_judgement.md
pytest
```

`uv run python ...` is the documented clean-shell equivalent.

## Work Loop

Each release loop must:

1. Run the relevant eval or release gate.
2. Identify the largest bottleneck.
3. Make one focused improvement.
4. Rerun the gate.
5. Update `GOAL_RUN_LOG.md` with commands, scores, failures, fixes, next experiment, and blockers.

## Stop Condition

Do not stop because the project compiles. Do not stop because the README exists. Do not stop because one demo looks good.

Stop only when:

- `reports/release_grade.json` reports `ready=true`;
- `reports/frontier_judgement.json` reports `symbolic_release_ready=true` with score at least `96/100`;
- required commands run;
- `pytest` passes;
- README and paper have no placeholders;
- `HOSTILE_REVIEW.md` and `AUTHOR_RESPONSE.md` exist;
- `GOAL_RUN_LOG.md` ends with either `STATUS: READY FOR HUMAN RELEASE REVIEW` for a scoped symbolic release or `STATUS: NOT WORLD_CLASS_READY - EXTERNAL VALIDATION REQUIRED` when the stricter world-class sidecar is still blocked by external evidence.
