"""Audit built package artifacts for release-critical contents."""

from __future__ import annotations

import argparse
from collections.abc import Iterable
from email.parser import Parser
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from typing import Any
import zipfile

from nanoim import __version__
from nanoim.repro import sha256_file


REQUIRED_WHEEL_FILES = (
    "nanoim/__init__.py",
    "nanoim/__main__.py",
    "nanoim/calibration.py",
    "nanoim/data/generate.py",
    "nanoim/data/human_protocol.py",
    "nanoim/eval.py",
    "nanoim/train.py",
    "nanoim/hf_export.py",
    "nanoim/hf_validate.py",
    "nanoim/package_audit.py",
    "nanoim/release_bundle.py",
)

REQUIRED_SDIST_FILES = (
    "pyproject.toml",
    "README.md",
    "LICENSE",
    "nanoim/__init__.py",
    "nanoim/__main__.py",
    "nanoim/data/generate.py",
    "nanoim/data/human_protocol.py",
    "nanoim/package_audit.py",
    "tests/test_human_protocol.py",
)

REQUIRED_DEPENDENCIES = ("numpy", "pyyaml", "torch")
FORBIDDEN_ROOT_PREFIXES = ("data/", "dist/", "reports/", "runs/")
FORBIDDEN_NAME_PARTS = ("__pycache__", ".pyc", ".pyo", ".env", ".DS_Store")
FORBIDDEN_TEXT_SNIPPETS = (
    "/" + "Users/",
    "OPENAI" + "_API_KEY",
    "ANTHROPIC" + "_API_KEY",
    "HUGGING_FACE" + "_HUB_TOKEN",
    "HF" + "_TOKEN=",
)
DEPENDENCY_NAME_RE = re.compile(r"^[A-Za-z0-9_.-]+")


def _check(name: str, passed: bool, detail: str) -> dict[str, Any]:
    return {"name": name, "pass": passed, "detail": detail}


def _dist_artifacts(dist: Path) -> tuple[Path | None, Path | None, list[str]]:
    wheels = sorted(dist.glob("nanoim-*.whl"))
    sdists = sorted(dist.glob("nanoim-*.tar.gz"))
    failures: list[str] = []
    if len(wheels) != 1:
        failures.append(f"expected exactly one wheel under {dist}, found {len(wheels)}")
    if len(sdists) != 1:
        failures.append(f"expected exactly one sdist under {dist}, found {len(sdists)}")
    return (wheels[0] if len(wheels) == 1 else None, sdists[0] if len(sdists) == 1 else None, failures)


def _metadata_name(names: Iterable[str], suffix: str) -> str | None:
    matches = sorted(name for name in names if name.endswith(suffix))
    return matches[0] if len(matches) == 1 else None


def _wheel_audit(wheel: Path | None) -> tuple[list[dict[str, Any]], list[str], dict[str, Any]]:
    checks: list[dict[str, Any]] = []
    failures: list[str] = []
    metadata: dict[str, Any] = {}
    if wheel is None:
        return checks, failures, metadata

    with zipfile.ZipFile(wheel) as archive:
        names = archive.namelist()
        name_set = set(names)
        metadata_path = _metadata_name(names, ".dist-info/METADATA")
        entry_points_path = _metadata_name(names, ".dist-info/entry_points.txt")
        wheel_metadata_path = _metadata_name(names, ".dist-info/WHEEL")
        license_path = _metadata_name(names, ".dist-info/licenses/LICENSE")

        missing_modules = [path for path in REQUIRED_WHEEL_FILES if path not in name_set]
        checks.append(_check("wheel_required_modules_present", not missing_modules, f"missing={missing_modules}"))
        if missing_modules:
            failures.append("wheel is missing required nanoim modules")

        forbidden_names = _forbidden_archive_names(names, allow_tests=False)
        checks.append(_check("wheel_has_no_forbidden_paths", not forbidden_names, f"hits={forbidden_names[:20]}"))
        if forbidden_names:
            failures.append("wheel contains forbidden paths")

        if metadata_path:
            parsed = Parser().parsestr(archive.read(metadata_path).decode("utf-8"))
            requires = [_dependency_name(value) for value in parsed.get_all("Requires-Dist", [])]
            metadata.update(
                {
                    "name": parsed.get("Name"),
                    "version": parsed.get("Version"),
                    "requires_dist": sorted(requires),
                }
            )
            metadata_ok = parsed.get("Name") == "nanoim" and parsed.get("Version") == __version__
            deps_ok = all(dependency in requires for dependency in REQUIRED_DEPENDENCIES)
            checks.append(
                _check(
                    "wheel_metadata_matches_project",
                    metadata_ok and deps_ok,
                    f"name={parsed.get('Name')}, version={parsed.get('Version')}, requires={sorted(requires)}",
                )
            )
            if not metadata_ok or not deps_ok:
                failures.append("wheel metadata does not match pyproject expectations")
        else:
            checks.append(_check("wheel_metadata_matches_project", False, "missing METADATA"))
            failures.append("wheel metadata is missing")

        entry_points = archive.read(entry_points_path).decode("utf-8") if entry_points_path else ""
        entry_ok = "[console_scripts]" in entry_points and "nanoim = nanoim.__main__:main" in entry_points
        checks.append(_check("wheel_console_script_present", entry_ok, entry_points.strip()))
        if not entry_ok:
            failures.append("wheel console script entry point is missing")

        wheel_metadata = archive.read(wheel_metadata_path).decode("utf-8") if wheel_metadata_path else ""
        root_is_purelib = "Root-Is-Purelib: true" in wheel_metadata
        checks.append(_check("wheel_is_pure_python", root_is_purelib, wheel_metadata.strip()))
        if not root_is_purelib:
            failures.append("wheel is not marked pure Python")

        checks.append(_check("wheel_license_present", license_path is not None, f"license_path={license_path}"))
        if license_path is None:
            failures.append("wheel license file is missing")

        text_hits = _forbidden_text_hits_from_zip(archive, names)
        checks.append(_check("wheel_has_no_private_text", not text_hits, f"hits={text_hits[:20]}"))
        if text_hits:
            failures.append("wheel contains private text snippets")

    metadata["path"] = wheel.as_posix()
    metadata["sha256"] = sha256_file(wheel)
    metadata["bytes"] = wheel.stat().st_size
    return checks, failures, metadata


