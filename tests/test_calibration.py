from __future__ import annotations

from pathlib import Path

from nanoim.calibration import audit_calibration


def test_noisy_checkpoint_calibration_audit_passes() -> None:
    report = audit_calibration(
        checkpoint=Path("runs/noisy/full/seed_7/best.pt"),
        suite="noisy",
        data_path=Path("data/noisy.jsonl"),
        eval_split="test",
    )

    assert report["status"] == "pass"
    assert report["metrics"]["accuracy"] == 1.0
    assert report["metrics"]["expected_calibration_error"] <= report["thresholds"]["max_expected_calibration_error"]
    assert report["metrics"]["brier_score"] <= report["thresholds"]["max_brier_score"]
    assert report["failure_examples"] == []
