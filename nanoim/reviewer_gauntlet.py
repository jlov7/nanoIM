"""Deterministic simulated reviewer gauntlet for nanoIM.

The gauntlet is an internal adversarial-preparedness check. It helps the repo
prepare for hostile review, but it cannot satisfy the external-review gate.
"""

from __future__ import annotations

import argparse
from datetime import UTC, datetime
import json
from pathlib import Path
from typing import Any


def _read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.exists() else ""


def _read_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    value = json.loads(path.read_text(encoding="utf-8"))
    return value if isinstance(value, dict) else {}


def _has_all(text: str, needles: tuple[str, ...]) -> bool:
    lowered = text.lower()
    return all(needle.lower() in lowered for needle in needles)


def _scenario(
    *,
    persona: str,
    scenario: str,
    severity: str,
    attack: str,
    passed: bool,
    evidence: str,
    prepared_response: str,
    points: float,
    external_limit: bool = False,
) -> dict[str, Any]:
    if passed:
        status = "documented_external_limit" if external_limit else "answered"
    else:
        status = "unanswered"
    return {
        "persona": persona,
        "scenario": scenario,
        "severity": severity,
        "attack": attack,
        "status": status,
        "pass": passed,
        "evidence": evidence,
        "prepared_response": prepared_response,
        "points": points,
        "external_limit": external_limit,
    }


