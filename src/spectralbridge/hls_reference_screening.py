"""Numerical contracts shared by historical and agent-free HLS screening."""

import numpy as np
from shapely import box


def fmask_clear(values):
    """HLS v2 lower six flags; reject high AOT, preserve climatology flag."""
    q = np.asarray(values, dtype=np.uint8)
    aerosol = (q >> 6) & 3
    return (q != 255) & ((q & 63) == 0) & (aerosol < 3), aerosol


def scale_hls(values):
    values = np.asarray(values)
    return np.where(values == -9999, np.nan, values.astype(float) * 0.0001)


def source_kernel(x, y, anchor):
    """Full 4x4 support of cubic convolution on the frozen native source lattice.

    Valid for same-UTM, same-phase native Landsat scenes only. Unlike weighted
    fractions, this conservative area diagnostic never cancels negative weights.
    """
    left = float(anchor["easting"]) - 15
    top = float(anchor["northing"]) + 15
    col = int(np.floor((x - left) / 30 - 0.5))
    row = int(np.floor((top - y) / 30 - 0.5))
    return box(
        left + (col - 1) * 30,
        top - (row + 3) * 30,
        left + (col + 3) * 30,
        top - (row - 1) * 30,
    )


def structural_fraction(grid, geometry, anchor):
    """Exact 1 m bin area for axis-aligned, integral footprints; outside unknown."""
    left = anchor["easting"] - 120
    bottom = anchor["northing"] - 120
    west, south, east, north = geometry.bounds
    indices = np.array([west - left, south - bottom, east - left, north - bottom])
    if not np.allclose(indices, np.round(indices), atol=1e-6):
        raise ValueError("Structural bins and HLS footprint need exact area handling")
    x0, y0, x1, y1 = np.round(indices).astype(int)
    view = grid[max(0, y0) : min(240, y1), max(0, x0) : min(240, x1)]
    if x1 <= 0 or y1 <= 0 or x0 >= 240 or y0 >= 240:
        return 0.0, 0.0
    return float((view > 5).sum() / geometry.area), float(
        np.isfinite(view).sum() / geometry.area
    )


def photo_fraction(target, geometry):
    return float(target.intersection(geometry).area / geometry.area)
