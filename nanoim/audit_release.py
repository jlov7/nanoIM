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
    "docs/reproduction.md",
    "docs/launch_packet.md",
    "paper/temporal_aliasing.md",
    "paper/the_interaction_bottleneck.md",
    "HOSTILE_REVIEW.md",
    "AUTHOR_RESPONSE.md",
    "reports/release_verification.json",
    "reports/release_grade.json",
    "reports/frontier_judgement.json",
    "reports/frontier_judgement.md",
    "reports/human_event_protocol_audit.json",
    "reports/timeline_gallery.html",
)

TEXT_AUDIT_GLOBS = (
    "*.md",
    "docs/*.md",
    "paper/*.md",
    "reports/*.md",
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
    grade = _read_json(root / "reports/release_grade.json")
    checks.append(_check(release.get("status") == "pass", "release_verifier_passes", "release_verification.status"))
    checks.append(
        _check(
            grade.get("ready") is True and float(grade.get("score", 0)) >= 92,
            "release_grade_ready",
            f"ready={grade.get('ready')} score={grade.get('score')}/{grade.get('max_score')}",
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
                    "local review proxy 100/100",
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
    checks.append(
        _check(
            log_text.rstrip().endswith("STATUS: READY FOR HUMAN RELEASE REVIEW"),
            "run_log_ready",
            "GOAL_RUN_LOG final status",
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
