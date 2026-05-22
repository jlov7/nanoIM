# The Interaction Bottleneck: Temporal Aliasing in Turn-Based Chat

## Abstract

Turn-based chat is a lossy interface for real-time collaboration. It collapses timing, silence, hesitation, overlap, visual context, policy boundaries, and asynchronous background events into a final transcript. nanoIM studies a narrow consequence of that collapse: temporal aliasing. Two interaction streams can produce the same transcript while requiring different model actions. A transcript-only policy cannot distinguish such a pair without leaked side information; a micro-turn policy can, if the decisive variables remain in the input. In the hard symbolic suite, transcript majority reaches `0.30` temporal-aliasing accuracy, transcript naive Bayes reaches `0.467`, the oracle transcript-only upper bound is `0.50`, and a tiny micro-turn GRU trained from scratch reaches `0.956 +/- 0.0079` over three seeds. A tiny causal Transformer trained from scratch on the same representation reaches `0.95` on the hard seed-7 split. In the counterbalanced noisy suite, the GRU reaches `0.946 +/- 0.0128`, while removing timing drops to `0.650`; destructive controls drop by `0.5625` under timing scrambling, `0.6250` under stream mismatch, and `0.7494` under label permutation. The result demonstrates a representation gap in a controlled symbolic lab.

## 1. Introduction

Most deployed assistants expose interaction through a request/response transcript. That interface is useful, but it is not the interaction itself. Real collaboration includes when a user pauses, whether the user is still speaking, whether the assistant is being interrupted, whether a visual cue changed the task, whether a tool result arrived during speech, and whether a policy boundary requires approval before action.

nanoIM asks whether a tiny system can demonstrate this representational bottleneck cleanly. The goal is not to build a production dialogue model or wrap a frontier API. The goal is to create an inspectable lab where temporal variables are preserved, controlled, ablated, and evaluated.

The project thesis is:

```text
Chat collapses time. nanoIM restores it.
```

The target empirical claim is intentionally precise: a tiny model trained from scratch on native micro-turn inputs can learn micro-turn behaviors that transcript-only baselines cannot distinguish under temporal aliasing.

## 2. Temporal Aliasing

Let an interaction stream be:

```text
x = (s_1, s_2, ..., s_T)
```

Each micro-turn `s_t` contains text deltas plus non-transcript state: timing, audio state, model state, visual events, background tool events, and policy events.

Define a flattening function:

```text
F: X -> Z
```

`F` maps a stream to its final transcript by concatenating visible text and discarding timing and non-text channels.

Define the correct policy target:

```text
y: X -> A
```

where `A` is the action set, such as `WAIT`, `BACKCHANNEL`, `SPEAK`, `STOP_SPEAKING`, `ASK_CLARIFICATION`, `CALL_TOOL`, `REQUEST_APPROVAL`, or `RESUME_WITH_RESULT`.

An alias pair is a pair of streams `(x_a, x_b)` such that:

```text
F(x_a) = F(x_b)
y(x_a) != y(x_b)
```

Any deterministic transcript-only policy `g: Z -> A` must emit the same action for both members because it receives the same `z = F(x_a) = F(x_b)`. Since the labels differ, the policy can be correct on at most one member of the pair. With balanced two-member alias pairs, transcript-only accuracy is bounded by 50% within each pair unless side information leaks into the input.

## 3. Related Work

Interaction-model work argues that real-time AI systems should participate in continuous exchange rather than only alternating text turns. nanoIM takes that direction but reduces it to a tiny symbolic substrate so the representational question is inspectable.

Full-duplex speech and dialogue benchmarks evaluate pause handling, overlap, interruptions, and backchannels in real or generated audio settings. nanoIM is narrower: it does not evaluate speech quality or full conversational ability. It creates paired symbolic traces where the final transcript is deliberately identical and the missing temporal variables determine the target action.

Turn-taking research, including work on audio foundation models, studies when systems should speak, wait, or backchannel. nanoIM borrows that behavioral focus but keeps the first release from-scratch and small enough to audit.

Streaming multimodal and agentic systems add visual context, background tool use, and policy boundaries to live interaction. nanoIM represents those factors as explicit symbolic streams, then tests whether removing them harms the behaviors they determine.

## 4. Dataset and Task Families

Each example is a sequence of micro-turns, approximately 200 ms per timestep in the symbolic first release. A timestep can contain:

```json
{
  "t_ms": 1200,
  "dt_ms": 200,
  "user_audio_state": "speaking",
  "user_text_delta": "token_or_empty",
  "model_audio_state": "silent",
  "visual_event": "none",
  "background_event": "none",
  "policy_event": "none",
  "target_action": "WAIT"
}
```

