# nanoIM

<p align="center">
  <img src="assets/readme/nanoim-hero.svg" alt="nanoIM temporal aliasing lab: same transcript, different timing, different actions" width="100%">
</p>

<p align="center">
  <strong>Chat collapses time. nanoIM restores it.</strong><br>
  A tiny, from-scratch interaction-model lab for the temporal-aliasing bottleneck.
</p>

<p align="center">
  <strong>Current status:</strong> controlled symbolic release candidate; external world-class validation is intentionally incomplete.
</p>

<p align="center">
  <img src="assets/readme/release-badges.svg" alt="local symbolic evidence badges: release gate 100/100; symbolic release gate 100/100; hard/noisy/Transformer temporal aliasing accuracy 100 percent; package build gated; no paid API keys" width="100%">
</p>

<p align="center">
  <sub>Badges summarize local symbolic evidence only. They are committed assets, not live badge-service claims or external validation. Hosted CI and public Hugging Face validation remain separate gates.</sub>
</p>

---

## What This Is

nanoIM is a compact research artifact for one question:

> If two interactions flatten to the same final chat transcript but require different next actions, what can a transcript-only model know?

The answer is structural. A transcript-only model cannot separate the pair because its input is identical. A native micro-turn model can, if the missing variables are preserved: silence, timing, overlap, interruptions, visual cues, policy boundaries, and asynchronous tool events.

The repository is intentionally small enough to read like `nanoGPT`, but complete enough to generate data, train models from scratch, evaluate baselines, render proof galleries, audit leakage, and grade the release.

| Layer | What is included | Why it matters |
| --- | --- | --- |
| Formal spine | `paper/temporal_aliasing.md`, `paper/the_interaction_bottleneck.md` | States the impossibility argument and experimental method. |
| Data lab | symbolic 200 ms-style micro-turn traces across 10 task families | Tests interaction states that disappear in chat transcripts. |
| Fair baselines | transcript majority, transcript naive Bayes, transcript oracle upper bound, rule harness | Separates structural transcript failure from weak modeling. |
| Trainable models | tiny GRU and tiny Transformer, stream/time embeddings, action head | Proves the effect with from-scratch local models. |
| Anti-cheat gates | alias equality tests, no transcript leakage, destructive controls | Makes shortcut explanations harder. |
| Reviewer proof | scorecards, timeline gallery, symbolic-release judge, release grader | Gives skeptics direct artifacts to inspect. |

## The Thesis

Turn-based chat is a lossy serialization format. It turns interaction into alternating messages and erases the variables that often decide whether a system should wait, speak, yield, interrupt, request approval, resume after a tool result, or integrate a background event.

nanoIM studies that bottleneck as temporal aliasing:

```text
flatten(trace_a) == flatten(trace_b)
target_action(trace_a) != target_action(trace_b)
```

Any policy that only receives `flatten(trace)` must assign the same action distribution to both traces. If the required actions differ, it must fail at least one member of the pair. That is the core claim, and the repo turns it into executable tests.

## One-Minute Result

Held-out `test` split, hard suite:

| System | Temporal aliasing accuracy | Paired separation | Notes |
| --- | ---: | ---: | --- |
| Transcript majority | `0.300` | `0.000` | final transcript only |
| Transcript naive Bayes | `0.467` | `0.000` | still transcript only |
| Transcript oracle upper bound | `0.500` | n/a | structural pair ceiling |
| Rule harness | `0.750` | n/a | symbolic timing heuristics |
| MicroTurn Tiny GRU | `1.000 +/- 0.0000` | `1.000 +/- 0.0000` | seeds 3/7/11 |
| MicroTurn Tiny Transformer | `1.000` | `1.000` | seed 7 comparator |

Held-out `test` split, noisy counterbalanced suite:

