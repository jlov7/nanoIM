from __future__ import annotations

from pathlib import Path
import subprocess

from nanoim.security_audit import audit


def test_security_audit_recomputes_from_workspace() -> None:
    result = audit(Path("."))

    assert result["status"] == "pass"
    assert not result["failures"]


def _git(root: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=root, check=True)


def test_security_audit_can_flag_forbidden_history_paths(tmp_path: Path) -> None:
    _git(tmp_path, "init")
    _git(tmp_path, "config", "user.email", "test@example.com")
    _git(tmp_path, "config", "user.name", "Test User")
    (tmp_path / ".codex").mkdir()
    (tmp_path / ".codex/SCRATCHPAD.md").write_text("internal notes\n", encoding="utf-8")
    _git(tmp_path, "add", ".codex/SCRATCHPAD.md")
    _git(tmp_path, "commit", "-m", "add internal scratchpad")
    (tmp_path / ".codex/SCRATCHPAD.md").unlink()
    _git(tmp_path, "add", "-u")
    _git(tmp_path, "commit", "-m", "remove internal scratchpad")

    result = audit(tmp_path, include_history=True)

    assert result["status"] == "fail"
    assert ".codex/SCRATCHPAD.md" in result["public_history"]["forbidden_path_hits"]


def test_security_audit_can_flag_superseded_public_tags(tmp_path: Path) -> None:
    _git(tmp_path, "init")
    _git(tmp_path, "config", "user.email", "test@example.com")
    _git(tmp_path, "config", "user.name", "Test User")
    (tmp_path / "README.md").write_text("test\n", encoding="utf-8")
    _git(tmp_path, "add", "README.md")
    _git(tmp_path, "commit", "-m", "initial")
    _git(tmp_path, "tag", "v0.1.0")
    _git(tmp_path, "tag", "v0.1.1")

    result = audit(tmp_path, include_history=True, expected_public_tag="v0.1.1")

    assert result["status"] == "fail"
    assert result["public_history"]["unexpected_version_tags"] == ["v0.1.0"]
