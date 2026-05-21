# RELATED_WORK_MAP

nanoIM sits between interaction-model research, full-duplex speech evaluation, streaming multimodal modeling, and agentic tool-use systems. Its purpose is narrower than all of those areas: prove a representation claim in a tiny, inspectable lab.

The public thesis is:

> Chat collapses time. nanoIM restores it.

nanoIM should not read as a generic chatbot, a frontier API wrapper, or a broad benchmark. It is a symbolic micro-turn substrate for testing temporal aliasing with paired examples, fair transcript-only baselines, and a small model trained from scratch without paid APIs.

The release contract is `NANOIM_FRONTIER_RELEASE_SPEC.md`; `SOURCE_MAP.md` maps that contract to the implementation, tests, scorecards, and public artifacts.

## Core Position

The central claim is formal:

```text
F(x1) = F(x2), but correct_action(x1) != correct_action(x2)
```

`F` flattens a time-aligned interaction stream into a final transcript. If two streams flatten to the same transcript but require different actions, a transcript-only policy cannot distinguish the pair from input alone. A micro-turn model can receive the missing variables: timing, silence, overlap, interruption, visual cues, policy boundaries, and async tool state.

This is the useful distinction from most adjacent work. The question is not whether symbolic traces replace real audio/video, or whether nanoIM competes with frontier realtime systems. The question is whether a minimal substrate can make the interaction bottleneck testable, reproducible, and visible.

## Thinking Machines Interaction Models