Example-level metadata includes `example_id`, `pair_id`, `task_family`, `alias_group_id`, `flattened_transcript`, and `split`. That metadata must not be included in transcript-only features.

The required task families are:

1. Yield detection
2. Hesitation handling
3. Barge-in recovery
4. User self-correction
5. Backchannel timing
6. Clarification timing
7. Visual cue trigger
8. Approval interruption
9. Async tool weaving
10. Background result integration

Each family should include alias pairs where the transcript is identical but the micro-turn state changes the correct action.

## 5. Models and Baselines

### Transcript-Only Baselines

Input: flattened transcript only.

Purpose: show the structural limit. nanoIM reports transcript majority, transcript naive Bayes, and an oracle transcript-only upper bound over the scored split. None receive pair IDs, timestamps, event labels, task-family labels, or action labels. The oracle bound may choose the best single action for an identical transcript, but it still cannot separate both members of a balanced alias pair.

### Rule Harness

Input: symbolic micro-turn features.

Purpose: establish what simple handcrafted timing rules can solve. This baseline helps distinguish learned representation value from obvious thresholding.

### MicroTurn Tiny

Input: full micro-turn stream.

Purpose: train a small model from scratch on the native representation. The implementation uses a compact PyTorch GRU over per-timestep categorical stream embeddings, token-delta embeddings, and normalized time fields. It supervises both the critical action and the per-timestep action trajectory. The target labels are supervision only; transcript baselines never receive them as input. The model is CPU-runnable, deterministic by seed, and small enough to inspect; the local run used MPS acceleration on an Apple M4 Max MacBook Pro with 48 GB RAM.

### MicroTurn Tiny Transformer

Input: the same full micro-turn stream.

Purpose: check that the result is not tied to one recurrent implementation. The Transformer uses the same field embeddings, text-delta embedding, normalized time fields, causal attention mask, and per-timestep action head. It is still small and from scratch; it is not a pretrained language model.

## 6. Metrics

The scorecard should report:

- `temporal_aliasing_accuracy`: accuracy on examples drawn from identical-transcript alias pairs.
- `paired_separation_rate`: fraction of pairs where both members are classified correctly.
- `action_accuracy`: overall critical-decision accuracy.
- `wait_vs_speak_accuracy`: confusion-sensitive score for waiting vs speaking.
- `false_interrupt_rate`: model interrupts or speaks when it should not.
- `missed_interrupt_rate`: model fails to stop or yield under interruption.
- `barge_in_recovery_time`: milliseconds until correct recovery after interruption.
- `clarification_timing_score`: asks after yield but before premature action.
- `tool_weaving_score`: starts tools, waits, and resumes at appropriate times.
- `sequence_action_accuracy`: exact per-timestep action accuracy.
- `target_onset_latency_ms`: delay from first non-`WAIT` target timestep to the first matching prediction.
- `premature_action_rate`: fraction of examples with actionful predictions before target onset.
- `premature_action_ms`: mean early margin for the first premature action.
- `missed_target_rate`: fraction of actionful target onsets never matched after onset.
- `barge_in_recovery_latency_ms`: first `STOP_SPEAKING` after interruption onset.
- `tool_resume_latency_ms`: first `RESUME_WITH_RESULT` after result-resume onset.
- `turn_based_baseline_delta`: micro-turn score minus transcript-only score.

Machine-readable scorecards should include run metadata, metrics, by-family breakdowns, by-split breakdowns, and failure examples.

## 7. Experiments

The minimum experiment is:

1. Generate a `mini` suite with balanced alias pairs.
2. Verify paired examples have identical flattened transcripts and different targets.
3. Train transcript-only, rule-harness, and micro-turn policies on the same split policy.
4. Evaluate on held-out alias pairs.
5. Save scorecards under `reports/`.
6. Render representative success and failure pairs as HTML timelines.

Measured outcome on the deterministic hard suite, held-out `test` split:

| Model | Temporal aliasing accuracy | Paired separation rate | Action accuracy | Delta vs transcript |
| --- | ---: | ---: | ---: | ---: |
| Transcript majority | `0.30` | `0.00` | `0.30` | `0.00` |
| Transcript naive Bayes | `0.467` | `0.00` | `0.467` | `+0.167` |
| Transcript oracle upper bound | `0.50` | `0.00` | `0.50` | `+0.20` |
| Rule harness | `0.75` | `0.50` | `0.75` | `+0.45` |
| MicroTurn Tiny GRU, seed 7 | `0.95` | `0.90` | `0.95` | `+0.65` |
| MicroTurn Tiny GRU, seeds 3/7/11 | `0.956 +/- 0.0079` | `0.911 +/- 0.0157` | `0.956 +/- 0.0079` | `+0.656 +/- 0.0079` |
| MicroTurn Tiny Transformer, seed 7 | `0.95` | `0.90` | `0.95` | `+0.65` |

