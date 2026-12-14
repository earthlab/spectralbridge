"""Pixel-weighted PFT evidence with intact parent clusters for randomization/CV."""
from __future__ import annotations

from itertools import combinations
import json
from pathlib import Path
import re
import time
import warnings

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from scipy.sparse import csr_matrix
from threadpoolctl import threadpool_limits

from pixel_pooled_figure4 import AOP, HLS, DRONE_RECORD, DRONE_CACHE, digest
from figure4_without_drone_brightness import COEFFICIENTS, reverse_gains
from landsat_pft_panel import CATEGORIES, LABEL, ROOT
from spectralbridge.library_analysis import _classification_fit, _splits
from spectralbridge.pft_method_audit import npc_probability, wavelength_weights
from spectralbridge.plant_pft_statistics import holm
from spectralbridge.plant_spectral_atlas import harmonize_spectrum

OUTPUT = ROOT / "output/pdf/figure4_pixel_si_20261210"
SEED = 20261210
PERMUTATIONS = 9999


def harmonize_complete_pixels(values, waves, target):
    """Apply canonical linear harmonization to every complete pixel via its basis."""
    if not np.isfinite(values).all():
        raise ValueError("Pixel harmonization needs explicit finite native support")
    # The shared helper defines every coefficient, excluded interval and gap.
    basis = np.eye(len(waves))
    operator = np.stack([harmonize_spectrum(waves, row, target) for row in basis])
    supported = np.isfinite(operator).all(axis=0)
    result = values @ np.nan_to_num(operator, nan=0.)
    result[:, ~supported] = np.nan
    return result


def aop_full_pixels(path):
    directory = ROOT/"artifacts/plant_spectral_atlas/sensor_pft_transfer/compact"
    prior = pq.read_schema(directory/"corr_polygon_year.parquet").names
    waves = np.array(sorted(float(c.split("_wl")[1][:-2]) for c in prior if "_wl" in c))
    grids = pd.read_csv(directory/"corr/flight_source_grids.csv")
    if grids.flight_id.duplicated().any():
        raise ValueError("Multiple native sources per flight need explicit identity mapping")
    frame = pd.read_parquet(path, columns=["GlobalID", LABEL, "aop_site", "flight_id"])
    result = np.full((len(frame), len(waves)), np.nan)
    for grid_id, group in grids.groupby("grid_id"):
        columns = json.loads(group.iloc[0]["columns"])
        native_waves = np.array(json.loads(group.iloc[0].wavelengths_nm))
        if not group["columns"].eq(group.iloc[0]["columns"]).all():
            raise ValueError("Ambiguous native grid definition")
        ix = np.flatnonzero(frame.flight_id.isin(group.flight_id))
        if not len(ix):
            continue
        values = pd.read_parquet(path, columns=columns).iloc[ix].to_numpy(float)
        print(f"  harmonizing grid {grid_id}: {len(ix)} pixel spectra", flush=True)
        result[ix] = harmonize_complete_pixels(values, native_waves, waves)
    columns = [f"corr_wl{w:g}nm" for w in waves]
    meta = frame.rename(columns={"GlobalID": "parent", "aop_site": "domain"})
    return prepare(pd.concat([meta, pd.DataFrame(result, columns=columns)], axis=1), columns, waves)


def read_pixels(path, prefix, *, aop=False):
    schema = pq.read_schema(path).names
    wavecols = []
    for col in schema:
        match = re.fullmatch(re.escape(prefix)+r"_b\d+_wl(\d+(?:\.\d+)?)nm", col)
        if match:
            wavecols.append((float(match[1]), col))
    wavecols.sort()
    if prefix == "corr":
        prior = pq.read_schema(ROOT/"artifacts/plant_spectral_atlas/sensor_pft_transfer/compact/corr_polygon_year.parquet").names
        support = {float(c.split("_wl")[1][:-2]) for c in prior if "_wl" in c}
        wavecols = [pair for pair in wavecols if pair[0] in support]
    columns = [c for _, c in wavecols]
    domain = "aop_site" if aop else "flight_id"
    frame = pd.read_parquet(path, columns=["GlobalID", LABEL, domain, *columns])
    frame = frame.rename(columns={"GlobalID": "parent", domain: "domain"})
    return prepare(frame, columns, np.array([w for w, _ in wavecols]))


