"""Seeded pixel purity index diagnostics for local HLS reference populations.

PPI measures spectral extremeness in a specified population. It is not a cover
fraction, a biological label check, or a field validation. Direct B1–B7 NBAR
reflectance is used without MNF, whitening, per-band scaling or clipping.
"""

from dataclasses import asdict, dataclass
import json
from numbers import Integral
from pathlib import Path

import numpy as np
import pandas as pd

from spectralbridge.bulk.provenance import signature_sha256, write_json_atomic


@dataclass(frozen=True)
class PPIConfig:
    """Explicit projection settings; threshold is in fractional reflectance units."""

    iterations: int = 10000
    seed: int = 0
    threshold: float = 0.0
    projection_batch: int = 32
    row_batch: int = 4096
    report_every: int = 1000

    def validate(self):
        for name in ["iterations", "projection_batch", "row_batch", "report_every"]:
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, Integral) or value <= 0:
                raise ValueError(f"PPI {name} must be a positive integer")
        if (
            isinstance(self.seed, bool)
            or not isinstance(self.seed, Integral)
            or self.seed < 0
        ):
            raise ValueError("PPI seed must be a nonnegative integer")
        if not np.isfinite(self.threshold) or self.threshold < 0:
            raise ValueError("PPI threshold must be finite and nonnegative")


def pixel_purity_index(spectra, config=None, progress=None):
    """Count random-direction extrema with all ties and at most one hit per direction.

    Parameters
    ----------
    spectra : array-like
        Finite observations-by-bands data in one common unit system.
    config : PPIConfig, optional
        Local PCG64 seed, projection count and absolute extreme-distance threshold.
    progress : callable, optional
        Called with completed and total projection counts at report boundaries.

    Returns
    -------
    dict
        Counts, effective iteration count, status and convergence records. A
        constant population or fewer than two observations is unassessable.

    Notes
    -----
    Unit vectors are normalized independent Gaussian draws (uniform spherical
    directions). Each projection flags observations at or within threshold of
    either end. All exact ties count; overlapping tails count once. Zero-range
    projections are skipped, not interpreted as all observations being pure.
    Temporary projection storage is bounded by row_batch * projection_batch.
    No acceptance threshold or automatic convergence claim is supplied.
    """
    config = config or PPIConfig()
    config.validate()
    values = np.asarray(spectra, dtype=np.float64)
    if values.ndim != 2 or values.shape[1] == 0 or not np.isfinite(values).all():
        raise ValueError("PPI requires a finite observations-by-bands matrix")
    counts = np.zeros(len(values), dtype=np.uint64)
    result = dict(counts=counts, effective_iterations=0, convergence=[])
    if len(values) < 2:
        return result | dict(status="insufficient_population")
    if not np.any(values != values[0]):
        return result | dict(status="no_spectral_variation")
    centered = values - values.mean(axis=0)
    rng = np.random.Generator(np.random.PCG64(config.seed))
    effective, completed, previous_unique = 0, 0, 0
    previous_rates = np.zeros(len(values))
    while completed < config.iterations:
        # Report boundaries must not depend on projection_batch.
        until_report = config.report_every - completed % config.report_every
        width = min(
            config.projection_batch, config.iterations - completed, until_report
        )
        vectors = rng.standard_normal((width, values.shape[1]))
        vectors /= np.linalg.norm(vectors, axis=1)[:, None]
        low, high = np.full(width, np.inf), np.full(width, -np.inf)
        for start in range(0, len(values), config.row_batch):
            # Sum in a fixed band order so performance batch sizes do not change ties.
            projected = np.einsum(
                "ij,kj->ik",
                centered[start : start + config.row_batch],
                vectors,
                optimize=False,
            )
            low = np.minimum(low, projected.min(axis=0))
            high = np.maximum(high, projected.max(axis=0))
        active = high > low
        effective += int(active.sum())
        for start in range(0, len(values), config.row_batch):
            projected = np.einsum(
                "ij,kj->ik",
                centered[start : start + config.row_batch],
                vectors,
                optimize=False,
            )
            hits = (
                (projected <= low + config.threshold)
                | (projected >= high - config.threshold)
            ) & active
            counts[start : start + len(projected)] += hits.sum(axis=1, dtype=np.uint64)
        completed += width
        if completed % config.report_every == 0 or completed == config.iterations:
            unique = int(np.count_nonzero(counts))
            rates = counts / effective if effective else np.zeros(len(values))
            result["convergence"].append(
                dict(
                    iterations=completed,
                    effective_iterations=effective,
                    unique_extreme_pixels=unique,
                    new_extreme_pixels=unique - previous_unique,
                    mean_absolute_rate_change=float(
                        np.abs(rates - previous_rates).mean()
                    ),
                )
            )
            previous_unique, previous_rates = unique, rates.copy()
            if progress:
                progress(completed, config.iterations)
    return result | dict(
        status="assessed" if effective else "no_nonconstant_projections",
        effective_iterations=effective,
    )


