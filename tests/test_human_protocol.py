from __future__ import annotations

import json
from pathlib import Path

from nanoim.data.human_protocol import audit_protocol, template_events, validate_events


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