def _dependency_name(value: str) -> str:
    match = DEPENDENCY_NAME_RE.match(value.strip())
    return match.group(0).lower() if match else value.strip().lower()


def _sdist_audit(sdist: Path | None) -> tuple[list[dict[str, Any]], list[str], dict[str, Any]]:
    checks: list[dict[str, Any]] = []
    failures: list[str] = []
    metadata: dict[str, Any] = {}
    if sdist is None:
        return checks, failures, metadata

    with tarfile.open(sdist, "r:gz") as archive:
        names = archive.getnames()
        stripped = _strip_sdist_root(names)
        stripped_set = set(stripped)
        missing = [path for path in REQUIRED_SDIST_FILES if path not in stripped_set]
        checks.append(_check("sdist_required_files_present", not missing, f"missing={missing}"))
        if missing:
            failures.append("sdist is missing required files")

        forbidden_names = _forbidden_archive_names(stripped, allow_tests=True)
        checks.append(_check("sdist_has_no_forbidden_paths", not forbidden_names, f"hits={forbidden_names[:20]}"))
        if forbidden_names:
            failures.append("sdist contains forbidden paths")

        pkg_info_path = next((name for name in names if name.endswith("/PKG-INFO")), None)
        if pkg_info_path:
            member = archive.extractfile(pkg_info_path)
            pkg_info = member.read().decode("utf-8") if member else ""
            parsed = Parser().parsestr(pkg_info)
            metadata_ok = parsed.get("Name") == "nanoim" and parsed.get("Version") == __version__
            checks.append(
                _check(
                    "sdist_metadata_matches_project",
                    metadata_ok,
                    f"name={parsed.get('Name')}, version={parsed.get('Version')}",
                )
            )
            if not metadata_ok:
                failures.append("sdist metadata does not match project version")
        else:
            checks.append(_check("sdist_metadata_matches_project", False, "missing PKG-INFO"))
            failures.append("sdist PKG-INFO is missing")

        text_hits = _forbidden_text_hits_from_tar(archive, names)
        checks.append(_check("sdist_has_no_private_text", not text_hits, f"hits={text_hits[:20]}"))
        if text_hits:
            failures.append("sdist contains private text snippets")

    metadata["path"] = sdist.as_posix()
    metadata["sha256"] = sha256_file(sdist)
    metadata["bytes"] = sdist.stat().st_size
    return checks, failures, metadata


