"""Explicit cloud recovery orchestration; scientific algorithms remain in package APIs."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import subprocess

from spectralbridge.remote import GocmdRemoteBackend, RemoteEntry, remote_join

CAUTIONS = [
    "Retain ten TIFF bands only after exact H5 equality; other channels are unclassified.",
    "Bundled acquisition times are used; package/manifest date disagreements require review.",
    "Terrain masks are preserved. Review scientific QA before promoting results.",
]


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".part")
    temporary.write_text(json.dumps(value, indent=2, default=str) + "\n")
    temporary.replace(path)


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def parse_listing(text, parent):
    entries = []
    for section in json.loads(text):
        for row in section["data"]:
            if "Name" not in row:
                continue
            name, kind = row["Name"], row["Type"]
            if "/" in name or name in {".", ".."} or kind not in {"collection", "data-object"}:
                raise ValueError(f"Unexpected remote child: {row}")
            entries.append(RemoteEntry(remote_join(parent, name), name, kind == "collection",
                                       int(row["Size"]) if row.get("Size") else None,
                                       modified=row.get("Modify Time")))
    return entries


class JsonGocmdBackend(GocmdRemoteBackend):
    """Read GoCommands' explicit JSON, independently of the default table UI."""

    def download_file(self, remote_path, local_path):
        # Keep long VM transfers visible instead of buffering progress until exit.
        self.ensure_available()
        local_path = Path(local_path)
        local_path.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(self._command("get", "--progress", remote_path, local_path), check=True)

    def list_directory(self, remote_path):
        result = self._run("ls", "--output_json", remote_path, operation="JSON inventory")
        return parse_listing(result.stdout, remote_path)


def download_sources(package, directory, backend, *, bound_sources=None):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    entries = {e.name: e for e in backend.list_directory(package.remote_package_path)
               if not e.is_collection}
    required = [package.h5_name, "aligned_orthomosaic.tif", "aligned_slope.tif", "aligned_aspect.tif"]
    # Supported TIFF/H5 sidecars are part of the source contract, not repairs.
    sidecars = [name + suffix for name in required for suffix in (".msk", ".aux.xml", ".radiometry.json")
                if name + suffix in entries]
    names = [*required, *sidecars]
    if bound_sources is not None and set(bound_sources) != set(names):
        raise ValueError("Source file set changed since per-flight binding")
    identities = {}
    for name in names:
        entry = entries.get(name)
        if entry is None or not entry.size_bytes:
            raise ValueError(f"Missing source/size: {package.package_name}/{name}")
        target = directory / name
        receipt = target.with_name(name + ".transfer.json")
        if target.exists() and receipt.exists():
            saved = json.loads(receipt.read_text())
            if saved.get("remote") == entry.to_dict() and saved.get("sha256") == sha256(target):
                if bound_sources is not None and saved['sha256'] != bound_sources[name]:
                    raise ValueError(f'Source bytes changed since per-flight binding: {name}')
                identities[name] = saved['sha256']
                continue
        temporary = target.with_name(name + ".part")
        temporary.unlink(missing_ok=True)
        print(f"[cloud] downloading {entry.name} ({entry.size_bytes:,} bytes)", flush=True)
        backend.download_file(entry.path, temporary)
        if temporary.stat().st_size != entry.size_bytes:
            raise ValueError(f"Incomplete transfer: {entry.path}")
        downloaded_hash = sha256(temporary)
        if bound_sources is not None and downloaded_hash != bound_sources[name]:
            temporary.unlink()
            raise ValueError(f'Source bytes changed since per-flight binding: {name}')
        identities[name] = downloaded_hash
        if target.exists() and sha256(target) == downloaded_hash:
            temporary.unlink()  # Metadata refresh must not invalidate identical source bytes.
        else:
            temporary.replace(target)
        write_json(receipt, {"remote": entry.to_dict(), "sha256": downloaded_hash})
    write_json(directory / "source_inventory.json", {"sources": identities})
    return directory


