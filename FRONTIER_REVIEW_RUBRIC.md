# nanoIM Symbolic Release Review Rubric

This rubric is a harsh local proxy for the question:

> Would a skeptical frontier AI lab researcher find nanoIM unusually crisp, rigorous, inspectable, and worth arguing with?

It cannot predict any specific person's reaction. It scores observable artifact quality: falsifiability, anti-leakage, empirical strength, controls, reproducibility, reviewer ergonomics, honesty, and extension readiness.

The command is:

```bash
python -m nanoim.frontier_judge --out reports/frontier_judgement.json --markdown-out reports/frontier_judgement.md
```

The default elite bar is `96/100`. A run is `frontier_ready=true` only if:

- the score is at least the elite bar;
- release verification passes;
- public artifact audit passes;
- release-security audit passes;
- Hugging Face dataset/model/static Space export metadata is present;
- transcript-only paired separation remains exactly zero;
- micro-turn models beat the transcript-only oracle by at least `+0.40` on hard, noisy, and Transformer evidence;
- the pilot result is described as an importer/proof-of-shape artifact, not real audio/video validation.

The reproducibility manifest hashes the frontier judge source and rubric, but not the generated frontier judgement report. The report depends on the manifest, so hashing the report inside that same manifest would create a self-referential cycle.

The same command also emits a separate `recognition_readiness` score. That score checks whether public-facing material ties claims to evidence without implying unsupported real-world competence.

It also reports `human_event_protocol_ready`, a bridge score for the future natural event-log corpus. That score is not counted as a natural-data result; it only checks that consent, redaction, schema, and non-claim boundaries are in place.

The command also emits an `external_validity` sidecar. That sidecar reports whether a consented natural human-event corpus is actually committed. It is intentionally not counted in the symbolic `100/100` release score, because the score is for nanoIM's declared controlled temporal-aliasing release, not for natural audio/video validation.

## Sections

| Section | Points | What It Rewards |
| --- | ---: | --- |
| Research taste and thesis | 12 | Sharp thesis, formal aliasing argument, paper structure, related-work positioning. |
| Structural impossibility and fair baselines | 16 | Identical transcript pairs, oracle ceiling, stronger transcript baselines, anti-leakage tests, placeholder-free public surfaces. |
| Empirical strength | 18 | Hard/noisy/Transformer temporal-aliasing accuracy, delta over transcript oracle, multi-seed sweeps, trajectory quality, ten task families. |
| Anti-shortcut and negative controls | 16 | Timing ablation, stream/label corruption controls, small-model evidence, categorical shortcut audit. |
| Reproducibility and inspectability | 14 | Release grade, artifact/security audits, reproducibility hashes, frozen-lock CI, HF/release bundle gates, small dependency footprint, source/schema/reviewer maps. |
| Visual and reviewer experience | 8 | Timeline gallery, example trace, reviewer guide, launch packet, scorecard/failure reports. |
| Honesty and limits | 10 | Hostile review, author response, scoped dataset/model cards, explicit pilot limitation. |
| Extension trajectory | 6 | Second model family, pilot importer, schema for future real event logs, explicit next research path, build-gated package metadata, and deterministic HF package export. |

## Interpretation

- `>=96`: symbolic release gate passed inside the declared scope.
- `92-95`: strong public candidate but not yet harsh-frontier ready.
- `80-91`: credible research prototype with meaningful blockers.
- `<80`: not ready for public attention.

The score is intentionally scoped. nanoIM can clear the elite local bar while still not claiming natural speech/video competence, production assistant quality, or frontier-model parity. Natural human-event data belongs in the separate external-validity sidecar until a consented corpus and scorecard exist.