def prepare(frame, columns, waves):
    frame = frame.copy()
    if frame[["parent", "domain", LABEL]].isna().any().any() or not frame[LABEL].isin(CATEGORIES).all():
        raise ValueError("Missing identity/domain or noncanonical category")
    if frame.groupby("parent")[LABEL].nunique().gt(1).any() or frame.groupby("parent").domain.nunique().gt(1).any():
        raise ValueError("Parents must have one category and domain")
    complete = np.isfinite(frame[columns]).all(axis=0).to_numpy()
    retained = [c for c, valid in zip(columns, complete, strict=True) if valid]
    if len(retained) < 2:
        raise ValueError("Insufficient common finite bands")
    return frame[["parent", "domain", LABEL, *retained]], retained, waves[complete]


def cluster_design(x, labels, parents, domains):
    """Exact per-parent sums retain every pixel in the blocked contrast."""
    parents = np.asarray(parents)
    unique, inverse, counts = np.unique(parents, return_inverse=True, return_counts=True)
    operator = csr_matrix((np.ones(len(x)), (inverse, np.arange(len(x)))), shape=(len(unique), len(x)))
    sums = operator @ x
    first = np.unique(parents, return_index=True)[1]
    z = np.asarray(labels, float)[first]
    blocks = np.asarray(domains)[first]
    meta = pd.DataFrame(dict(parent=parents, label=np.asarray(labels), domain=np.asarray(domains)))
    if meta.groupby("parent")[["label", "domain"]].nunique().gt(1).any().any():
        raise ValueError("Cluster labels/domains conflict")
    centered = sums.copy()
    variance = np.zeros(x.shape[1])
    for block in np.unique(blocks):
        group = blocks == block
        mean = sums[group].sum(axis=0)/counts[group].sum()
        centered[group] -= counts[group, None]*mean
        pixels = np.asarray(domains) == block
        variance += np.sum((x[pixels]-mean)**2, axis=0)
    scale = np.sqrt(variance/(len(x)-len(np.unique(blocks))))
    return z, blocks, counts.astype(float), centered, scale


def cluster_statistics(assignments, blocks, counts, centered, scale, weights):
    """Observed/permuted pixel statistic; cluster sizes may be unequal."""
    assignments = np.atleast_2d(assignments)
    denominator = np.zeros(len(assignments))
    for block in np.unique(blocks):
        ix = blocks == block
        total = counts[ix].sum()
        a = assignments[:, ix] @ counts[ix]
        denominator += a*(total-a)/total
    if np.any(denominator <= 0):
        raise ValueError("No mixed-label pixel support")
    t = ((assignments @ centered)/scale)/np.sqrt(denominator[:, None])
    return np.column_stack([np.max(abs(t), axis=1), (t*t) @ weights])


