from __future__ import annotations

import json
from pathlib import Path


def _json(path: str) -> dict[str, object]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def test_field_oracle_report_is_strong_and_scoped() -> None:
    report = _json("reports/field_oracle_scorecard.json")

    assert report["status"] == "pass"
    assert "forbidden identifiers" in str(report["scope"])
    suites = report["suites"]
    assert isinstance(suites, dict)
    assert suites["hard"]["metrics"]["temporal_aliasing_accuracy"] == 1.0
    assert suites["noisy"]["metrics"]["paired_separation_rate"] == 1.0


def test_bootstrap_and_counterfactual_reports_pass_thresholds() -> None:
    bootstrap = _json("reports/bootstrap_confidence_intervals.json")
    causal = _json("reports/causal_counterfactual_controls.json")

    assert bootstrap["status"] == "pass"
    assert causal["status"] == "pass"
    for row in bootstrap["suites"].values():
        assert row["temporal_aliasing_accuracy_ci95"][0] >= 0.85
        assert row["delta_vs_transcript_oracle_ci95"][0] >= 0.35
    for row in causal["suites"].values():
        assert row["target_accuracy"] >= 0.9
        assert row["flip_rate"] >= 0.9


def test_lofo_report_preserves_negative_lookup_and_positive_invariant_transfer() -> None:
    report = _json("reports/leave_one_family_out.json")

    assert report["status"] == "pass"
    assert report["result"] == "positive_invariant_transfer_with_negative_lookup_control"
    assert "not evidence of natural human-event transfer" in report["interpretation"]
    assert report["suites"]["hard"]["min_temporal_aliasing_accuracy"] >= 0.8
    assert report["suites"]["noisy"]["min_temporal_aliasing_accuracy"] >= 0.8
    assert report["suites"]["hard"]["field_lookup_negative_control"]["mean_temporal_aliasing_accuracy"] < 0.5
    assert report["suites"]["noisy"]["field_lookup_negative_control"]["mean_temporal_aliasing_accuracy"] < 0.5


def test_unseen_seed_stress_preserves_symbolic_generalization() -> None:
    report = _json("reports/unseen_seed_stress.json")

    assert report["status"] == "pass"
    assert report["minimums"]["temporal_aliasing_accuracy"] >= 0.9
    assert report["minimums"]["paired_separation_rate"] >= 0.85
    assert report["minimums"]["transcript_upper_bound"] == 0.5
    assert "not count as natural human-event transfer" in report["scope"]


def test_nuisance_invariance_controls_pass_without_claiming_natural_robustness() -> None:
    report = _json("reports/nuisance_invariance_controls.json")

    assert report["status"] == "pass"
    assert report["minimums"]["prediction_stability_rate"] >= 0.95
    assert report["minimums"]["target_accuracy_under_perturbation"] >= 0.95
    assert "not evidence of natural human-event robustness" in report["scope"]


def test_external_status_report_does_not_fake_hosted_ci() -> None:
    report = _json("reports/hosted_ci_status.json")

    if report["status"] == "pass":
        assert report["conclusion"] == "success"
        assert report["head_sha"]
        assert all(run["conclusion"] == "success" for run in report["check_runs"]["runs"])
    else:
        assert report["conclusion"] in {"failure", "missing", "pending", "unavailable", "workflow_misconfigured"}
    assert report["workflow_missing_expected_jobs"] == []
    assert "failure_annotations" in report
    assert "cannot turn account-level billing failures into passing CI" in report["note"]


def test_hugging_face_public_validation_requires_real_public_urls() -> None:
    report = _json("reports/huggingface_public_validation.json")

    assert report["status"] == "fail"
    assert report["public_urls"] == {}
    assert "real public dataset/model/Space URLs" in report["note"]


def test_independent_review_packet_is_a_replication_packet_not_an_endorsement() -> None:
    report = _json("reports/independent_review_packet.json")

    assert report["status"] == "pass"
    assert "not an independent endorsement" in report["scope"]
    assert "docs/independent_reviewer_packet.md" in report["artifact_paths"]


def test_critical_acclaim_audit_is_harsher_than_local_sidecar() -> None:
    report = _json("reports/critical_acclaim_audit.json")

    assert report["status"] == "fail"
    assert report["verdict"] == "not-critical-acclaim-ready"
    assert report["bar"] == 95
    assert report["capped_score"] == 70.0
    assert report["raw_score"] > report["capped_score"]
    assert any("No consented natural human-event corpus" in cap["reason"] for cap in report["score_caps"])
    assert not any("Whole-family holdout" in cap["reason"] for cap in report["score_caps"])
    assert any("external review" in cap["reason"] for cap in report["score_caps"])
    assert "Whole-family holdout is positive, not merely preserved as a negative result" not in report["blockers"]
    assert "Actual external review or independent replication is recorded" in report["blockers"]
    definition = " ".join(report["true_100_definition"])
    assert "Consented natural human-event corpus" in definition
    assert "external review" in definition
    assert report["sections"]["benchmark_integrity"]["score"] == report["sections"]["benchmark_integrity"]["max_score"]
    assert report["sections"]["external_validity"]["score"] < report["sections"]["external_validity"]["max_score"]
    assert report["sections"]["reviewer_trust"]["score"] == 11.0
    assert any(
        check["label"] == "Unseen-generator-seed noisy stress test remains strong"
        and check["pass"] is True
        for check in report["sections"]["empirical_strength"]["checks"]
    )
    assert any(
        check["label"] == "Non-critical nuisance interventions preserve predictions"
        and check["pass"] is True
        for check in report["sections"]["empirical_strength"]["checks"]
    )
    assert any(
        check["label"] == "Simulated hostile reviewer gauntlet is complete and non-substitutive"
        and check["pass"] is True
        for check in report["sections"]["reviewer_trust"]["checks"]
    )