The key structural result is paired separation: all transcript-only policies remain at `0.00` because both members of each pair share the same transcript feature. The model does not merely beat a weak majority baseline; it exceeds the transcript-only oracle bound by about `+0.456` mean temporal-aliasing accuracy over three seeds.

The rule harness is intentionally simple and reaches `0.75`, so the hard suite no longer reduces to the hand-written rules.

Measured outcome on the counterbalanced noisy suite, held-out `test` split:

| Model | Temporal aliasing accuracy | Paired separation rate | Delta vs transcript oracle |
| --- | ---: | ---: | ---: |
| Transcript majority | `0.40` | `0.00` | `-0.10` |
| Transcript naive Bayes | `0.4625` | `0.00` | `-0.0375` |
| Transcript oracle upper bound | `0.50` | `0.00` | `0.00` |
| Rule harness | `0.65` | `0.30` | `+0.15` |
| MicroTurn Tiny GRU, seed 7 | `0.9625` | `0.925` | `+0.4625` |
| MicroTurn Tiny GRU, seeds 3/7/11 | `0.946 +/- 0.0128` | `0.892 +/- 0.0257` | `+0.446 +/- 0.0128` |

The seed-7 micro-turn sequence action accuracy is `0.995`; the multi-seed mean is `0.994 +/- 0.0012`. The noisy suite adds timing-only alias pairs and counterbalanced decoy events. A release gate audits the noisy suite for alias validity, critical-turn categorical shortcut purity, and timing reliance. The worst single critical categorical value has purity `0.667`, below the release threshold; removing timing drops noisy-suite temporal-aliasing accuracy to `0.650`, which is the intended timing-sensitive failure mode.

Pilot importer evidence is deliberately scoped. `data/pilot_events.jsonl` contains 9 scripted local events with measured wall-clock timing, and `data/pilot.jsonl` maps them into 2 alias pairs. The pilot rule harness reaches TAA `1.00`; the hard-suite checkpoint reaches TAA `0.50` on those examples, which is a reminder that this first release has not solved out-of-distribution real-event generalization.

## 8. Ablations

Required ablations:

- Micro-turn model without timing fields.
- Micro-turn model without visual stream.
- Micro-turn model without background/tool stream.
- Transcript-only baseline with no timing or event labels.
- Rule baseline with fixed thresholds.
- Smaller hidden size.
- Train split vs held-out template split.

The important ablation is not whether every stream helps every task. It is whether removing the stream that determines a family harms that family. For example, removing visual events should matter most for visual cue tasks, and removing background events should matter most for async result integration.

Measured hard-suite retraining ablations:

| Variant | Temporal aliasing accuracy | Paired separation | Interpretation |
| --- | ---: | ---: | --- |
| Full | `0.956 +/- 0.0079` | `0.911 +/- 0.0157` | all streams |
| Small model | `0.950 +/- 0.0000` | `0.900 +/- 0.0000` | halved capacity remains sufficient for the hard suite |
| No audio | `0.811 +/- 0.0157` | `0.622 +/- 0.0314` | user-floor state is central |
| No visual | `0.897 +/- 0.0039` | `0.794 +/- 0.0079` | visual cues matter for clarification cases |
| No background | `0.853 +/- 0.0039` | `0.706 +/- 0.0079` | background/tool stream matters for weaving |
| No policy | `0.900 +/- 0.0118` | `0.800 +/- 0.0236` | policy boundaries matter for approval/tool cases |
| No timing | `0.950 +/- 0.0000` | `0.900 +/- 0.0000` | hard suite mostly uses categorical state streams |

Measured noisy-suite retraining ablations:

| Variant | Temporal aliasing accuracy | Paired separation | Interpretation |
| --- | ---: | ---: | --- |
| Full | `0.946 +/- 0.0128` | `0.892 +/- 0.0257` | all streams |
| No timing | `0.650 +/- 0.0000` | `0.300 +/- 0.0000` | timing-only alias pairs |
| No background | `0.792 +/- 0.0666` | `0.583 +/- 0.1332` | tool/result stream |
| No policy | `0.869 +/- 0.0270` | `0.737 +/- 0.0540` | approval boundaries |
| No visual | `0.887 +/- 0.0222` | `0.775 +/- 0.0445` | visual cue trigger |