| System | Temporal aliasing accuracy | Paired separation | Notes |
| --- | ---: | ---: | --- |
| Transcript majority | `0.400` | `0.000` | final transcript only |
| Transcript naive Bayes | `0.4625` | `0.000` | still transcript only |
| Transcript oracle upper bound | `0.500` | n/a | structural pair ceiling |
| Rule harness | `0.650` | n/a | symbolic timing heuristics |
| MicroTurn Tiny GRU | `1.000 +/- 0.0000` | `1.000 +/- 0.0000` | seeds 3/7/11 |
| No-timing ablation | `0.650 +/- 0.0000` | `0.300 +/- 0.0000` | timestamp-sensitive evidence |

The release target was `+25pp` over transcript-only, with `+40pp` as the stretch target. The current hard, noisy, and Transformer runs clear the oracle transcript ceiling by `+50pp`.

## Proof Spine

<p align="center">
  <img src="assets/readme/proof-spine.svg" alt="nanoIM proof spine from generator to frontier judge" width="100%">
</p>

```mermaid
flowchart LR
    A["Symbolic micro-turn generator"] --> B["Paired alias examples"]
    B --> C["Anti-leakage tests"]
    C --> D["Transcript baselines"]
    C --> E["Rule harness"]
    C --> F["MicroTurn Tiny GRU / Transformer"]
    F --> G["Ablations and destructive controls"]
    D --> H["Machine-readable scorecards"]
    E --> H
    G --> H
    H --> I["Timeline gallery"]
    H --> J["Release grade"]
    H --> K["Symbolic release judgement"]
```

## Quickstart

Use `uv` for an isolated local environment:

```bash
uv sync --dev
uv run python -m nanoim --help
uv run python -m nanoim.data.generate --suite mini --out data/mini.jsonl
uv run python -m nanoim.train --config configs/tiny.yaml
uv run python -m nanoim.eval --checkpoint runs/tiny/best.pt --suite mini --out reports/scorecard.json
uv run python -m nanoim.viz.render --run reports/example_trace.jsonl --out reports/timeline.html
uv run pytest
uv build
```

After activating `.venv`, the spec's bare commands work as written:

```bash
source .venv/bin/activate
python -m nanoim --help
python -m nanoim.data.generate --suite mini --out data/mini.jsonl
python -m nanoim.train --config configs/tiny.yaml
python -m nanoim.eval --checkpoint runs/tiny/best.pt --suite mini --out reports/scorecard.json
python -m nanoim.viz.render --run reports/example_trace.jsonl --out reports/timeline.html
pytest
```

## Start Here For Reviewers

If you have ten minutes and want to attack the claim instead of reading marketing copy, start here:

1. `docs/lab_review_packet.md` - short claim/evidence packet for a busy technical reviewer.
2. `CLAIM_LEDGER.md` - public claims tied to exact evidence, reviewer attacks, and non-claims.
3. `SOURCE_MAP.md` - where every artifact, command, model, report, and test lives.
4. `reports/failure_report.md` - preserved failure analysis and interpretation.
5. `reports/timeline_gallery.html` - local visual proof gallery for same-transcript/different-timing pairs.

The commands below refresh committed artifact paths. Use `--out /tmp/...` for no-diff smoke runs.

## Ten-Minute Command Path

If you are reviewing the claim skeptically, read these in order:

1. `paper/temporal_aliasing.md` for the toy impossibility argument.
2. `tests/test_aliasing.py` for the anti-leakage contract.
3. `reports/frontier_judgement.md` for the harsh local review rubric.
4. `reports/noisy_sweep.json` and `reports/adversarial_controls.json` for timing and shortcut checks.
5. `reports/timeline_gallery.html` for side-by-side same-transcript/different-timing examples.
6. `reports/failure_report.md` for known failures and interpretation.
7. `HOSTILE_REVIEW.md` and `AUTHOR_RESPONSE.md` for the strongest objections and current answers.
8. `reports/simulated_reviewer_gauntlet.md` for deterministic hostile-review simulation and prepared responses.

## Task Families

nanoIM ships at least 10 interaction families, each designed so a transcript can be identical while the correct micro-turn action differs:

