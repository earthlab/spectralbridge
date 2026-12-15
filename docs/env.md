# Environment

| Component | Known-good |
|---|---|
| Python   | 3.11.5–3.12 |
| OS       | macOS 13+, Ubuntu 22.04+ |
| Core libs| numpy, pandas, pyarrow, h5py, rasterio, geopandas, ray, duckdb, spectral |

## Setup (venv)

Choose one environment method. Both install the
[RC2 prerelease](https://pypi.org/project/earthlab-spectralbridge/2.3.0rc2/).
On Windows Command Prompt, create the environment with `python -m venv .venv`
and activate it with `.venv\Scripts\activate`.

```bash
python -m venv .venv && source .venv/bin/activate
python -m pip install -U pip
python -m pip install earthlab-spectralbridge==2.3.0rc2
```

`rioxarray` / `xarray` remain useful optional analysis companions for reading
ENVI outputs in notebooks, but they are not declared as direct runtime package
dependencies.

## Setup (conda)
```bash
conda create -n spectralbridge python=3.11 -y
conda activate spectralbridge
python -m pip install -U pip
python -m pip install earthlab-spectralbridge==2.3.0rc2
```

To work from a clone, substitute `python -m pip install -e .` in the repository
root for the pinned install. See the [beginner path](getting-started.md) for
the offline example and optional dependencies.
