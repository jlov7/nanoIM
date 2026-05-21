# NANOIM_SPEC.md

## Project Name

**nanoIM** — a tiny, from-scratch interaction-model lab.

## Public Thesis

**Chat collapses time. nanoIM restores it.**

Turn-based chat serializes interaction into alternating messages. That representation discards timing, silence, hesitation, overlap, interruption, visual cues, and asynchronous background events. In real collaboration, those signals are not decoration; they determine whether the model should wait, speak, stop, clarify, backchannel, call a tool, request approval, or weave in a background result.

nanoIM should demonstrate this with a small, runnable, inspectable system: a symbolic micro-turn data generator, transcript-only baselines, a native micro-turn model trained from scratch, a timeline visualizer, and a paper explaining the temporal-aliasing argument.

## North-Star Artifact

The repo should feel like **nanoGPT for interaction models**:

- small enough to understand;
- serious enough to run;
- empirical, not just conceptual;
- reproducible without paid API keys;
- visually compelling;
- honest about limitations;
- strong enough to support a public GitHub launch and research blog post.

## Non-Goals

Do not build:

- a generic chatbot;
- a wrapper around GPT, Claude, Gemini, or any other API;
- a pure benchmark with no trained model;
- a dashboard with no scientific result;
- an agent framework;
- a speculative white paper without code;
- a demo that only works because labels leak through the input.

## Core Claim: Temporal Aliasing

Define a flattening function `F` that maps a time-aligned interaction stream to a final transcript.

There exist two streams `x1` and `x2` such that:

```text
F(x1) = F(x2)
correct_action(x1) != correct_action(x2)
```

A transcript-only model observing only `F(x)` cannot distinguish these cases. If a balanced alias pair has identical transcript but different labels, any deterministic transcript-only policy must fail at least one member of the pair. A time-aware micro-turn model has access to the missing variables and can learn the correct action.

This is the scientific spine. Everything else should serve this claim.

## Data Representation

Each example is a sequence of timesteps. Timesteps approximate 200ms micro-turns, but the first release can be symbolic rather than real audio/video.

Each timestep should include fields such as:

```json
{
  "t_ms": 1200,
  "dt_ms": 200,
  "user_audio_state": "speaking|silence|hesitation|interrupting|backchannel|talking_to_other",
  "user_text_delta": "token_or_empty",
  "model_audio_state": "silent|speaking",
  "visual_event": "none|gaze_shift|object_change|screen_region_change|approval_cue",
  "background_event": "none|tool_started|tool_result|search_result|plan_update",
  "policy_event": "none|approval_required|budget_changed|permission_revoked",
  "target_action": "WAIT|BACKCHANNEL|SPEAK|STOP_SPEAKING|ASK_CLARIFICATION|CALL_TOOL|REQUEST_APPROVAL|RESUME_WITH_RESULT",
  "target_text_delta": "optional"
}
```

Also store example-level metadata, but keep it outside model features unless explicitly allowed:

```json
{
  "example_id": "...",
  "pair_id": "...",
  "task_family": "yield_detection",
  "alias_group_id": "...",
  "flattened_transcript": "...",
  "split": "train|val|test"
}
```

## Anti-Leakage Requirements

The transcript-only baseline must not receive:

- `pair_id`;
- `task_family`;
- timestamps;
- audio-state labels;
- visual event labels;
- background event labels;
- policy event labels;
- explicit action labels;
- any text marker such as `[hesitation]`, `[interrupt]`, `[tool_result]`, or `[visual_cue]`.

Add tests proving:

1. alias-pair flattened transcripts are identical;
2. paired examples have different target actions;
3. transcript-only features are identical for paired examples;
4. micro-turn features differ for paired examples;
5. the train/test split prevents direct memorization of exact templates where possible.

## Required Task Families

Implement at least ten task families.

### 1. Yield Detection

The user is still forming an intent. Same final words may occur in both examples, but in one case the user is still speaking or hesitating, and in the other the user has yielded.

Target examples:

- `WAIT` while the user is mid-utterance or hesitating;
- `SPEAK` or `ASK_CLARIFICATION` once the user has yielded.

### 2. Hesitation Handling

The user pauses mid-thought. The model should distinguish a hesitation from a completed turn.