def separate(frame, columns, waves, *, full=False, permutations=PERMUTATIONS):
    rows = []
    for index, (a, b) in enumerate(combinations(CATEGORIES, 2)):
        pair = frame[frame[LABEL].isin([a, b])]
        mixed = pair.groupby("domain")[LABEL].nunique()
        pair = pair[pair.domain.isin(mixed[mixed.eq(2)].index)]
        parent_counts = pair.groupby(LABEL).parent.nunique()
        row = dict(a=a, b=b, pixels_a=int(pair[LABEL].eq(a).sum()), pixels_b=int(pair[LABEL].eq(b).sum()),
                   parents_a=int(parent_counts.get(a, 0)), parents_b=int(parent_counts.get(b, 0)),
                   domains=pair.domain.nunique(), p_npc=np.nan, status="insufficient_parent_support")
        print(f"  S {index+1}/10 {a}/{b}: {row['parents_a']}/{row['parents_b']} parents", flush=True)
        if min(row["parents_a"], row["parents_b"]) >= 10:
            x = pair[columns].to_numpy(float)
            z, blocks, counts, centered, scale = cluster_design(x, pair[LABEL].eq(a), pair.parent, pair.domain)
            variable = np.isfinite(scale) & (scale > 0)
            if variable.sum() < 2:
                row["status"] = "insufficient_variable_bands"
                rows.append(row)
                continue
            scale, centered = scale[variable], centered[:, variable]
            weights = wavelength_weights(waves[variable]) if full else np.ones(variable.sum())/variable.sum()
            rng = np.random.default_rng(SEED+index)
            stats = np.empty((permutations+1, 2))
            for start in range(0, permutations+1, 128):
                size = min(128, permutations+1-start)
                zz = np.repeat(z[None, :], size, axis=0)
                for i in range(size):
                    if start+i == 0:
                        continue
                    for block in np.unique(blocks):
                        ix = np.flatnonzero(blocks == block)
                        zz[i, ix] = rng.permutation(z[ix])
                stats[start:start+size] = cluster_statistics(zz, blocks, counts, centered, scale, weights)
            row.update(p_npc=npc_probability(stats), status="tested", bands=int(variable.sum()))
        rows.append(row)
    result = pd.DataFrame(rows)
    result["p_npc_holm"] = holm(result.p_npc.fillna(1))
    result.loc[result.p_npc.isna(), "p_npc_holm"] = np.nan
    return result


def identify(frame, columns, output, *, held_domain=False):
    """Training uses all pixels; score pixels while keeping parent groups intact."""
    x = frame[columns].to_numpy(float)
    y = frame[LABEL].to_numpy()
    ids = frame.parent.to_numpy()
    # Preserve lexicographic parent order while avoiding object-array O(N*M) isin.
    _, id_codes = np.unique(ids, return_inverse=True)
    domain = frame.domain.to_numpy() if held_domain else None
    try:
        splits = list(_splits(x, y, id_codes, 5, SEED, domain))
    except ValueError as error:
        (output/"unavailable.json").write_text(json.dumps({"reason": str(error)}, indent=2)+"\n")
        return dict(status="unavailable", reason=str(error), recall={c: np.nan for c in CATEGORIES})
    predicted = np.full(len(y), -1, dtype=np.int16)
    fold_code = np.full(len(y), -1, dtype=np.int16)
    memberships, convergence = [], []
    for code, (name, train, test) in enumerate(splits):
        print(f"  I {'domain' if held_domain else 'parent'} {code+1}/{len(splits)} {name}: {len(train)}/{len(test)} pixels", flush=True)
        assert set(ids[train]).isdisjoint(ids[test])
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            model, _ = _classification_fit(x[train], y[train], id_codes[train], inner_folds=3,
                                           regularization=(1,), seed=SEED)
        convergence.extend(dict(fold=name, warning=str(w.message)) for w in caught)
        labels = model.predict(x[test])
        predicted[test] = pd.Categorical(labels, categories=CATEGORIES).codes
        fold_code[test] = code
        for role, ix in [("train", train), ("test", test)]:
            parents, counts = np.unique(ids[ix], return_counts=True)
            memberships.extend(dict(fold=name, parent=parent, role=role, pixels=int(n))
                               for parent, n in zip(parents, counts, strict=True))
    assert (fold_code >= 0).all()
    truth = pd.Categorical(y, categories=CATEGORIES).codes
    predictions = pd.DataFrame(dict(row=np.arange(len(y)), parent=ids, truth=truth, prediction=predicted, fold=fold_code))
    predictions.to_parquet(output/"pixel_predictions.parquet", index=False)
    pd.DataFrame(memberships).to_csv(output/"parent_memberships.csv", index=False)
    (output/"warnings.json").write_text(json.dumps(convergence, indent=2)+"\n")
    recalls = {c: float(np.mean(predicted[truth == i] == i)) for i, c in enumerate(CATEGORIES)}
    return dict(status="complete" if not convergence else "complete_with_warnings", recall=recalls,
                warnings=convergence, classes=CATEGORIES)


