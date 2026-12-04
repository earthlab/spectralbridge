# Packaged Scientific Data

This is the authoritative data directory installed with SpectralBridge. Runtime
code resolves these files through `spectralbridge.utils.get_package_data_path`;
do not replace those lookups with paths relative to a checkout.

| File | Meaning | Units / key contract | Primary consumer |
| --- | --- | --- | --- |
| `landsat_band_parameters.json` | Target sensor band centers and full widths at half maximum | Nanometers; each sensor has equal-length `wavelengths` and `fwhms` arrays | `standard_resample.py`, pipeline convolution, bulk pair validation/results, sensor panels |
| `hyperspectral_bands.json` | Reference hyperspectral wavelength axis used by sensor-panel visualization | Nanometers in the `bands` array | `sensor_panel_plots.py` |
| `brightness/landsat_to_micasense.json` | Percent brightness coefficients for the current Landsat-to-MicaSense system pair | Integer-like string band keys; percent values | `brightness_config.py` |
| `brightness/landsat_tm_etm_to_micasense.json` | Percent brightness coefficients for the TM/ETM+-specific comparison | Wavelength-aligned band order, not native Landsat band numbering | `brightness_config.py` |

`drone_translation_coefficients_v1.json` is the reviewed 18-record production
drone-translation registry, generated from the exact completed compact bulk
output with `scripts/build_drone_translation_registry.py`. It uses site-balanced
affine coefficients, records all compact source hashes and confidence evidence,
and is consumed after native drone correction. Its intercepts retain bulk ENVI
numeric units; fractional drone input is refused before translation output is
written rather than converted implicitly.

The similarly named JSON files in repository-root `data/` are example/notebook
copies. Installed code uses this directory. Any scientific value change needs a
test, provenance note, and deliberate synchronization of example copies.

See `docs/reference/json-catalog.md` before editing a JSON value.

Added 2026-12-03: `brightness/micasense_to_hls_niwo_20230814_masked.json`
preserves the supplied draft NIWO masked MicaSense-to-OLI percent gains verbatim.
It is an explicit post-translation drone option, not a replacement for either
Landsat-to-MicaSense table. See the drone-processing vignette for scope and usage.

Scope clarified 2026-12-03: NIWO is the calibration site; the user intends the
NIWO-derived brightness table as the common correction across drone analyses
using the supported five-band OLI product, including other flightlines/sites.
The source filename and draft metadata remain unchanged for reproducibility.