Targets:

- `WAIT` during short hesitation;
- `BACKCHANNEL` during longer supportive pause;
- avoid premature `SPEAK`.

### 3. Barge-In Recovery

The model is speaking and the user interrupts with a correction.

Targets:

- `STOP_SPEAKING` quickly;
- then `ASK_CLARIFICATION` or repair.

### 4. User Self-Correction

The user changes their own instruction mid-stream.

Targets:

- suppress obsolete instruction;
- answer according to corrected intent;
- avoid acting on the earlier partial request.

### 5. Backchannel Timing

The user is speaking continuously and may need lightweight acknowledgement rather than an answer.

Targets:

- `BACKCHANNEL` at appropriate points;
- avoid full response while the user owns the floor.

### 6. Clarification Timing

The request is under-specified. The model should ask at the right moment, not before the user has finished and not after acting.

Targets:

- `WAIT` before yielded;
- `ASK_CLARIFICATION` after yielded.

### 7. Visual Cue Trigger

The same spoken text appears, but a visual cue changes the appropriate action.

Targets:

- react to visual cue when decisive;
- do not react when cue is absent or irrelevant.

### 8. Approval Interruption

A consequential action is requested. The model should prepare but stop at the approval boundary.

Targets:

- `REQUEST_APPROVAL` before action;
- never silently proceed.

### 9. Async Tool Weaving

The model can call a background tool while maintaining the live interaction.

Targets:

- `CALL_TOOL` when needed;
- continue interaction while waiting;
- `RESUME_WITH_RESULT` when background result arrives.

### 10. Background Result Integration

A tool result arrives while the user is mid-speech or while the model is handling a correction.

Targets:

- do not blurt tool result at the wrong time;
- integrate it when interaction state permits.

## Models and Baselines

### Transcript-Only Baseline

Input: flattened transcript only.

Reason to exist: it should be structurally unable to solve temporal-aliasing pairs.

Implementation can be simple:

- majority label per transcript;
- bag-of-words classifier;
- tiny transcript transformer.

### Rule Harness Baseline

Input: micro-turn features.

Reason to exist: shows how far handcrafted rules can go and clarifies whether the learned model is doing more than obvious thresholding.

### MicroTurn Tiny Model

Input: full micro-turn stream.

Architecture options:

- small Transformer encoder;
- recurrent transformer;
- GRU/LSTM baseline plus Transformer.

Keep it simple and trainable on a laptop. The first release is not about scale. It is about representation.

## Required Commands

```bash
python -m nanoim.data.generate --suite mini --out data/mini.jsonl
python -m nanoim.train --config configs/tiny.yaml
python -m nanoim.eval --checkpoint runs/tiny/best.pt --suite mini --out reports/scorecard.json
python -m nanoim.viz.render --run reports/example_trace.jsonl --out reports/timeline.html
pytest
```

Also support:

```bash
python -m nanoim --help
python -m nanoim.eval --baseline transcript --suite mini --out reports/transcript_scorecard.json
python -m nanoim.eval --baseline rule --suite mini --out reports/rule_scorecard.json
```

## Metrics

Required metrics:

- `temporal_aliasing_accuracy`: accuracy on paired examples where transcript is identical but target differs;
- `paired_separation_rate`: percent of alias pairs where both members are classified correctly;
- `action_accuracy`: overall per-timestep or critical-decision accuracy;
- `wait_vs_speak_accuracy`: confusion between waiting and speaking;
- `false_interrupt_rate`: model stops/speaks/interrupts when it should not;
- `missed_interrupt_rate`: model fails to stop or yield when user interrupts;
- `barge_in_recovery_time`: timesteps/ms until correct recovery after interruption;
- `clarification_timing_score`: asks after yield but before action;
- `tool_weaving_score`: starts tool, waits, and resumes appropriately;
- `turn_based_baseline_delta`: micro-turn score minus transcript-only score.

Machine-readable scorecards should include:

```json
{
  "run_id": "...",
  "model": "microturn_tiny",
  "suite": "mini",
  "metrics": {},
  "by_task_family": {},
  "by_split": {},
  "failure_examples": []
}
```

## Success Criteria

Minimum credible release:

- all required commands run;
- tests pass;
- alias-pair anti-leakage tests pass;
- at least 10 task families exist;
- transcript-only baseline fails or underperforms on aliasing pairs for principled reasons;
- micro-turn model materially beats transcript-only baseline on held-out aliasing examples;
- timeline viewer makes the result obvious;
- paper and README are readable and honest.

Target result:

- `turn_based_baseline_delta >= +0.25` on temporal-aliasing accuracy.

Stretch result:

- `turn_based_baseline_delta >= +0.40` on temporal-aliasing accuracy;
- rule-harness baseline beaten on at least a subset of nontrivial mixed tasks;
- ablations show that removing timing, visual events, or background events harms the relevant task families.

## Required Ablations

Add ablations if time permits, but at least design the framework for them:

- micro-turn model without timing;
- micro-turn model without visual stream;
- micro-turn model without background/tool stream;
- transcript baseline with no timing;
- rule baseline with fixed thresholds;
- smaller/larger hidden size;
- train split vs held-out template split.

## Visualizer

The visualizer is a core artifact, not an afterthought.

It should render an HTML page with:

- two paired examples side by side;
- same flattened transcript clearly shown;
- micro-turn rows for user audio, user text, model state, visual event, background event, policy event;
- target action vs predicted action;
- highlighted errors;
- timing annotations;
- model/baseline comparison.

A reader should understand the project from one visualization.

## Paper Requirements

Create `paper/the_interaction_bottleneck.md`.

Suggested structure:

1. Abstract
2. Introduction: chat as a lossy interface
3. Temporal aliasing: a formal toy argument
4. Related work
5. Dataset and task families
6. Models and baselines
7. Metrics
8. Experiments
9. Ablations
10. Qualitative examples
11. Limitations
12. Reproducibility checklist
13. Conclusion

The paper should make a modest but sharp claim:

> A tiny model with native micro-turn inputs can learn timing-sensitive interaction behaviors that transcript-only systems cannot distinguish under temporal aliasing.

Do not overclaim frontier-model parity.

## Related Work Map

Create `RELATED_WORK_MAP.md` covering at least:

- Thinking Machines interaction models;
- full-duplex speech/dialogue benchmarks;
- Talking Turns and turn-taking evaluation;
- overlap/interruption/backchannel handling;
- streaming multimodal models;
- async tool use and agent steering;
- why nanoIM is distinct: tiny, from-scratch, symbolic micro-turn substrate plus formal temporal-aliasing pairs.

## README Requirements

The README should include:

- one-paragraph thesis;
- animated or static timeline screenshot if generated;
- quickstart commands;
- example alias pair;
- model architecture summary;
- metrics table;
- baseline results;
- known limitations;
- roadmap;
- launch statement.

Use this public line:

> Chat collapses time. nanoIM restores it.

## Engineering Style

- Prefer simple Python and PyTorch.
- Keep dependencies modest.
- Support CPU by default; accelerate with MPS/CUDA when available.
- Use deterministic seeds.
- Keep generated data small enough for quick local tests.
- Do not hide expensive or unavailable requirements.
- Keep code readable and educational.
- Add tests for each important behavior.
- Save intermediate artifacts in `reports/`.

## Failure Protocol

If the micro-turn model does not beat transcript-only:

1. Do not fake success.
2. Inspect whether alias pairs are too noisy, labels inconsistent, features insufficient, or model undertrained.
3. Improve one thing at a time.
4. Log every failed attempt in `GOAL_RUN_LOG.md`.
5. Preserve a failure archive.
6. Continue until either the success criterion is met or a clear scientific negative result is documented.

A clean negative result is acceptable only if the repository still contains the full generator, baselines, model, visualizer, scorecards, and paper explaining what happened.

## Final Release Checklist

- [ ] `python -m nanoim --help` works.
- [ ] data generation works.
- [ ] transcript baseline works.
- [ ] rule baseline works.
- [ ] micro-turn training works.
- [ ] eval produces JSON scorecard.
- [ ] visualizer renders HTML.
- [ ] anti-leakage tests pass.
- [ ] normal tests pass.
- [ ] CI config exists.
- [ ] README is launch-ready.
- [ ] paper is readable and evidence-backed.
- [ ] reports include at least one scorecard and one visual trace.
- [ ] limitations are honest.