[Thinking Machines Lab's interaction-model post](https://thinkingmachines.ai/blog/interaction-models/) is the closest conceptual neighbor. It argues that turn-based interfaces flatten interaction into an ordered token sequence, while time-aware interaction models see continuous micro-turn streams where silence, overlap, interruption, audio, video, text, and model output coexist. It also separates a fast interaction model from an asynchronous background model for longer reasoning, tool use, browsing, and planning.

Direct mapping to nanoIM:

- `yield_detection`, `hesitation_handling`, `barge_in_recovery`, and `backchannel_timing` test the time-aware interaction claim in symbolic form.
- `visual_cue_trigger` tests whether non-text context can change the correct action while the final transcript remains identical.
- `async_tool_weaving` and `background_result_integration` test whether background work can be started, delayed, and surfaced without disrupting the live exchange.

Distinction: Thinking Machines targets native realtime multimodal collaboration. nanoIM targets a small, from-scratch, educational proof of the representation problem. It deliberately removes speech synthesis, ASR, video models, paid APIs, and frontier-model scale so the alias pairs and anti-leakage rules are inspectable.

## Full-Duplex Speech and Dialogue Benchmarks

[Full-Duplex-Bench](https://arxiv.org/abs/2503.04721) evaluates spoken dialogue models on interactive behaviors such as pause handling, backchanneling, turn-taking, and interruption management. Its value for nanoIM is the behavioral taxonomy: these are the kinds of actions that transcript-only evaluation tends to miss.

[Full-Duplex-Bench v1.5](https://arxiv.org/abs/2507.23159) focuses on overlap handling: user interruption, listener backchannels, side conversation, and ambient speech. Its categorical behavior and latency metrics motivate nanoIM metrics such as `false_interrupt_rate`, `missed_interrupt_rate`, and `barge_in_recovery_time`.

[FD-Bench](https://arxiv.org/abs/2507.19040) evaluates full-duplex spoken dialogue systems under interruptions, delays, and noisy conditions. It is useful evidence that interruption handling and robustness under disruption are active evaluation targets, not just product polish.

Distinction: these benchmarks evaluate deployed or pipeline-based speech systems, often with generated or recorded audio and model-specific latency. nanoIM instead generates formal paired symbolic traces where the flattened transcript is intentionally identical and the correct action changes. The scorecard should emphasize `temporal_aliasing_accuracy`, `paired_separation_rate`, and `turn_based_baseline_delta`, not broad speech naturalness.

## Talking Turns and Turn-Taking Evaluation

[Talking Turns](https://machinelearning.apple.com/research/talking-turns) studies whether audio foundation models can understand, predict, and perform turn-taking events. It highlights failures directly relevant to nanoIM: speaking at the wrong time, interrupting too aggressively, producing too much overlap, leaving long silences, and rarely backchanneling.

Distinction: Talking Turns evaluates audio foundation models and spoken dialogue systems with supervised turn-taking judges and human conversation signals. nanoIM converts the same class of timing problems into a controlled micro-turn lab with exact alias pairs, deterministic generators, anti-leakage tests, and from-scratch training.

Paper implication: cite Talking Turns as evidence that timing failures are measurable and common, but do not claim nanoIM solves natural audio turn-taking. nanoIM only shows that the missing temporal variables can matter even in a tiny symbolic world.

## Overlap, Interruption, and Backchannel Handling

The overlap literature treats simultaneous speech as signal rather than noise. nanoIM should preserve that framing but keep the task families concrete:

- `barge_in_recovery`: the model is speaking and the user interrupts with a correction; the correct action is `STOP_SPEAKING` before repair.
- `backchannel_timing`: the user owns the floor; the correct action may be `BACKCHANNEL`, not a full answer.
- `yield_detection` and `hesitation_handling`: the same words can be a completed turn or an unfinished thought depending on silence and hesitation timing.
- `clarification_timing`: the model should ask after yield, not during the user's partial utterance and not after acting.

nanoIM's contribution is the paired construction. The final transcript can be the same while overlap timing changes the correct action. That turns "turn-taking is hard" into a small empirical impossibility test for transcript-only inputs.

## Streaming Multimodal Models

[Moshi](https://arxiv.org/abs/2410.00037) is a speech-text foundation model and full-duplex dialogue framework. It moves away from cascaded VAD/ASR/LLM/TTS systems and models user speech and model speech as parallel streams, avoiding explicit speaker-turn segmentation.

[Qwen2.5-Omni](https://arxiv.org/abs/2503.20215) is an end-to-end multimodal model for text, images, audio, and video that generates text and speech in a streaming manner. Its time-aligned multimodal position encoding and Thinker-Talker architecture show that temporal alignment becomes an architectural concern once modalities are streamed rather than batched into text.

Distinction: nanoIM should not imply it is a miniature Moshi or Qwen-Omni. It has no speech codec, no audio tokens, no ASR, no TTS, no visual encoder, and no large pretrained backbone. Its micro-turn fields are symbolic by design so leakage, ablations, and alias-pair construction are easy to audit.

## Async Tool Use and Agent Steering

Realtime interaction is not only about speech timing. A useful assistant may need to call a tool, wait for a result, continue listening, handle a correction, respect an approval boundary, and decide when to surface the background result.

nanoIM models this with explicit streams:

- `background_event`: `tool_started`, `tool_result`, `search_result`, `plan_update`.
- `policy_event`: `approval_required`, `budget_changed`, `permission_revoked`.
- `target_action`: `CALL_TOOL`, `REQUEST_APPROVAL`, `RESUME_WITH_RESULT`, or a conversational timing action such as `WAIT`.

Distinction: nanoIM is not an agent framework. It should not benchmark browsing quality, planning depth, or tool correctness. It should test whether the interaction state changes when a tool or policy event arrives at a particular micro-turn, even when the transcript baseline sees the same final text.

## What To Borrow

- From interaction-model work: the language of time-aligned micro-turns, continuous exchange, co-presence, simultaneity, and asynchronous background work.
- From full-duplex benchmarks: task families and latency-style metrics for pause handling, backchanneling, interruption, overlap, and robustness.
- From turn-taking evaluation: the claim that "when to speak" is a separate capability from "what to say."
- From streaming multimodal systems: the need to preserve alignment across streams instead of collapsing everything into post-hoc text.
- From agent systems: background work and approval boundaries as interaction events, not hidden implementation details.

## What Not To Claim

- Do not claim nanoIM evaluates real speech quality, prosody, ASR robustness, or multimodal perception.
- Do not claim frontier-model parity.
- Do not claim transcript-only systems are always bad; claim they are structurally blind on balanced alias pairs where `F(x1) = F(x2)` and labels differ.
- Do not imply timestamps, task IDs, pair IDs, event labels, or action labels are available to the transcript baseline.
- Do not present synthetic success as general conversational intelligence.

## Why nanoIM Is Distinct

- Tiny and from scratch: runnable on a laptop, no paid APIs, no hidden frontier model.
- Symbolic micro-turn substrate: every timing, visual, background, and policy feature can be inspected.
- Formal temporal-aliasing pairs: identical flattened transcript, different correct action.
- Fair transcript baseline: the baseline only sees flattened text and cannot receive timestamps, pair IDs, task IDs, event labels, or action labels.
- Native micro-turn model: trained on the time-aligned stream, not wrapped around a general chat model.
- Empirical but modest: the target is a representation result, especially `turn_based_baseline_delta`, not a claim of natural dialogue competence.
- Visual proof: paired timelines should let a reader see why the transcript collapsed two different interactions into one.

## Suggested Paper Placement

Use this map to keep the related-work section short:

1. Start with interaction models as the conceptual frame.
2. Use full-duplex and turn-taking benchmarks to show the behavior class is real.
3. Mention streaming multimodal systems as scaled architectural neighbors.
4. Close with the gap: those works evaluate or build large realtime systems; nanoIM isolates the representation bottleneck with formal symbolic alias pairs and a from-scratch model.

The paper's related-work section should end by restating the narrow contribution:

> nanoIM does not propose a new speech model. It provides a minimal empirical testbed for whether time-aligned micro-turn inputs can solve paired interaction cases that a final-transcript representation provably aliases.

## Primary Sources Checked

- Thinking Machines Lab, [Interaction Models: A Scalable Approach to Human-AI Collaboration](https://thinkingmachines.ai/blog/interaction-models/).
- Lin et al., [Full-Duplex-Bench](https://arxiv.org/abs/2503.04721).
- Lin et al., [Full-Duplex-Bench v1.5](https://arxiv.org/abs/2507.23159).
- Peng et al., [FD-Bench](https://arxiv.org/abs/2507.19040).
- Arora et al., [Talking Turns](https://machinelearning.apple.com/research/talking-turns).
- Defossez et al., [Moshi](https://arxiv.org/abs/2410.00037).
- Xu et al., [Qwen2.5-Omni](https://arxiv.org/abs/2503.20215).
