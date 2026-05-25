from __future__ import annotations

from pathlib import Path

from nanoim.evidence_audit import audit


def test_evidence_audit_passes_and_catches_public_drift() -> None:
    result = audit(Path("."))

    assert result["status"] == "pass"
    assert result["current_head"]
    checks = {check["name"]: check for check in result["checks"]}
    assert checks["release_grade_headline_current"]["pass"] is True
    assert checks["public_surface_has_no_stale_headline_numbers"]["pass"] is True
    assert checks["hf_cards_have_discovery_metadata"]["pass"] is True
    assert checks["symbolic_and_world_class_keys_are_separated"]["pass"] is True
    assert result == audit(Path("."))