SCORE_COLUMNS = [
    "candidate_id",
    "aerial_year",
    "hls_item_id",
    "easting",
    "northing",
    "epsg",
    "hls_row",
    "hls_col",
    "ppi_extreme_count",
    "ppi_extreme_fraction",
    "ppi_status",
    "ppi_population_size",
    "ppi_effective_iterations",
]
SUMMARY_COLUMNS = [
    "hls_item_id",
    "status",
    "qa_date_valid_context_cells",
    "finite_excluded",
    "population_size",
    "effective_iterations",
    "unique_extreme_pixels",
]
CONVERGENCE_COLUMNS = [
    "hls_item_id",
    "iterations",
    "effective_iterations",
    "unique_extreme_pixels",
    "new_extreme_pixels",
    "mean_absolute_rate_change",
]


def diagnose_hls_ppi(selected, audit, granules, config, read_spectra, output, identity):
    """Append PPI evidence without changing reference membership or review decisions.

    The comparison population is unique, finite, core/context-QA- and date-valid
    cells in the enumerated reference contexts of each selected HLS granule.
    Cover, category, human acceptance and PPI never select this background.
    Per-granule checkpoints reuse verified projection counts on restart.
    """
    config.validate()
    all_scores, summaries, convergence = [], [], []
    used = set(selected.hls_item_id)
    for index, item in enumerate(granules, 1):
        item_id = item["id"]
        if item_id not in used:
            summaries.append(
                dict(
                    hls_item_id=item_id,
                    status="no_selected_candidates",
                    qa_date_valid_context_cells=0,
                    finite_excluded=0,
                    population_size=0,
                    effective_iterations=0,
                    unique_extreme_pixels=0,
                )
            )
            continue
        rows = (
            audit.loc[
                audit.hls_item_id.eq(item_id)
                & audit.core_qa_clear
                & audit.context_150m_clear
                & audit.aerial_gap_days.le(45)
                & audit.season_offset_days.le(21)
                & audit.acquisition_date.str[:4].astype(int).eq(audit.aerial_year)
            ]
            .sort_values(["candidate_id", "aerial_year"], kind="stable")
            .drop_duplicates(["candidate_id", "aerial_year"])
            .copy()
        )
        checkpoint = Path(output) / f"ppi-granule-{index:05d}.json"
        saved = None
        if checkpoint.exists():
            try:
                candidate = json.loads(checkpoint.read_text())
                checksum = candidate.pop("content_sha256")
                if (
                    candidate["identity"] == identity
                    and candidate["candidate_ids"] == rows.candidate_id.tolist()
                    and signature_sha256(candidate) == checksum
                ):
                    saved = candidate
                    print(f"PPI {item_id}: reusing verified checkpoint", flush=True)
            except (KeyError, TypeError, AttributeError, json.JSONDecodeError):
                pass
        if saved is None:
            print(
                f"PPI {item_id}: reading {len(rows)} QA/date-valid context cells",
                flush=True,
            )
            spectra = read_spectra(item, rows)
            finite = np.isfinite(spectra).all(axis=1)
            result = pixel_purity_index(
                spectra[finite],
                config,
                progress=lambda done, total: print(
                    f"PPI {item_id}: projections {done}/{total}", flush=True
                ),
            )
            saved = dict(
                identity=identity,
                candidate_ids=rows.candidate_id.tolist(),
                finite=finite.tolist(),
                counts=result["counts"].tolist(),
                status=result["status"],
                effective_iterations=result["effective_iterations"],
                convergence=result["convergence"],
            )
            write_json_atomic(
                checkpoint, saved | dict(content_sha256=signature_sha256(saved))
            )
        population = rows.loc[np.asarray(saved["finite"], dtype=bool)].copy()
        counts = np.asarray(saved["counts"], dtype=np.uint64)
        effective = saved["effective_iterations"]
        population["ppi_extreme_count"] = pd.array(
            counts if effective else [None] * len(counts), dtype="Int64"
        )
        population["ppi_extreme_fraction"] = counts / effective if effective else np.nan
        population["ppi_status"] = saved["status"]
        population["ppi_population_size"] = len(population)
        population["ppi_effective_iterations"] = effective
        all_scores.extend(population[SCORE_COLUMNS].to_dict("records"))
        summaries.append(
            dict(
                hls_item_id=item_id,
                status=saved["status"],
                qa_date_valid_context_cells=len(rows),
                finite_excluded=len(rows) - len(population),
                population_size=len(population),
                effective_iterations=effective,
                unique_extreme_pixels=int(np.count_nonzero(counts)),
            )
        )
        convergence.extend(
            dict(hls_item_id=item_id, **row) for row in saved["convergence"]
        )
    scores = pd.DataFrame(all_scores, columns=SCORE_COLUMNS)
    scores["ppi_extreme_count"] = pd.array(scores.ppi_extreme_count, dtype="Int64")
    scores["ppi_extreme_fraction"] = scores.ppi_extreme_fraction.astype(float)
    keys = ["candidate_id", "aerial_year", "hls_item_id"]
    extra = [column for column in SCORE_COLUMNS if column.startswith("ppi_")]
    annotated = selected.merge(
        scores[keys + extra], on=keys, how="left", validate="one_to_one"
    )
    if len(annotated) and annotated.ppi_status.isna().any():
        raise ValueError("Selected HLS candidates are absent from their PPI background")
    annotated["ppi_iterations"] = config.iterations
    annotated["ppi_seed"] = config.seed
    annotated["ppi_threshold"] = config.threshold
    annotated["ppi_scope"] = "per_granule_reference_contexts"
    annotated["ppi_input_space"] = "direct_B1_B7_reflectance_no_MNF"
    tables = {
        "ppi_background_scores.csv": scores,
        "ppi_population_summary.csv": pd.DataFrame(summaries, columns=SUMMARY_COLUMNS),
        "ppi_convergence.csv": pd.DataFrame(convergence, columns=CONVERGENCE_COLUMNS),
        "ppi_candidate_diagnostics.csv": annotated,
    }
    policy = asdict(config) | dict(
        role="diagnostic_only_no_acceptance_cutoff",
        bands=[f"B{i}" for i in range(1, 8)],
        input_space="direct fractional NBAR; mean-centered; no MNF/whitening/standardization",
        scope="QA/date-valid unique cells within supplied reference contexts, per granule",
        ties="all inclusive; union of tails; at most one hit per direction",
        directions="PCG64 normalized independent Gaussian vectors",
        threshold_units="fractional reflectance projection distance",
        citation="https://www.nv5geospatialsoftware.com/docs/pixelpurityindex.html",
        biological_purity_verified=False,
    )
    return annotated, tables, policy