def prepare_reference(source_dir, h5_name, destination, bands=tuple(range(1, 11)), *, use_legacy_view=True):
    """Explicit ten-band recipe with bounded exact comparisons and strict grids."""
    import h5py
    import numpy as np
    import rasterio
    from rasterio.windows import Window
    from spectralbridge.pipelines.drone import _drone_grid_transforms_match

    source_dir, destination = Path(source_dir), Path(destination)
    destination.mkdir(parents=True, exist_ok=True)
    output = destination / "verified_reflectance.tif"
    temporary = destination / "verified_reflectance.part.tif"
    with rasterio.open(source_dir / "aligned_orthomosaic.tif") as src, h5py.File(source_dir / h5_name) as h:
        groups = [v["Reflectance"] for v in h.values()
                  if isinstance(v, h5py.Group) and "Reflectance" in v]
        if len(groups) != 1:
            raise ValueError("Expected one source reflectance group")
        group = groups[0]
        data = group["Reflectance_Data"]
        t = src.transform
        if not src.crs or not src.crs.is_projected or t.a <= 0 or t.e >= 0 or t.b or t.d:
            raise ValueError("Expected projected north-up unrotated TIFF")
        if len(bands) != 10 or len(set(bands)) != 10 or min(bands) < 1 or max(bands) > src.count:
            raise ValueError("Recipe requires ten distinct existing TIFF bands")
        if data.shape != (src.height, src.width, 10):
            raise ValueError("TIFF/H5 dimensions disagree")
        ancillary_grids = {}
        for name in ["aligned_slope.tif", "aligned_aspect.tif"]:
            with rasterio.open(source_dir / name) as terrain:
                if (terrain.crs != src.crs or terrain.shape != src.shape or terrain.count != 1
                        or not _drone_grid_transforms_match(t, terrain.transform, src.shape)):
                    raise ValueError(f"Ancillary grid mismatch: {name}")
                corners = ((0, 0), (src.width, 0), (0, src.height), (src.width, src.height))
                differences = np.asarray([np.asarray(t * c) - np.asarray(terrain.transform * c)
                                          for c in corners])
                ancillary_grids[name] = {
                    "maximum_corner_displacement_map_units": float(np.abs(differences).max()),
                    "source_transform_gdal": list(terrain.transform.to_gdal()),
                    "reference_transform_gdal": list(t.to_gdal()),
                    "policy": "eight_float64_coordinate_ulps; no resampling or value changes",
                }
        view = {}
        for field in (["Zenith", "Azimuth"] if use_legacy_view else []):
            ds = group[f"Metadata/to-sensor_{field}_Angle"]
            first = None
            for row in range(0, ds.shape[0], 128):
                values = np.asarray(ds[row:row + 128])
                if first is None:
                    first = float(values.flat[0])
                if not np.isfinite(values).all() or not np.all(values == first):
                    raise ValueError("View geometry is not a validated finite scalar")
            view[field.lower()] = first
        waves = group["Metadata/Spectral_Data/Wavelength"][()].tolist()
        widths = group["Metadata/Spectral_Data/FWHM"][()].tolist()
        if len(waves) != 10 or len(widths) != 10:
            raise ValueError("Expected ten wavelengths and FWHMs")
        profile = src.profile.copy()
        profile.update(driver="GTiff", count=10)
        try:
            with (rasterio.Env(GDAL_TIFF_INTERNAL_MASK=True),
                  rasterio.open(temporary, "w", **profile) as dst):
                # The derived ten-band layout has its own explicit radiometry
                # supplied by the runner; do not inherit an eleven-band layout tag.
                dst.update_tags(**{key: value for key, value in src.tags().items()
                                   if key.lower() != "spectralbridge_source_encoding"})
                for row in range(0, src.height, 128):
                    window = Window(0, row, src.width, min(128, src.height - row))
                    a = src.read(list(bands), window=window)
                    b = np.moveaxis(data[row:row + int(window.height), :, :], 2, 0)
                    if not np.array_equal(a, b, equal_nan=True):
                        raise ValueError("Retained TIFF values differ from source H5")
                    masks = src.read_masks(list(bands), window=window) > 0
                    represented = np.isfinite(a)
                    if src.nodata is not None:
                        represented &= a != src.nodata
                    valid = np.any(masks & represented, axis=0)
                    if np.any(represented & ~masks & valid[None]):
                        raise ValueError("Independent per-band masks cannot be represented losslessly in the retained-value TIFF recipe")
                    for alpha in [i for i, role in enumerate(src.colorinterp, 1) if role.name == "alpha"]:
                        valid &= src.read(alpha, window=window) > 0
                    dst.write(a, window=window)
                    dst.write_mask(valid.astype(np.uint8) * 255, window=window)
                for index, band in enumerate(bands, 1):
                    if src.descriptions[band - 1]:
                        dst.set_band_description(index, src.descriptions[band - 1])
            if output.exists() and sha256(output) == sha256(temporary):
                temporary.unlink()
            else:
                temporary.replace(output)
        finally:
            temporary.unlink(missing_ok=True)
        omitted = sorted(set(range(1, src.count + 1)) - set(bands))
    for name in ["aligned_slope.tif", "aligned_aspect.tif"]:
        target = destination / name
        if target.is_symlink():
            target.unlink()
        target.symlink_to((source_dir / name).resolve())
    write_json(destination / "source_recipe.json", {
        "recipe": "explicit-ten-band-source-grid-v1", "selected_bands": list(bands),
        "omitted_bands_unclassified": omitted, "view": view, "cautions": CAUTIONS,
        "view_policy": "legacy_scalar" if use_legacy_view else "external_camera_geometry_required",
        "validity_policy": "source GDAL masks, declared alpha and finite retained values; raw values unchanged",
        "ancillary_grid_validation": ancillary_grids,
        "sources": {p.name: sha256(p) for p in source_dir.iterdir()
                    if p.is_file() and (p.suffix in {".h5", ".tif"} or p.name.endswith((".msk", ".aux.xml", ".radiometry.json")))},
        "reference_sha256": sha256(output),
    })
    options = dict(tiff_wavelengths_nm=waves, tiff_fwhm_nm=widths)
    if use_legacy_view:
        options.update(tiff_sensor_zenith_deg=view["zenith"], tiff_sensor_azimuth_deg=view["azimuth"])
    return output, options


