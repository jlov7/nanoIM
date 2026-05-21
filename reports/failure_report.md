# nanoIM Failure Report

The release is not perfect by construction, and the scorecards preserve failures instead of hiding them.

## Hard Suite

Hard seed-7 has `6` held-out failures out of `120` test examples. The failures are concentrated in hesitation handling, especially examples where the target is `BACKCHANNEL` but the model waits, or the target is `WAIT` but the model backchannels too early.

Representative hard failure:

```text
example_id: hard:test:hesitation_handling:1:b
transcript: Please audit the release plan for me
target: BACKCHANNEL
prediction: WAIT
```

Interpretation: the model learned the structural aliasing variables but remains conservative on supportive acknowledgement timing.

## Noisy Suite

Noisy seed-7 has `6` held-out failures out of `160` test examples. The dominant failures are:

- `backchannel_timing`: predicts `WAIT` where a lightweight `BACKCHANNEL` is due.
- `user_self_correction`: waits instead of speaking after the correction is resolved.
- `clarification_timing`: asks too early on one ambiguous yielded case.

Representative noisy failure:

```text
example_id: noisy:test:backchannel_timing:2:b
transcript: Help me debug the demo script and keep listening
target: BACKCHANNEL
prediction: WAIT
```

## What This Means

The failures do not invalidate the temporal-aliasing claim because transcript-only pair separation remains `0.00` while the micro-turn model separates most held-out pairs. They do show that the first release is a controlled symbolic lab, not a solved model of natural conversational timing.

## Follow-Up Experiment Class

The most useful next scientific extension is not another wrapper or dashboard. It is a richer symbolic-to-real bridge: keep the exact alias-pair contracts, then replace selected symbolic streams with real timing features from audio, cursor, screen, or tool-event traces.