| Family | Missing variable | Example action contrast |
| --- | --- | --- |
| yield detection | silence duration and user audio state | `WAIT` vs `SPEAK` |
| hesitation | filled pauses and non-final prosody proxy | `WAIT` vs `CLARIFY` |
| barge-in recovery | overlap and interruption onset | `STOP_SPEAKING` vs `CONTINUE` |
| self-correction | revision timing | `WAIT` vs `REPAIR_CONTEXT` |
| backchannel timing | short acknowledgement placement | `BACKCHANNEL` vs `SILENT` |
| clarification timing | visual/text confidence cue | `CLARIFY` vs `SPEAK` |
| visual cue trigger | non-verbal event stream | `WAIT` vs `ACT_ON_VISUAL` |
| approval interruption | policy boundary during speech | `REQUEST_APPROVAL` vs `WAIT` |
| async tool weaving | background tool result timing | `RESUME_WITH_TOOL` vs `WAIT` |
| background result integration | external result arrives mid-turn | `INTEGRATE_RESULT` vs `SPEAK` |

## Example Alias Pair

Both examples flatten to the same transcript:

```text
User: book the 3 pm slot
```

But they require different actions:

| Trace | Preserved micro-turn state | Correct action |
| --- | --- | --- |
| A | user is still hesitating, no approval cue | `WAIT` |
| B | user has yielded, approval cue is active | `REQUEST_APPROVAL` |

The transcript-only model sees identical input. The micro-turn model receives the streams that decide the action.

## Architecture

```mermaid
flowchart TB
    subgraph Data["data layer"]
        G["nanoim.data.generate"]
        P["nanoim.data.pilot"]
        HP["nanoim.data.human_protocol"]
    end

    subgraph Features["representation"]
        TF["transcript-only features"]
        MF["micro-turn stream/time features"]
    end

    subgraph Policies["policies"]
        TM["transcript majority / NB / oracle"]
        RH["rule harness"]
        GRU["tiny GRU"]
        TX["tiny Transformer"]
    end

    subgraph Evidence["evidence"]
        EV["nanoim.eval"]
        SW["nanoim.experiments.sweep"]
        CT["nanoim.controls"]
        VZ["nanoim.viz.render"]
        RG["grade_release / frontier_judge"]
    end

    G --> TF
    G --> MF
    P --> MF
    HP --> MF
    TF --> TM
    MF --> RH
    MF --> GRU
    MF --> TX
    TM --> EV
    RH --> EV
    GRU --> EV
    TX --> EV
    EV --> SW
    EV --> CT
    EV --> VZ
    SW --> RG
    CT --> RG
    VZ --> RG
```

## Models

The default model is deliberately small:

- stream embeddings for symbolic audio/text/visual/background/policy state;
- time/delta-time embeddings for 200 ms-style micro-turns;
- a compact GRU backbone with per-timestep action supervision;
- an action head for both critical-decision and trajectory metrics;
- optional tiny Transformer comparator with the same feature boundary.

Everything trains locally from scratch. No paid API keys, frontier APIs, hosted models, or hidden services are used.

## Metrics

Scorecards are machine-readable JSON. The main release metrics include:

| Metric | Meaning |
| --- | --- |
| `transcript_upper_bound` | best possible transcript-only ceiling under paired aliases |
| `temporal_aliasing_accuracy` | critical-action accuracy on alias pairs |
| `paired_separation_rate` | fraction of pairs where the policy separates both members correctly |
| `action_accuracy` | ordinary critical-action accuracy |
| `sequence_action_accuracy` | per-timestep trajectory accuracy |
| `wait_vs_speak_accuracy` | separation of wait/speak timing decisions |
| `false_interrupt_rate` / `missed_interrupt_rate` | interruption handling errors |
| `barge_in_recovery_time` | recovery latency after barge-in |
| `clarification_timing_score` | timing-sensitive clarification behavior |
| `tool_weaving_score` | background/tool-event integration |
| `turn_based_baseline_delta` | micro-turn gain over transcript-only baseline |

