"""Public-release audit checks for nanoIM."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
from typing import Any


PUBLIC_FILES = (
    "LICENSE",
    "CITATION.cff",
    ".hfignore",
    ".github/dependabot.yml",
    ".github/workflows/ci.yml",
    ".github/workflows/security.yml",
    ".github/workflows/release.yml",
    "DATASET_CARD.md",
    "MODEL_CARD.md",
    "FRONTIER_REVIEW_RUBRIC.md",
    "CLAIM_LEDGER.md",
    "README.md",
    "assets/readme/nanoim-hero.svg",
    "assets/readme/release-badges.svg",
    "assets/readme/proof-spine.svg",
    "SOURCE_MAP.md",
    "RELATED_WORK_MAP.md",
    "docs/schema.md",
    "docs/reviewer_guide.md",
    "docs/lab_review_packet.md",
    "docs/human_event_corpus_protocol.md",
    "docs/external_review_protocol.md",
    "docs/simulated_reviewer_gauntlet.md",
    "docs/reproduction.md",
    "docs/huggingface_release.md",
    "docs/release_engineering.md",
    "docs/launch_packet.md",
    "hf/README.md",
    "hf/dataset/README.md",
    "hf/model/README.md",
    "hf/space/README.md",
    "hf/space/index.html",
    "paper/temporal_aliasing.md",
    "paper/the_interaction_bottleneck.md",
    "HOSTILE_REVIEW.md",
    "AUTHOR_RESPONSE.md",
    "reports/release_verification.json",
    "reports/release_grade.json",
    "reports/frontier_judgement.json",
    "reports/frontier_judgement.md",
    "reports/human_event_protocol_audit.json",
    "reports/huggingface_release_manifest.json",
    "reports/simulated_reviewer_gauntlet.json",
    "reports/simulated_reviewer_gauntlet.md",
    "reports/unseen_seed_stress.json",
    "reports/external_review_validation.json",
    "reports/security_audit.json",
    "reports/timeline_gallery.html",
)

TEXT_AUDIT_GLOBS = (
    "*.md",
    "docs/*.md",
    "paper/*.md",
    "reports/*.md",
    "hf/*.md",
    "hf/*/*.md",
    ".github/*.yml",
    ".github/workflows/*.yml",
    "hf/space/*.html",
    "nanoim/*.py",
    "nanoim/**/*.py",
    "tests/*.py",
)

FORBIDDEN_PATTERNS = (
    re.compile(r"\bTODO\s*[:\[]"),
    re.compile(r"\bTBD\s*[:\[]"),
    re.compile(r"\bFIXME\s*[:\[]"),
    re.compile(r"\bPLACEHOLDER\s*[:\[]", re.IGNORECASE),
    re.compile(r"lorem ipsum", re.IGNORECASE),
    re.compile(r"coming soon", re.IGNORECASE),
)


def _read_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise AssertionError(f"{path} is not a JSON object")
    return value


def _check(condition: bool, name: str, detail: str) -> dict[str, Any]:
    return {"name": name, "pass": condition, "detail": detail}


def _text_files(root: Path) -> list[Path]:
    files: set[Path] = set()
    for pattern in TEXT_AUDIT_GLOBS:
        files.update(path for path in root.glob(pattern) if path.is_file())
    skip = {"GOAL_RUN_LOG.md", "nanoim/audit_release.py"}
    return sorted(path for path in files if path.relative_to(root).as_posix() not in skip)


def audit(root: Path) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []
    missing = [path for path in PUBLIC_FILES if not (root / path).exists()]
    checks.append(_check(not missing, "public_files_present", f"missing={missing}"))

    license_text = (root / "LICENSE").read_text(encoding="utf-8") if (root / "LICENSE").exists() else ""
    checks.append(_check("MIT License" in license_text, "license_present", "LICENSE declares MIT License"))

    citation = (root / "CITATION.cff").read_text(encoding="utf-8") if (root / "CITATION.cff").exists() else ""
    checks.append(
        _check(
            "nanoIM" in citation and "Jason" in citation and "repository-code" in citation,
            "citation_present",
            "CITATION.cff includes title, author, and repository-code",
        )
    )

    forbidden_hits: list[str] = []
    for path in _text_files(root):
        text = path.read_text(encoding="utf-8")
        for pattern in FORBIDDEN_PATTERNS:
            if pattern.search(text):
                forbidden_hits.append(f"{path.relative_to(root)}:{pattern.pattern}")
    checks.append(_check(not forbidden_hits, "no_placeholders", f"hits={forbidden_hits[:20]}"))

    release = _read_json(root / "reports/release_verification.json")
    security = _read_json(root / "reports/security_audit.json")
    hf_manifest = _read_json(root / "reports/huggingface_release_manifest.json")
    checks.append(_check(release.get("status") == "pass", "release_verifier_passes", "release_verification.status"))
    checks.append(
        _check(
            security.get("status") == "pass",
            "release_security_audit_passes",
            f"security_audit.status={security.get('status')}",
        )
    )
    checks.append(
        _check(
            "dataset" in hf_manifest.get("repos", {})
            and "model" in hf_manifest.get("repos", {})
            and "space" in hf_manifest.get("repos", {})
            and "does not claim natural audio/video" in hf_manifest.get("claim_boundary", ""),
            "huggingface_manifest_scoped",
            "HF bundle manifest covers dataset/model/space and states the claim boundary",
        )
    )
    checks.append(
        _check(
            release["transcript_baselines"]["hard"]["paired_separation_rate"] == 0.0
            and release["transcript_baselines"]["noisy"]["paired_separation_rate"] == 0.0,
            "transcript_pair_separation_zero",
            "hard/noisy transcript paired separation remains zero",
        )
    )
    checks.append(
        _check(
            release["pilot_checkpoint_transfer"]["temporal_aliasing_accuracy"] <= 0.5
            and "not a real audio/video benchmark" in release["pilot_contract"]["note"],
            "pilot_scope_honest",
            "pilot transfer is weak and note explicitly limits claim",
        )
    )

    dataset_card = (root / "DATASET_CARD.md").read_text(encoding="utf-8") if (root / "DATASET_CARD.md").exists() else ""
    model_card = (root / "MODEL_CARD.md").read_text(encoding="utf-8") if (root / "MODEL_CARD.md").exists() else ""
    hf_dataset_card = (
        (root / "hf/dataset/README.md").read_text(encoding="utf-8")
        if (root / "hf/dataset/README.md").exists()
        else ""
    )
    hf_model_card = (
        (root / "hf/model/README.md").read_text(encoding="utf-8")
        if (root / "hf/model/README.md").exists()
        else ""
    )
    hf_space_card = (
        (root / "hf/space/README.md").read_text(encoding="utf-8")
        if (root / "hf/space/README.md").exists()
        else ""
    )
    checks.append(
        _check(
            all(term in dataset_card for term in ("Anti-Leakage", "Out Of Scope", "Limitations")),
            "dataset_card_scoped",
            "dataset card includes anti-leakage, out-of-scope, and limitations",
        )
    )
    checks.append(
        _check(
            all(term in model_card for term in ("Intended Use", "Safety", "Limitations")),
            "model_card_scoped",
            "model card includes intended use, safety, and limitations",
        )
    )
    checks.append(
        _check(
            "license: mit" in hf_dataset_card
            and "configs:" in hf_dataset_card
            and "library_name: pytorch" in hf_model_card
            and "sdk: static" in hf_space_card,
            "huggingface_cards_scoped",
            "HF dataset/model/space cards include required metadata",
        )
    )

    readme = (root / "README.md").read_text(encoding="utf-8") if (root / "README.md").exists() else ""
    checks.append(
        _check(
            all(
                term in readme
                for term in (
                    "assets/readme/nanoim-hero.svg",
                    "assets/readme/release-badges.svg",
                    "assets/readme/proof-spine.svg",
                    "local release gate 100/100",
                    "symbolic release gate 100/100",
                    "Hugging Face",
                    "Hosted CI is enabled",
                    "Start Here For Reviewers",
                    "Personal Work Disclaimer",
                    "not affiliated with, endorsed by, sponsored by, or representative of any current or former employer",
                )
            ),
            "readme_launch_surface",
            "README includes visual assets, evidence badges, and personal-work disclaimer",
        )
    )

    log_text = (root / "GOAL_RUN_LOG.md").read_text(encoding="utf-8")
    final_status = log_text.rstrip().splitlines()[-1] if log_text.strip() else ""
    checks.append(
        _check(
            final_status
            in {
                "- STATUS: READY FOR HUMAN RELEASE REVIEW",
                "- STATUS: NOT WORLD_CLASS_READY - EXTERNAL VALIDATION REQUIRED",
            },
            "run_log_final_status_scoped",
            f"GOAL_RUN_LOG final status={final_status}",
        )
    )

    failures = [check for check in checks if not check["pass"]]
    return {
        "status": "pass" if not failures else "fail",
        "checks": checks,
        "failures": failures,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit nanoIM public-release artifacts.")
    parser.add_argument("--root", default=".")
    parser.add_argument("--out", default="reports/audit_release.json")
    args = parser.parse_args()
    result = audit(Path(args.root))
    output = Path(args.out)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2, sort_keys=True))
    if result["status"] != "pass":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