def select_inventory(inventory, test_package=None):
    """Explicitly scope an integration test without weakening production completeness."""
    if test_package is None:
        return inventory
    from dataclasses import replace

    selected = tuple(p for p in inventory.eligible_packages if p.package_name == test_package)
    if len(selected) != 1 or not selected[0].manifest_matched:
        raise ValueError("One-flight test requires exactly one eligible manifest-matched package")
    package = selected[0]
    years = tuple(replace(y, expected_manifest_flights=(package.manifest_id,))
                  for y in inventory.year_sources if y.year == package.year)
    if len(years) != 1 or years[0].source_status != "resolved":
        raise ValueError("One-flight test year source is unavailable")
    return replace(inventory, packages=selected, year_sources=years,
                   requested_years=(package.year,))


def require_complete(inventory, statuses):
    expected = {p.remote_package_path for p in inventory.eligible_packages}
    completed = {k for k, v in statuses.items() if v.get("bulk_ready")}
    if not inventory.discovery_complete or not expected or completed != expected:
        raise RuntimeError(f"Campaign incomplete: {len(completed & expected)}/{len(expected)} ready")


def upload_tree(local, remote_parent, executable):
    """Resume checksum-verified uploads only within this run's own destination."""
    local = Path(local).resolve()
    if any(p.is_symlink() for p in local.rglob("*")):
        raise ValueError("Upload requires durable files, not symlinks")
    files = {str(p.relative_to(local)): {"bytes": p.stat().st_size, "sha256": sha256(p)}
             for p in sorted(local.rglob("*")) if p.is_file() and p.name != "upload_manifest.json"}
    write_json(local / "upload_manifest.json", {"files": files, "cautions": CAUTIONS})
    subprocess.run([executable, "mkdir", "-p", remote_parent], check=True)
    subprocess.run([executable, "put", "--diff", "--verify_checksum", "--progress",
                    "--stop_on_error", str(local), remote_parent], check=True)
    return remote_join(remote_parent, local.name)


