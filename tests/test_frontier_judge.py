from __future__ import annotations

import json
from pathlib import Path

from nanoim.frontier_judge import ELITE_BAR, WORLD_CLASS_BAR, judge


def test_frontier_judge_clears_elite_bar() -> None:
    result = judge(Path("."))

    assert result["frontier_ready"] is True
    assert result["symbolic_release_ready"] is True
    assert result["score"] >= ELITE_BAR
    assert result["score"] == result["max_score"]
    assert result["recognition_ready"] is True
    assert result["recognition_score"] == result["recognition_max_score"]
    assert result["human_event_protocol_ready"] is True
    assert result["human_event_protocol_score"] == result["human_event_protocol_max_score"]
    assert result["external_validity"]["natural_human_event_corpus_present"] is False
    assert "not counted" in result["external_validity"]["scope_note"]
    assert not result["hard_blockers"]


def test_world_class_sidecar_is_harsher_than_symbolic_release_gate() -> None:
    result = judge(Path("."))

    assert result["world_class_ready"] is False
    assert result["world_class_score"] < WORLD_CLASS_BAR
    assert result["world_class_score"] < result["score"]
    assert result["world_class_verdict"] == "not-world-class-ready"
    assert any("Consented natural human-event corpus" in blocker for blocker in result["world_class_blockers"])
    assert any("Hosted CI" in blocker for blocker in result["world_class_blockers"])
    assert any("Field-lookup" in blocker for blocker in result["world_class_blockers"])
    assert any("causal counterfactual" in blocker.lower() for blocker in result["world_class_blockers"])
    assert len(result["true_100_definition"]) >= 6


def test_frontier_judgement_artifact_matches_recomputed_score() -> None:
    saved = json.loads(Path("reports/frontier_judgement.json").read_text(encoding="utf-8"))
    current = judge(Path("."))

    assert saved["score"] == current["score"]
    assert saved["frontier_ready"] == current["frontier_ready"]
    assert saved["recognition_ready"] == current["recognition_ready"]
    assert saved["human_event_protocol_ready"] == current["human_event_protocol_ready"]
    assert saved["external_validity"] == current["external_validity"]
    assert saved["hard_blockers"] == current["hard_blockers"]
    assert saved["world_class_score"] == current["world_class_score"]
    assert saved["world_class_ready"] == current["world_class_ready"]
    assert saved["world_class_blockers"] == current["world_class_blockers"]


def test_frontier_judge_keeps_scope_limit_visible() -> None:
    result = judge(Path("."))

    assert "symbolic" in result["scope"].lower()
    assert "aspirational" in result["world_class_scope"].lower()
    assert any("audio/video" in risk for risk in result["remaining_risks"])
