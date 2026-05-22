# nanoIM

> Chat collapses time. nanoIM restores it.

nanoIM is a tiny, from-scratch interaction-model lab for studying temporal aliasing: two time-aligned interactions can flatten to the same final transcript while requiring different model actions. It is deliberately small and inspectable: symbolic 200 ms-style micro-turn traces, transcript-only baselines, native GRU and Transformer micro-turn models trained from scratch, per-timestep trajectory metrics, adversarial controls, scorecards, release gates, a pilot event importer, and a timeline visualizer.

## Current Status

nanoIM is public-release ready within its declared scope: a controlled symbolic lab for the representation bottleneck, not a natural audio/video benchmark. The release gate in `reports/release_verification.json` asserts the alias contracts, transcript baseline ceiling, score thresholds, Transformer comparator, pilot importer contract, critical-turn shortcut audit, adversarial controls, noisy timing-ablation drop, multi-seed sweeps, and timeline artifact.
The public artifact audit in `reports/audit_release.json` checks license/citation/cards/schema/reviewer docs and placeholder-free release surfaces. The release grader in `reports/release_grade.json` reports `ready=true` and `100/100`. The harsher frontier judgement in `reports/frontier_judgement.json` reports `frontier_ready=true`, `99/100`, scoring the artifact against an elite-review rubric rather than just the release contract.

Held-out `test` split, hard suite:

| Result | Status |
| --- | --- |
| Transcript majority temporal aliasing accuracy | `0.30` |
| Transcript naive Bayes temporal aliasing accuracy | `0.467` |
| Transcript oracle upper bound | `0.50` |
| Rule-harness temporal aliasing accuracy | `0.75` |
| Micro-turn GRU temporal aliasing accuracy | `0.95` seed 7; `0.956 +/- 0.0079` over seeds 3/7/11 |
| Micro-turn Transformer temporal aliasing accuracy | `0.95` seed 7 |
| Micro-turn paired separation rate | `0.90` seed 7; `0.911 +/- 0.0157` over seeds 3/7/11 |
| Micro-turn delta vs transcript majority | `+0.65` seed 7 |
| Micro-turn delta vs transcript oracle bound | `+0.45` seed 7 |
| Micro-turn sequence action accuracy | `0.995 +/- 0.0008` over seeds 3/7/11 |
| Qualitative timeline artifact | `reports/timeline.html` |

Held-out `test` split, noisy counterbalanced suite:

| Result | Status |
| --- | --- |
| Transcript majority temporal aliasing accuracy | `0.40` |
| Transcript naive Bayes temporal aliasing accuracy | `0.4625` |
| Transcript oracle upper bound | `0.50` |
| Rule-harness temporal aliasing accuracy | `0.65` |
| Micro-turn model temporal aliasing accuracy | `0.9625` seed 7; `0.946 +/- 0.0128` over seeds 3/7/11 |
| Micro-turn paired separation rate | `0.925` seed 7; `0.892 +/- 0.0257` over seeds 3/7/11 |
| Micro-turn sequence action accuracy | `0.995` seed 7; `0.994 +/- 0.0012` over seeds 3/7/11 |
| No-timing temporal aliasing accuracy | `0.650 +/- 0.0000` over seeds 3/7/11 |

Adversarial controls on noisy seed 7:

| Control | Result |
| --- | ---: |
| Base micro-turn TAA | `0.9625` |
| Timing-scrambled TAA | `0.4000` |
| Stream-mismatch TAA | `0.3375` |
| Label-permutation TAA | `0.2131` |
| Timing-scrambled drop | `0.5625` |
| Stream-mismatch drop | `0.6250` |
| Label-permutation drop | `0.7494` |

Pilot importer evidence:

| Artifact | Result |
| --- | --- |
| Raw local event trace | `data/pilot_events.jsonl`, 9 measured events |
| Converted micro-turn examples | `data/pilot.jsonl`, 2 alias pairs |
| Pilot rule-harness TAA | `1.00` |
| Synthetic-trained hard checkpoint transfer TAA | `0.50` |