## Anti-Cheat Contract

nanoIM is only interesting if the transcript baseline is fair. The repo therefore checks:

- alias-pair members share identical flattened transcripts;
- transcript features exclude pair IDs, task families, labels, event labels, timestamps, split IDs, and timing annotations;
- generated hard/noisy artifacts match deterministic generator output;
- destructive controls collapse performance when timing/stream/label structure is broken;
- public docs distinguish symbolic proof from real audio/video competence.

The relevant tests and gates are `tests/test_aliasing.py`, `nanoim.verify_release`, `nanoim.security_audit`, `nanoim.audit_release`, `nanoim.grade_release`, and `nanoim.frontier_judge`.

## Ablations And Controls

Hard-suite multi-seed input ablations:

| Variant | Temporal aliasing accuracy | Paired separation | Main observed hit |
| --- | ---: | ---: | --- |
| Full | `1.000 +/- 0.0000` | `1.000 +/- 0.0000` | baseline |
| Small model | `0.983 +/- 0.0236` | `0.967 +/- 0.0471` | capacity halved; hard suite remains learnable |
| No audio | `0.847 +/- 0.0039` | `0.694 +/- 0.0079` | turn ownership / hesitation |
| No visual | `0.942 +/- 0.0068` | `0.883 +/- 0.0136` | clarification timing |
| No background | `0.894 +/- 0.0039` | `0.789 +/- 0.0079` | tool weaving |
| No policy | `0.939 +/- 0.0079` | `0.878 +/- 0.0157` | approval/tool boundary |
| No timing | `0.950 +/- 0.0000` | `0.900 +/- 0.0000` | hard suite mostly uses state streams |

Noisy-suite multi-seed ablations:

| Variant | Temporal aliasing accuracy | Paired separation | Main observed hit |
| --- | ---: | ---: | --- |
| Full | `1.000 +/- 0.0000` | `1.000 +/- 0.0000` | baseline |
| No timing | `0.650 +/- 0.0000` | `0.300 +/- 0.0000` | timing-only alias pairs |
| No background | `0.935 +/- 0.0078` | `0.871 +/- 0.0156` | tool/result state |
| No policy | `0.950 +/- 0.0000` | `0.900 +/- 0.0000` | approval boundaries |
| No visual | `0.944 +/- 0.0051` | `0.887 +/- 0.0102` | visual cue trigger |

Destructive controls on noisy seed 7:

| Control | TAA | Drop from base |
| --- | ---: | ---: |
| Base | `1.0000` | n/a |
| Scramble `t_ms` within each trace | `0.4000` | `0.6000` |
| Mismatch critical non-transcript streams across examples | `0.3188` | `0.6813` |
| Permute held-out target labels | `0.1967` | `0.8033` |

## Visual Proof

The visualizer writes a self-contained HTML gallery:

```bash
uv run python -m nanoim.viz.render --run reports/example_trace.jsonl --out reports/timeline_gallery.html
```

It shows paired examples side by side with:

- the identical flattened transcript;
- micro-turn rows for user audio, text deltas, model state, visual events, background events, and policy events;
- target action vs micro-turn prediction;
- transcript-baseline prediction;
- highlighted row-level errors;
- timing annotations such as `0.2s-0.4s (200ms)`.

Open `reports/timeline_gallery.html` after running the command.

## Release Gates

The current committed release artifacts report:

