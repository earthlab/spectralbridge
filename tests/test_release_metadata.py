"""Contracts for the release metadata synchronization gate."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import sys
from types import ModuleType

import pytest


def _load_script() -> ModuleType:
    path = Path(__file__).resolve().parents[1] / "scripts" / "check_release_metadata.py"
    spec = importlib.util.spec_from_file_location("release_metadata_check", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


CHECK = _load_script()


def _write_release_files(root: Path, *, version: str) -> None:
    (root / "src" / "spectralbridge").mkdir(parents=True)
    (root / "pyproject.toml").write_text(
        f'[project]\nname = "earthlab-spectralbridge"\nversion = "{version}"\n',
        encoding="utf-8",
    )
    (root / "src" / "spectralbridge" / "__init__.py").write_text(
        f'__version__ = "{version}"\n', encoding="utf-8"
    )
    (root / "CITATION.cff").write_text(f'version: "{version}"\n', encoding="utf-8")
    (root / "CHANGELOG.md").write_text(f"## [{version}] - release\n", encoding="utf-8")


def test_release_metadata_gate_accepts_synchronized_version(tmp_path: Path) -> None:
    _write_release_files(tmp_path, version="2.4.0")
    assert CHECK.validate_release_tag("v2.4.0", tmp_path) == {
        "distribution_name": "earthlab-spectralbridge",
        "import_package": "spectralbridge",
        "pyproject": "2.4.0",
        "package": "2.4.0",
        "citation": "2.4.0",
        "changelog": "2.4.0",
    }


def test_release_metadata_gate_accepts_synchronized_rc(tmp_path: Path) -> None:
    _write_release_files(tmp_path, version="2.4.0rc1")
    assert CHECK.validate_release_tag("v2.4.0rc1", tmp_path)["pyproject"] == (
        "2.4.0rc1"
    )
    assert CHECK.is_prerelease_version("2.4.0rc1") is True
    assert CHECK.is_prerelease_version("2.4.0") is False


def test_release_metadata_gate_rejects_mismatch(tmp_path: Path) -> None:
    _write_release_files(tmp_path, version="2.4.0")
    with pytest.raises(RuntimeError, match="does not match"):
        CHECK.validate_release_tag("v2.5.0", tmp_path)


def test_release_metadata_gate_rejects_wrong_distribution_name(
    tmp_path: Path,
) -> None:
    _write_release_files(tmp_path, version="2.4.0")
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text(
        pyproject.read_text(encoding="utf-8").replace(
            'name = "earthlab-spectralbridge"', 'name = "spectralbridge"'
        ),
        encoding="utf-8",
    )
    with pytest.raises(RuntimeError, match="distribution name must be"):
        CHECK.validate_release_tag("v2.4.0", tmp_path)


def test_release_metadata_gate_requires_spectralbridge_import_package(
    tmp_path: Path,
) -> None:
    _write_release_files(tmp_path, version="2.4.0")
    (tmp_path / "src" / "spectralbridge" / "__init__.py").unlink()
    with pytest.raises(RuntimeError, match="Expected import package 'spectralbridge'"):
        CHECK.validate_release_tag("v2.4.0", tmp_path)


def test_release_metadata_gate_rejects_unversioned_tag(tmp_path: Path) -> None:
    _write_release_files(tmp_path, version="2.4.0")
    with pytest.raises(RuntimeError, match="vMAJOR.MINOR.PATCH"):
        CHECK.validate_release_tag("release-2.4.0", tmp_path)


@pytest.mark.parametrize("tag", ["v2.4.0-rc1", "v2.4.0.rc1", "v2.4.0preview1"])
def test_release_metadata_gate_rejects_non_pep440_rc_tags(
    tmp_path: Path, tag: str
) -> None:
    _write_release_files(tmp_path, version="2.4.0rc1")
    with pytest.raises(RuntimeError, match="optional PEP 440"):
        CHECK.validate_release_tag(tag, tmp_path)


def test_release_workflow_reuses_candidate_for_pypi() -> None:
    workflow = (
        Path(__file__).resolve().parents[1] / ".github" / "workflows" / "release.yml"
    ).read_text(encoding="utf-8")
    assert "prerelease: ${{ needs.source-gates.outputs.is_prerelease == 'true' }}" in workflow
    assert "uses: pypa/gh-action-pypi-publish@release/v1" in workflow
    assert "environment:\n      name: pypi" in workflow
    assert "url: https://pypi.org/p/earthlab-spectralbridge" in workflow
    assert "id-token: write" in workflow
    assert "needs: [resolve-tag, source-gates, build, wheel-smoke, sdist-smoke, github-release]" in workflow
    assert "packages-dir: release-candidate/dist/" in workflow


def test_release_installs_landsat_for_test_collection():
    workflow = Path(__file__).resolve().parents[1] / ".github/workflows/release.yml"
    source_gate = workflow.read_text().split("  source-gates:", 1)[1].split("  build:", 1)[0]
    assert ".[tests,docs,analytics,landsat]" in source_gate


def test_supported_python_floor_and_release_matrix():
    import tomllib

    from packaging.specifiers import SpecifierSet
    import yaml

    root = Path(__file__).resolve().parents[1]
    project = tomllib.loads((root / "pyproject.toml").read_text())["project"]
    lock = tomllib.loads((root / "uv.lock").read_text())
    assert lock["requires-python"] == project["requires-python"] == ">=3.11.5"
    supported = SpecifierSet(project["requires-python"])
    assert "3.11.4" not in supported
    assert "3.11.5" in supported

    workflows = root / ".github" / "workflows"
    ci = yaml.safe_load((workflows / "ci.yml").read_text())["jobs"]
    release = yaml.safe_load((workflows / "release.yml").read_text())["jobs"]
    for job in (ci["unit"], release["wheel-smoke"]):
        versions = job["strategy"]["matrix"]["python-version"]
        assert {"3.11.5", "3.11", "3.12"} <= set(versions)
        assert "3.10" not in versions
    setup = next(
        step for step in release["sdist-smoke"]["steps"]
        if step.get("uses", "").startswith("actions/setup-python@")
    )
    assert setup["with"]["python-version"] == "3.11.5"