def inputs():
    native = DRONE_CACHE.with_name("drone_native_polygon_spectral_library.parquet")
    record = json.loads(DRONE_RECORD.read_text())["results"]
    for path, key in [(native, "native"), (DRONE_CACHE, "oli")]:
        if digest(path) != record[key]["source_sha256"]:
            raise ValueError("Drone source identity mismatch")
    yield "AOP full spectra", AOP, lambda: aop_full_pixels(AOP), True
    yield "AOP OLI-like", AOP, lambda: read_pixels(AOP, "olioli_undarkened", aop=True), False
    yield "Drone native", native, lambda: read_pixels(native, "raw"), False
    def drone_oli():
        frame, columns, waves = read_pixels(DRONE_CACHE, "micasense")
        bands = [f"B{i}" for i in range(1, 6)]
        mapped = frame.rename(columns=dict(zip(columns, bands, strict=True)))
        mapped = reverse_gains(mapped, json.loads(COEFFICIENTS.read_text()))
        return mapped.rename(columns=dict(zip(bands, columns, strict=True))), columns, waves
    yield "Drone OLI-like", DRONE_CACHE, drone_oli, False
    def landsat():
        frame = pd.read_csv(HLS).query("sensor == 'HLS L30 NBAR'").rename(columns={
            "category": LABEL, "patch_group_id": "parent", "site": "domain"})
        return prepare(frame, [f"B{i}" for i in range(1, 8)], np.array([443, 482, 561, 655, 865, 1609, 2201]))
    yield "Landsat HLS", HLS, landsat, False


def draw_table(table):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.font_manager import FontProperties
    plt.rcParams.update({"font.family": "DejaVu Serif", "font.size": 11, "pdf.fonttype": 42})
    fig = plt.figure(figsize=(7.2, 10.0))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_axis_off()
    # All coordinates are inches; font sizes remain print sizes.
    def text(x, y, s, **kw):
        ax.text(x/7.2, y/10, s, transform=ax.transAxes, fontsize=11, **kw)
    widths = [1.05, 1.4, .75, .60, .60, 1.14, 1.14]
    edges = np.r_[.26, .26+np.cumsum(widths)]
    centers = (edges[:-1]+edges[1:])/2
    text(.26, 9.65, "Table S1. Pixel-level PFT separability and identifiability", weight="bold")
    headers = ["Spectral\nproduct", "Researcher\ncategory", "Pixel\nn", "Parent\nn", "S\npairs", "Recall (%)\nnew parent", "Recall (%)\nnew domain"]
    for x, label in zip(centers, headers, strict=True):
        text(x, 9.20, label, ha="center", va="center", weight="bold")
    top, step = 8.85, .23
    for i, row in table.iterrows():
        y = top-(i+.5)*step
        category = row.category.replace("Non-vegetated & dead", "Non-veg. & dead")
        values = ["", category, f"{row.pixels:,}", f"{row.parents:,}",
                  "NA" if row.tested == 0 else f"{row.supported}/{row.tested}",
                  "NA" if pd.isna(row.parent_recall) else f"{100*row.parent_recall:.0f}",
                  "NA" if pd.isna(row.domain_recall) else f"{100*row.domain_recall:.0f}"]
        for j, value in enumerate(values):
            if j:
                text(centers[j], y, value, ha="center", va="center")
        if i % 5 == 0:
            ax.plot([edges[0]/7.2, edges[-1]/7.2], [(top-i*step)/10]*2, color="#777777", lw=.5, transform=ax.transAxes)
            label = {"AOP full spectra": "NEON AOP\nfull spectra", "AOP OLI-like": "NEON AOP\nOLI-like",
                     "Drone native": "Drone\nnative", "Drone OLI-like": "Drone\nOLI-like", "Landsat HLS": "Landsat\nHLS L30"}[row.representation]
            text(centers[0], top-(i+2.5)*step, label, ha="center", va="center")
    ax.plot([edges[0]/7.2, edges[-1]/7.2], [(top-25*step)/10]*2, color="black", lw=.8, transform=ax.transAxes)
    notes = [
        "n counts pixels; parents are polygons (AOP/drone) or reference patches (Landsat). No polygon/patch spectrum is averaged before analysis.",
        "S pairs: supported/tested within-domain NPC contrasts; 9,999 whole-parent permutations; Holm across 10 planned pairs. Require 10 parents/class in shared domains; NA = insufficient support.",
        "Recall: pixels, balanced logistic C=1, training-only scaling; five parent-grouped folds. New domains: AOP sites, drone flights, HLS regions. No parent crosses train/test.",
        "Unnormalized spectra; drone OLI fixed brightness reversed. HLS region holdout lacks training-class support; labels provisional. Pixels are not independent replicates; cohorts differ. METHODS.md gives details.",
    ]
    y = 2.85
    renderer = fig.canvas.get_renderer()
    font = FontProperties(family="DejaVu Serif", size=11)
    for note in notes:
        lines, line = [], ""
        for word in note.split():
            trial = (line+" "+word).strip()
            if renderer.get_text_width_height_descent(trial, font, False)[0] > 6.68*fig.dpi:
                lines.append(line)
                line = word
            else:
                line = trial
        lines.append(line)
        text(.26, y, "\n".join(lines), va="top", linespacing=1.2)
        y -= .19*len(lines)+.08
    for ext in ["pdf", "png", "svg"]:
        fig.savefig(OUTPUT/f"table_s1_pixel_pft.{ext}", dpi=220)
    plt.close(fig)