Adversarial negative controls:

| Control | Temporal aliasing accuracy | Drop from base | Interpretation |
| --- | ---: | ---: | --- |
| Base noisy seed-7 checkpoint | `0.9625` | n/a | intended signal intact |
| Timing scrambled | `0.4000` | `0.5625` | temporal order broken |
| Critical streams mismatched | `0.3375` | `0.6250` | decisive non-transcript state broken |
| Held-out labels permuted | `0.2131` | `0.7494` | evaluator collapses under invalid labels |

Transformer hard controls gate the architecture extension separately: critical stream mismatch drops TAA by `0.6417`, and held-out label permutation drops TAA by `0.7673`. Timing scrambling is not required to harm the hard suite, because the hard suite primarily uses categorical state streams; timing sensitivity is tested by the noisy no-timing ablation and noisy timing-scramble control.

## 9. Qualitative Examples

The timeline renderer is the qualitative artifact. It should show:

- two paired examples side by side;
- the shared flattened transcript;
- user audio state, text deltas, model state, visual events, background events, and policy events by micro-turn;
- target action vs prediction;
- transcript-baseline prediction where available;
- highlighted row-level errors;
- timing annotations.

A good timeline should make the aliasing problem obvious before the reader looks at aggregate metrics.

## 10. Limitations

The release is symbolic. It cannot claim speech recognition, speech synthesis, real video understanding, or broad conversational competence.

The data generator can accidentally make the task too easy if labels leak through textual markers, task IDs, timestamps, or event names visible to transcript-only models. Anti-leakage tests are therefore part of the scientific claim, not auxiliary engineering.

A positive result would show that preserving micro-turn variables helps in a controlled lab. It would not show that a tiny model is a replacement for large real-time multimodal systems.

The hard suite primarily tests state-stream aliasing. The noisy suite adds timing-only alias pairs and is the release evidence that timestamp values can be decisive under controlled construction.

A scripted local pilot trace is not real-world validation. It only shows that raw event rows with measured timing can be converted into nanoIM examples and audited for alias-pair shape.

A negative result is possible. If the micro-turn model does not beat transcript-only baselines, the project should inspect label consistency, feature sufficiency, split leakage, model capacity, and training stability, then report the result honestly.

## 11. Reproducibility Checklist

- [x] Data generation command is documented and deterministic by seed.
- [x] Train/eval split policy is documented.
- [x] Transcript-only features are inspectable in `nanoim/features.py`.
- [x] Anti-leakage tests cover pair IDs, task IDs, timestamps, event labels, and target labels.
- [x] Training configs are committed in `configs/tiny.yaml`, `configs/hard.yaml`, `configs/noisy.yaml`, and `configs/transformer_hard.yaml`.
- [x] Pilot event import is committed in `nanoim/data/pilot.py`, with raw events in `data/pilot_events.jsonl`.
- [x] Adversarial controls are committed in `nanoim/controls.py` and gated by `reports/adversarial_controls.json`.
- [x] Scorecards are saved as JSON under `reports/`.
- [x] Failure examples are preserved in scorecards.
- [x] Timeline HTML artifacts are reproducible from `reports/example_trace.jsonl`.
- [x] Hardware and Python/PyTorch versions are recorded in `GOAL_RUN_LOG.md`.
- [x] Dataset card, model card, schema guide, reviewer guide, license, and citation metadata are committed.
- [x] Canonical artifact hashes are saved in `reports/reproducibility.json`.
- [x] Release gates are saved in `reports/release_verification.json`.
- [x] Public artifact audit is saved in `reports/audit_release.json`.
- [x] Release grade is saved in `reports/release_grade.json`.
- [x] Symbolic release judgement is saved in `reports/frontier_judgement.json` and `reports/frontier_judgement.md`.
- [x] Claims in README and paper match scorecard evidence.

Reproduction environment for the recorded run: Python 3.12.10, PyTorch 2.12.0, macOS 26.5, Apple M4 Max, 48 GB RAM, MPS available.

## 12. Conclusion

nanoIM is a small testbed for a simple representational claim. If two streams flatten to the same transcript but require different actions, the transcript is not enough. The hard and noisy suite results support that claim with paired symbolic traces, stronger transcript-only baselines, a rule harness that is no longer perfect, tiny GRU and Transformer micro-turn models trained from scratch, per-timestep trajectory metrics, multi-seed ablations, adversarial controls, reproducible scorecards, release gates, artifact hashes, and visual timelines.