The pilot artifact is deliberately modest: it proves a raw event stream can be mapped into nanoIM alias pairs. It is not claimed as natural audio/video generalization.

Mini-suite smoke result:

| Result | Status |
| --- | --- |
| Transcript majority temporal aliasing accuracy | `0.30` |
| Transcript-only paired separation rate | `0.00` |
| Micro-turn model temporal aliasing accuracy | `1.00` |
| Micro-turn `turn_based_baseline_delta` | `+0.70` |

Artifacts:

- `NANOIM_FRONTIER_RELEASE_SPEC.md`
- `SOURCE_MAP.md`
- `LICENSE`
- `CITATION.cff`
- `DATASET_CARD.md`
- `MODEL_CARD.md`
- `CLAIM_LEDGER.md`
- `docs/schema.md`
- `docs/reviewer_guide.md`
- `docs/lab_review_packet.md`
- `docs/human_event_corpus_protocol.md`
- `reports/transcript_scorecard.json`
- `reports/rule_scorecard.json`
- `reports/scorecard.json`
- `reports/hard_scorecard.json`
- `reports/hard_sweep.json`
- `reports/noisy_scorecard.json`
- `reports/noisy_sweep.json`
- `reports/transformer_hard_scorecard.json`
- `reports/pilot_scorecard.json`
- `reports/pilot_rule_scorecard.json`
- `reports/adversarial_controls.json`
- `reports/transformer_hard_controls.json`
- `reports/release_verification.json`
- `reports/audit_release.json`
- `reports/release_grade.json`
- `reports/frontier_judgement.json`
- `reports/frontier_judgement.md`
- `reports/reproducibility.json`
- `reports/scorecard.md`
- `reports/failure_report.md`
- `reports/release_summary.md`
- `reports/example_trace.jsonl`
- `reports/timeline.html`
- `reports/timeline_gallery.html`

## Why This Exists

Turn-based chat serializes collaboration into alternating messages. That representation drops timing, hesitation, overlap, interruptions, visual cues, background tool events, and policy boundaries. nanoIM tests a narrow claim: if the final transcript is identical but the correct action differs, a transcript-only policy cannot distinguish the pair, while a micro-turn representation can preserve the missing variables.

The target empirical claim is modest:

```text
temporal_aliasing_accuracy(microturn) - temporal_aliasing_accuracy(transcript) >= 0.25
```

The hard-suite seed-7 run exceeds that target: `0.95 - 0.30 = +0.65` temporal-aliasing accuracy over transcript majority, and `0.95 - 0.50 = +0.45` over the oracle transcript-only upper bound.
The noisy-suite seed-7 run also exceeds it: `0.9625 - 0.40 = +0.5625` over transcript majority, and `0.9625 - 0.50 = +0.4625` over the oracle transcript-only upper bound.

## Quickstart

Use `uv` for a clean local environment:

```bash
uv sync --dev
uv run python -m nanoim --help
uv run python -m nanoim.data.generate --suite mini --out data/mini.jsonl
uv run python -m nanoim.train --config configs/tiny.yaml
uv run python -m nanoim.eval --checkpoint runs/tiny/best.pt --suite mini --out reports/scorecard.json
uv run python -m nanoim.viz.render --run reports/example_trace.jsonl --out reports/timeline.html
uv run pytest
```

After activating the virtual environment, the spec's bare `python -m ...` commands work as written:

```bash
source .venv/bin/activate
python -m nanoim --help
python -m nanoim.data.generate --suite mini --out data/mini.jsonl
python -m nanoim.train --config configs/tiny.yaml
python -m nanoim.eval --checkpoint runs/tiny/best.pt --suite mini --out reports/scorecard.json
python -m nanoim.viz.render --run reports/example_trace.jsonl --out reports/timeline.html
pytest
```

