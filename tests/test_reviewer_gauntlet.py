from __future__ import annotations

import json
from pathlib import Path

from nanoim.reviewer_gauntlet import build_gauntlet


def test_simulated_reviewer_gauntlet_passes_without_faking_external_review() -> None:
    report = json.loads(Path("reports/simulated_reviewer_gauntlet.json").read_text(encoding="utf-8"))

    assert report["status"] == "pass_with_external_limits"
    assert report["adversarial_preparedness_score"] < 100.0
    assert report["answered_or_documented_score"] == 100.0
    assert report["cannot_satisfy_external_review"] is True
    assert report["world_class_ready_substitute"] is False
    assert report["unanswered_count"] == 0
    assert report["external_limit_count"] >= 4
    assert any(
        "simulated gauntlet is not independent review" in row["scenario"]
        and row["status"] == "documented_external_limit"
        for row in report["scenarios"]
    )


def test_simulated_reviewer_gauntlet_recomputes_from_workspace() -> None:
    current = build_gauntlet(Path("."))
    saved = json.loads(Path("reports/simulated_reviewer_gauntlet.json").read_text(encoding="utf-8"))

    assert current["status"] == saved["status"]
    assert current["adversarial_preparedness_score"] == saved["adversarial_preparedness_score"]
    assert current["answered_or_documented_score"] == saved["answered_or_documented_score"]
    assert current["scenario_count"] == saved["scenario_count"]
    assert current["summary"] == saved["summary"]


def test_simulated_reviewer_markdown_preserves_scope_boundary() -> None:
    text = Path("reports/simulated_reviewer_gauntlet.md").read_text(encoding="utf-8")

    assert "does not replace actual external review" in text
    assert "Can satisfy external-review gate: `False`" in text
    assert "Resolved preparedness score" in text
