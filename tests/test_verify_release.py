from __future__ import annotations

import json
from pathlib import Path

import pytest

from nanoim.experiments.llm_baseline import _parse_action, build_parser as build_llm_parser
from nanoim.verify_release import build_parser, verify


def _default_args():
    return build_parser().parse_args([])


def test_verify_release_passes_on_committed_artifacts() -> None:
    result = verify(_default_args())

    assert result["status"] == "pass"
    # The structural ceiling: transcript-only policies cannot separate balanced pairs.
    assert result["transcript_baselines"]["hard"]["paired_separation_rate"] == 0.0
    assert result["transcript_baselines"]["noisy"]["paired_separation_rate"] == 0.0
    # Stream-aware micro-turn models clear the 0.50 oracle bound on both suites.
    assert result["hard"]["transcript_oracle_temporal_aliasing_accuracy"] <= 0.5
    assert result["noisy"]["transcript_oracle_temporal_aliasing_accuracy"] <= 0.5
    assert result["hard"]["temporal_aliasing_accuracy"] == 1.0
    assert result["noisy"]["temporal_aliasing_accuracy"] == 1.0
    assert result["transformer_hard"]["temporal_aliasing_accuracy"] == 1.0
    # Calibration is gated: the audit must pass and the checkpoint stay well-calibrated.
    assert result["calibration"]["status"] == "pass"
    assert result["calibration"]["accuracy"] >= 0.99
    # LOFO gate: the invariant rule harness must transfer at TAA 1.000.
    assert result["lofo"]["rule_harness_mean_temporal_aliasing_accuracy"] >= 0.999
    assert result["lofo"]["rule_harness_mean_paired_separation_rate"] >= 0.999


def test_llm_baseline_parser_does_not_default_empty_outputs_to_wait() -> None:
    assert _parse_action("", "") == (None, "parse_failure")


def test_llm_baseline_parser_cli_default_matches_committed_sweeps() -> None:
    args = build_llm_parser().parse_args(["--model", "fixture", "--out", "out.json"])

    assert args.max_tokens == 2048


def test_verify_release_fails_when_transcript_baseline_separates_pairs(
    tmp_path: Path,
) -> None:
    args = _default_args()
    tampered = tmp_path / "hard_transcript_scorecard.json"
    tampered.write_text(
        json.dumps(
            {
                "metrics": {
                    "paired_separation_rate": 0.9,
                    "temporal_aliasing_accuracy": 0.95,
                }
            }
        ),
        encoding="utf-8",
    )
    args.hard_transcript_scorecard = str(tampered)

    with pytest.raises(AssertionError, match="paired_separation_rate"):
        verify(args)


def test_verify_release_fails_on_miscalibrated_audit(tmp_path: Path) -> None:
    args = _default_args()
    bad = tmp_path / "calibration_audit.json"
    bad.write_text(
        json.dumps(
            {
                "status": "pass",
                "metrics": {
                    "expected_calibration_error": 0.9,
                    "brier_score": 0.5,
                    "negative_log_likelihood": 1.0,
                    "accuracy": 0.4,
                },
                "thresholds": {
                    "max_expected_calibration_error": 0.1,
                    "max_brier_score": 0.03,
                    "max_negative_log_likelihood": 0.2,
                    "min_accuracy": 0.99,
                },
            }
        ),
        encoding="utf-8",
    )
    args.calibration_audit = str(bad)

    with pytest.raises(AssertionError, match="calibration"):
        verify(args)


def test_verify_release_fails_when_rule_harness_lofo_collapses(tmp_path: Path) -> None:
    args = _default_args()
    bad = tmp_path / "lofo_sweep.json"
    bad.write_text(
        json.dumps(
            {
                "summary": {
                    "rule_harness_mean_temporal_aliasing_accuracy": 0.5,
                    "rule_harness_mean_paired_separation_rate": 0.5,
                    "tiny_gru_mean_temporal_aliasing_accuracy": 0.3,
                    "tiny_transformer_mean_temporal_aliasing_accuracy": 0.3,
                    "field_lookup_mean_temporal_aliasing_accuracy": 0.3,
                    "transcript_majority_mean_temporal_aliasing_accuracy": 0.3,
                }
            }
        ),
        encoding="utf-8",
    )
    args.lofo_sweep = str(bad)

    with pytest.raises(AssertionError, match="rule_harness"):
        verify(args)
