# Human Event Corpus Protocol

This protocol defines the next paper-grade extension for nanoIM: a consented human event-log corpus that preserves the existing alias-pair contract while replacing selected symbolic fields with measured events.

The current release does not ship a natural human-event corpus. This document exists so that future data collection has a strict boundary before any public claims are made.

## Goals

- Preserve the temporal-aliasing construction: paired examples must share the same flattened transcript while requiring different target actions.
- Capture measured event timing rather than synthetic timing alone.
- Keep participant consent, privacy review, and redaction ahead of model training.
- Make the dataset auditable with the same transcript-only leakage tests used by the symbolic suites.

## Required Consent

Every session must have:

- a consent record identifier;
- a participant hash, not a name or email address;
- an explicit statement that text, timing, visual, tool, and policy events may be logged;
- a withdrawal path;
- a retention policy.

Raw personal identifiers must not be committed to this repository.

## Event Schema

Each JSONL event must include:

| Field | Requirement |
| --- | --- |
| `schema_version` | Must be `nanoim-human-event-v0`. |
| `session_id` | Stable session identifier with no personal data. |
| `participant_hash` | Pseudonymous participant identifier. |
| `consent_id` | Consent record identifier. |
| `t_ms` | Monotonic event timestamp in milliseconds. |
| `kind` | One of `text`, `vad`, `visual`, `tool_start`, `tool_result`, `policy`, `cursor`, `screen`. |
| `redaction_status` | Must be `redacted` before public release; synthetic protocol fixtures may use `synthetic`. |

Optional payload fields depend on `kind`. Text payloads should use `text_delta` only after redaction. Visual and screen payloads should use symbolic or bounding-box descriptors, not raw images, unless a separate media-consent packet exists.

## Alias Pair Construction

Human events become release-quality examples only if:

1. two examples flatten to the same transcript;
2. their correct actions differ;
3. the differentiating information is timing or non-transcript event state;
4. transcript-only features remain identical;
5. all raw identifiers and sensitive content are removed before commit.

## Exclusion Rules

Do not commit:

- names, email addresses, phone numbers, addresses, or account identifiers;
- raw screenshots or audio;
- private tool output;
- unredacted typed text;
- session logs without consent metadata.

## Acceptance Gate

The command below audits the protocol and validates any candidate event file:

```bash
python -m nanoim.data.human_protocol \
  --events data/human_events.jsonl \
  --examples data/human_examples.jsonl \
  --out reports/human_event_protocol_audit.json
```

If `data/human_events.jsonl` does not exist, the command still audits the protocol and reports `corpus_present=false`. That is the current release state and should not be described as real-world validation.

The optional `--examples` file is the human-derived nanoIM example file produced after redaction and alias-pair construction. When present, the validator checks that every pair has exactly two members, identical transcript-only features, different target actions, and different micro-turn features. This catches the failure mode where a future corpus is privacy-clean but no longer proves temporal aliasing.

The protocol audit only treats a corpus as satisfying the natural-data gate when `human_corpus_ready=true`. Synthetic template events, synthetic consent IDs, synthetic participant IDs, missing candidate examples, or candidate examples without the alias-pair contract keep this field false even if the raw event JSONL is structurally valid.

To create a synthetic schema template for a future review packet:

```bash
python -m nanoim.data.human_protocol --template-out docs/human_event_template.jsonl --out reports/human_event_protocol_audit.json
```
