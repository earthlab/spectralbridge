# SpectralBridge

SpectralBridge is scientific Python software for preparing and comparing
reflectance across airborne, drone and satellite sensor representations. It
serves remote-sensing researchers who need traceable intermediate products,
restart-safe processing and explicit quality checks.

Three separate workflows process NEON flightlines, supported local drone imagery,
and collections of completed products. Spectral libraries and numerical analysis
methods support downstream research. Configured sensor-like bands do not establish
agreement with independent sensor observations or field fractional cover.

[Documentation](https://earthlab.github.io/spectralbridge/) ·
[Scientific synthesis](https://earthlab.github.io/spectralbridge/spectral-library/scientific-synthesis/) ·
[Python API](https://earthlab.github.io/spectralbridge/api/) ·
[Issues](https://github.com/earthlab/spectralbridge/issues)

## Install and verify

The distribution is **`earthlab-spectralbridge`**; the Python import is
**`spectralbridge`**. Requires Python 3.11.5 or newer. Release CI targets Python 3.11 and 3.12.

[2.3.0rc2 on PyPI](https://pypi.org/project/earthlab-spectralbridge/2.3.0rc2/) is a
**prerelease**. It masks poorly supported sensor bands by default and rejects
unequal input shapes in agreement metrics. See the
[release notes](https://github.com/earthlab/spectralbridge/blob/v2.3.0rc2/CHANGELOG.md).

In an activated virtual environment, run

```bash
python -m pip install earthlab-spectralbridge==2.3.0rc2
```

Wait for installation to finish. Run this offline check in Python from any
directory. It uses three invented pairs and needs no files or optional extras.

```python
from spectralbridge.landsat_agreement import compute_agreement_metrics

result = compute_agreement_metrics([0.1, 0.2, 0.3], [0.2, 0.3, 0.4])
if result["status"] == "ok":
    print(result["N"], round(result["mean_bias"], 2), round(result["RMSE"], 2))
else:
    print(result["status"])
```

Expected output is `3 0.1 0.1`. The second series is higher by 0.1.
For optional analytics, run `python -m pip install 'earthlab-spectralbridge[analytics]==2.3.0rc2'`.

### Run the lesson from a checkout

The wheel does not install an `examples/` directory. The following commands
install the checked-out source and run an offline lesson. Use a
virtual environment so this installation stays separate from other projects:

```bash
git clone https://github.com/earthlab/spectralbridge.git
cd spectralbridge
python -m venv .venv
source .venv/bin/activate
python -m pip install -e .
python examples/first_example.py
```

On Windows, activate with `.venv\Scripts\activate` in Command Prompt.
For numerical separability, recognition and mixture examples, install the optional
analysis dependencies with `python -m pip install -e '.[analytics]'`.
To reproduce RC2 from source, clone with `--branch v2.3.0rc2`. Check the installed
version with `python -c "import spectralbridge; print(spectralbridge.__version__)"`.

The tiny example inspects an invented spectral table without downloads or
credentials. It verifies software use, not scientific accuracy.
[Continue the beginner path](https://earthlab.github.io/spectralbridge/getting-started/).

## Choose a workflow

| Your goal / inputs | Start here |
| --- | --- |
| Process NEON airborne flightlines | [NEON processing](https://earthlab.github.io/spectralbridge/vignettes/full-pipeline/) |
| Process supported drone TIFF/HDF5 | [Drone processing](https://earthlab.github.io/spectralbridge/vignettes/drone-processing/) |
| Translate spectra into target-sensor bands | [Sensor harmonization](https://earthlab.github.io/spectralbridge/vignettes/sensor-harmonization/) |
| Create a library from imagery and field polygons | [Polygon extraction](https://earthlab.github.io/spectralbridge/vignettes/polygon-extraction/) |
| Inspect a library or evaluate spectral differences, recognition and mixtures | [Library reporting](https://earthlab.github.io/spectralbridge/vignettes/spectral-library/) and [analysis methods](https://earthlab.github.io/spectralbridge/api/scientific-analysis/) |
| Analyze many completed flightline products | [Bulk analysis](https://earthlab.github.io/spectralbridge/vignettes/bulk-analysis/) |

Current [Landsat HLS reference documentation](https://earthlab.github.io/spectralbridge/validation/landsat-pilot/)
explains the L30 v2 NBAR product, nominal 95% mapped-cover screening, independent
patch units and provisional-label limits. The
[current drone findings](https://earthlab.github.io/spectralbridge/validation/drone-findings/)
cover camera-position correction, shade-mask tests, unit-audited translations
and the distinction between numerical QA and independent scientific validation.

The [drone architecture study](https://github.com/earthlab/spectralbridge/blob/main/provenance/drone-architecture-2026-11-06/REPORT.md)
compares verified H5 inputs, camera geometry, compact calibration and original
photographs, with measured benefits and remaining correction limitations.

The [workflow map](https://earthlab.github.io/spectralbridge/vignettes/) lists
inputs, outputs, entry points and support limits. To keep a small result you can
inspect, run `python examples/scientific_workflows_offline.py --output-dir lesson_output`.
It writes an invented teaching table, compact plant summaries and an explained
JSON result without credentials or downloads.

Review [output contracts](https://earthlab.github.io/spectralbridge/pipeline/outputs/)
and [QA evidence](https://earthlab.github.io/spectralbridge/validation/evidence-hierarchy/)
before drawing conclusions. Reusable numerical methods require the `analytics`
extra; [their API guide](https://earthlab.github.io/spectralbridge/api/scientific-analysis/)
separates supported numerical contracts from conditional scientific inference.

For drone work, read [Choosing corrections](https://earthlab.github.io/spectralbridge/concepts/correction-eligibility/)
and [validation findings and current limitations](https://earthlab.github.io/spectralbridge/validation/drone-findings/).
Spatial repair and numerical recovery do not establish physical reflectance or
BRDF eligibility.

## Cite, contribute and find the evidence

Cite the software release actually used and relevant scientific methods.
[Software citation guidance](https://earthlab.github.io/spectralbridge/dev/software-citation/)
explains the current author-metadata and archive limitations. The repository's
[CITATION.cff](https://github.com/earthlab/spectralbridge/blob/main/CITATION.cff)
still requires maintainer-approved authorship; the
[software paper sources](https://github.com/earthlab/spectralbridge/tree/main/paper)
are a prepared manuscript, not an accepted publication.

Read [contribution guidance](https://github.com/earthlab/spectralbridge/blob/main/CONTRIBUTING.md),
[tests](https://github.com/earthlab/spectralbridge/tree/main/tests) and
[release gates](https://earthlab.github.io/spectralbridge/dev/releasing/).
The license is **GPL-3.0-or-later**; see
[LICENSE](https://github.com/earthlab/spectralbridge/blob/main/LICENSE),
[NOTICE](https://github.com/earthlab/spectralbridge/blob/main/NOTICE) and
[HyTools lineage](https://github.com/earthlab/spectralbridge/blob/main/HYTOOLS_PROVENANCE.md).
Historical research is preserved in
[provenance](https://github.com/earthlab/spectralbridge/tree/main/provenance) and
[archive](https://github.com/earthlab/spectralbridge/tree/main/archive).

Read the automated [AI transparency statement](https://earthlab.github.io/spectralbridge/ai-transparency/) for the maintainer-reported GPT-3.5 history, prompt-log figures and evidence limitations.