def export_latex(table):
    def escape(value):
        return str(value).replace("&", r"\&").replace("_", r"\_")
    lines = [r"\documentclass[11pt]{article}",
             r"\usepackage[paperwidth=7.2in,paperheight=10in,margin=0.26in]{geometry}",
             r"\usepackage{booktabs,multirow}", r"\pagestyle{empty}", r"\begin{document}",
             r"\noindent\textbf{Table S1. Pixel-level PFT separability and identifiability}\par\medskip",
             r"\setlength{\tabcolsep}{2pt}\renewcommand{\arraystretch}{1.2}",
             r"\begin{tabular}{@{}p{0.95in}p{1.25in}r r c c c@{}}\toprule",
             r"Representation & Category & Pixel $n$ & Parent $n$ & Supported & \shortstack{New-parent\\pixel recall (\%)} & \shortstack{New-domain\\pixel recall (\%)}\\\midrule"]
    for i, row in table.iterrows():
        label = escape(row.representation)
        if i % 5:
            label = ""
        else:
            label = r"\multirow{5}{0.95in}{"+label+"}"
            if i:
                lines.append(r"\midrule")
        values = [label, escape(row.category.replace("Non-vegetated & dead", "Non-veg. & dead")),
                  f"{row.pixels:,}", f"{row.parents:,}", "NA" if row.tested == 0 else f"{row.supported}/{row.tested}",
                  "NA" if pd.isna(row.parent_recall) else f"{100*row.parent_recall:.0f}",
                  "NA" if pd.isna(row.domain_recall) else f"{100*row.domain_recall:.0f}"]
        lines.append(" & ".join(values)+r"\\")
    lines.extend([r"\bottomrule\end{tabular}\par\medskip",
                  r"Pixel spectra enter directly; parent clusters stay intact for 9,999 within-domain label permutations and grouped holdout. Holm covers ten planned pairs per representation; minimum ten parents per class in shared domains. NA denotes unavailable support, not no effect. Recall is pixel-weighted; classifier C=1 with training-only scaling. Spectra are unnormalized; drone OLI fixed brightness gains are reversed. HLS region holdout lacks training-class support; references remain provisional. Pixels are not independent biological replicates. Full methods and evidence accompany the table.",
                  r"\end{document}"])
    (OUTPUT/"table_s1_pixel_pft.tex").write_text("\n".join(lines)+"\n")


