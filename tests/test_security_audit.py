from __future__ import annotations

from pathlib import Path

from nanoim.security_audit import audit


def test_security_audit_recomputes_from_workspace() -> None:
    result = audit(Path("."))

    assert result["status"] == "pass"
    assert not result["failures"]
