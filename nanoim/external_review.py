"""Validate external review and independent replication packets.

This validator is intentionally conservative: an absent packet is a failing
external-review gate, and simulated/internal review packets cannot pass it.
"""

from __future__ import annotations

import argparse
from datetime import UTC, datetime
import json
from pathlib import Path
import subprocess
from typing import Any


REQUIRED_COMMAND_FRAGMENTS = (
    "uv sync --dev",
    "uv run pytest",
    "nanoim.reviewer_gauntlet",
    "nanoim.world_class",
    "nanoim.frontier_judge",
)

PASSING_VERDICTS = {
    "replicated_with_limits",
    "replicated",
    "reviewed_with_limits",
}


def _git_head(root: Path) -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
    except (FileNotFoundError, subprocess.CalledProcessError):
        return "unavailable"


def _load_packet(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"{path} is not a JSON object")
    return value


def _commands_include(commands: list[Any], fragment: str) -> bool:
    return any(fragment in str(command) for command in commands)


def validate_packet(packet: dict[str, Any], *, head_sha: str) -> dict[str, Any]:
    failures: list[str] = []
    schema = packet.get("schema_version")
    if schema != "nanoim.external_review.v1":
        failures.append("schema_version must be nanoim.external_review.v1")

    reviewer = packet.get("reviewer")
    if not isinstance(reviewer, dict):
        failures.append("reviewer must be an object")
        reviewer = {}
    if not reviewer.get("name") and not reviewer.get("handle"):
        failures.append("reviewer.name or reviewer.handle is required")
    if not reviewer.get("role"):
        failures.append("reviewer.role is required")
    if packet.get("reviewer_is_internal") is True:
        failures.append("internal reviewers cannot satisfy the external-review gate")
    if packet.get("simulated") is True:
        failures.append("simulated review packets cannot satisfy the external-review gate")

    conflict = str(packet.get("conflict_statement", "")).strip()
    if len(conflict) < 12:
        failures.append("conflict_statement is required")

    commit_sha = str(packet.get("commit_sha", "")).strip()
    if not commit_sha:
        failures.append("commit_sha is required")
    elif head_sha != "unavailable" and commit_sha != head_sha:
        failures.append("commit_sha must match current HEAD")

    commands = packet.get("commands_run")
    if not isinstance(commands, list):
        failures.append("commands_run must be a list")
        commands = []
    for fragment in REQUIRED_COMMAND_FRAGMENTS:
        if not _commands_include(commands, fragment):
            failures.append(f"commands_run must include {fragment}")

    result = packet.get("result")
    if not isinstance(result, dict):
        failures.append("result must be an object")
        result = {}
    if result.get("tests_passed") is not True:
        failures.append("result.tests_passed must be true")
    if result.get("symbolic_release_reproduced") is not True:
        failures.append("result.symbolic_release_reproduced must be true")
    if result.get("world_class_ready_observed") is True:
        failures.append("world_class_ready_observed must not be true unless all external gates are actually cleared")
    verdict = result.get("verdict")
    if verdict not in PASSING_VERDICTS:
        failures.append(f"result.verdict must be one of {sorted(PASSING_VERDICTS)}")

    artifacts = packet.get("artifacts_reviewed")
    if not isinstance(artifacts, list):
        failures.append("artifacts_reviewed must be a list")
        artifacts = []
    for required in (
        "reports/frontier_judgement.json",
        "reports/critical_acclaim_audit.json",
        "reports/simulated_reviewer_gauntlet.json",
        "CLAIM_LEDGER.md",
    ):
        if required not in artifacts:
            failures.append(f"artifacts_reviewed must include {required}")

    return {
        "pass": not failures,
        "failures": failures,
        "reviewer": {
            "name": reviewer.get("name", ""),
            "handle": reviewer.get("handle", ""),
            "role": reviewer.get("role", ""),
        },
        "commit_sha": commit_sha,
        "verdict": verdict,
    }


def validate_review_dir(root: Path, review_dir: Path) -> dict[str, Any]:
    head_sha = _git_head(root)
    packet_paths = sorted(review_dir.glob("*.json")) if review_dir.exists() else []
    packet_results = []
    for path in packet_paths:
        try:
            packet = _load_packet(path)
            result = validate_packet(packet, head_sha=head_sha)
        except (json.JSONDecodeError, OSError, ValueError) as exc:
            result = {
                "pass": False,
                "failures": [str(exc)],
                "reviewer": {},
                "commit_sha": "",
                "verdict": None,
            }
        packet_results.append({"path": path.as_posix(), **result})

    passing_packets = [packet for packet in packet_results if packet["pass"]]
    status = "pass" if passing_packets else "fail"
    blockers = [] if passing_packets else ["No valid external review or independent replication packet is present."]
    return {
        "generated_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "status": status,
        "head_sha": head_sha,
        "review_dir": review_dir.as_posix(),
        "packet_count": len(packet_results),
        "passing_packet_count": len(passing_packets),
        "packets": packet_results,
        "blockers": blockers,
        "scope": (
            "Validates actual external review or independent replication packets. "
            "Simulated, internal, missing, stale-commit, or command-incomplete packets fail."
        ),
        "required_schema": {
            "schema_version": "nanoim.external_review.v1",
            "required_command_fragments": REQUIRED_COMMAND_FRAGMENTS,
            "passing_verdicts": sorted(PASSING_VERDICTS),
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate nanoIM external review packets.")
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--review-dir", type=Path, default=Path("external_review/reviews"))
    parser.add_argument("--out", type=Path, default=Path("reports/external_review_validation.json"))
    args = parser.parse_args()
    report = validate_review_dir(args.root, args.review_dir)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, sort_keys=True))
    if report["status"] != "pass":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