def _install_smoke_audit(wheel: Path | None) -> tuple[list[dict[str, Any]], list[str], dict[str, Any]]:
    checks: list[dict[str, Any]] = []
    failures: list[str] = []
    metadata: dict[str, Any] = {
        "enabled": wheel is not None,
        "method": "uv venv --seed + venv pip install --no-deps + module/console CLI smoke",
    }
    if wheel is None:
        return checks, failures, metadata

    with tempfile.TemporaryDirectory(prefix="nanoim-wheel-smoke-") as tmp:
        tmp_dir = Path(tmp)
        env_dir = tmp_dir / "venv"
        repo_root = wheel.parent.parent.resolve()
        uv = shutil.which("uv")
        if uv is None:
            check = _check("wheel_installs_without_dependencies", False, "uv is required for isolated install smoke")
            return [check], ["wheel install smoke could not find uv"], metadata
        smoke_env = os.environ.copy()
        smoke_env["UV_CACHE_DIR"] = (tmp_dir / "uv-cache").as_posix()
        create_env = _run(
            [uv, "venv", "--seed", "--python", sys.executable, "--no-project", env_dir.as_posix()],
            root=repo_root,
            env=smoke_env,
        )
        checks.append(_check("wheel_smoke_venv_created", create_env["returncode"] == 0, create_env["detail"]))
        if create_env["returncode"] != 0:
            failures.append("wheel install smoke could not create isolated uv venv")
            metadata["commands"] = {"create_env": create_env}
            return checks, failures, metadata

        python = _venv_python(env_dir)
        console = _venv_console_script(env_dir, "nanoim")
        venv_pip = env_dir / "bin" / "pip"
        if not venv_pip.exists():
            venv_pip = env_dir / "Scripts" / "pip.exe"
        install = _run(
            [venv_pip.as_posix(), "install", "--no-deps", wheel.resolve().as_posix()],
            root=repo_root,
            env=smoke_env,
        )
        checks.append(_check("wheel_installs_without_dependencies", install["returncode"] == 0, install["detail"]))
        if install["returncode"] != 0:
            failures.append("wheel failed isolated no-deps install smoke")
            metadata["commands"] = {"create_env": _command_summary(create_env), "install": install}
            return checks, failures, metadata

        module_version = _run([python.as_posix(), "-m", "nanoim", "--version"], root=repo_root, env=smoke_env)
        module_ok = module_version["returncode"] == 0 and module_version["stdout"].strip() == __version__
        checks.append(_check("installed_module_cli_version_runs", module_ok, module_version["detail"]))
        if not module_ok:
            failures.append("installed wheel module CLI version smoke failed")

        console_version = _run([console.as_posix(), "--version"], root=repo_root, env=smoke_env)
        console_ok = console_version["returncode"] == 0 and console_version["stdout"].strip() == __version__
        checks.append(_check("installed_console_script_version_runs", console_ok, console_version["detail"]))
        if not console_ok:
            failures.append("installed wheel console script smoke failed")

        module_help = _run([python.as_posix(), "-m", "nanoim", "--help"], root=repo_root, env=smoke_env)
        help_ok = module_help["returncode"] == 0 and "tiny symbolic interaction-model lab" in module_help["stdout"]
        checks.append(_check("installed_module_cli_help_runs", help_ok, module_help["detail"]))
        if not help_ok:
            failures.append("installed wheel module CLI help smoke failed")

    metadata["commands"] = {
        "create_env": _command_summary(create_env),
        "install": _command_summary(install),
        "module_version": _command_summary(module_version),
        "console_version": _command_summary(console_version),
        "module_help": _command_summary(module_help),
    }
    return checks, failures, metadata


def _venv_python(env_dir: Path) -> Path:
    if sys.platform == "win32":
        return env_dir / "Scripts" / "python.exe"
    return env_dir / "bin" / "python"


def _venv_console_script(env_dir: Path, name: str) -> Path:
    if sys.platform == "win32":
        return env_dir / "Scripts" / f"{name}.exe"
    return env_dir / "bin" / name


def _run(command: list[str], *, root: Path, env: dict[str, str] | None = None) -> dict[str, Any]:
    completed = subprocess.run(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        timeout=120,
        check=False,
        cwd=root,
        env=env,
    )
    stdout = _sanitize_output(completed.stdout, root=root)
    return {
        "command": _redact_command(command),
        "returncode": completed.returncode,
        "stdout": stdout,
        "detail": f"returncode={completed.returncode}, output={stdout[-600:]}",
    }


def _sanitize_output(text: str, *, root: Path) -> str:
    sanitized = text.replace(root.as_posix(), "<repo>")
    sanitized = re.sub(r"/private/[^ \n]+", "<tmp>", sanitized)
    sanitized = re.sub(r"/var/[^ \n]+", "<tmp>", sanitized)
    sanitized = re.sub(r"/tmp/[^ \n]+", "<tmp>", sanitized)
    return sanitized.strip()


