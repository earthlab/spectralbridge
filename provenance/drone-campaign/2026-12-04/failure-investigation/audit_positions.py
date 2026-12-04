import json
import sys
from pathlib import Path
import numpy as np
from pyproj import Transformer
from rasterio.transform import Affine

sys.path.insert(0, str(Path("scripts").resolve()))
sys.path.insert(0, str(Path("provenance/drone-campaign/2026-12-04").resolve()))
from spectralbridge.drone_view_geometry import read_metashape_camera_locations

work = Path("/private/tmp/spectralbridge-drone-campaign-20261204/execution")
contracts = json.loads((work / "flight_contracts.prepared.json").read_text())
records = []
for key, c in contracts.items():
    m = c["source_metadata"]
    cam = m["camera"]
    photos, _ = read_metashape_camera_locations(
        cam["path"],
        allow_duplicate_photo_ids=True,
        crs_override=c["camera_geometry"].get("crs_override"),
        crs_override_provenance=c["camera_geometry"].get("crs_override_provenance"),
    )
    grid = m["derived"]
    tr = Affine(*grid["transform"][:6])
    h, w = grid["shape"]
    center = tr * (w / 2, h / 2)
    geo = Transformer.from_crs(grid["crs"], 4326, always_xy=True).transform(*center)
    xy = photos[["X", "Y"]].to_numpy()
    tx = Transformer.from_crs(cam["adopted_crs"], grid["crs"], always_xy=True)
    x, y = tx.transform(xy[:, 0], xy[:, 1])
    d = np.hypot(x - center[0], y - center[1])
    r = dict(
        package=key.rsplit("/", 1)[-1],
        flight_id=Path(c["processing_mask"]["path"]).stem,
        camera_crs=cam["adopted_crs"],
        camera_raw_median=photos[["X", "Y", "Z"]].median().to_dict(),
        raster_crs=grid["crs"],
        raster_center=list(center),
        raster_lonlat=list(geo),
        camera_center_distance_m=dict(
            min=float(d.min()), median=float(np.median(d)), max=float(d.max())
        ),
        original_remote=c["vendor_original"]["remote"],
        camera_sha256=cam["source_sha256"],
    )
    if (np.abs(xy[:, 0]) <= 180).all() and (np.abs(xy[:, 1]) <= 90).all():
        gx, gy = Transformer.from_crs(4326, grid["crs"], always_xy=True).transform(
            xy[:, 0], xy[:, 1]
        )
        dd = np.hypot(gx - center[0], gy - center[1])
        r["geographic_interpretation_center_distance_m"] = dict(
            min=float(dd.min()), median=float(np.median(dd)), max=float(dd.max())
        )
    records.append(r)
for r in records:
    if r["camera_center_distance_m"]["min"] > 500 or any(
        x in r["package"] for x in ["beartooth", "kremmling"]
    ):
        print(json.dumps(r))
out = Path("provenance/drone-campaign/2026-12-04/failure-investigation")
out.mkdir(exist_ok=True)
(out / "all_flight_position_audit.json").write_text(
    json.dumps(records, indent=2) + "\n"
)