def run():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    result, source_hashes = [], {}
    with threadpool_limits(limits=1):
        for name, source, load, full in inputs():
            slug = name.lower().replace(" ", "_").replace("-", "_")
            folder = OUTPUT/slug
            folder.mkdir(exist_ok=True)
            import hashlib
            method_code = Path(__file__).read_text().split("def draw_table", 1)[0]
            signature = dict(source=digest(source), code=hashlib.sha256(method_code.encode()).hexdigest(), permutations=PERMUTATIONS,
                             brightness=digest(COEFFICIENTS), seed=SEED)
            signature["dependencies"] = {str(p):digest(p) for p in [
                ROOT/"src/spectralbridge/library_analysis.py",
                ROOT/"src/spectralbridge/plant_spectral_atlas.py",
                ROOT/"src/spectralbridge/pft_method_audit.py",
                ROOT/"artifacts/plant_spectral_atlas/sensor_pft_transfer/compact/corr/flight_source_grids.csv",
                ROOT/"artifacts/plant_spectral_atlas/sensor_pft_transfer/compact/corr_polygon_year.parquet"]}
            source_hashes[str(source)] = signature["source"]
            checkpoint = folder/"completed.json"
            previous = json.loads(checkpoint.read_text()) if checkpoint.exists() else {}
            valid = previous.get("signature") == signature and bool(previous.get("outputs"))
            valid = valid and all((folder/p).is_file() and digest(folder/p) == h for p, h in previous.get("outputs", {}).items())
            if valid:
                print("Reusing "+name, flush=True)
                result.extend(json.loads(checkpoint.read_text())["rows"])
                continue
            print("Starting "+name, flush=True)
            start = time.monotonic()
            frame, columns, waves = load()
            (folder/"support.json").write_text(json.dumps(dict(pixels=len(frame), parents=frame.parent.nunique(),
                domains=frame.domain.nunique(), columns=columns, wavelengths=waves.tolist()), indent=2)+"\n")
            pairs = separate(frame, columns, waves, full=full)
            pairs.to_csv(folder/"separability.csv", index=False)
            evaluations = []
            for held in [False, True]:
                dest = folder/("held_domain" if held else "held_parent")
                dest.mkdir(exist_ok=True)
                evaluations.append(identify(frame, columns, dest, held_domain=held))
            rows = []
            for category in CATEGORIES:
                support = frame[frame[LABEL].eq(category)]
                contrast = pairs[pairs.a.eq(category) | pairs.b.eq(category)]
                rows.append(dict(representation=name, category=category, pixels=len(support),
                    parents=support.parent.nunique(), supported=int(contrast.p_npc_holm.le(.05).sum()),
                    tested=int(contrast.status.eq("tested").sum()),
                    parent_recall=evaluations[0]["recall"][category], domain_recall=evaluations[1]["recall"][category],
                    parent_status=evaluations[0]["status"], domain_status=evaluations[1]["status"]))
            files = {str(p.relative_to(folder)):digest(p) for p in folder.rglob("*") if p.is_file() and p.name != "completed.json"}
            checkpoint.write_text(json.dumps(dict(signature=signature, rows=rows, outputs=files, elapsed_seconds=time.monotonic()-start), indent=2)+"\n")
            result.extend(rows)
            print(f"Finished {name}: {time.monotonic()-start:.1f}s", flush=True)
    table = pd.DataFrame(result)
    table.to_csv(OUTPUT/"table_s1_pixel_pft.csv", index=False)
    draw_table(table)
    export_latex(table)
    (OUTPUT/"manifest.json").write_text(json.dumps(dict(source_sha256=source_hashes, code_sha256=digest(Path(__file__)),
        seed=SEED, permutations=PERMUTATIONS, equation="blocked pixel-weighted contrast with whole-parent randomization",
        units="pixels; parents retained as CV/randomization clusters", normalization="none",
        classifier="training-only StandardScaler; balanced logistic C=1; pixel-weighted recall",
        outputs={str(p.relative_to(OUTPUT)):digest(p) for p in OUTPUT.rglob("*") if p.is_file() and p.name != "manifest.json"}), indent=2)+"\n")


if __name__ == "__main__":
    run()