def build_gauntlet(root: Path) -> dict[str, Any]:
    release = _read_json(root / "reports/release_verification.json")
    grade = _read_json(root / "reports/release_grade.json")
    frontier = _read_json(root / "reports/frontier_judgement.json")
    critical = _read_json(root / "reports/critical_acclaim_audit.json")
    bootstrap = _read_json(root / "reports/bootstrap_confidence_intervals.json")
    causal = _read_json(root / "reports/causal_counterfactual_controls.json")
    lofo = _read_json(root / "reports/leave_one_family_out.json")
    human_protocol = _read_json(root / "reports/human_event_protocol_audit.json")
    hf_public = _read_json(root / "reports/huggingface_public_validation.json")
    hosted_ci = _read_json(root / "reports/hosted_ci_status.json")
    external_review = _read_json(root / "reports/external_review_validation.json")

    readme = _read_text(root / "README.md")
    claim_ledger = _read_text(root / "CLAIM_LEDGER.md")
    temporal_note = _read_text(root / "paper/temporal_aliasing.md")
    paper = _read_text(root / "paper/the_interaction_bottleneck.md")
    hostile = _read_text(root / "HOSTILE_REVIEW.md")
    author = _read_text(root / "AUTHOR_RESPONSE.md")
    reviewer_guide = _read_text(root / "docs/reviewer_guide.md")
    human_protocol_doc = _read_text(root / "docs/human_event_corpus_protocol.md")
    rubric = _read_text(root / "FRONTIER_REVIEW_RUBRIC.md")
    alias_tests = _read_text(root / "tests/test_aliasing.py")

    transcript_pair_separation_zero = (
        release.get("transcript_baselines", {}).get("hard", {}).get("paired_separation_rate") == 0.0
        and release.get("transcript_baselines", {}).get("noisy", {}).get("paired_separation_rate") == 0.0
    )
    oracle_ceiling = (
        release.get("hard", {}).get("transcript_oracle_temporal_aliasing_accuracy") == 0.5
        and release.get("noisy", {}).get("transcript_oracle_temporal_aliasing_accuracy") == 0.5
    )
    headline = grade.get("headline_metrics", {}) if isinstance(grade.get("headline_metrics"), dict) else {}
    world_class_blockers = frontier.get("world_class_blockers", [])

    scenarios = [
        _scenario(
            persona="formal-methods reviewer",
            scenario="The theorem is hand-wavy.",
            severity="critical",
            attack="A transcript-only impossibility claim needs a precise flattening map and a balanced-pair argument.",
            passed=_has_all(temporal_note, ("flattening function", "Proposition", "balanced alias"))
            and _has_all(paper, ("Abstract", "Models and Baselines", "Experiments", "Limitations")),
            evidence="paper/temporal_aliasing.md and paper/the_interaction_bottleneck.md contain the formal note and paper structure.",
            prepared_response="Point reviewers to the executable balanced-pair contract and the formal toy argument.",
            points=8,
        ),
        _scenario(
            persona="benchmark-leakage reviewer",
            scenario="The transcript baseline may be leaking timing or labels.",
            severity="critical",
            attack="If task IDs, pair IDs, timestamps, labels, or event names enter transcript features, the claim collapses.",
            passed=transcript_pair_separation_zero
            and oracle_ceiling
            and _has_all(alias_tests, ("pair_id", "task_family", "target_action", "t_ms")),
            evidence="release_verification reports zero transcript paired separation; tests name forbidden fields.",
            prepared_response="Run tests/test_aliasing.py and inspect transcript feature construction.",
            points=10,
        ),
        _scenario(
            persona="non-straw-baseline reviewer",
            scenario="The transcript baseline is too weak.",
            severity="high",
            attack="A majority baseline alone would be unconvincing.",
            passed=(root / "reports/hard_transcript_nb_scorecard.json").exists()
            and (root / "reports/noisy_transcript_nb_scorecard.json").exists()
            and (root / "reports/field_oracle_scorecard.json").exists(),
            evidence="Transcript majority, naive Bayes, transcript oracle, rule harness, and symbolic field lookup are reported.",
            prepared_response="Separate the transcript structural ceiling from stronger non-transcript symbolic baselines.",
            points=7,
        ),
        _scenario(
            persona="model-generalization reviewer",
            scenario="The learned model may only memorize templates.",
            severity="high",
            attack="High score on a symbolic generator can still be memorization.",
            passed=bootstrap.get("status") == "pass" and causal.get("status") == "pass" and lofo.get("status") == "pass",
            evidence="Bootstrap CIs, causal counterfactuals, and leave-one-family-out invariant controls pass.",
            prepared_response="Treat symbolic transfer as a control, not as natural human-event generalization.",
            points=8,
        ),
        _scenario(
            persona="interaction-research reviewer",
            scenario="Synthetic symbolic traces may not reflect real interaction.",
            severity="critical",
            attack="Without consented natural event logs, the result may be a clean toy problem only.",
            passed=human_protocol.get("status") == "pass"
            and human_protocol.get("human_corpus_ready") is False
            and "does not claim natural audio/video understanding" in claim_ledger
            and "consented" in human_protocol_doc.lower(),
            evidence="Human-event protocol passes while explicitly reporting no natural corpus.",
            prepared_response="Concede the limitation; the gauntlet prepares the objection but does not solve it.",
            points=8,
            external_limit=True,
        ),
        _scenario(
            persona="reproducibility reviewer",
            scenario="The repo may be a local-only demo.",
            severity="high",
            attack="A credible release needs package build, tests, hashes, and a reviewer path.",
            passed=grade.get("ready") is True
            and frontier.get("symbolic_release_ready") is True
            and (root / "reports/reproducibility.json").exists()
            and "Start Here For Reviewers" in readme,
            evidence="release_grade is ready, frontier symbolic gate passes, reproducibility manifest exists.",
            prepared_response="Give reviewers the ten-minute command path plus machine-readable manifests.",
            points=7,
        ),
        _scenario(
            persona="hosted-ci reviewer",
            scenario="Local tests are not enough.",
            severity="high",
            attack="Hosted CI must be green on the published commit for public confidence.",
            passed=hosted_ci.get("status") != "pass"
            and any("Hosted CI" in str(blocker) for blocker in world_class_blockers),
            evidence=f"hosted_ci.status={hosted_ci.get('status')}; world-class blockers keep hosted CI visible.",
            prepared_response="Do not claim this gate until the published commit has green hosted CI.",
            points=6,
            external_limit=True,
        ),
        _scenario(
            persona="hugging-face reviewer",
            scenario="The Hugging Face path may be hand-wavy.",
            severity="medium",
            attack="A local bundle is not the same as validated public Hub URLs.",
            passed=hf_public.get("status") != "pass"
            and (root / "reports/huggingface_release_manifest.json").exists()
            and (root / "reports/huggingface_offline_validation.json").exists()
            and any("Public Hugging Face" in str(blocker) for blocker in world_class_blockers),
            evidence="Local HF bundle and offline validation exist; public URL validation remains a blocker.",
            prepared_response="Publish and validate real dataset/model/Space URLs before claiming this gate.",
            points=5,
            external_limit=True,
        ),
        _scenario(
            persona="privacy reviewer",
            scenario="Future human-event data may leak personal information.",
            severity="critical",
            attack="Interaction traces can expose voice, identity, behavior, and private context.",
            passed=_has_all(human_protocol_doc, ("consent", "withdrawal", "redaction", "retention"))
            and human_protocol.get("status") == "pass",
            evidence="docs/human_event_corpus_protocol.md and human_event_protocol_audit.json define the privacy gate.",
            prepared_response="Keep natural data out until consent, redaction, and retention checks pass.",
            points=7,
        ),
        _scenario(
            persona="public-claims reviewer",
            scenario="The launch copy may overclaim frontier status.",
            severity="critical",
            attack="Prestige-oriented claims without external evidence would damage credibility.",
            passed=frontier.get("world_class_ready") is False
            and critical.get("status") == "fail"
            and float(critical.get("capped_score", 0.0)) <= 70.0
            and _has_all(claim_ledger, ("Claims Not Made", "frontier-model parity", "human-subject behavioral results")),
            evidence="frontier_judgement keeps world_class_ready=false and claim ledger lists non-claims.",
            prepared_response="Lead with evidence, not predicted acclaim; preserve the 70/100 external-validation cap.",
            points=8,
        ),
        _scenario(
            persona="employer-affiliation reviewer",
            scenario="The README may imply employer endorsement.",
            severity="medium",
            attack="A public artifact should not imply employer/client affiliation.",
            passed="Personal Work Disclaimer" in readme
            and "not affiliated with, endorsed by, sponsored by, or representative of any current or former employer" in readme,
            evidence="README includes a personal-work disclaimer.",
            prepared_response="Keep personal independent R&D wording in all public surfaces.",
            points=4,
        ),
        _scenario(
            persona="hostile-lab reviewer",
            scenario="The authors have not steelmanned the strongest objections.",
            severity="high",
            attack="A serious lab reviewer will ask the hardest questions first.",
            passed=_has_all(hostile, ("synthetic", "leak", "baseline"))
            and _has_all(author, ("fix", "limit"))
            and "skeptical" in reviewer_guide.lower()
            and "world_class_ready=false" in rubric,
            evidence="HOSTILE_REVIEW, AUTHOR_RESPONSE, reviewer guide, and rubric preserve hostile framing.",
            prepared_response="Use the hostile review as the public map of known attacks and responses.",
            points=7,
        ),
        _scenario(
            persona="external-review reviewer",
            scenario="A simulated gauntlet is not independent review.",
            severity="critical",
            attack="Simulated humans cannot replace real external replication or endorsement.",
            passed=external_review.get("status") != "pass"
            and any("external review" in str(blocker).lower() for blocker in world_class_blockers),
            evidence="No external_review_validation.json pass is present; the world-class blocker remains active.",
            prepared_response="State plainly that this gauntlet is internal preparation only.",
            points=10,
            external_limit=True,
        ),
    ]

    total_points = sum(float(row["points"]) for row in scenarios)
    answered_points = sum(float(row["points"]) for row in scenarios if row["pass"])
    unanswered = [row for row in scenarios if not row["pass"]]
    external_limits = [row for row in scenarios if row["external_limit"]]
    external_limit_points = sum(float(row["points"]) for row in external_limits if row["pass"])
    answered_or_documented_score = answered_points / total_points * 100.0 if total_points else 0.0
    resolved_score = (answered_points - external_limit_points) / total_points * 100.0 if total_points else 0.0
    if unanswered:
        status = "fail"
    elif external_limits:
        status = "pass_with_external_limits"
    else:
        status = "pass"
    return {
        "generated_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "status": status,
        "adversarial_preparedness_score": round(resolved_score, 2),
        "answered_or_documented_score": round(answered_or_documented_score, 2),
        "external_limit_points": round(external_limit_points, 2),
        "bar": 95,
        "scenario_count": len(scenarios),
        "unanswered_count": len(unanswered),
        "external_limit_count": len(external_limits),
        "cannot_satisfy_external_review": True,
        "world_class_ready_substitute": False,
        "scope": (
            "Deterministic internal simulation of hostile reviewer personas. It improves preparedness, "
            "but it is not independent external review, not human-subject validation, and not public Hub validation."
        ),
        "summary": {
            "answered_or_documented": len(scenarios) - len(unanswered),
            "unanswered": [row["scenario"] for row in unanswered],
            "documented_external_limits": [row["scenario"] for row in external_limits],
        },
        "scenarios": scenarios,
    }


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Simulated Reviewer Gauntlet",
        "",
        "This is a deterministic internal adversarial-preparedness report. It does not replace actual external review, independent replication, hosted CI, public Hugging Face validation, or consented human-event data.",
        "",
        f"- Status: `{report['status']}`",
        f"- Resolved preparedness score: `{report['adversarial_preparedness_score']}/100`",
        f"- Answered-or-documented score: `{report['answered_or_documented_score']}/100`",
        f"- Scenarios: `{report['scenario_count']}`",
        f"- External limits documented: `{report['external_limit_count']}`",
        f"- Can satisfy external-review gate: `{not report['cannot_satisfy_external_review']}`",
        "",
        "| Persona | Severity | Scenario | Status | Evidence |",
        "| --- | --- | --- | --- | --- |",
    ]
    for row in report["scenarios"]:
        lines.append(
            "| {persona} | {severity} | {scenario} | `{status}` | {evidence} |".format(
                persona=row["persona"],
                severity=row["severity"],
                scenario=row["scenario"],
                status=row["status"],
                evidence=str(row["evidence"]).replace("|", "\\|"),
            )
        )
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "A `pass_with_external_limits` gauntlet means the repository has a prepared answer or an explicitly documented limitation for each simulated hostile-review scenario. The resolved preparedness score is capped when a scenario needs real external evidence. It does not mean the artifact has been reviewed by an independent person.",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run nanoIM's deterministic simulated reviewer gauntlet.")
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--out", type=Path, default=Path("reports/simulated_reviewer_gauntlet.json"))
    parser.add_argument("--markdown-out", type=Path, default=Path("reports/simulated_reviewer_gauntlet.md"))
    args = parser.parse_args()

    report = build_gauntlet(args.root)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    args.markdown_out.parent.mkdir(parents=True, exist_ok=True)
    args.markdown_out.write_text(render_markdown(report), encoding="utf-8")
    print(json.dumps(report, indent=2, sort_keys=True))
    if report["status"] == "fail":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
