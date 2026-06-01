# The Interaction Bottleneck: Temporal Aliasing in Turn-Based Chat

## Abstract

Turn-based chat is a lossy interface for real-time collaboration. It collapses timing, silence, hesitation, overlap, visual context, policy boundaries, and asynchronous background events into a final transcript. nanoIM studies a narrow consequence of that collapse: temporal aliasing. Two interaction streams can produce the same transcript while requiring different model actions. A transcript-only policy cannot distinguish such a pair without leaked side information; a micro-turn policy can, if the decisive variables remain in the input. In the hard symbolic suite, transcript majority reaches `0.30` temporal-aliasing accuracy, transcript naive Bayes reaches `0.467`, the oracle transcript-only upper bound is `0.50`, and a tiny micro-turn GRU trained from scratch reaches `1.000 +/- 0.0000` over three seeds. A tiny causal Transformer trained from scratch on the same representation reaches `1.000` on the hard seed-7 split. In the counterbalanced noisy suite, the GRU reaches `1.000 +/- 0.0000`, while removing timing drops to `0.650`; destructive controls drop by `0.6000` under timing scrambling, `0.6813` under stream mismatch, and `0.8033` under label permutation. The result demonstrates a representation gap in a controlled symbolic lab.

## 1. Introduction

Most deployed assistants expose interaction through a request/response transcript. That interface is useful, but it is not the interaction itself. Real collaboration depends on pauses, interruptions, mid-utterance tool results, and approval boundaries — none of which a flattened transcript records.

nanoIM asks whether a tiny system can demonstrate this representational bottleneck cleanly. The goal is not to build a production dialogue model or wrap a frontier API. The goal is to create an inspectable lab where temporal variables are preserved, controlled, ablated, and evaluated.

The project thesis is:

```text
flatten(trace_a) == flatten(trace_b)
target_action(trace_a) != target_action(trace_b)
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

## 6. Input-field importance (inference-time occlusion)

To probe what the trained model actually uses, the committed full-suite hard checkpoints (GRU and Transformer, seed 7) are evaluated on the hard-suite test split with each input field blanked at inference time. Same trained weights, no retraining. The ranking is consistent across architectures: `user_audio_state` is the most load-bearing field (GRU TAA drop -0.350, Transformer -0.400), followed by `visual_event`, `background_event`, then the timing fields, `model_audio_state`, and `policy_event` at roughly equal influence. Full table in `reports/occlusion_analysis.json`.

## 7. Metrics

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

## 8. Experiments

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
| Rule harness (stream-aware) | `1.00` | `1.00` | `1.00` | `+0.70` |
| Field-lookup table (stream-aware) | `1.00` | `1.00` | `1.00` | `+0.70` |
| MicroTurn Tiny GRU, seed 7 | `1.00` | `1.00` | `1.00` | `+0.70` |
| MicroTurn Tiny GRU, seeds 3/7/11 | `1.000 +/- 0.0000` | `1.000 +/- 0.0000` | `1.000 +/- 0.0000` | `+0.700 +/- 0.0000` |
| MicroTurn Tiny Transformer, seed 7 | `1.00` | `1.00` | `1.00` | `+0.70` |

The key structural result is paired separation: all transcript-only policies remain at `0.00` because both members of each pair share the same transcript feature. The transcript-only oracle is bounded at `0.50` by construction; every stream-aware policy clears it by `+0.500` mean temporal-aliasing accuracy over three seeds.

The hardened rule harness and a memorized field-lookup table both reach `1.00` on the hard suite. That is the point: once a policy receives the micro-turn streams, the task is solvable by rules, a lookup table, or a learned model alike. The result is about the transcript representation's `0.50` ceiling, not about the neural model being uniquely capable. The learned model is an existence proof that the signal is learnable from scratch.

Measured outcome on the counterbalanced noisy suite, held-out `test` split:

| Model | Temporal aliasing accuracy | Paired separation rate | Delta vs transcript oracle |
| --- | ---: | ---: | ---: |
| Transcript majority | `0.40` | `0.00` | `-0.10` |
| Transcript naive Bayes | `0.4625` | `0.00` | `-0.0375` |
| Transcript oracle upper bound | `0.50` | `0.00` | `0.00` |
| Rule harness (stream-aware) | `1.000` | `1.000` | `+0.500` |
| Field-lookup table (stream-aware) | `1.000` | `1.000` | `+0.500` |
| MicroTurn Tiny GRU, seed 7 | `1.000` | `1.000` | `+0.500` |
| MicroTurn Tiny GRU, seeds 3/7/11 | `1.000 +/- 0.0000` | `1.000 +/- 0.0000` | `+0.500 +/- 0.0000` |

The seed-7 micro-turn sequence action accuracy is `0.9992`; the multi-seed mean is `0.9997 +/- 0.0004`. The noisy suite adds timing-only alias pairs and counterbalanced decoy events. A release gate audits the noisy suite for alias validity, critical-turn categorical shortcut purity, and timing reliance. The worst single critical categorical value has purity `0.667`, below the release threshold; removing timing drops noisy-suite temporal-aliasing accuracy to `0.650`, which is the intended timing-sensitive failure mode.

Pilot importer evidence is deliberately scoped. `data/pilot_events.jsonl` contains 9 scripted local events with measured wall-clock timing, and `data/pilot.jsonl` maps them into 2 alias pairs. The pilot rule harness reaches TAA `1.00`; the hard-suite checkpoint reaches TAA `0.50` on those examples, which is a reminder that this first release has not solved out-of-distribution real-event generalization.

## 9. Ablations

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
| Full | `1.000 +/- 0.0000` | `1.000 +/- 0.0000` | all streams |
| Small model | `0.983 +/- 0.0236` | `0.967 +/- 0.0471` | halved capacity remains sufficient for the hard suite |
| No audio | `0.847 +/- 0.0039` | `0.694 +/- 0.0079` | user-floor state is central |
| No visual | `0.942 +/- 0.0068` | `0.883 +/- 0.0136` | visual cues matter for clarification cases |
| No background | `0.894 +/- 0.0039` | `0.789 +/- 0.0079` | background/tool stream matters for weaving |
| No policy | `0.939 +/- 0.0079` | `0.878 +/- 0.0157` | policy boundaries matter for approval/tool cases |
| No timing | `0.950 +/- 0.0000` | `0.900 +/- 0.0000` | hard suite mostly uses categorical state streams |

Measured noisy-suite retraining ablations:

| Variant | Temporal aliasing accuracy | Paired separation | Interpretation |
| --- | ---: | ---: | --- |
| Full | `1.000 +/- 0.0000` | `1.000 +/- 0.0000` | all streams |
| No timing | `0.650 +/- 0.0000` | `0.300 +/- 0.0000` | timing-only alias pairs |
| No background | `0.935 +/- 0.0078` | `0.871 +/- 0.0156` | tool/result stream |
| No policy | `0.950 +/- 0.0000` | `0.900 +/- 0.0000` | approval boundaries |
| No visual | `0.944 +/- 0.0051` | `0.887 +/- 0.0102` | visual cue trigger |

Adversarial negative controls:

| Control | Temporal aliasing accuracy | Drop from base | Interpretation |
| --- | ---: | ---: | --- |
| Base noisy seed-7 checkpoint | `1.0000` | n/a | intended signal intact |
| Timing scrambled | `0.4000` | `0.6000` | temporal order broken |
| Critical streams mismatched | `0.3188` | `0.6813` | decisive non-transcript state broken |
| Held-out labels permuted | `0.1967` | `0.8033` | evaluator collapses under invalid labels |

Transformer hard controls gate the architecture extension separately: critical stream mismatch drops TAA by `0.6750`, and held-out label permutation drops TAA by `0.8462`. Timing scrambling is not required to harm the hard suite, because the hard suite primarily uses categorical state streams; timing sensitivity is tested by the noisy no-timing ablation and noisy timing-scramble control.

## 10. Qualitative Examples

The timeline renderer is the qualitative artifact. It should show:

- two paired examples side by side;
- the shared flattened transcript;
- user audio state, text deltas, model state, visual events, background events, and policy events by micro-turn;
- target action vs prediction;
- transcript-baseline prediction where available;
- highlighted row-level errors;
- timing annotations.

A good timeline should make the aliasing problem obvious before the reader looks at aggregate metrics.

## 11. Limitations

The release is symbolic. It cannot claim speech recognition, speech synthesis, real video understanding, or broad conversational competence.

The data generator can accidentally make the task too easy if labels leak through textual markers, task IDs, timestamps, or event names visible to transcript-only models. Anti-leakage tests are therefore part of the scientific claim, not auxiliary engineering.

A positive result would show that preserving micro-turn variables helps in a controlled lab. It would not show that a tiny model is a replacement for large real-time multimodal systems.

The hard suite primarily tests state-stream aliasing. The noisy suite adds timing-only alias pairs and is the release evidence that timestamp values can be decisive under controlled construction.

A scripted local pilot trace is not real-world validation. It only shows that raw event rows with measured timing can be converted into nanoIM examples and audited for alias-pair shape.

A negative result is possible. If the micro-turn model does not beat transcript-only baselines, the project should inspect label consistency, feature sufficiency, split leakage, model capacity, and training stability, then report the result honestly.

## 12. Reproducibility Checklist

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
- [x] Dataset card, model card, schema guide, reviewer guide, license, and citation metadata are committed.
- [x] Canonical artifact hashes are saved in `reports/reproducibility.json`.
- [x] The scientific result contract is checked by `reports/release_verification.json`.
- [x] Claims in README and paper match scorecard evidence.

Reproduction environment for the recorded run: Python 3.12.10, PyTorch 2.12.0, macOS 26.5, Apple M4 Max, 48 GB RAM, MPS available.

## 13. Conclusion

nanoIM is a small testbed for a simple representational claim. If two streams flatten to the same transcript but require different actions, the transcript is not enough. The hard and noisy suite results support that claim with paired symbolic traces, stronger transcript-only baselines, a stream-aware rule harness and field-lookup table that both reach `1.00`, tiny GRU and Transformer micro-turn models trained from scratch, per-timestep trajectory metrics, multi-seed ablations, adversarial controls, reproducible scorecards, a release-verification contract, artifact hashes, and visual timelines.
