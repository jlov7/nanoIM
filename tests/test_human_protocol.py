from __future__ import annotations

from collections import defaultdict
from dataclasses import replace
import json
from pathlib import Path

from nanoim.data.generate import generate_examples
from nanoim.data.human_protocol import (
    audit_protocol,
    template_events,
    validate_candidate_examples,
    validate_events,
)
from nanoim.schema import Example


def test_human_protocol_template_validates() -> None:
    assert validate_events(template_events()) == []


def test_human_protocol_rejects_obvious_identifiers() -> None:
    event = dict(template_events()[0])
    event["text_delta"] = "email me at person@example.com"

    failures = validate_events([event])

    assert any("personal identifier" in failure for failure in failures)


def test_human_protocol_audit_passes_without_claiming_corpus() -> None:
    result = audit_protocol(Path("."), Path("data/human_events.jsonl"))

    assert result["status"] == "pass"
    assert result["corpus_present"] is False
    assert result["candidate_examples_present"] is False
    assert result["human_corpus_ready"] is False
    assert "does not constitute real-world validation" in result["scope_note"]


def test_human_protocol_template_cannot_satisfy_human_corpus_gate(tmp_path: Path) -> None:
    events_path = tmp_path / "human_events.jsonl"
    events_path.write_text(
        "\n".join(json.dumps(event, sort_keys=True) for event in template_events()) + "\n",
        encoding="utf-8",
    )

    result = audit_protocol(Path("."), events_path)

    assert result["status"] == "pass"
    assert result["corpus_present"] is True
    assert result["synthetic_event_count"] == len(template_events())
    assert result["human_corpus_ready"] is False


def test_human_candidate_examples_validate_alias_contract() -> None:
    pair = _first_alias_pair()

    result = validate_candidate_examples(pair)

    assert result["alias_ready"] is True
    assert result["example_count"] == 2
    assert result["pair_count"] == 1
    assert result["failures"] == []


def test_human_candidate_examples_reject_transcript_mismatch() -> None:
    left, right = _first_alias_pair()
    poisoned = replace(right, flattened_transcript=f"{right.flattened_transcript} leaked timing")

    result = validate_candidate_examples([left, poisoned])

    assert result["alias_ready"] is False
    assert any("transcript-only features differ" in failure for failure in result["failures"])


def _first_alias_pair() -> list[Example]:
    grouped: dict[str, list[Example]] = defaultdict(list)
    for example in generate_examples("mini"):
        grouped[example.pair_id].append(example)
    return next(pair for pair in grouped.values() if len(pair) == 2)
