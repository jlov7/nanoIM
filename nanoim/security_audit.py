"""Local release-security checks for nanoIM."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import subprocess
from typing import Iterable


SECRET_PATTERNS = (
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"(?i)\b(openai|anthropic|hf|huggingface|github)_(api_)?key\s*=\s*['\"][^'\"]{12,}"),
    re.compile(r"\bghp_[A-Za-z0-9_]{30,}"),
    re.compile(r"\bhf_[A-Za-z0-9]{30,}"),
    re.compile(r"\bsk-[A-Za-z0-9]{20,}"),
)

FORBIDDEN_TRACKED_PARTS = {
    ".venv",
    ".pytest_cache",
    "dist",
    "nanoim.egg-info",
    "__pycache__",
}

FORBIDDEN_HISTORY_PARTS = FORBIDDEN_TRACKED_PARTS | {
    ".claude",
    ".codex",
    ".cursor",
    ".specstory",
    ".vscode",
    ".env",
    ".env.local",
    ".envrc",
    "drafts",
}


def _git_files(root: Path) -> list[Path]:
    output = subprocess.check_output(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
        cwd=root,
        text=True,
    )
    return [root / line for line in output.splitlines() if line.strip()]


def _git_text(root: Path, args: list[str]) -> str:
    return subprocess.check_output(["git", *args], cwd=root, text=True)


def _check(condition: bool, name: str, detail: str) -> dict[str, object]:
    return {"name": name, "pass": condition, "detail": detail}


def _history_forbidden_paths(root: Path) -> list[str]:
    output = _git_text(root, ["log", "--all", "--name-only", "--pretty=format:"])
    hits = {
        line
        for line in output.splitlines()
        if line.strip() and any(part in FORBIDDEN_HISTORY_PARTS for part in Path(line).parts)
    }
    return sorted(hits)


def _unexpected_version_tags(root: Path, expected_public_tag: str | None) -> list[str]:
    if expected_public_tag is None:
        return []
    output = _git_text(root, ["tag", "--list", "v[0-9]*"])
    return sorted(tag for tag in output.splitlines() if tag.strip() and tag.strip() != expected_public_tag)


def _secret_hits(files: Iterable[Path], root: Path) -> list[str]:
    hits: list[str] = []
    for file_path in files:
        if file_path.suffix in {".pt", ".whl", ".gz", ".png", ".jpg", ".jpeg"}:
            continue
        try:
            text = file_path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for pattern in SECRET_PATTERNS:
            if pattern.search(text):
                hits.append(f"{file_path.relative_to(root).as_posix()}:{pattern.pattern}")
    return hits


def audit(root: Path, *, include_history: bool = False, expected_public_tag: str | None = None) -> dict[str, object]:
    files = _git_files(root)
    relative_files = [path.relative_to(root).as_posix() for path in files]
    forbidden = [
        path
        for path in relative_files
        if any(part in FORBIDDEN_TRACKED_PARTS for part in Path(path).parts)
    ]
    large = [
        f"{path.relative_to(root).as_posix()}:{path.stat().st_size}"
        for path in files
        if path.exists() and path.stat().st_size > 10 * 1024 * 1024
    ]
    secret_hits = _secret_hits(files, root)
    checks = [
        _check(not forbidden, "no_forbidden_tracked_paths", f"hits={forbidden[:20]}"),
        _check(not large, "tracked_file_size_policy", f"files_over_10mb={large[:20]}"),
        _check(not secret_hits, "secret_pattern_scan", f"hits={secret_hits[:20]}"),
        _check((root / ".hfignore").exists(), "hfignore_present", ".hfignore exists for Hub upload hygiene"),
        _check(
            (root / "hf/dataset/README.md").exists()
            and (root / "hf/model/README.md").exists()
            and (root / "hf/space/README.md").exists(),
            "hf_cards_present",
            "HF dataset/model/space cards exist",
        ),
        _check(
            (root / ".github/dependabot.yml").exists(),
            "dependabot_present",
            "Dependabot configuration exists",
        ),
        _check(
            (root / ".github/workflows/security.yml").exists(),
            "security_workflow_present",
            "Scheduled security workflow exists",
        ),
        _check(
            (root / ".github/workflows/release.yml").exists(),
            "release_workflow_present",
            "Tag/manual release workflow exists",
        ),
    ]
    public_history: dict[str, object] = {"checked": include_history}
    if include_history:
        history_forbidden = _history_forbidden_paths(root)
        unexpected_tags = _unexpected_version_tags(root, expected_public_tag)
        checks.extend(
            [
                _check(
                    not history_forbidden,
                    "no_forbidden_paths_in_git_history",
                    f"hits={history_forbidden[:20]}",
                ),
                _check(
                    not unexpected_tags,
                    "only_expected_public_version_tag",
                    f"expected={expected_public_tag!r}, unexpected={unexpected_tags[:20]}",
                ),
            ]
        )
        public_history = {
            "checked": True,
            "expected_public_tag": expected_public_tag,
            "forbidden_path_hits": history_forbidden,
            "unexpected_version_tags": unexpected_tags,
        }
    failures = [check for check in checks if not check["pass"]]
    return {
        "status": "pass" if not failures else "fail",
        "checks": checks,
        "failures": failures,
        "public_history": public_history,
        "tracked_files": len(files),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run local nanoIM release-security checks.")
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--out", type=Path, default=Path("reports/security_audit.json"))
    parser.add_argument(
        "--include-history",
        action="store_true",
        help="Also audit reachable git history and public version tags for pre-publication hygiene.",
    )
    parser.add_argument(
        "--expected-public-tag",
        help="When --include-history is set, fail if other v* version tags are present.",
    )
    args = parser.parse_args()
    result = audit(args.root, include_history=args.include_history, expected_public_tag=args.expected_public_tag)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2, sort_keys=True))
    if result["status"] != "pass":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
