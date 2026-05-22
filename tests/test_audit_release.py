from __future__ import annotations

import json
from pathlib import Path

from nanoim.audit_release import audit


def test_audit_release_artifact_passes() -> None:
    result = json.loads(Path("reports/audit_release.json").read_text(encoding="utf-8"))

    assert result["status"] == "pass"
    assert not result["failures"]


def test_audit_release_recomputes_from_workspace() -> None:
    result = audit(Path("."))

    assert result["status"] == "pass"
    assert not result["failures"]
