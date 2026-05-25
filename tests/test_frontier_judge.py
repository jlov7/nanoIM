from __future__ import annotations

import json
from pathlib import Path

from nanoim.frontier_judge import ELITE_BAR, WORLD_CLASS_BAR, judge


def test_frontier_judge_clears_elite_bar() -> None:
    result = judge(Path("."))

    assert result["frontier_ready"] is True
    assert result["frontier_ready_deprecated"] is True
    assert "Prefer symbolic_release_ready" in result["frontier_ready_deprecation_note"]
    assert result["symbolic_release_ready"] is True
    assert result["score"] >= ELITE_BAR
    assert result["score"] == result["max_score"]
    assert result["recognition_ready"] is True
    assert result["recognition_score"] == result["recognition_max_score"]
    assert result["public_claim_hygiene_ready"] is True
    assert result["public_claim_hygiene_score"] == result["public_claim_hygiene_max_score"]
    assert result["human_event_protocol_ready"] is True
    assert result["human_event_protocol_score"] == result["human_event_protocol_max_score"]
    assert result["external_validity"]["natural_human_event_corpus_present"] is False
    assert "not counted" in result["external_validity"]["scope_note"]
    assert not result["hard_blockers"]


def test_world_class_sidecar_is_harsher_than_symbolic_release_gate() -> None:
    result = judge(Path("."))
    critical = json.loads(Path("reports/critical_acclaim_audit.json").read_text(encoding="utf-8"))

    assert result["world_class_ready"] is False
    assert result["world_class_score"] < WORLD_CLASS_BAR
    assert result["world_class_score"] < result["score"]
    assert result["world_class_verdict"] == "not-world-class-ready"
    assert result["world_class_score"] == critical["capped_score"]
    assert result["world_class_raw_score"] == critical["raw_score"]
    assert result["legacy_world_class_score"] >= result["world_class_score"]
    assert result["world_class_score"] == 70.0
    assert any("No consented natural human-event corpus" in cap["reason"] for cap in result["world_class_score_caps"])
    assert not any("Whole-family holdout" in cap["reason"] for cap in result["world_class_score_caps"])
    assert any("external review" in cap["reason"] for cap in result["world_class_score_caps"])
    assert not any("Whole-family holdout" in blocker for blocker in result["world_class_blockers"])
    assert any("Consented natural human-event corpus" in blocker for blocker in result["world_class_blockers"])
    assert any("Public Hugging Face" in blocker for blocker in result["world_class_blockers"])
    assert any("external review" in blocker.lower() for blocker in result["world_class_blockers"])
    hosted_ci = json.loads(Path("reports/hosted_ci_status.json").read_text(encoding="utf-8"))
    if hosted_ci["status"] != "pass":
        assert any("Hosted CI" in blocker for blocker in result["world_class_blockers"])
    fresh_clone = json.loads(Path("reports/fresh_clone_reproduction.json").read_text(encoding="utf-8"))
    if fresh_clone["status"] == "pass":
        assert not any("Fresh-clone" in blocker for blocker in result["world_class_blockers"])
    else:
        assert any("Fresh-clone" in blocker for blocker in result["world_class_blockers"])
    assert not any("Independent replication packet" in blocker for blocker in result["world_class_blockers"])
    assert not any("Field-lookup" in blocker for blocker in result["world_class_blockers"])
    assert not any("causal counterfactual" in blocker.lower() for blocker in result["world_class_blockers"])
    assert len(result["true_100_definition"]) >= 6


def test_frontier_judgement_artifact_matches_recomputed_score() -> None:
    saved = json.loads(Path("reports/frontier_judgement.json").read_text(encoding="utf-8"))
    current = judge(Path("."))

    assert saved["score"] == current["score"]
    assert saved["frontier_ready"] == current["frontier_ready"]
    assert saved["recognition_ready"] == current["recognition_ready"]
    assert saved["public_claim_hygiene_ready"] == current["public_claim_hygiene_ready"]
    assert saved["human_event_protocol_ready"] == current["human_event_protocol_ready"]
    assert saved["external_validity"] == current["external_validity"]
    assert saved["hard_blockers"] == current["hard_blockers"]
    assert saved["world_class_score"] == current["world_class_score"]
    assert saved["world_class_raw_score"] == current["world_class_raw_score"]
    assert saved["legacy_world_class_score"] == current["legacy_world_class_score"]
    assert saved["world_class_ready"] == current["world_class_ready"]
    assert saved["world_class_blockers"] == current["world_class_blockers"]
    assert saved["world_class_score_caps"] == current["world_class_score_caps"]


def test_frontier_judge_keeps_scope_limit_visible() -> None:
    result = judge(Path("."))

    assert "symbolic" in result["scope"].lower()
    assert "aspirational" in result["world_class_scope"].lower()
    assert any("audio/video" in risk for risk in result["remaining_risks"])
