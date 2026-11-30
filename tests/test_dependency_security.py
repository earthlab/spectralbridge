"""Regression guard for the November 2026 aiohttp security refresh."""

from pathlib import Path
import sys

from packaging.version import Version

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib


ROOT = Path(__file__).resolve().parents[1]


def test_every_locked_aiohttp_variant_contains_november_security_fixes():
    lock = tomllib.loads((ROOT / "uv.lock").read_text(encoding="utf-8"))
    versions = [p["version"] for p in lock["package"] if p["name"] == "aiohttp"]
    assert versions, "Ray's default extra must retain a locked aiohttp dependency"
    # GHSA-24c4-3p7v-29cm and GHSA-jm3w-gw2p-xjfj affect <=3.14.3.
    assert all(Version(version) >= Version("3.14.4") for version in versions)


def test_supported_newer_python_branches_retain_security_fixes():
    from packaging.markers import Marker, default_environment

    fixed = {
        "aiohttp": "3.14.4",
        "certifi": "2026.10.18",
        "filelock": "4.2.1",
        "jupyter-server": "2.21.0",
        "jupyterlab": "4.6.4",
        "msgpack": "1.2.3",
        "multidict": "6.9.1",
        "opentelemetry-api": "1.45.2",
        "pillow": "13.0.0",
        "pyasn1": "0.6.5",
        "soupsieve": "4.0.0",
        "tornado": "6.6.1",
        "urllib3": "2.8.0",
        "virtualenv": "21.14.10",
    }
    lock = tomllib.loads((ROOT / "uv.lock").read_text(encoding="utf-8"))
    for python in ("3.11.5", "3.12.0"):
        for platform in ("linux", "darwin", "win32"):
            env = default_environment()
            env.update(
                python_full_version=python,
                python_version=".".join(python.split(".")[:2]),
                sys_platform=platform,
            )
            found = set()
            for package in lock["package"]:
                name = package["name"]
                markers = package.get("resolution-markers", [])
                if name not in fixed or (
                    markers and not any(Marker(m).evaluate(env) for m in markers)
                ):
                    continue
                found.add(name)
                assert Version(package["version"]) >= Version(fixed[name]), (
                    name, package["version"], python, platform
                )
            assert found == set(fixed)
