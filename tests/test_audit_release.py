from __future__ import annotations

import json
from pathlib import Path

import nanoim.audit_release as audit_module
from nanoim.audit_release import audit


def test_audit_release_artifact_passes() -> None:
    result = json.loads(Path("reports/audit_release.json").read_text(encoding="utf-8"))

    assert result["status"] == "pass"
    assert not result["failures"]


def test_audit_release_recomputes_from_workspace() -> None:
    result = audit(Path("."))

    assert result["status"] == "pass"
    assert not result["failures"]


def test_audit_release_does_not_depend_on_release_grade(monkeypatch) -> None:
    original_read_json = audit_module._read_json

    def guarded_read_json(path: Path) -> dict[str, object]:
        assert path.name != "release_grade.json"
        return original_read_json(path)

    monkeypatch.setattr(audit_module, "_read_json", guarded_read_json)
    result = audit_module.audit(Path("."))

    assert result["status"] == "pass"