| Gate | Artifact | Result |
| --- | --- | --- |
| Release verification | `reports/release_verification.json` | `status=pass` |
| Public artifact audit | `reports/audit_release.json` | `status=pass` |
| Release-security audit | `reports/security_audit.json` | `status=pass` |
| Hugging Face bundle | `reports/huggingface_release_manifest.json` | dataset/model/static Space package |
| Hugging Face offline validator | `reports/huggingface_offline_validation.json` | local bundle checksums, cards, split schema, and exported-checkpoint replay pass |
| Release grade | `reports/release_grade.json` | `ready=true`, `100/100` |
| Symbolic release judgement | `reports/frontier_judgement.json` | `symbolic_release_ready=true`, `100/100`; `frontier_ready` is a legacy alias |
| Unseen-seed stress benchmark | `reports/unseen_seed_stress.json` | fresh noisy seeds `13/99/123`; min TAA `0.99375`; transcript upper bound `0.50` |
| Simulated reviewer gauntlet | `reports/simulated_reviewer_gauntlet.json` | `status=pass_with_external_limits`; resolved score `69.47/100`; answered-or-documented score `100/100`; not an external-review substitute |
| World-class critical-acclaim sidecar | `reports/frontier_judgement.json`, `reports/critical_acclaim_audit.json` | `world_class_ready=false`, `70.00/100` |
| Public claim hygiene | `reports/frontier_judgement.json` | `public_claim_hygiene_ready=true`, `10/10` |
| External review validator | `reports/external_review_validation.json` | `status=fail` until a real external review or independent replication packet exists |
| Human-event protocol | `reports/human_event_protocol_audit.json` | `status=pass`, `corpus_present=false` |
| External validity sidecar | `reports/frontier_judgement.json` | `natural_human_event_corpus_present=false`, `0/1` |

The symbolic release judgement is a harsh local proxy for evidence quality inside the declared symbolic scope. It is not a prediction of any specific person's reaction, and its natural human-event data status is reported separately instead of being counted inside the symbolic release score. The JSON key `frontier_ready` is retained only as a backward-compatible alias for `symbolic_release_ready`.

The world-class critical-acclaim sidecar is deliberately harsher than local release scoring. Its active score is `70.00/100`: the invariant rule harness now passes whole-family symbolic transfer, the field-lookup negative control remains weak, and the trained noisy checkpoint survives fresh unseen generator seeds, but the score is capped by missing external evidence. It cannot honestly pass until there is a `human_corpus_ready=true` consented natural human-event corpus, a human-event transfer scorecard, hosted CI green on the published commit, validated public Hugging Face URLs, and actual independent review or replication.

The simulated reviewer gauntlet is not scored as external review. Its resolved score is capped whenever a scenario requires evidence from outside the repository, even when the limitation is documented cleanly.

## Human Event Bridge

The release includes a future-facing protocol for collecting consented human event logs:

```bash
uv run python -m nanoim.data.human_protocol --out reports/human_event_protocol_audit.json
```

This protocol validates schema, monotonic timing, consent metadata, redaction status, and obvious identifier leakage. Passing without a corpus is not real-world validation; it only proves the repo is ready to collect a real corpus without changing the claim boundary.

## Hugging Face Release Kit

nanoIM includes local Hub-ready package templates for a dataset repo, a model repo, and a static Space:

```bash
uv run python -m nanoim.hf_export --out dist/huggingface --manifest-out reports/huggingface_release_manifest.json
uv run python -m nanoim.hf_validate --bundle dist/huggingface --manifest reports/huggingface_release_manifest.json --out reports/huggingface_offline_validation.json
uv run python -m nanoim.release_bundle --out dist/release/nanoim-0.1.0 --manifest-out reports/release_bundle_manifest.json
```

`dist/huggingface/dataset` contains the JSONL data and dataset card. `dist/huggingface/model` contains checkpoints, configs, scorecards, and a model card. `dist/huggingface/space` contains a static proof-gallery front door. The offline validator checks cards, repo IDs, split files, checksums, manifests, alias contracts, and exported noisy-checkpoint replay before upload. The export is local-only and does not upload credentials or call the Hugging Face API.

See `docs/huggingface_release.md` and `docs/release_engineering.md` for the pre-upload checklist, `.hfignore` hygiene, SBOM/checksum bundle, and provenance workflow.

## Full Reproduction

The full reproduction path is intentionally explicit:

