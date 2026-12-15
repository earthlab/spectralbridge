"""Installed-wheel onboarding and numerical boundary regressions."""

import json
from pathlib import Path
import re

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
pytestmark = [pytest.mark.scientific, pytest.mark.regression]


def test_offline_package_example_executes_and_keeps_original_table(tmp_path):
    import subprocess
    import sys

    # Run as a real installed-package user would, isolated from legacy tests
    # that temporarily replace optional IO modules in the parent interpreter.
    process = subprocess.run(
        [
            sys.executable,
            "-c",
            "import json,sys; from pathlib import Path; "
            "from examples.scientific_workflows_offline import run_example; "
            "print(json.dumps(run_example(Path(sys.argv[1]))))",
            str(tmp_path),
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    assert "Arrow output on a DB-API result" not in process.stderr
    result = json.loads(process.stdout)
    assert [band["band"] for band in result["band_support"]] == [
        "Coastal", "Blue", "Green", "Red", "NIR", "SWIR1", "SWIR2"
    ]
    assert all(band["valid"] and band["fraction"] >= 0.99 for band in result["band_support"])
    summary = tmp_path / "library_summary" / "analyses" / "spectral_library"
    bounds = pd.read_parquet(summary / "species_plot_ranges.parquet").iloc[0]
    assert bounds.global_robust_upper == bounds.full_maximum == 0.42000000000000004
    assert bounds.global_values_above == bounds.global_spectra_outside == 0


def test_documented_small_python_snippet_executes():
    text = (ROOT / "docs/api/scientific-analysis.md").read_text()
    code = re.search(r"```python\n(.*?)```", text, re.S).group(1)
    scope = {}
    exec(compile(code, "docs/api/scientific-analysis.md", "exec"), scope)
    assert scope["offset"]["mean_bias"] == pytest.approx(0.1)
    visible = code.replace("2511.0", "581.0")
    with pytest.raises(ValueError, match="requires all seven bands"):
        exec(compile(visible, "visible-only", "exec"), {})


def test_wheel_quickstart_needs_no_files(tmp_path, capsys, monkeypatch):
    readme = (ROOT / "README.md").read_text()
    code = re.search(r"```python\n(.*?)```", readme, re.S).group(1)
    monkeypatch.chdir(tmp_path)
    exec(compile(code, "README.md", "exec"), {})
    assert capsys.readouterr().out.strip() == "3 0.1 0.1"
    assert not list(tmp_path.iterdir())