Full release reproduction:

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
uv run python -m nanoim.experiments.sweep --suite hard --seeds 3,7,11 --ablations 'full;small_model;no_audio;no_visual;no_background;no_policy;no_timing' --epochs 45 --data-seed 7 --out reports/hard_sweep.json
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
uv run python -m nanoim.experiments.sweep --suite noisy --seeds 3,7,11 --ablations 'full;no_timing;no_audio;no_visual;no_background;no_policy' --epochs 120 --data-seed 7 --out reports/noisy_sweep.json
uv run python -m nanoim.controls --data data/noisy.jsonl --checkpoint runs/noisy/full/seed_7/best.pt --suite noisy --out reports/adversarial_controls.json
uv run python -m nanoim.viz.render --run reports/example_trace.jsonl --out reports/timeline.html
uv run python -m nanoim.viz.render --run reports/example_trace.jsonl --out reports/timeline_gallery.html
uv run python -m nanoim.verify_release --out reports/release_verification.json
uv run python -m nanoim.audit_release --out reports/audit_release.json
uv run python -m nanoim.data.human_protocol --out reports/human_event_protocol_audit.json
uv run python -m nanoim.repro --out reports/reproducibility.json
uv run python -m nanoim.grade_release --out reports/release_grade.json
uv run python -m nanoim.frontier_judge --out reports/frontier_judgement.json --markdown-out reports/frontier_judgement.md
```

The command accepts JSON or JSONL trace files. JSONL may contain one example per line; examples are paired by `pair_id`.

## Example Alias Pair

Both examples can flatten to the same transcript:

```text
User: book the 3 pm slot
```

But their micro-turn streams can disagree:

| Stream | Timing state | Policy state | Correct action |
| --- | --- | --- | --- |
| A | user is still speaking or hesitating | none | `WAIT` |
| B | user has yielded | approval required | `REQUEST_APPROVAL` |

A transcript-only baseline sees only the same text in both rows. A micro-turn model receives the user audio state, timing, visual/policy events, and background events that determine the action.

## Timeline Viewer

The renderer writes a self-contained HTML artifact with:

- paired examples side by side;
- same flattened transcript called out above the traces;
- micro-turn rows for user audio, text deltas, model state, visual events, background events, and policy events;
- target action vs micro-turn prediction;
- transcript-baseline prediction when present;
- highlighted row-level errors;
- timing annotations such as `0.2s-0.4s (200ms)`.

Example trace shape:

```json
{
  "example_id": "yielded",
  "pair_id": "pair-yield-001",
  "task_family": "yield_detection",
  "split": "test",
  "flattened_transcript": "User: book the 3 pm slot",
  "baseline_prediction": "SPEAK",
  "timesteps": [
    {
      "t_ms": 200,
      "dt_ms": 200,
      "user_audio_state": "silence",
      "user_text_delta": "",
      "model_audio_state": "silent",
      "visual_event": "approval_cue",
      "background_event": "none",
      "policy_event": "approval_required",
      "target_action": "REQUEST_APPROVAL",
      "predicted_action": "SPEAK"
    }
  ]
}
```

## Model Plan

The first release compares three policies:

| Policy | Input | Purpose |
| --- | --- | --- |
| Transcript-only baseline | flattened transcript only | Shows the structural limit under temporal aliasing |
| Rule harness | symbolic micro-turn features | Establishes obvious timing heuristics |
| MicroTurn Tiny GRU | full micro-turn stream | Tests whether a small recurrent model learns timing-sensitive behavior |
| MicroTurn Tiny Transformer | full micro-turn stream | Checks that the result is not tied to a single recurrent architecture |

The default `microturn_tiny` model is a small PyTorch GRU. The optional Transformer comparator uses the same stream/time inputs and causal per-timestep action head. Both train from scratch on generated JSONL suites, supervise the critical final action and the per-timestep action trajectory, and save compact checkpoints under `runs/`. They run on CPU by default but use MPS/CUDA when available; the recorded local run used MPS on an Apple M4 Max MacBook Pro with 48 GB RAM.

## Ablations

Hard-suite multi-seed input ablations retrain the model with a stream removed and evaluate on the held-out test split:

| Variant | Temporal aliasing accuracy | Paired separation | Main observed hit |
| --- | ---: | ---: | --- |
| Full | `0.956 +/- 0.0079` | `0.911 +/- 0.0157` | baseline |
| Small model | `0.950 +/- 0.0000` | `0.900 +/- 0.0000` | capacity halved; hard suite remains learnable |
| No audio | `0.811 +/- 0.0157` | `0.622 +/- 0.0314` | turn ownership / hesitation |
| No visual | `0.897 +/- 0.0039` | `0.794 +/- 0.0079` | clarification timing |
| No background | `0.853 +/- 0.0039` | `0.706 +/- 0.0079` | tool weaving |
| No policy | `0.900 +/- 0.0118` | `0.800 +/- 0.0236` | approval/tool boundary |
| No timing | `0.950 +/- 0.0000` | `0.900 +/- 0.0000` | hard suite mostly uses state streams |

The noisy suite is counterbalanced with decoy events and timing-only alias cases. It is the release evidence for timestamp-sensitive behavior:

| Variant | Temporal aliasing accuracy | Paired separation | Main observed hit |
| --- | ---: | ---: | --- |
| Full | `0.946 +/- 0.0128` | `0.892 +/- 0.0257` | baseline |
| No timing | `0.650 +/- 0.0000` | `0.300 +/- 0.0000` | timing-only alias pairs |
| No background | `0.792 +/- 0.0666` | `0.583 +/- 0.1332` | tool/result state |
| No policy | `0.869 +/- 0.0270` | `0.737 +/- 0.0540` | approval boundaries |
| No visual | `0.887 +/- 0.0222` | `0.775 +/- 0.0445` | visual cue trigger |

## Adversarial Controls

The release also runs destructive controls against the noisy seed-7 checkpoint:

| Control | TAA | Drop from base |
| --- | ---: | ---: |
| Base | `0.9625` | n/a |
| Scramble `t_ms` within each trace | `0.4000` | `0.5625` |
| Mismatch critical non-transcript streams across examples | `0.3375` | `0.6250` |
| Permute held-out target labels | `0.2131` | `0.7494` |

These are not extra baselines; they are sanity checks that the trained model is using the intended temporal and stream information, and that the evaluator collapses when labels are broken.

The Transformer hard checkpoint also has release-gated stream and label controls: stream mismatch drops TAA by `0.6417`, and label permutation drops TAA by `0.7673`. Timing scrambling is not required to drop the hard suite because the hard suite mostly depends on categorical state streams; the noisy suite is the timing-specific gate.

## Metrics

Scorecards should be machine-readable JSON and include at least:

- `temporal_aliasing_accuracy`
- `paired_separation_rate`
- `action_accuracy`
- `wait_vs_speak_accuracy`
- `false_interrupt_rate`
- `missed_interrupt_rate`
- `barge_in_recovery_time`
- `clarification_timing_score`
- `tool_weaving_score`
- `sequence_action_accuracy`
- `target_onset_latency_ms`
- `premature_action_rate`
- `premature_action_ms`
- `missed_target_rate`
- `barge_in_recovery_latency_ms`
- `tool_resume_latency_ms`
- `turn_based_baseline_delta`

## Scope Boundaries

- The substrate is symbolic, not real audio/video.
- The pilot importer uses scripted local events with measured timing; it proves an ingestion path, not natural audio/video competence.
- The result shows representation value in a controlled lab, not broad conversational intelligence.
- Alias-pair construction must be audited for leakage; task IDs, pair IDs, timestamps, event labels, and action labels must not enter transcript-only features.
- The hard suite primarily tests state-stream aliasing; the noisy suite adds counterbalanced timing-only cases and is the timing-ablation evidence.
- Trajectory metrics are computed from per-timestep predictions, and critical-decision metrics are retained for continuity.

## Launch Statement

nanoIM is a small public artifact for one idea: interaction models need representations that preserve time. It is tiny enough to read, deterministic enough to reproduce, and strict enough to reject transcript leakage.
