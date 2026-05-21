import json
from pathlib import Path


def test_release_grade_artifact_is_ready() -> None:
    result = json.loads(Path("reports/release_grade.json").read_text(encoding="utf-8"))

    assert result["ready"] is True
    assert result["score"] >= 92
    assert result["missing_artifacts"] == []