```bash
uv run python -m nanoim.data.generate --suite mini --out data/mini.jsonl
uv lock --check
uv build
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
uv run python -m nanoim.data.human_protocol --out reports/human_event_protocol_audit.json
uv run python -m nanoim.hf_export --out dist/huggingface --manifest-out reports/huggingface_release_manifest.json
uv run python -m nanoim.hf_validate --bundle dist/huggingface --manifest reports/huggingface_release_manifest.json --out reports/huggingface_offline_validation.json
uv run python -m nanoim.security_audit --out reports/security_audit.json
uv run python -m nanoim.audit_release --out reports/audit_release.json
uv run python -m nanoim.grade_release --out reports/release_grade.json
uv run python -m nanoim.world_class --reports-dir reports --fresh-clone
uv run python -m nanoim.repro --out reports/reproducibility.json
uv run python -m nanoim.frontier_judge --out reports/frontier_judgement.json --markdown-out reports/frontier_judgement.md
uv run python -m nanoim.release_bundle --out dist/release/nanoim-0.1.0 --manifest-out reports/release_bundle_manifest.json
```

## Repository Map

| Path | Role |
| --- | --- |
| `nanoim/data/generate.py` | deterministic symbolic suite generator |
| `nanoim/data/pilot.py` | raw event-log to micro-turn importer |
| `nanoim/data/human_protocol.py` | future consented human-event protocol validator |
| `nanoim/features.py` | transcript and micro-turn feature boundaries |
| `nanoim/baselines.py` | transcript and rule baselines |
| `nanoim/model.py` | tiny GRU and Transformer models |
| `nanoim/train.py` | from-scratch training loop |
| `nanoim/eval.py` | scorecard evaluator |
| `nanoim/controls.py` | destructive controls |
| `nanoim/viz/render.py` | timeline HTML renderer |
| `nanoim/verify_release.py` | scientific release contract |
| `nanoim/security_audit.py` | local release-security audit |
| `nanoim/hf_export.py` | Hugging Face dataset/model/Space export |
| `nanoim/hf_validate.py` | offline Hugging Face bundle validator |
| `nanoim/hf_public_validation.py` | published Hugging Face URL validator |
| `nanoim/release_bundle.py` | checksummed release bundle and SBOM |
| `nanoim/audit_release.py` | public artifact audit |
| `nanoim/grade_release.py` | machine-readable release grade |
| `nanoim/frontier_judge.py` | symbolic release judgement proxy |
| `nanoim/reviewer_gauntlet.py` | deterministic simulated hostile-review gauntlet |
| `SOURCE_MAP.md` | reviewer map from claims to files |
| `CLAIM_LEDGER.md` | public claims, evidence, non-claims |

## Scope Boundaries

- The substrate is symbolic, not real audio/video.
- The pilot importer uses scripted local events with measured timing; it proves an ingestion path, not natural audio/video competence.
- The result shows representation value in a controlled lab, not broad conversational intelligence.
- The hard suite primarily tests state-stream aliasing; the noisy suite adds counterbalanced timing-only cases and is the timing-ablation evidence.
- The human-event protocol is ready, but no consented natural human-event corpus is included.
- Public claims should say "controlled symbolic evidence for a representation bottleneck," not "solved interaction modeling."

## Citation

```bibtex
@software{lovell_nanoim,
  title = {nanoIM: A Tiny Temporal-Aliasing Lab for Interaction Models},
  author = {Jason Lovell},
  license = {MIT},
  url = {https://github.com/jlov7/nanoIM}
}
```

See `CITATION.cff` for machine-readable citation metadata.

## Launch Line

> Chat collapses time. nanoIM restores it.

That is the whole artifact: a small, inspectable proof that interaction modeling needs representations that preserve time.

## Personal Work Disclaimer

This repository is personal research and engineering work by Jason Lovell. It is not affiliated with, endorsed by, sponsored by, or representative of any current or former employer or organization. All views, code, claims, mistakes, and limitations are the author's own.