def prepare_alpha_aware_vendor_reference(original, grid_reference, destination, *,
                                         spectral_bands, wavelengths_nm,
                                         source_radiometry, storage_multiplier, validity_policy="require_declared_alpha"):
    """Build a new declared source from original alpha, never repair legacy pixels.

    Mask original transparent pixels *before* bilinear interpolation. Bright
    opaque measurements, roads, dark finite reflectance and zeros are preserved.
    The legacy file supplies only the explicit destination grid, not measurements.
    """
    import numpy as np
    import rasterio
    from rasterio.warp import reproject, Resampling
    from spectralbridge.radiometry import Radiometry
    original, grid_reference, destination = map(Path, [original, grid_reference, destination])
    decoder = Radiometry.from_record(source_radiometry).require_valid()
    bands = tuple(spectral_bands)
    if len(bands) != len(wavelengths_nm) or len(set(bands)) != len(bands) or not bands:
        raise ValueError('Explicit unique spectral bands and matching wavelengths required')
    if not np.isfinite(storage_multiplier) or storage_multiplier <= 0:
        raise ValueError('Explicit positive storage multiplier required')
    if validity_policy not in {'require_declared_alpha', 'respect_source_masks'}:
        raise ValueError('Unsupported original source validity policy')
    destination.mkdir(parents=True, exist_ok=True)
    output = destination / 'verified_reflectance.tif'
    temporary = destination / 'verified_reflectance.part.tif'
    input_identity = dict(recipe='declared-original-alpha-before-interpolation-v1',
                          implementation_sha256=sha256(Path(__file__)),
                          rasterio_version=rasterio.__version__, gdal_version=rasterio.__gdal_version__,
                          original_sha256=sha256(original), grid_reference_sha256=sha256(grid_reference),
                          spectral_bands=list(bands), wavelengths_nm=list(wavelengths_nm),
                          source_radiometry=decoder.record(), storage_multiplier=storage_multiplier, validity_policy=validity_policy,
                          sidecar_sha256={str(p): sha256(p) for source in (original, grid_reference)
                                          for suffix in ('.aux.xml', '.msk', '.radiometry.json')
                                          if (p := source.with_name(source.name + suffix)).is_file()})
    marker = destination / 'source_recipe.json'
    try:
        previous = json.loads(marker.read_text()) if marker.is_file() else {}
    except (OSError, json.JSONDecodeError):
        previous = {}
    if (output.is_file() and previous.get('input_identity') == input_identity
            and previous.get('output_sha256') == sha256(output)):
        return output, Radiometry.from_record(previous['derived_radiometry']).require_valid().record()
    with rasterio.open(original) as src, rasterio.open(grid_reference) as grid:
        alpha = [i for i, role in enumerate(src.colorinterp, 1) if role.name == 'alpha']
        if min(bands) < 1 or max(bands) > src.count or len(alpha) > 1 or any(a in bands for a in alpha):
            raise ValueError('Original must explicitly declare one separate alpha band; no channel guessing')
        if not alpha and (validity_policy != 'respect_source_masks' or set(bands) != set(range(1, src.count + 1))):
            raise ValueError('Original must explicitly declare one separate alpha band; no channel guessing')
        t = grid.transform
        if not grid.crs or not grid.crs.is_projected or t.a <= 0 or t.e >= 0 or t.b or t.d:
            raise ValueError('Destination must be an explicit projected north-up grid')
        alpha_valid = src.read(alpha[0]) > 0 if alpha else np.ones(src.shape, dtype=bool)
        mask_flags = [[flag.name for flag in flags] for flags in src.mask_flag_enums]
        profile = grid.profile.copy()
        profile.update(driver='GTiff',count=len(bands),dtype='float32',nodata=np.nan)
        support = np.zeros(grid.shape, bool)
        derived = Radiometry(np.asarray(decoder.scale)/storage_multiplier,decoder.offset,'VALID',
                             decoder.provenance + ('; original declared alpha masked before bilinear reprojection' if alpha else '; original source masks and finite support honored; no alpha invented') + '; explicit storage multiplier '+str(storage_multiplier),
                             encoding=decoder.encoding).require_valid().record()
        declaration = dict(schema_version=1,input_encoding='explicit_calibrated_affine',
                           verification_status='VERIFIED_ENCODING',processing_state='calibrated_reflectance',
                           scale=derived['scale'],offset=derived['offset'],provenance=derived['provenance'],
                           independent_physical_accuracy='UNVERIFIED',wavelengths_nm=list(wavelengths_nm))
        try:
            with rasterio.Env(GDAL_TIFF_INTERNAL_MASK=True), rasterio.open(temporary,'w',**profile) as dst:
                dst.update_tags(spectralbridge_source_encoding=json.dumps(declaration))
                for i,band in enumerate(bands,1):
                    print(f'[source preparation] original alpha-aware band {i}/{len(bands)}',flush=True)
                    data = src.read(band,out_dtype='float32')
                    valid = alpha_valid & (src.read_masks(band)>0) & np.isfinite(data)
                    data[~valid] = np.nan
                    values = np.full(grid.shape,np.nan,'float32')
                    reproject(data,values,src_transform=src.transform,src_crs=src.crs,src_nodata=np.nan,
                              dst_transform=grid.transform,dst_crs=grid.crs,dst_nodata=np.nan,
                              resampling=Resampling.bilinear,num_threads=1)
                    values *= np.float32(storage_multiplier)
                    support |= np.isfinite(values)
                    dst.write(values,i)
                dst.write_mask(support.astype('uint8')*255)
            if output.exists() and sha256(output)==sha256(temporary):
                temporary.unlink()
            else:
                temporary.replace(output)
        finally:
            temporary.unlink(missing_ok=True)
    write_json(destination/'source_recipe.json',dict(
        recipe='declared-original-alpha-before-interpolation-v1', input_identity=input_identity,
        original_sha256=input_identity['original_sha256'],grid_reference_sha256=input_identity['grid_reference_sha256'],
        original_path=str(original),grid_reference_path=str(grid_reference),
        sources={original.name:input_identity['original_sha256'],grid_reference.name:input_identity['grid_reference_sha256']},
        selected_bands=list(bands),original_declared_alpha_band=alpha[0] if alpha else None,
        validity_policy=validity_policy, source_mask_flags=mask_flags,
        storage_multiplier=storage_multiplier,
        source_radiometry=source_radiometry,derived_radiometry=derived,
        output_sha256=sha256(output),valid_pixels=int(support.sum()),
        policy='Original pixels unchanged; fresh source product. Declared source masks/alpha are source quality, not brightness/land-cover filtering; no missing quality mask is inferred.'))
    return output,derived


def link_reference_terrain(reference, source_dir, destination):
    """Attach the required unchanged same-grid terrain to a new source recipe."""
    import rasterio
    from spectralbridge.pipelines.drone import _drone_grid_transforms_match
    destination = Path(destination)
    with rasterio.open(reference) as image:
        for name in ['aligned_slope.tif','aligned_aspect.tif']:
            source = Path(source_dir)/name
            with rasterio.open(source) as terrain:
                if (image.crs != terrain.crs or image.shape != terrain.shape or terrain.count != 1
                        or not _drone_grid_transforms_match(image.transform,terrain.transform,image.shape)):
                    raise ValueError(f'Terrain does not match original-derived grid: {name}')
            target = destination/name
            if target.is_symlink():
                if target.resolve()==source.resolve():
                    continue
                target.unlink()
            if target.exists():
                raise ValueError(f'Refusing to replace a terrain file: {target}')
            target.symlink_to(source.resolve())
    recipe_path=destination/'source_recipe.json'
    recipe=json.loads(recipe_path.read_text())
    recipe.setdefault('sources',{}).update({name:sha256(Path(source_dir)/name)
                                          for name in ['aligned_slope.tif','aligned_aspect.tif']})
    write_json(recipe_path,recipe)
