"""Consent-aware protocol audit for future human event corpora."""

from __future__ import annotations

import argparse
from collections import defaultdict
import json
from pathlib import Path
import re
from typing import Any

from nanoim.features import microturn_features, transcript_features
from nanoim.schema import Example, read_jsonl


SCHEMA_VERSION = "nanoim-human-event-v0"
ALLOWED_KINDS = {"text", "vad", "visual", "tool_start", "tool_result", "policy", "cursor", "screen"}
ALLOWED_REDACTION = {"redacted", "synthetic"}
PII_PATTERNS = (
    re.compile(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", re.IGNORECASE),
    re.compile(r"\b(?:\+?1[-.\s]?)?(?:\(?\d{3}\)?[-.\s]?)\d{3}[-.\s]?\d{4}\b"),
)


def template_events() -> list[dict[str, Any]]:
    return [
        {
            "schema_version": SCHEMA_VERSION,
            "session_id": "synthetic-session-001",
            "participant_hash": "synthetic-participant",
            "consent_id": "synthetic-consent",
            "t_ms": 0,
            "kind": "text",
            "text_delta": "review",
            "redaction_status": "synthetic",
        },
        {
            "schema_version": SCHEMA_VERSION,
            "session_id": "synthetic-session-001",
            "participant_hash": "synthetic-participant",
            "consent_id": "synthetic-consent",
            "t_ms": 420,
            "kind": "vad",
            "state": "hesitation",
            "redaction_status": "synthetic",
        },
        {
            "schema_version": SCHEMA_VERSION,
            "session_id": "synthetic-session-001",
            "participant_hash": "synthetic-participant",
            "consent_id": "synthetic-consent",
            "t_ms": 760,
            "kind": "tool_result",
            "tool": "local_probe",
            "redaction_status": "synthetic",
        },
    ]


def read_events(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_events(events: list[dict[str, Any]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(event, sort_keys=True) for event in events) + "\n", encoding="utf-8")


def _contains_pii(value: Any) -> bool:
    if isinstance(value, str):
        return any(pattern.search(value) for pattern in PII_PATTERNS)
    if isinstance(value, dict):
        return any(_contains_pii(item) for item in value.values())
    if isinstance(value, list):
        return any(_contains_pii(item) for item in value)
    return False


def validate_events(events: list[dict[str, Any]]) -> list[str]:
    failures: list[str] = []
    previous_t = -1
    for index, event in enumerate(events):
        prefix = f"event[{index}]"
        if event.get("schema_version") != SCHEMA_VERSION:
            failures.append(f"{prefix}: invalid schema_version")
        if event.get("kind") not in ALLOWED_KINDS:
            failures.append(f"{prefix}: invalid kind")
        if event.get("redaction_status") not in ALLOWED_REDACTION:
            failures.append(f"{prefix}: invalid redaction_status")
        for key in ("session_id", "participant_hash", "consent_id"):
            if not isinstance(event.get(key), str) or not event[key].strip():
                failures.append(f"{prefix}: missing {key}")
        t_ms = event.get("t_ms")
        if not isinstance(t_ms, int | float):
            failures.append(f"{prefix}: non-numeric t_ms")
        elif t_ms < previous_t:
            failures.append(f"{prefix}: non-monotonic t_ms")
        else:
            previous_t = int(t_ms)
        if _contains_pii(event):
            failures.append(f"{prefix}: possible raw personal identifier")
    return failures


def validate_candidate_examples(examples: list[Example]) -> dict[str, Any]:
    failures: list[str] = []
    grouped: dict[str, list[Example]] = defaultdict(list)
    for example in examples:
        grouped[example.pair_id].append(example)
        if _contains_pii(example.flattened_transcript):
            failures.append(f"{example.example_id}: possible raw personal identifier in flattened_transcript")

    for pair_id, pair in sorted(grouped.items()):
        prefix = f"pair[{pair_id}]"
        if len(pair) != 2:
            failures.append(f"{prefix}: expected exactly two examples, got {len(pair)}")
            continue
        transcript_payloads = {json.dumps(transcript_features(example), sort_keys=True) for example in pair}
        target_actions = {example.target_action for example in pair}
        microturn_payloads = {json.dumps(microturn_features(example), sort_keys=True) for example in pair}
        if len(transcript_payloads) != 1:
            failures.append(f"{prefix}: transcript-only features differ")
        if len(target_actions) != 2:
            failures.append(f"{prefix}: target actions do not differ")
        if len(microturn_payloads) == 1:
            failures.append(f"{prefix}: micro-turn features do not separate the pair")

    return {
        "alias_ready": bool(examples) and not failures,
        "example_count": len(examples),
        "pair_count": len(grouped),
        "failures": failures,
    }


def audit_protocol(
    root: Path,
    events_path: Path | None = None,
    examples_path: Path | None = None,
) -> dict[str, Any]:
    protocol_path = root / "docs/human_event_corpus_protocol.md"
    text = protocol_path.read_text(encoding="utf-8") if protocol_path.exists() else ""
    doc_checks = {
        "protocol_doc_present": protocol_path.exists(),
        "consent_boundary_documented": all(term in text for term in ("Required Consent", "withdrawal", "retention")),
        "privacy_exclusions_documented": all(term in text for term in ("Exclusion Rules", "raw screenshots", "unredacted")),
        "alias_contract_documented": all(term in text for term in ("same flattened transcript", "correct actions differ")),
    }

    corpus_present = bool(events_path and events_path.exists())
    event_failures: list[str] = []
    event_count = 0
    synthetic_events = 0
    if corpus_present and events_path:
        events = read_events(events_path)
        event_count = len(events)
        event_failures = validate_events(events)
        synthetic_events = sum(
            1
            for event in events
            if event.get("redaction_status") == "synthetic"
            or str(event.get("session_id", "")).startswith("synthetic")
            or str(event.get("participant_hash", "")).startswith("synthetic")
            or str(event.get("consent_id", "")).startswith("synthetic")
        )

    candidate_examples_present = bool(examples_path and examples_path.exists())
    candidate_examples = {
        "alias_ready": False,
        "example_count": 0,
        "pair_count": 0,
        "failures": [],
    }
    if candidate_examples_present and examples_path:
        try:
            candidate_examples = validate_candidate_examples(read_jsonl(examples_path))
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            candidate_examples["failures"] = [f"candidate_examples: {exc}"]

    candidate_failures = list(candidate_examples["failures"])
    failures = [name for name, passed in doc_checks.items() if not passed] + event_failures + candidate_failures
    human_corpus_ready = (
        corpus_present
        and not event_failures
        and event_count > 0
        and synthetic_events == 0
        and candidate_examples_present
        and candidate_examples["alias_ready"] is True
    )
    return {
        "status": "pass" if not failures else "fail",
        "corpus_present": corpus_present,
        "candidate_examples_present": candidate_examples_present,
        "candidate_examples": candidate_examples,
        "event_count": event_count,
        "human_corpus_ready": human_corpus_ready,
        "synthetic_event_count": synthetic_events,
        "schema_version": SCHEMA_VERSION,
        "checks": doc_checks,
        "event_failures": event_failures,
        "failures": failures,
        "scope_note": (
            "This is a protocol audit. Passing without a human_corpus_ready=true corpus does not constitute "
            "real-world validation; synthetic templates or candidate examples without the alias-pair contract "
            "cannot satisfy the natural human-event corpus gate."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit the nanoIM human event corpus protocol.")
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--events", type=Path, default=Path("data/human_events.jsonl"))
    parser.add_argument("--examples", type=Path, default=Path("data/human_examples.jsonl"))
    parser.add_argument("--template-out", type=Path, default=None)
    parser.add_argument("--out", type=Path, default=Path("reports/human_event_protocol_audit.json"))
    args = parser.parse_args()

    if args.template_out:
        write_events(template_events(), args.template_out)

    result = audit_protocol(args.root, args.events, args.examples)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2, sort_keys=True))
    if result["status"] != "pass":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
