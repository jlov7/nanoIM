# nanoIM Frontier Review Rubric

This rubric now separates two different questions that must not be blurred:

1. **Symbolic release gate:** is nanoIM a rigorous, reproducible controlled artifact for the declared temporal-aliasing thesis?
2. **World-class frontier-lab readiness:** is nanoIM strong enough, under hostile expert scrutiny, to plausibly earn serious attention from top interaction-model or model-building researchers?

The first question can be answered by repo-controlled evidence. The second requires a much harsher sidecar because it includes external validity, independent reproduction, public distribution proof, and anti-shortcut tests that the repo cannot simply wave away with a clean local score.

The command is:

```bash
python -m nanoim.frontier_judge --out reports/frontier_judgement.json --markdown-out reports/frontier_judgement.md
```

The command exits successfully when the scoped symbolic release gate passes. It still emits a strict `world_class_ready` sidecar, and that sidecar is allowed to fail. A failing world-class sidecar is not a tooling failure; it is the honest answer to the harder question.

## Symbolic Release Gate

The default symbolic elite bar is `96/100`. A run is `symbolic_release_ready=true` only if:

- the symbolic score is at least the elite bar;
- release verification passes;
- public artifact audit passes;
- release-security audit passes;
- Hugging Face dataset/model/static Space export metadata is present;
- transcript-only paired separation remains exactly zero;
- micro-turn models beat the transcript-only oracle by at least `+0.40` on hard, noisy, and Transformer evidence;
- the pilot result is described as an importer/proof-of-shape artifact, not real audio/video validation.

The symbolic score intentionally measures nanoIM inside its declared controlled symbolic scope. It is not a prediction of how any specific person will react, and it is not a claim of natural speech/video competence.

## World-Class Frontier-Lab Readiness

The world-class bar is `95/100`, but unlike the symbolic gate it is judged against external-science expectations. The current sidecar answers the user's harder question: "What would real 100/100 mean if this had to survive a frontier lab researcher or world-class model builder trying to break it?"

The active critical-acclaim sidecar is intentionally harsher than local release scoring. In the current committed packet it reports `70.00/100`, `world_class_ready=false`, and a raw score of `74.29/100` before the no-natural-corpus cap. The repo-controllable side now includes perfect bootstrap lower bounds, causal counterfactual flips, positive invariant whole-family symbolic transfer, and unseen-generator-seed stress; the lower active score is still correct because the audit treats natural event data, human-event transfer, public infrastructure, and independent scrutiny as hard credibility gates.

The simulated reviewer gauntlet can report `answered_or_documented_score=100/100` while its resolved preparedness score is lower. That split is deliberate: it gives credit for documenting external limits while refusing to count missing outside evidence as solved.

True `100/100` means:

- the formal temporal-aliasing claim is tied to executable balanced-pair contracts and anti-leakage tests;
- strong micro-turn results survive multiple model families, seed sweeps, bootstrap confidence intervals, leave-one-family-out splits, and non-straw transcript/symbolic baselines;
- counterfactual controls prove that success depends on timing and stream structure rather than direct symbolic shortcuts;
- a consented natural human-event corpus exists, with a separate transfer scorecard or a clearly labeled negative result;
- fresh-clone reproduction, hosted CI, release checksums, and public Hugging Face validation all pass on the published commit;
- public writing makes the claim legible without implying unsupported frontier-model, natural audio/video, employer, or personal-recognition guarantees.
- `frontier_ready` is treated as a legacy JSON alias for `symbolic_release_ready`, not as a world-class or natural-data claim.

## World-Class Sections

| Section | Raw Points | What It Rewards |
| --- | ---: | --- |
| Scientific spine | 12 | Formal theorem, executable verifier, related-work positioning, falsifiable non-prestige claim ledger. |
| Benchmark integrity | 16 | Transcript alias bound, strong symbolic field baseline, causal counterfactual controls, anti-leakage tests. |
| Empirical strength | 21 | Multi-model +40pp effect, bootstrap lower bounds, seed sweeps, unseen-generator-seed stress, and positive whole-family transfer. |
| External validity | 16 | Consented natural event logs, human-event transfer scorecard, audited human-event protocol. |
| Reproducibility | 14 | Local gates, fresh-clone replay, hosted CI green on head, public Hugging Face validation. |
| Engineering taste | 9 | Small from-scratch implementation, package/release bundle, visual proof, reviewer path. |
| Reviewer trust | 17 | Hostile review, author response, replication packet, simulated hostile-review gauntlet, and actual external review or independent replication. |

The sidecar also applies explicit caps:

- cap at `70` without a consented natural human-event corpus;
- cap at `84` without hosted CI green on the published commit;
- cap at `86` without validated public Hugging Face dataset/model/Space URLs;
- cap at `88` without actual external review or independent replication.

## Interpretation

- `world_class_ready=true`: the artifact clears a severe external-science bar and has enough independent proof to invite hostile public review.
- `80-94`: unusually strong, but still missing one or more hard credibility gates. This range should require at least one real external gate, not just local polish.
- `60-79`: credible controlled research prototype, not yet elite-lab impressive. This is the current band.
- `<60`: the artifact may be useful, but it is not close to the aspirational world-class bar.

The symbolic release score and world-class score can disagree. In fact, that disagreement is the point: a controlled symbolic release can be excellent while still not yet being a world-class external-validation artifact.

The reproducibility manifest hashes the frontier judge source and rubric, but not the generated frontier judgement report. The report depends on the manifest, so hashing the report inside that same manifest would create a self-referential cycle.
