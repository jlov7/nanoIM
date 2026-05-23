# Launch Post Draft

## Title

Chat Collapses Time. nanoIM Restores It.

## Short Version

nanoIM is a tiny, from-scratch interaction-model lab for temporal aliasing. It shows that two interactions can have the same final transcript while requiring different actions because of timing, silence, interruption, visual cues, policy boundaries, or async tool events.

Transcript-only baselines cannot separate balanced alias pairs: they see the same text on both sides. Tiny micro-turn GRU and Transformer models trained from scratch can, because they receive the missing interaction state.

## Result

On the hard symbolic suite, the transcript oracle bound is `0.50` temporal-aliasing accuracy and paired separation remains `0.00`. The micro-turn model reaches `1.00` TAA on seed 7 and `1.000 +/- 0.0000` over seeds 3/7/11.

On the noisy counterbalanced suite, the micro-turn model reaches `1.00` TAA on seed 7 and `1.000 +/- 0.0000` over seeds 3/7/11. Removing timing drops the noisy mean to `0.650`, which is the intended evidence that timestamps can be decisive in this construction. Fresh noisy seeds `13/99/123` retain minimum TAA `0.99375`.

A tiny Transformer trained from scratch on the hard suite reaches TAA `1.00`, matching the GRU seed-7 result. Destructive controls on the noisy checkpoint are also gated: scrambling timing drops TAA by `0.6000`, mismatching critical streams drops it by `0.6813`, and permuting held-out labels drops it by `0.8033`.

There is also a small pilot importer: a scripted local event trace with measured timing is converted into 2 alias pairs. It is included to show the ingestion shape, not to claim real audio/video generalization.

## Why It Matters

Modern assistants are usually trained and evaluated through transcript-shaped interfaces. That is convenient, but it erases interaction state. nanoIM isolates one consequence: a transcript-only policy can be structurally unable to choose correctly even when a time-aware policy has enough information.

## What It Is Not

nanoIM is not a chatbot, not an agent framework, not a wrapper around a frontier API, and not a claim about natural audio/video performance. It is a small symbolic lab designed to make the representation bottleneck reproducible and inspectable.

## Links to Point Readers At

- README for quickstart and architecture.
- `paper/the_interaction_bottleneck.md` for the research-style writeup.
- `paper/temporal_aliasing.md` for the formal toy argument.
- `reports/timeline.html` for paired visual examples.
- `docs/launch_packet.md` for the public evidence map.
- `CLAIM_LEDGER.md` and `docs/lab_review_packet.md` for quotable claims and a fast skeptical-review path.
- `reports/release_verification.json` and `reports/release_grade.json` for machine-readable release evidence.
