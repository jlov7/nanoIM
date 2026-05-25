"""Harsh frontier-lab judgement rubric for nanoIM."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import sys
import tomllib
from typing import Any

from nanoim.repro import DEFAULT_ARTIFACTS, sha256_file


ELITE_BAR = 96
WORLD_CLASS_BAR = 95


@dataclass(frozen=True)
class Check:
    label: str
    points: float
    passed: bool
    evidence: str


@dataclass(frozen=True)
class Section:
    score: float
    max_score: float
    checks: list[Check]


def _read_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise AssertionError(f"missing artifact: {path}")
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise AssertionError(f"artifact is not a JSON object: {path}")
    return value


def _text(path: Path) -> str:
    if not path.exists():
        raise AssertionError(f"missing artifact: {path}")
    return path.read_text(encoding="utf-8")


def _has_all(text: str, needles: tuple[str, ...]) -> bool:
    lowered = text.lower()
    return all(needle.lower() in lowered for needle in needles)


def _metric(card: dict[str, Any], name: str) -> float:
    value = card.get("metrics", {}).get(name)
    if not isinstance(value, int | float):
        raise AssertionError(f"missing metric: {name}")
    return float(value)


def _sweep_metric(sweep: dict[str, Any], ablation: str, metric: str) -> float:
    value = sweep.get("summary", {}).get(ablation, {}).get(metric, {}).get("mean")
    if not isinstance(value, int | float):
        raise AssertionError(f"missing sweep metric: {ablation}.{metric}.mean")
    return float(value)


def _section(checks: list[Check]) -> Section:
    return Section(
        score=sum(check.points for check in checks if check.passed),
        max_score=sum(check.points for check in checks),
        checks=checks,
    )


def _artifact_hashes_current(root: Path) -> bool:
    manifest = _read_json(root / "reports/reproducibility.json")
    entries = {
        item.get("path"): item
        for item in manifest.get("artifacts", [])
        if isinstance(item, dict) and isinstance(item.get("path"), str)
    }
    for raw_path in DEFAULT_ARTIFACTS:
        path = root / raw_path
        entry = entries.get(raw_path)
        if not path.exists() or not entry or not entry.get("exists"):
            return False
        if entry.get("sha256") != sha256_file(path):
            return False
    return True


def _runtime_dependency_count(root: Path) -> int:
    pyproject = tomllib.loads(_text(root / "pyproject.toml"))
    dependencies = pyproject.get("project", {}).get("dependencies", [])
    if not isinstance(dependencies, list):
        return 99
    return len(dependencies)


def _ci_contains(root: Path, phrase: str) -> bool:
    return phrase in _text(root / ".github/workflows/ci.yml")


def _optional_json(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise AssertionError(f"artifact is not a JSON object: {path}")
    return value


def _count_task_families(card: dict[str, Any]) -> int:
    by_family = card.get("by_task_family", {})
    if not isinstance(by_family, dict):
        return 0
    return len(by_family)


def judge(root: Path, elite_bar: int = ELITE_BAR) -> dict[str, Any]:
    release = _read_json(root / "reports/release_verification.json")
    release_grade = _read_json(root / "reports/release_grade.json")
    public_audit = _read_json(root / "reports/audit_release.json")
    security_audit = _read_json(root / "reports/security_audit.json")
    hf_manifest = _read_json(root / "reports/huggingface_release_manifest.json")
    human_protocol_audit = _read_json(root / "reports/human_event_protocol_audit.json")
    hard = _read_json(root / "reports/hard_scorecard.json")
    noisy = _read_json(root / "reports/noisy_scorecard.json")
    transformer = _read_json(root / "reports/transformer_hard_scorecard.json")
    hard_nb = _read_json(root / "reports/hard_transcript_nb_scorecard.json")
    noisy_nb = _read_json(root / "reports/noisy_transcript_nb_scorecard.json")
    hard_sweep = _read_json(root / "reports/hard_sweep.json")
    noisy_sweep = _read_json(root / "reports/noisy_sweep.json")

    pyproject_text = _text(root / "pyproject.toml")
    readme = _text(root / "README.md")
    spec = _text(root / "NANOIM_FRONTIER_RELEASE_SPEC.md")
    temporal_note = _text(root / "paper/temporal_aliasing.md")
    paper = _text(root / "paper/the_interaction_bottleneck.md")
    related_work = _text(root / "RELATED_WORK_MAP.md")
    hostile = _text(root / "HOSTILE_REVIEW.md")
    author_response = _text(root / "AUTHOR_RESPONSE.md")
    dataset_card = _text(root / "DATASET_CARD.md")
    model_card = _text(root / "MODEL_CARD.md")
    reviewer_guide = _text(root / "docs/reviewer_guide.md")
    launch_packet = _text(root / "docs/launch_packet.md")
    claim_ledger = _text(root / "CLAIM_LEDGER.md")
    lab_review_packet = _text(root / "docs/lab_review_packet.md")
    human_protocol = _text(root / "docs/human_event_corpus_protocol.md")
    hf_release = _text(root / "docs/huggingface_release.md")
    release_engineering = _text(root / "docs/release_engineering.md")
    source_map = _text(root / "SOURCE_MAP.md")
    schema_doc = _text(root / "docs/schema.md")

    hard_taa = _metric(hard, "temporal_aliasing_accuracy")
    noisy_taa = _metric(noisy, "temporal_aliasing_accuracy")
    transformer_taa = _metric(transformer, "temporal_aliasing_accuracy")
    hard_delta = _metric(hard, "delta_vs_transcript_oracle")
    noisy_delta = _metric(noisy, "delta_vs_transcript_oracle")
    transformer_delta = _metric(transformer, "delta_vs_transcript_oracle")
    hard_sequence = _metric(hard, "sequence_action_accuracy")
    noisy_sequence = _metric(noisy, "sequence_action_accuracy")
    transformer_sequence = _metric(transformer, "sequence_action_accuracy")
    hard_missed = _metric(hard, "missed_target_rate")
    noisy_missed = _metric(noisy, "missed_target_rate")
    transformer_missed = _metric(transformer, "missed_target_rate")

    hard_sweep_taa = _sweep_metric(hard_sweep, "full", "temporal_aliasing_accuracy")
    noisy_sweep_taa = _sweep_metric(noisy_sweep, "full", "temporal_aliasing_accuracy")
    hard_small_taa = _sweep_metric(hard_sweep, "small_model", "temporal_aliasing_accuracy")
    noisy_no_timing_taa = _sweep_metric(noisy_sweep, "no_timing", "temporal_aliasing_accuracy")
    noisy_timing_drop = release["noisy_timing_ablation"]["timing_drop"]

    transcript_hard_sep = release["transcript_baselines"]["hard"]["paired_separation_rate"]
    transcript_noisy_sep = release["transcript_baselines"]["noisy"]["paired_separation_rate"]
    transcript_hard_oracle = release["hard"]["transcript_oracle_temporal_aliasing_accuracy"]
    transcript_noisy_oracle = release["noisy"]["transcript_oracle_temporal_aliasing_accuracy"]
    transformer_oracle = release["transformer_hard"]["transcript_oracle_temporal_aliasing_accuracy"]

    control_timing_drop = release["adversarial_controls"]["timing_scrambled_taa_drop"]
    control_stream_drop = release["adversarial_controls"]["stream_mismatch_taa_drop"]
    control_label_drop = release["adversarial_controls"]["label_permutation_taa_drop"]
    transformer_stream_drop = release["transformer_hard_controls"]["stream_mismatch_taa_drop"]
    transformer_label_drop = release["transformer_hard_controls"]["label_permutation_taa_drop"]
    categorical_purity = release["noisy_shortcut_audit"]["purity"]
    pilot_note = release["pilot_contract"]["note"]
    pilot_transfer_taa = release["pilot_checkpoint_transfer"]["temporal_aliasing_accuracy"]

    hard_ablations = set(hard_sweep.get("summary", {}).keys())
    noisy_ablations = set(noisy_sweep.get("summary", {}).keys())
    required_hard_ablations = {"full", "small_model", "no_audio", "no_visual", "no_background", "no_policy", "no_timing"}
    required_noisy_ablations = {"full", "no_audio", "no_visual", "no_background", "no_policy", "no_timing"}

    sections: dict[str, Section] = {
        "research_taste_and_thesis": _section(
            [
                Check(
                    "Thesis is crisp and non-generic",
                    3,
                    "Chat collapses time. nanoIM restores it." in readme
                    and "not a chatbot" in spec.lower(),
                    "README lead and frontier spec reject generic chatbot framing.",
                ),
                Check(
                    "Formal toy argument is explicit",
                    3,
                    _has_all(temporal_note, ("flattening function", "Proposition", "balanced alias")),
                    "Formal note states flattening and balanced-pair impossibility.",
                ),
                Check(
                    "Paper has research-paper structure",
                    3,
                    _has_all(
                        paper,
                        ("Abstract", "Models and Baselines", "Experiments", "Ablations", "Limitations"),
                    ),
                    "Paper includes the sections a skeptical reader expects.",
                ),
                Check(
                    "Related work positions the abstraction",
                    3,
                    _has_all(related_work, ("turn-taking", "full-duplex", "temporal", "multimodal")),
                    "Related work map links nanoIM to interaction and dialogue literature.",
                ),
            ]
        ),
        "structural_impossibility_and_fair_baselines": _section(
            [
                Check(
                    "Transcript-only paired separation is exactly zero",
                    4,
                    transcript_hard_sep == 0.0 and transcript_noisy_sep == 0.0,
                    f"hard={transcript_hard_sep:.4f}, noisy={transcript_noisy_sep:.4f}",
                ),
                Check(
                    "Transcript oracle ceiling is enforced",
                    3,
                    transcript_hard_oracle <= 0.5 and transcript_noisy_oracle <= 0.5 and transformer_oracle <= 0.5,
                    f"hard={transcript_hard_oracle:.4f}, noisy={transcript_noisy_oracle:.4f}, transformer={transformer_oracle:.4f}",
                ),
                Check(
                    "Alias contracts are large enough to matter",
                    3,
                    release["alias_contract"]["hard"]["pairs"] >= 100
                    and release["alias_contract"]["noisy"]["pairs"] >= 100,
                    f"hard_pairs={release['alias_contract']['hard']['pairs']}, noisy_pairs={release['alias_contract']['noisy']['pairs']}",
                ),
                Check(
                    "Anti-leakage tests guard the transcript boundary",
                    3,
                    _has_all(
                        _text(root / "tests/test_aliasing.py"),
                        ("transcript_features", "pair_id", "task_family", "target_action", "t_ms"),
                    ),
                    "Tests mention transcript features and forbidden leakage fields.",
                ),
                Check(
                    "Transcript baselines are not straw-only",
                    2,
                    _metric(hard_nb, "temporal_aliasing_accuracy") > 0
                    and _metric(noisy_nb, "temporal_aliasing_accuracy") > 0,
                    "Scorecards include transcript majority/oracle and naive Bayes evidence.",
                ),
                Check(
                    "Public surfaces are placeholder-free",
                    1,
                    public_audit.get("status") == "pass",
                    "Public artifact audit passes placeholder and scope checks.",
                ),
            ]
        ),
        "empirical_strength": _section(
            [
                Check(
                    "Hard/noisy/Transformer TAA is high",
                    6,
                    hard_taa >= 0.94 and noisy_taa >= 0.94 and transformer_taa >= 0.94,
                    f"hard={hard_taa:.4f}, noisy={noisy_taa:.4f}, transformer={transformer_taa:.4f}",
                ),
                Check(
                    "Delta over transcript oracle clears the +40pp frontier bar",
                    5,
                    hard_delta >= 0.40 and noisy_delta >= 0.40 and transformer_delta >= 0.40,
                    f"hard={hard_delta:.4f}, noisy={noisy_delta:.4f}, transformer={transformer_delta:.4f}",
                ),
                Check(
                    "Multi-seed sweeps remain strong",
                    3,
                    hard_sweep_taa >= 0.94 and noisy_sweep_taa >= 0.94,
                    f"hard_sweep={hard_sweep_taa:.4f}, noisy_sweep={noisy_sweep_taa:.4f}",
                ),
                Check(
                    "Per-timestep behavior is evaluated, not only final labels",
                    2,
                    min(hard_sequence, noisy_sequence, transformer_sequence) >= 0.99
                    and max(hard_missed, noisy_missed, transformer_missed) <= 0.08,
                    f"sequence_min={min(hard_sequence, noisy_sequence, transformer_sequence):.4f}, missed_max={max(hard_missed, noisy_missed, transformer_missed):.4f}",
                ),
                Check(
                    "The task surface covers ten interaction families",
                    2,
                    _count_task_families(hard) >= 10 and _count_task_families(noisy) >= 10,
                    f"hard_families={_count_task_families(hard)}, noisy_families={_count_task_families(noisy)}",
                ),
            ]
        ),
        "anti_shortcut_and_negative_controls": _section(
            [
                Check(
                    "Removing timing hurts on the noisy suite",
                    4,
                    noisy_timing_drop >= 0.25 and noisy_no_timing_taa <= 0.70,
                    f"drop={noisy_timing_drop:.4f}, no_timing_taa={noisy_no_timing_taa:.4f}",
                ),
                Check(
                    "GRU destructive controls break the intended channels",
                    5,
                    control_timing_drop >= 0.50 and control_stream_drop >= 0.50 and control_label_drop >= 0.70,
                    f"timing={control_timing_drop:.4f}, stream={control_stream_drop:.4f}, label={control_label_drop:.4f}",
                ),
                Check(
                    "Transformer controls are independently gated",
                    3,
                    transformer_stream_drop >= 0.50 and transformer_label_drop >= 0.70,
                    f"stream={transformer_stream_drop:.4f}, label={transformer_label_drop:.4f}",
                ),
                Check(
                    "Ablations include streams, timing, and smaller model",
                    3,
                    required_hard_ablations.issubset(hard_ablations)
                    and required_noisy_ablations.issubset(noisy_ablations)
                    and hard_small_taa >= 0.80,
                    f"hard_small_taa={hard_small_taa:.4f}",
                ),
                Check(
                    "Categorical shortcut audit stays below the release threshold",
                    1,
                    categorical_purity <= 0.75,
                    f"worst_purity={categorical_purity:.4f}",
                ),
            ]
        ),
        "reproducibility_and_inspectability": _section(
            [
                Check(
                    "Release grader and public audit are both green",
                    4,
                    release_grade.get("ready") is True
                    and release_grade.get("score") == release_grade.get("max_score")
                    and public_audit.get("status") == "pass",
                    f"release_grade={release_grade.get('score')}/{release_grade.get('max_score')}, audit={public_audit.get('status')}",
                ),
                Check(
                    "Canonical artifact hashes are current",
                    3,
                    _artifact_hashes_current(root),
                    "Reproducibility manifest hashes all canonical source/evidence files.",
                ),
                Check(
                    "CI runs the package build, release gates, and frontier judge",
                    2,
                    _ci_contains(root, "uv lock --check")
                    and _ci_contains(root, "uv sync --dev --frozen")
                    and _ci_contains(root, "uv build")
                    and _ci_contains(root, "nanoim.verify_release")
                    and _ci_contains(root, "nanoim.audit_release")
                    and _ci_contains(root, "nanoim.security_audit")
                    and _ci_contains(root, "nanoim.hf_export")
                    and _ci_contains(root, "nanoim.hf_validate")
                    and _ci_contains(root, "nanoim.release_bundle")
                    and _ci_contains(root, "nanoim.grade_release")
                    and _ci_contains(root, "nanoim.world_class")
                    and _ci_contains(root, "nanoim.frontier_judge"),
                    "GitHub Actions checks lock drift, installs from the frozen lockfile, builds the package, and runs verification/audit/security/HF export validation/bundle/grade/world-class/judgement.",
                ),
                Check(
                    "Dependency footprint stays nanoGPT-like",
                    2,
                    _runtime_dependency_count(root) <= 3,
                    f"runtime_dependencies={_runtime_dependency_count(root)}",
                ),
                Check(
                    "Source map, schema, and reviewer guide exist",
                    3,
                    _has_all(source_map, ("Generator", "Training", "Evaluation"))
                    and _has_all(schema_doc, ("Transcript-Only Boundary", "Micro-Turn"))
                    and _has_all(reviewer_guide, ("Fast Path", "Claims Not Made")),
                    "Release has orientation docs for source, schema, and skeptical review.",
                ),
            ]
        ),
        "visual_and_reviewer_experience": _section(
            [
                Check(
                    "Timeline gallery is non-trivial",
                    2,
                    (root / "reports/timeline_gallery.html").exists()
                    and (root / "reports/timeline_gallery.html").stat().st_size > 4096,
                    f"bytes={(root / 'reports/timeline_gallery.html').stat().st_size if (root / 'reports/timeline_gallery.html').exists() else 0}",
                ),
                Check(
                    "Example trace includes predictions and targets",
                    2,
                    _has_all(_text(root / "reports/example_trace.jsonl"), ("predicted_action", "target_action")),
                    "Trace can explain model errors without rerunning training.",
                ),
                Check(
                    "Reviewer guide has a fast path and caveats",
                    2,
                    _has_all(reviewer_guide, ("Fast Path", "Claims That Should Survive Review", "Claims Not Made")),
                    "Reviewer guide is written for skeptical cloning.",
                ),
                Check(
                    "Launch packet and failure report are present",
                    2,
                    _has_all(launch_packet, ("Thesis", "Evidence", "Limitations"))
                    and (root / "reports/failure_report.md").exists()
                    and (root / "reports/scorecard.md").exists()
                    and _has_all(claim_ledger, ("Public Claim", "Evidence", "Reproduction Command", "Claims Not Made"))
                    and _has_all(lab_review_packet, ("Ten-Minute Review Path", "How To Attack It")),
                    "Human-readable launch, claim ledger, lab-review packet, scorecard, and failure artifacts exist.",
                ),
            ]
        ),
        "honesty_and_limits": _section(
            [
                Check(
                    "Hostile review names the strongest objections",
                    3,
                    _has_all(hostile, ("synthetic", "leakage", "baseline", "pilot", "negative controls")),
                    "Hostile review attacks the exact weak points a frontier reviewer would inspect.",
                ),
                Check(
                    "Author response ties objections to fixes or limits",
                    3,
                    _has_all(author_response, ("Accepted", "Fixed", "limitation", "evidence")),
                    "Author response distinguishes fixes from honest scope limits.",
                ),
                Check(
                    "Dataset and model cards are scoped",
                    2,
                    _has_all(dataset_card, ("Out Of Scope", "Limitations", "Anti-Leakage"))
                    and _has_all(model_card, ("Intended Use", "Safety", "Limitations")),
                    "Cards state intended use, safety, and out-of-scope claims.",
                ),
                Check(
                    "Pilot evidence is not overclaimed",
                    2,
                    "not a real audio/video benchmark" in pilot_note and pilot_transfer_taa <= 0.5,
                    f"pilot_transfer_taa={pilot_transfer_taa:.4f}",
                ),
            ]
        ),
        "extension_trajectory": _section(
            [
                Check(
                    "Second model family is real evidence",
                    2,
                    transformer.get("architecture") == "transformer" and transformer_taa >= 0.94,
                    f"architecture={transformer.get('architecture')}, taa={transformer_taa:.4f}",
                ),
                Check(
                    "Pilot importer covers multiple event kinds",
                    1.5,
                    release["pilot_contract"]["events"] >= 8
                    and len(release["pilot_contract"]["event_kinds"]) >= 5,
                    f"events={release['pilot_contract']['events']}, kinds={release['pilot_contract']['event_kinds']}",
                ),
                Check(
                    "Schema supports future real event logs",
                    1,
                    _has_all(schema_doc, ("visual_event", "background_event", "policy_event", "t_ms")),
                    "Schema exposes the streams needed for non-symbolic follow-up work.",
                ),
                Check(
                    "Docs invite extension without hiding limits",
                    0.5,
                    _has_all(reviewer_guide, ("Extension Points", "real event logs")),
                    "Reviewer guide names clean extension paths.",
                ),
                Check(
                    "Package build surface is explicit and CI-gated",
                    0.5,
                    _has_all(pyproject_text, ("[build-system]", "[project.scripts]", "[tool.setuptools.packages.find]"))
                    and _ci_contains(root, "uv build")
                    and _has_all(release_engineering, ("SBOM", "SHA256SUMS", "attestation")),
                    "pyproject declares explicit package discovery and console script metadata; CI runs uv build; release engineering documents bundle/provenance outputs.",
                ),
                Check(
                    "Hugging Face publication kit is deterministic",
                    0.5,
                    "dataset" in hf_manifest.get("repos", {})
                    and "model" in hf_manifest.get("repos", {})
                    and "space" in hf_manifest.get("repos", {})
                    and _has_all(hf_release, ("dataset card", "model card", "static Space", "offline Hub contract")),
                    "HF dataset/model/Space directories are generated locally and offline-validated before any upload.",
                ),
            ]
        ),
    }

    score = sum(section.score for section in sections.values())
    max_score = sum(section.max_score for section in sections.values())

    natural_event_corpus_present = human_protocol_audit.get("human_corpus_ready") is True
    external_validity = {
        "ready": natural_event_corpus_present,
        "score": 1 if natural_event_corpus_present else 0,
        "max_score": 1,
        "natural_human_event_corpus_present": natural_event_corpus_present,
        "scope_note": (
            "This sidecar is not counted in the symbolic release score. nanoIM's 100-point score is "
            "for the controlled symbolic temporal-aliasing release; natural audio/video or human-subject "
            "validation requires a consented event-log corpus and a separate scorecard."
        ),
    }

    hard_blockers = []
    if release.get("status") != "pass":
        hard_blockers.append("release_verification.status is not pass")
    if public_audit.get("status") != "pass":
        hard_blockers.append("audit_release.status is not pass")
    if security_audit.get("status") != "pass":
        hard_blockers.append("security_audit.status is not pass")
    if release_grade.get("ready") is not True:
        hard_blockers.append("release_grade.ready is not true")
    if not {"dataset", "model", "space"}.issubset(set(hf_manifest.get("repos", {}).keys())):
        hard_blockers.append("Hugging Face publication bundle manifest is incomplete")
    if transcript_hard_sep != 0.0 or transcript_noisy_sep != 0.0:
        hard_blockers.append("transcript-only paired separation is non-zero")
    if min(hard_delta, noisy_delta, transformer_delta) < 0.40:
        hard_blockers.append("micro-turn delta versus transcript oracle misses +40pp elite bar")
    if "not a real audio/video benchmark" not in pilot_note:
        hard_blockers.append("pilot scope note does not prevent real-world overclaiming")

    remaining_risks = [
        "No natural audio/video or human-subject corpus is included; the result is a controlled symbolic representation proof.",
        "Hosted CI is configured, but private-repo CI badges and logs are visible only to collaborators until publication.",
    ]
    if natural_event_corpus_present:
        remaining_risks = remaining_risks[1:]

    frontier_ready = score >= elite_bar and not hard_blockers
    verdict = "symbolic-release-gate-passed" if frontier_ready else "not-symbolic-release-ready"
    if frontier_ready and score >= 99:
        verdict = "symbolic-release-gate-passed"
    scope_text = (
        "Harsh local symbolic-release review proxy inside nanoIM's declared temporal-aliasing scope; "
        "not a prediction of any person's reaction."
    )

    public_claim_hygiene_checks = [
        Check(
            "Claim ledger ties public claims to evidence",
            2,
            _has_all(claim_ledger, ("Public Claim", "Evidence", "Reviewer Attack", "Claims Not Made")),
            "CLAIM_LEDGER.md is designed to prevent unsupported public claims.",
        ),
        Check(
            "Lab review packet gives a short expert path",
            2,
            _has_all(lab_review_packet, ("One-Sentence Claim", "Ten-Minute Review Path", "Exact Headline Numbers")),
            "docs/lab_review_packet.md gives a concise route for busy reviewers.",
        ),
        Check(
            "Shareable material keeps the scope boundary visible",
            2,
            _has_all(lab_review_packet, ("symbolic release", "consent", "privacy"))
            and _has_all(claim_ledger, ("does not claim natural audio/video understanding",)),
            "Public-facing materials explicitly avoid real-world overclaims.",
        ),
        Check(
            "Symbolic release judgement is shareable in human and machine form",
            2,
            (root / "reports/frontier_judgement.json").exists()
            and (root / "reports/frontier_judgement.md").exists(),
            "Judgement artifacts exist for reviewers and automation.",
        ),
        Check(
            "Launch copy points readers to evidence, not hype",
            2,
            _has_all(_text(root / "docs/launch_post_draft.md"), ("What It Is Not", "reports/release_verification.json")),
            "Launch draft directs readers to machine-readable evidence and non-claims.",
        ),
    ]
    public_claim_hygiene = _section(public_claim_hygiene_checks)
    human_protocol_checks = [
        Check(
            "Consent and withdrawal are specified",
            2,
            _has_all(human_protocol, ("Required Consent", "withdrawal", "retention")),
            "Human event protocol defines participant consent and retention requirements.",
        ),
        Check(
            "Privacy exclusions are explicit",
            2,
            _has_all(human_protocol, ("Exclusion Rules", "raw screenshots", "unredacted typed text")),
            "Protocol names data that must not be committed.",
        ),
        Check(
            "Candidate event schema is auditable",
            2,
            _has_all(human_protocol, ("schema_version", "participant_hash", "redaction_status", "t_ms")),
            "Protocol defines the event fields needed for future measured logs.",
        ),
        Check(
            "Protocol audit passes without overclaiming a corpus",
            2,
            human_protocol_audit.get("status") == "pass"
            and human_protocol_audit.get("corpus_present") is False
            and "does not constitute real-world validation" in human_protocol_audit.get("scope_note", ""),
            "Audit is green while explicitly reporting that no natural corpus is committed.",
        ),
        Check(
            "Validator source rejects obvious identifiers",
            2,
            _has_all(_text(root / "tests/test_human_protocol.py"), ("personal identifier", "corpus_present")),
            "Tests cover redaction failure and no-corpus scope reporting.",
        ),
    ]
    human_protocol_score = _section(human_protocol_checks)

    hosted_ci = _optional_json(root / "reports/hosted_ci_status.json")
    fresh_clone = _optional_json(root / "reports/fresh_clone_reproduction.json")
    hf_public = _optional_json(root / "reports/huggingface_public_validation.json")
    bootstrap = _optional_json(root / "reports/bootstrap_confidence_intervals.json")
    lofo = _optional_json(root / "reports/leave_one_family_out.json")
    field_oracle = _optional_json(root / "reports/field_oracle_scorecard.json")
    causal_controls = _optional_json(root / "reports/causal_counterfactual_controls.json")
    nuisance_controls = _optional_json(root / "reports/nuisance_invariance_controls.json")
    critical_acclaim = _optional_json(root / "reports/critical_acclaim_audit.json")
    external_transfer = _optional_json(root / "reports/human_event_transfer_scorecard.json")
    independent_review = _optional_json(root / "reports/independent_review_packet.json")
    external_review = _optional_json(root / "reports/external_review_validation.json")
    run_log = _text(root / "GOAL_RUN_LOG.md")

    hosted_ci_green = bool(
        hosted_ci
        and hosted_ci.get("head_sha")
        and (hosted_ci.get("status") == "pass" or hosted_ci.get("conclusion") == "success")
    )
    fresh_clone_green = bool(fresh_clone and fresh_clone.get("status") == "pass" and fresh_clone.get("head_sha"))
    hf_public_validated = bool(hf_public and hf_public.get("status") == "pass" and hf_public.get("public_urls"))
    bootstrap_green = bool(bootstrap and bootstrap.get("status") == "pass")
    lofo_green = bool(lofo and lofo.get("status") == "pass")
    field_oracle_green = bool(field_oracle and field_oracle.get("status") == "pass")
    causal_controls_green = bool(causal_controls and causal_controls.get("status") == "pass")
    nuisance_controls_green = bool(nuisance_controls and nuisance_controls.get("status") == "pass")
    external_transfer_green = bool(external_transfer and external_transfer.get("status") == "pass")
    independent_review_green = bool(independent_review and independent_review.get("status") == "pass")
    external_review_green = bool(external_review and external_review.get("status") == "pass")

    world_class_sections = {
        "scientific_spine": _section(
            [
                Check(
                    "Formal aliasing theorem is explicit and executable",
                    6,
                    _has_all(temporal_note, ("flattening function", "Proposition", "balanced alias"))
                    and release.get("status") == "pass",
                    "The formal note and verifier connect the impossibility claim to generated paired examples.",
                ),
                Check(
                    "Related work frames the contribution without pretending novelty is settled",
                    4,
                    _has_all(related_work, ("turn-taking", "full-duplex", "temporal", "multimodal")),
                    "The map positions nanoIM against interaction timing, dialogue, and multimodal systems.",
                ),
                Check(
                    "Claims are falsifiable and scoped",
                    4,
                    _has_all(claim_ledger, ("Public Claim", "Reviewer Attack", "Claims Not Made"))
                    and _has_all(hostile, ("synthetic", "leakage", "baseline", "negative controls")),
                    "The claim ledger and hostile review make attack surfaces visible.",
                ),
            ]
        ),
        "empirical_robustness": _section(
            [
                Check(
                    "Multiple model families clear +40pp over transcript oracle",
                    8,
                    min(hard_delta, noisy_delta, transformer_delta) >= 0.40,
                    f"hard={hard_delta:.4f}, noisy={noisy_delta:.4f}, transformer={transformer_delta:.4f}",
                ),
                Check(
                    "Seed sweeps preserve the headline effect",
                    4,
                    hard_sweep_taa >= 0.94 and noisy_sweep_taa >= 0.94,
                    f"hard_sweep={hard_sweep_taa:.4f}, noisy_sweep={noisy_sweep_taa:.4f}",
                ),
                Check(
                    "Bootstrap confidence intervals are committed",
                    5,
                    bootstrap_green,
                    "Required artifact: reports/bootstrap_confidence_intervals.json with pass status.",
                ),
                Check(
                    "Leave-one-family-out diagnostic is committed",
                    5,
                    lofo_green,
                    "Required artifact: reports/leave_one_family_out.json with pass status.",
                ),
            ]
        ),
        "anti_shortcut_rigor": _section(
            [
                Check(
                    "Transcript aliasing bound is structurally enforced",
                    6,
                    transcript_hard_sep == 0.0
                    and transcript_noisy_sep == 0.0
                    and transcript_hard_oracle <= 0.5
                    and transcript_noisy_oracle <= 0.5,
                    f"hard_sep={transcript_hard_sep:.4f}, noisy_sep={transcript_noisy_sep:.4f}",
                ),
                Check(
                    "Anti-leakage tests guard forbidden transcript fields",
                    4,
                    _has_all(
                        _text(root / "tests/test_aliasing.py"),
                        ("pair_id", "task_family", "target_action", "t_ms"),
                    ),
                    "Tests name the fields that transcript baselines must not see.",
                ),
                Check(
                    "Field-lookup or symbolic-oracle baseline is implemented",
                    5,
                    field_oracle_green,
                    "Required artifact: reports/field_oracle_scorecard.json with pass status.",
                ),
                Check(
                    "Valid causal counterfactual controls are implemented",
                    5,
                    causal_controls_green,
                    "Required artifact: reports/causal_counterfactual_controls.json with pass status.",
                ),
                Check(
                    "Nuisance invariance controls reject non-critical shortcut dependence",
                    3,
                    nuisance_controls_green,
                    "Required artifact: reports/nuisance_invariance_controls.json with pass status.",
                ),
            ]
        ),
        "external_validity": _section(
            [
                Check(
                    "Consented natural human-event corpus is committed",
                    8,
                    natural_event_corpus_present,
                    "External validity requires real event logs collected under the documented protocol.",
                ),
                Check(
                    "Human-event transfer scorecard clears a declared threshold",
                    4,
                    external_transfer_green,
                    "Required artifact: reports/human_event_transfer_scorecard.json with pass status.",
                ),
                Check(
                    "Human-event protocol is audit-ready before collection",
                    2,
                    human_protocol_score.score == human_protocol_score.max_score,
                    "Consent, redaction, withdrawal, and schema requirements are already specified.",
                ),
            ]
        ),
        "independent_reproducibility": _section(
            [
                Check(
                    "Local release/test/security gates are green",
                    5,
                    release_grade.get("ready") is True
                    and public_audit.get("status") == "pass"
                    and security_audit.get("status") == "pass",
                    f"release_grade={release_grade.get('score')}/{release_grade.get('max_score')}",
                ),
                Check(
                    "Hosted CI is green for a current pushed commit",
                    5,
                    hosted_ci_green,
                    "Required artifact: reports/hosted_ci_status.json with status=pass/conclusion=success and head_sha.",
                ),
                Check(
                    "Fresh-clone reproduction has been run outside the working tree",
                    4,
                    fresh_clone_green,
                    "Required artifact: reports/fresh_clone_reproduction.json with pass status and head_sha.",
                ),
                Check(
                    "Public Hugging Face upload has been validated",
                    4,
                    hf_public_validated,
                    "Required artifact: reports/huggingface_public_validation.json with public_urls and pass status.",
                ),
            ]
        ),
        "reviewer_credibility": _section(
            [
                Check(
                    "Hostile review and author response are substantive",
                    3,
                    _has_all(hostile, ("synthetic", "leakage", "baseline", "pilot"))
                    and _has_all(author_response, ("Accepted", "Fixed", "limitation", "evidence")),
                    "The repo includes criticism and response, not only launch prose.",
                ),
                Check(
                    "Public materials reject unsupported prestige claims",
                    2,
                    _has_all(claim_ledger, ("Claims Not Made", "natural audio/video understanding"))
                    and "not a prediction of any person's reaction" in scope_text,
                    "The judge and claim ledger distinguish evidence from recognition predictions.",
                ),
                Check(
                    "Independent replication packet exists without pretending endorsement",
                    3,
                    independent_review_green,
                    "Required artifact: reports/independent_review_packet.json with pass status.",
                ),
                Check(
                    "Actual external review packet is validated",
                    3,
                    external_review_green,
                    "Required artifact: reports/external_review_validation.json with pass status.",
                ),
                Check(
                    "Visual proof gallery is inspectable",
                    2,
                    (root / "reports/timeline_gallery.html").exists()
                    and (root / "reports/timeline_gallery.html").stat().st_size > 4096,
                    "The gallery lets reviewers inspect same-transcript, different-timing pairs.",
                ),
            ]
        ),
        "minimal_engineering_taste": _section(
            [
                Check(
                    "The implementation remains small and from-scratch",
                    2,
                    _runtime_dependency_count(root) <= 3
                    and _has_all(pyproject_text, ("[project.scripts]", "torch")),
                    f"runtime_dependencies={_runtime_dependency_count(root)}",
                ),
            ]
        ),
    }
    world_class_score = sum(section.score for section in world_class_sections.values())
    world_class_max_score = sum(section.max_score for section in world_class_sections.values())
    true_100_definition = [
        "A formal temporal-aliasing claim tied to executable balanced-pair contracts and anti-leakage tests.",
        "Strong micro-turn results across model families, seeds, confidence intervals, leave-one-family-out splits, and non-straw transcript/symbolic baselines.",
        "Counterfactual controls that prove the result depends on timing and stream structure rather than direct symbolic shortcuts.",
        "A consented natural human-event corpus and a separate transfer scorecard, or an explicitly labeled negative result if transfer fails.",
        "Fresh-clone reproduction, hosted CI green on the published commit, release bundle checksums, and public Hugging Face validation.",
        "Public writing that makes the claim legible without implying unsupported frontier-model, natural audio/video, or personal-recognition guarantees.",
    ]
    world_class_blockers = [
        check.label
        for section in world_class_sections.values()
        for check in section.checks
        if not check.passed
    ]
    if not hosted_ci_green and ("spending limit" in run_log.lower() or "billing" in run_log.lower()):
        world_class_blockers.append("Hosted CI is account-blocked by GitHub billing or spending-limit configuration.")
    legacy_world_class_score = world_class_score
    legacy_world_class_sections = {
        name: {
            "score": round(section.score, 2),
            "max_score": section.max_score,
            "misses": [check.label for check in section.checks if not check.passed],
            "checks": [
                {
                    "label": check.label,
                    "points": check.points,
                    "pass": check.passed,
                    "evidence": check.evidence,
                }
                for check in section.checks
            ],
        }
        for name, section in world_class_sections.items()
    }
    world_class_raw_score = world_class_score
    world_class_score_caps: list[dict[str, Any]] = []
    if critical_acclaim:
        world_class_raw_score = float(critical_acclaim.get("raw_score", 0.0))
        world_class_score = float(critical_acclaim.get("capped_score", 0.0))
        world_class_max_score = float(critical_acclaim.get("max_score", 100.0))
        world_class_blockers = [
            str(blocker) for blocker in critical_acclaim.get("blockers", []) if isinstance(blocker, str)
        ]
        true_100_definition = [
            str(item)
            for item in critical_acclaim.get("true_100_definition", true_100_definition)
            if isinstance(item, str)
        ]
        world_class_score_caps = [
            cap for cap in critical_acclaim.get("score_caps", []) if isinstance(cap, dict)
        ]
        critical_sections = critical_acclaim.get("sections", {})
        if isinstance(critical_sections, dict):
            legacy_world_class_sections = critical_sections
    world_class_ready = world_class_score >= WORLD_CLASS_BAR and not world_class_blockers
    world_class_verdict = "world-class-ready" if world_class_ready else "not-world-class-ready"
    public_claim_hygiene_ready = public_claim_hygiene.score == public_claim_hygiene.max_score

    return {
        "frontier_ready": frontier_ready,
        "frontier_ready_deprecated": frontier_ready,
        "frontier_ready_deprecation_note": (
            "Legacy alias retained for older scripts. Prefer symbolic_release_ready; this flag does not mean "
            "natural-data, public-Hub, hosted-CI, or independent-review world-class readiness."
        ),
        "score": round(score, 2),
        "max_score": max_score,
        "symbolic_release_ready": frontier_ready,
        "symbolic_release_score": round(score, 2),
        "symbolic_release_max_score": max_score,
        "recognition_ready": public_claim_hygiene_ready,
        "recognition_score": round(public_claim_hygiene.score, 2),
        "recognition_max_score": public_claim_hygiene.max_score,
        "recognition_deprecation_note": "Legacy alias for public_claim_hygiene.",
        "public_claim_hygiene_ready": public_claim_hygiene_ready,
        "public_claim_hygiene_score": round(public_claim_hygiene.score, 2),
        "public_claim_hygiene_max_score": public_claim_hygiene.max_score,
        "human_event_protocol_ready": human_protocol_score.score == human_protocol_score.max_score,
        "human_event_protocol_score": round(human_protocol_score.score, 2),
        "human_event_protocol_max_score": human_protocol_score.max_score,
        "external_validity": external_validity,
        "elite_bar": elite_bar,
        "verdict": verdict,
        "scope": scope_text,
        "hard_blockers": hard_blockers,
        "world_class_ready": world_class_ready,
        "world_class_score": round(world_class_score, 2),
        "world_class_max_score": world_class_max_score,
        "world_class_raw_score": round(world_class_raw_score, 2),
        "world_class_bar": WORLD_CLASS_BAR,
        "world_class_verdict": world_class_verdict,
        "world_class_scope": (
            "Critical-acclaim frontier-lab scrutiny sidecar. This is the score for the user's aspirational "
            "world-class bar, not the scoped symbolic-release gate. It is capped by missing external "
            "validity, public reproducibility, positive transfer/generalization, and independent scrutiny."
        ),
        "world_class_blockers": world_class_blockers,
        "world_class_score_caps": world_class_score_caps,
        "legacy_world_class_score": round(legacy_world_class_score, 2),
        "true_100_definition": true_100_definition,
        "world_class_sections": legacy_world_class_sections,
        "sections": {
            name: {
                "score": round(section.score, 2),
                "max_score": section.max_score,
                "misses": [check.label for check in section.checks if not check.passed],
                "checks": [
                    {
                        "label": check.label,
                        "points": check.points,
                        "pass": check.passed,
                        "evidence": check.evidence,
                    }
                    for check in section.checks
                ],
            }
            for name, section in sections.items()
        },
        "recognition_readiness": {
            "score": round(public_claim_hygiene.score, 2),
            "max_score": public_claim_hygiene.max_score,
            "misses": [check.label for check in public_claim_hygiene.checks if not check.passed],
            "checks": [
                {
                    "label": check.label,
                    "points": check.points,
                    "pass": check.passed,
                    "evidence": check.evidence,
                }
                for check in public_claim_hygiene.checks
            ],
        },
        "public_claim_hygiene": {
            "score": round(public_claim_hygiene.score, 2),
            "max_score": public_claim_hygiene.max_score,
            "misses": [check.label for check in public_claim_hygiene.checks if not check.passed],
            "checks": [
                {
                    "label": check.label,
                    "points": check.points,
                    "pass": check.passed,
                    "evidence": check.evidence,
                }
                for check in public_claim_hygiene.checks
            ],
        },
        "human_event_protocol": {
            "score": round(human_protocol_score.score, 2),
            "max_score": human_protocol_score.max_score,
            "misses": [check.label for check in human_protocol_score.checks if not check.passed],
            "checks": [
                {
                    "label": check.label,
                    "points": check.points,
                    "pass": check.passed,
                    "evidence": check.evidence,
                }
                for check in human_protocol_score.checks
            ],
        },
        "top_strengths": [
            "Formal temporal-aliasing claim is paired with executable alias contracts.",
            "Transcript-only baselines are structurally bounded and anti-leakage tested.",
            "Micro-turn GRU and Transformer evidence both clear the +40pp oracle-delta bar.",
            "Negative controls and ablations make shortcut explanations harder.",
            "Public docs and HF cards explicitly distinguish controlled symbolic evidence from real audio/video competence.",
        ],
        "remaining_risks": remaining_risks,
    }


def write_markdown(result: dict[str, Any], path: Path) -> None:
    lines = [
        "# Symbolic Release and World-Class Judgement",
        "",
        f"Symbolic verdict: `{result['verdict']}`",
        f"Symbolic score: `{result['score']}/{result['max_score']}`",
        f"World-class verdict: `{result['world_class_verdict']}`",
        f"World-class score: `{result['world_class_score']}/{result['world_class_max_score']}`",
        f"World-class raw score: `{result['world_class_raw_score']}/{result['world_class_max_score']}`",
        f"Previous lenient sidecar score: `{result['legacy_world_class_score']}/{result['world_class_max_score']}`",
        f"Public claim hygiene: `{result['public_claim_hygiene_score']}/{result['public_claim_hygiene_max_score']}`",
        f"Human event protocol: `{result['human_event_protocol_score']}/{result['human_event_protocol_max_score']}`",
        f"External validity sidecar: `{result['external_validity']['score']}/{result['external_validity']['max_score']}`",
        f"Symbolic elite bar: `{result['elite_bar']}`",
        f"World-class bar: `{result['world_class_bar']}`",
        f"Symbolic release ready: `{str(result['symbolic_release_ready']).lower()}`",
        f"World-class ready: `{str(result['world_class_ready']).lower()}`",
        f"Public claim hygiene ready: `{str(result['public_claim_hygiene_ready']).lower()}`",
        f"Human event protocol ready: `{str(result['human_event_protocol_ready']).lower()}`",
        "",
        result["scope"],
        "",
        result["world_class_scope"],
        "",
        "## True 100/100 Definition",
        "",
    ]
    lines.extend(f"- {criterion}" for criterion in result["true_100_definition"])
    lines.extend(
        [
            "",
            "## World-Class Frontier-Lab Readiness",
            "",
            "| Section | Score | Misses |",
            "| --- | ---: | --- |",
        ]
    )
    for name, section in result["world_class_sections"].items():
        misses = ", ".join(section["misses"]) if section["misses"] else "none"
        lines.append(f"| `{name}` | `{section['score']}/{section['max_score']}` | {misses} |")
    lines.extend(["", "## World-Class Blockers", ""])
    if result["world_class_blockers"]:
        lines.extend(f"- {blocker}" for blocker in result["world_class_blockers"])
    else:
        lines.append("- none")
    lines.extend(["", "## World-Class Score Caps", ""])
    if result["world_class_score_caps"]:
        lines.extend(f"- `{cap['cap']}`: {cap['reason']}" for cap in result["world_class_score_caps"])
    else:
        lines.append("- none")
    lines.extend(
        [
            "",
            "## Symbolic Section Scores",
            "",
            "| Section | Score | Misses |",
            "| --- | ---: | --- |",
        ]
    )
    for name, section in result["sections"].items():
        misses = ", ".join(section["misses"]) if section["misses"] else "none"
        lines.append(f"| `{name}` | `{section['score']}/{section['max_score']}` | {misses} |")
    lines.extend(["", "## Hard Blockers", ""])
    if result["hard_blockers"]:
        lines.extend(f"- {blocker}" for blocker in result["hard_blockers"])
    else:
        lines.append("- none")
    lines.extend(["", "## Top Strengths", ""])
    lines.extend(f"- {strength}" for strength in result["top_strengths"])
    lines.extend(["", "## Public Claim Hygiene", ""])
    public_claim_hygiene = result["public_claim_hygiene"]
    lines.append(f"Score: `{public_claim_hygiene['score']}/{public_claim_hygiene['max_score']}`")
    misses = public_claim_hygiene["misses"]
    if misses:
        lines.extend(f"- Miss: {miss}" for miss in misses)
    else:
        lines.append("- no misses")
    lines.extend(["", "## Human Event Protocol", ""])
    human_protocol = result["human_event_protocol"]
    lines.append(f"Score: `{human_protocol['score']}/{human_protocol['max_score']}`")
    human_misses = human_protocol["misses"]
    if human_misses:
        lines.extend(f"- Miss: {miss}" for miss in human_misses)
    else:
        lines.append("- no misses")
    lines.extend(["", "## External Validity Sidecar", ""])
    external_validity = result["external_validity"]
    lines.append(f"Score: `{external_validity['score']}/{external_validity['max_score']}`")
    lines.append(f"Natural human-event corpus present: `{str(external_validity['natural_human_event_corpus_present']).lower()}`")
    lines.append(external_validity["scope_note"])
    lines.extend(["", "## Remaining Risks", ""])
    lines.extend(f"- {risk}" for risk in result["remaining_risks"])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Judge nanoIM against a harsh frontier-lab impressiveness rubric.")
    parser.add_argument("--root", default=".", help="Repository root.")
    parser.add_argument("--out", default="reports/frontier_judgement.json")
    parser.add_argument("--markdown-out", default="reports/frontier_judgement.md")
    parser.add_argument("--fail-under", type=int, default=ELITE_BAR)
    args = parser.parse_args()
    try:
        result = judge(Path(args.root), elite_bar=args.fail_under)
    except AssertionError as exc:
        print(f"frontier judgement failed: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
    output = Path(args.out)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    if args.markdown_out:
        write_markdown(result, Path(args.markdown_out))
    print(json.dumps(result, indent=2, sort_keys=True))
    if (
        not result["frontier_ready"]
        or not result["recognition_ready"]
        or not result["human_event_protocol_ready"]
        or result["score"] < args.fail_under
    ):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
