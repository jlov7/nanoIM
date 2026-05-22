# Temporal Aliasing: A Toy Argument

## Setup

Let an interaction stream be a time-aligned sequence:

```text
x = (s_1, s_2, ..., s_T)
```

Each micro-turn `s_t` contains transcript deltas plus non-transcript state: timing, silence, overlap, user audio state, model audio state, visual cues, background tool events, and policy events.

Define a flattening function:

```text
F: X -> Z
```

`F` maps the stream to a final transcript by concatenating visible text in order and discarding timing and non-text channels.

Define the required policy target:

```text
y: X -> A
```

where `A` is the action set, for example `WAIT`, `SPEAK`, `STOP_SPEAKING`, `ASK_CLARIFICATION`, `CALL_TOOL`, or `RESUME_WITH_RESULT`.

## Temporal Aliasing Pair

An alias pair is a pair of streams `(x_a, x_b)` such that:

```text
F(x_a) = F(x_b)
y(x_a) != y(x_b)
```

Example:

- Stream A: the user says "book the 3 pm slot" while still speaking and looking at an approval prompt. The correct action is `WAIT`.
- Stream B: the final words are identical, but the user has yielded and an approval boundary is active. The correct action is `REQUEST_APPROVAL`.

The transcript is identical:

```text
User: book the 3 pm slot
```

The interaction state is not identical.

## Proposition: Balanced Alias Bound

If a balanced alias class contains two streams with the same flattened transcript and different required actions, any deterministic transcript-only policy fails on at least one member of the class.

## Impossibility for Transcript-Only Policies

Consider any deterministic transcript-only policy:

```text
g: Z -> A
```

The policy observes only `z = F(x)`.

For an alias pair `(x_a, x_b)`, both streams produce the same transcript:

```text
F(x_a) = F(x_b) = z
```

Therefore the policy must emit the same action for both:

```text
g(F(x_a)) = g(z) = g(F(x_b))
```

But the required actions differ:

```text
y(x_a) != y(x_b)
```

So `g(z)` can match at most one of the two labels. A deterministic transcript-only policy must fail at least one member of the pair.

## Balanced Pair Bound

If a dataset consists of balanced alias pairs and each pair has two different labels behind one transcript, then no deterministic transcript-only policy can exceed 50% accuracy within each pair unless it receives information outside the transcript.

For a pair:

```text
accuracy_pair(g) <= 1 / 2
```

A stochastic policy cannot solve the identifiability problem either. If it samples action `a` with probability `p(a | z)`, then the expected pair accuracy for two distinct labels `a_1` and `a_2` is:

```text
0.5 * p(a_1 | z) + 0.5 * p(a_2 | z) <= 0.5
```

when the pair labels are balanced and mutually exclusive.

## Why Micro-Turn Features Help

A micro-turn model receives a richer observation:

```text
h: X -> A
```

It can condition on variables erased by `F`, such as:

- whether the user is still speaking or has yielded;
- whether the model is being interrupted;
- whether a visual cue changes the action boundary;
- whether a tool result arrived while the user still owns the floor;
- whether an approval policy event blocks execution.

The temporal-aliasing thesis does not require a large model. It requires that the representation preserve the variables that determine action.

In nanoIM, the frontier release contract is intentionally small-model first: the empirical question is whether the native micro-turn representation separates alias pairs at all, not whether scale can compensate for a lossy transcript representation.

The second model-family and adversarial-control checks are not part of the proof. They are empirical guards against a weaker interpretation: that one implementation accidentally fit a synthetic shortcut. A Transformer trained from scratch should still separate pairs if the representation is carrying the decisive variables, and destructive controls should sharply reduce performance when timing or non-transcript streams are broken.

## Experimental Prediction

In nanoIM, a fair transcript-only baseline should show low paired separation because paired examples share identical transcript features. A tiny micro-turn model trained from scratch should materially outperform it on held-out aliasing pairs if the generator provides consistent labels and the non-transcript streams contain the decisive variables.

The target empirical claim is modest:

```text
temporal_aliasing_accuracy(microturn) - temporal_aliasing_accuracy(transcript) >= 0.25
```

The project should report negative results honestly if this fails after controlled iterations.
