import json
import sys
from pathlib import Path
import numpy as np
import rasterio
from scipy.spatial import cKDTree
from pyproj import Transformer

sys.path.insert(0, str(Path("scripts").resolve()))
sys.path.insert(0, str(Path("provenance/drone-campaign/2026-12-04").resolve()))
from refresh_from_staged import staged_backend
from spectralbridge.drone_view_geometry import read_metashape_camera_locations

work = Path("/private/tmp/spectralbridge-drone-campaign-20261204/execution")
contracts = json.loads((work / "flight_contracts.prepared.json").read_text())
catalog = json.loads(
    Path(
        "provenance/drone-datastore-locations/2026-11-30/notebook_paths.json"
    ).read_text()
)
backend = staged_backend(catalog, work)
records = []
for key, c in contracts.items():
    if not any(
        s in key
        for s in [
            "AOP-Ruby-",
            "kremmling_22-",
            "mtst_5-",
            "AOP-GOLDHILL-",
            "kremmling_2-",
            "mtst_13-",
        ]
    ):
        continue
    photos, meta = read_metashape_camera_locations(
        c["source_metadata"]["camera"]["path"],
        crs_override=c["camera_geometry"].get("crs_override"),
        crs_override_provenance=c["camera_geometry"].get("crs_override_provenance"),
    )
    surfacepath = backend.local[c["auxiliary_sources"]["surface"]]
    with (
        rasterio.open(surfacepath) as surface,
        rasterio.open(c["processing_mask"]["path"]) as mask,
    ):
        tx = Transformer.from_crs(meta["adopted_crs"], surface.crs, always_xy=True)
        x, y = tx.transform(photos.X.to_numpy(), photos.Y.to_numpy())
        pos = np.c_[x, y, photos.Z.to_numpy()]
        tree = cKDTree(pos[:, :2])
        s = surface.read(1, masked=True)
        m = mask.read(1, masked=True)
        rr, cc = np.mgrid[: surface.height : 4, : surface.width : 4]
        gx, gy = surface.transform * (cc + 0.5, rr + 0.5)
        distance, idx = tree.query(np.c_[gx.ravel(), gy.ravel()])
        elev = s.data[rr, cc].ravel()
        dz = pos[idx, 2] - elev
        good = (
            ~np.ma.getmaskarray(s)[rr, cc].ravel()
            & ~np.ma.getmaskarray(m)[rr, cc].ravel()
            & (m.data[rr, cc].ravel() == 0)
            & np.isfinite(dz)
            & (dz > 0)
        )
        zen = np.rad2deg(np.arctan2(distance, dz))
        r = dict(
            package=key.rsplit("/", 1)[-1],
            sample_stride=4,
            surface_path=str(surfacepath),
            camera_z_range=[float(photos.Z.min()), float(photos.Z.max())],
            surface_z_quantiles=np.quantile(s.compressed(), [0, 0.5, 1]).tolist(),
            nearest_distance_quantiles_m=np.quantile(
                distance[good], [0, 0.5, 0.95, 1]
            ).tolist(),
            height_above_surface_quantiles_m=np.quantile(
                dz[good], [0, 0.5, 0.95, 1]
            ).tolist(),
            zenith_quantiles_deg=np.quantile(zen[good], [0, 0.5, 0.95, 1]).tolist(),
        )
        records.append(r)
        print(json.dumps(r), flush=True)
Path(
    "provenance/drone-campaign/2026-12-04/failure-investigation/height_audit.json"
).write_text(json.dumps(records, indent=2) + "\n")