def _redact_command(command: list[str]) -> list[str]:
    redacted = []
    for part in command:
        part_path = Path(part)
        if part.endswith(".whl"):
            redacted.append("<wheel>")
        elif "nanoim-wheel-smoke-" in part:
            executable_names = {"python", "python.exe", "nanoim", "nanoim.exe"}
            if part_path.name in executable_names:
                redacted.append(f"<venv>/{part_path.name}")
            else:
                redacted.append("<venv>")
        elif part_path.name == "uv":
            redacted.append("uv")
        elif "/" in part and part_path.name.startswith("python"):
            redacted.append(part_path.name)
        else:
            redacted.append(part_path.name if part.endswith(("/python", "/python.exe", "/nanoim", "/nanoim.exe")) else part)
    return redacted


def _command_summary(result: dict[str, Any]) -> dict[str, Any]:
    return {
        "command": result["command"],
        "returncode": result["returncode"],
        "stdout": result["stdout"],
    }


def _strip_sdist_root(names: Iterable[str]) -> list[str]:
    stripped = []
    for name in names:
        parts = Path(name).parts
        if len(parts) > 1:
            stripped.append(Path(*parts[1:]).as_posix())
    return stripped


def _forbidden_archive_names(names: Iterable[str], *, allow_tests: bool) -> list[str]:
    hits = []
    for raw_name in names:
        name = raw_name.replace("\\", "/")
        if any(part in name for part in FORBIDDEN_NAME_PARTS):
            hits.append(name)
            continue
        if any(name.startswith(prefix) for prefix in FORBIDDEN_ROOT_PREFIXES):
            hits.append(name)
            continue
        if not allow_tests and name.startswith("tests/"):
            hits.append(name)
    return sorted(hits)


def _forbidden_text_hits_from_zip(archive: zipfile.ZipFile, names: Iterable[str]) -> list[str]:
    hits: list[str] = []
    for name in names:
        if not name.endswith((".py", ".txt", ".md", "METADATA", "WHEEL", "entry_points.txt")):
            continue
        try:
            text = archive.read(name).decode("utf-8")
        except UnicodeDecodeError:
            continue
        for snippet in FORBIDDEN_TEXT_SNIPPETS:
            if snippet in text:
                hits.append(f"{name}:{snippet}")
    return sorted(hits)


def _forbidden_text_hits_from_tar(archive: tarfile.TarFile, names: Iterable[str]) -> list[str]:
    hits: list[str] = []
    for name in names:
        if not name.endswith((".py", ".txt", ".md", ".toml", "PKG-INFO")):
            continue
        member = archive.extractfile(name)
        if member is None:
            continue
        try:
            text = member.read().decode("utf-8")
        except UnicodeDecodeError:
            continue
        for snippet in FORBIDDEN_TEXT_SNIPPETS:
            if snippet in text:
                hits.append(f"{name}:{snippet}")
    return sorted(hits)


def audit_package_artifacts(root: Path, *, install_smoke: bool = True) -> dict[str, Any]:
    dist = root / "dist"
    wheel, sdist, artifact_failures = _dist_artifacts(dist)
    checks = [
        _check(
            "exactly_one_wheel_and_sdist",
            not artifact_failures,
            f"wheel={wheel.name if wheel else None}, sdist={sdist.name if sdist else None}, failures={artifact_failures}",
        )
    ]
    wheel_checks, wheel_failures, wheel_metadata = _wheel_audit(wheel)
    sdist_checks, sdist_failures, sdist_metadata = _sdist_audit(sdist)
    smoke_checks, smoke_failures, smoke_metadata = _install_smoke_audit(wheel) if install_smoke else ([], [], {"enabled": False})
    checks.extend(wheel_checks)
    checks.extend(sdist_checks)
    checks.extend(smoke_checks)
    failures = artifact_failures + wheel_failures + sdist_failures + smoke_failures
    return {
        "status": "pass" if not failures else "fail",
        "version": __version__,
        "dist_dir": dist.as_posix(),
        "artifacts": {
            "wheel": wheel_metadata,
            "sdist": sdist_metadata,
            "install_smoke": smoke_metadata,
        },
        "checks": checks,
        "failures": failures,
        "scope": (
            "Local package artifact audit. It verifies built wheel/sdist metadata, expected nanoim CLI modules, "
            "console script entry point, license inclusion, absence of obvious private/generated paths, and isolated "
            "wheel install/module/console CLI smoke behavior."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit built nanoIM wheel and sdist artifacts.")
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--out", type=Path, default=Path("reports/package_audit.json"))
    parser.add_argument("--no-install-smoke", action="store_true", help="Skip isolated wheel install and CLI smoke checks.")
    args = parser.parse_args()
    result = audit_package_artifacts(args.root, install_smoke=not args.no_install_smoke)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2, sort_keys=True))
    if result["status"] != "pass":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
