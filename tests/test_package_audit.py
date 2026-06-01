from __future__ import annotations

from io import BytesIO
from pathlib import Path
import tarfile
import zipfile

from nanoim import __version__
from nanoim import package_audit
from nanoim.package_audit import (
    REQUIRED_SDIST_FILES,
    REQUIRED_WHEEL_FILES,
    audit_package_artifacts,
)


def test_package_audit_accepts_valid_wheel_and_sdist(tmp_path: Path) -> None:
    _write_wheel(tmp_path / f"dist/nanoim-{__version__}-py3-none-any.whl")
    _write_sdist(tmp_path / f"dist/nanoim-{__version__}.tar.gz")

    report = audit_package_artifacts(tmp_path, install_smoke=False)

    assert report["status"] == "pass"
    assert report["artifacts"]["wheel"]["version"] == __version__
    assert report["artifacts"]["sdist"]["path"].endswith(".tar.gz")


def test_package_audit_rejects_missing_console_script(tmp_path: Path) -> None:
    _write_wheel(tmp_path / f"dist/nanoim-{__version__}-py3-none-any.whl", entry_points="")
    _write_sdist(tmp_path / f"dist/nanoim-{__version__}.tar.gz")

    report = audit_package_artifacts(tmp_path, install_smoke=False)

    assert report["status"] == "fail"
    assert any("console script" in failure for failure in report["failures"])


def test_package_audit_rejects_private_text(tmp_path: Path) -> None:
    _write_wheel(tmp_path / f"dist/nanoim-{__version__}-py3-none-any.whl", private_text=True)
    _write_sdist(tmp_path / f"dist/nanoim-{__version__}.tar.gz")

    report = audit_package_artifacts(tmp_path, install_smoke=False)

    assert report["status"] == "fail"
    assert any("private text" in failure for failure in report["failures"])


def test_package_audit_includes_install_smoke_failures(tmp_path: Path, monkeypatch) -> None:
    _write_wheel(tmp_path / f"dist/nanoim-{__version__}-py3-none-any.whl")
    _write_sdist(tmp_path / f"dist/nanoim-{__version__}.tar.gz")

    def fake_install_smoke(wheel: Path) -> tuple[list[dict[str, object]], list[str], dict[str, object]]:
        assert wheel.name.endswith(".whl")
        return (
            [{"name": "wheel_installs_without_dependencies", "pass": False, "detail": "boom"}],
            ["wheel failed isolated no-deps install smoke"],
            {"enabled": True, "method": "fixture"},
        )

    monkeypatch.setattr(package_audit, "_install_smoke_audit", fake_install_smoke)

    report = audit_package_artifacts(tmp_path, install_smoke=True)

    assert report["status"] == "fail"
    assert report["artifacts"]["install_smoke"]["enabled"] is True
    assert any("install smoke" in failure for failure in report["failures"])


def _write_wheel(path: Path, *, entry_points: str | None = None, private_text: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w") as archive:
        for file_name in REQUIRED_WHEEL_FILES:
            body = "# fixture\n"
            if private_text and file_name == "nanoim/__main__.py":
                private_path = "/" + "Users/example/private"
                body = f"path = '{private_path}'\n"
            archive.writestr(file_name, body)
        archive.writestr(f"nanoim-{__version__}.dist-info/licenses/LICENSE", "MIT\n")
        archive.writestr(
            f"nanoim-{__version__}.dist-info/METADATA",
            "\n".join(
                (
                    "Metadata-Version: 2.4",
                    "Name: nanoim",
                    f"Version: {__version__}",
                    "Requires-Dist: numpy>=2.4.6",
                    "Requires-Dist: pyyaml>=6.0.2",
                    "Requires-Dist: torch>=2.5.0",
                    "",
                )
            ),
        )
        archive.writestr(f"nanoim-{__version__}.dist-info/WHEEL", "Wheel-Version: 1.0\nRoot-Is-Purelib: true\n")
        archive.writestr(
            f"nanoim-{__version__}.dist-info/entry_points.txt",
            "[console_scripts]\nnanoim = nanoim.__main__:main\n" if entry_points is None else entry_points,
        )
        archive.writestr(f"nanoim-{__version__}.dist-info/RECORD", "")


def _write_sdist(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(path, "w:gz") as archive:
        _add_text(
            archive,
            f"nanoim-{__version__}/PKG-INFO",
            f"Metadata-Version: 2.4\nName: nanoim\nVersion: {__version__}\n",
        )
        for file_name in REQUIRED_SDIST_FILES:
            _add_text(archive, f"nanoim-{__version__}/{file_name}", "fixture\n")


def _add_text(archive: tarfile.TarFile, name: str, text: str) -> None:
    payload = text.encode("utf-8")
    info = tarfile.TarInfo(name)
    info.size = len(payload)
    archive.addfile(info, BytesIO(payload))
