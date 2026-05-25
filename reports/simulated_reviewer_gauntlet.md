# Simulated Reviewer Gauntlet

This is a deterministic internal adversarial-preparedness report. It does not replace actual external review, independent replication, hosted CI, public Hugging Face validation, or consented human-event data.

- Status: `pass_with_external_limits`
- Resolved preparedness score: `69.47/100`
- Answered-or-documented score: `100.0/100`
- Scenarios: `13`
- External limits documented: `4`
- Can satisfy external-review gate: `False`

| Persona | Severity | Scenario | Status | Evidence |
| --- | --- | --- | --- | --- |
| formal-methods reviewer | critical | The theorem is hand-wavy. | `answered` | paper/temporal_aliasing.md and paper/the_interaction_bottleneck.md contain the formal note and paper structure. |
| benchmark-leakage reviewer | critical | The transcript baseline may be leaking timing or labels. | `answered` | release_verification reports zero transcript paired separation; tests name forbidden fields. |
| non-straw-baseline reviewer | high | The transcript baseline is too weak. | `answered` | Transcript majority, naive Bayes, transcript oracle, rule harness, and symbolic field lookup are reported. |
| model-generalization reviewer | high | The learned model may only memorize templates. | `answered` | Bootstrap CIs, causal counterfactuals, and leave-one-family-out invariant controls pass. |
| interaction-research reviewer | critical | Synthetic symbolic traces may not reflect real interaction. | `documented_external_limit` | Human-event protocol passes while explicitly reporting no natural corpus. |
| reproducibility reviewer | high | The repo may be a local-only demo. | `answered` | release_grade is ready, frontier symbolic gate passes, reproducibility manifest exists. |
| hosted-ci reviewer | high | Local tests are not enough. | `documented_external_limit` | hosted_ci.status=fail; world-class blockers keep hosted CI visible. |
| hugging-face reviewer | medium | The Hugging Face path may be hand-wavy. | `documented_external_limit` | Local HF bundle and offline validation exist; public URL validation remains a blocker. |
| privacy reviewer | critical | Future human-event data may leak personal information. | `answered` | docs/human_event_corpus_protocol.md and human_event_protocol_audit.json define the privacy gate. |
| public-claims reviewer | critical | The launch copy may overclaim frontier status. | `answered` | frontier_judgement keeps world_class_ready=false and claim ledger lists non-claims. |
| employer-affiliation reviewer | medium | The README may imply employer endorsement. | `answered` | README includes a personal-work disclaimer. |
| hostile-lab reviewer | high | The authors have not steelmanned the strongest objections. | `answered` | HOSTILE_REVIEW, AUTHOR_RESPONSE, reviewer guide, and rubric preserve hostile framing. |
| external-review reviewer | critical | A simulated gauntlet is not independent review. | `documented_external_limit` | No external_review_validation.json pass is present; the world-class blocker remains active. |

## Interpretation

A `pass_with_external_limits` gauntlet means the repository has a prepared answer or an explicitly documented limitation for each simulated hostile-review scenario. The resolved preparedness score is capped when a scenario needs real external evidence. It does not mean the artifact has been reviewed by an independent person.
