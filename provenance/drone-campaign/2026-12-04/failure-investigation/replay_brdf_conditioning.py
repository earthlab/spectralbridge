import json
from pathlib import Path
import numpy as np
from spectralbridge.neon_cube import NeonCube
from spectralbridge.drone_campaign_inputs import bind_campaign_cube
from spectralbridge.corrections import (
    BRDFKernelConfig,
    _brdf_design,
    calc_volume_kernel,
    calc_geom_kernel,
)
from spectralbridge.envi import hdr_to_dict, memmap_bsq

root = Path(
    "/private/tmp/spectralbridge-drone-campaign-20261204/execution/drone_2023_2024_calibrated_v1/90a2a872b2796d70"
)
out = Path("provenance/drone-campaign/2026-12-04/failure-investigation")
records = []
for token in ["2023_AOP-Ruby", "2024_kremmling_22", "2024_mtst_5"]:
    folder = next(root.glob("flight_products/" + token + "*"))
    modelpath = next(folder.glob("**/*brdf_model.json"))
    model = json.loads(modelpath.read_text())
    flight = next(p for p in folder.iterdir() if p.is_dir() and p.name != "qa")
    cube = NeonCube(next(flight.glob("*__working.h5")))
    bind_campaign_cube(cube)
    cfg = BRDFKernelConfig(**model["kernel_config"])
    X, valid, solar = _brdf_design(cube, cfg)
    image = next(flight.glob("*__corrected.img"))
    hdr = hdr_to_dict(image.with_suffix(".hdr"))
    data = memmap_bsq(image, hdr)
    values = np.asarray(data[0], dtype=float)
    radi = model["radiometry"]
    scale = np.broadcast_to(np.asarray(radi["scale"]), (data.shape[0],))[0]
    offset = np.broadcast_to(np.asarray(radi["offset"]), (data.shape[0],))[0]
    physical = values * scale + offset
    eligible = (
        valid
        & np.isfinite(values)
        & (values != float(hdr["data ignore value"]))
        & (physical >= model["rho_min"])
        & (physical <= model["rho_max"])
    )
    A = X[eligible].astype(np.float64)
    sv = np.linalg.svd(A, compute_uv=False)
    cond = float(sv[0] / sv[-1])
    limit = float(1 / np.sqrt(np.finfo(np.float32).eps))
    # Diagnostic only: repeat kernels in float64; preserve source geometry, population and model.
    angles = [
        np.asarray(cube.get_ancillary(k, radians=False), dtype=float) * np.pi / 180
        for k in ["solar_az", "solar_zn", "sensor_az", "sensor_zn"]
    ]
    if cfg.solar_zn_type == "scene":
        angles[1] = np.full_like(angles[1], solar)
    kv = calc_volume_kernel(*angles, kernel_type=cfg.volume_kernel)
    kg = calc_geom_kernel(
        *angles, kernel_type=cfg.geom_kernel, b_r=cfg.b_r, h_b=cfg.h_b
    )
    Ad = np.c_[np.ones(int(eligible.sum())), kv[eligible], kg[eligible]]
    sd = np.linalg.svd(Ad, compute_uv=False)
    cd = float(sd[0] / sd[-1])
    record = dict(
        flight_id=flight.name,
        eligible_pixels=int(eligible.sum()),
        recorded_condition_number=model["validation"]["fits"][0]["condition_number"],
        replayed_condition_number=cond,
        float64_kernel_diagnostic_condition_number=cd,
        unchanged_production_limit=float(limit),
        percent_over_limit=100 * (cond / limit - 1),
        still_exceeds_unchanged_limit_with_float64_kernels=bool(cd > limit),
        view_zenith_degrees_quantiles=np.quantile(
            np.rad2deg(cube.get_ancillary("sensor_zn", radians=True)[eligible]),
            [0, 0.5, 0.95, 1],
        ).tolist(),
        interpretation="Read-only diagnostic. No model approved, thresholds changed, products replaced or alternate geometry adopted.",
    )
    records.append(record)
    print(json.dumps(record), flush=True)
    del cube, X, A, Ad, data, angles
(out / "brdf_conditioning_replay.json").write_text(json.dumps(records, indent=2) + "\n")
