"""Print-size Figure 4: 7.2 inches wide with no type smaller than 11 points."""

from itertools import combinations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.lines import Line2D
from matplotlib.offsetbox import AnchoredOffsetbox, HPacker, TextArea
from matplotlib.text import Text
from matplotlib.transforms import blended_transform_factory
import numpy as np

from manuscript_pft_panel import (
    BANDS,
    CATEGORIES,
    COLORS,
    DISPLAY_SCALE,
    LINE_WIDTH,
    SENSORS,
    category_gaps,
    sensor_gaps,
    style_heatmap_cells,
)

PAGE_WIDTH = 7.2
PAGE_HEIGHT = 9.5
MIN_FONT = 11


def make_page_figure(summary, *, pixel_pooled=False, section_gap_inches=0.0, difference_units=False, wavelength_labels=False, row_xlabels=False):
    """Use physical-inch geometry so font sizes survive full-width placement."""
    plt.rcParams.update(
        {
            "font.family": "DejaVu Serif",
            "font.size": MIN_FONT,
            "pdf.fonttype": 42,
            "axes.labelsize": MIN_FONT,
            "axes.titlesize": MIN_FONT,
            "xtick.labelsize": MIN_FONT,
            "ytick.labelsize": MIN_FONT,
            "legend.fontsize": MIN_FONT,
        }
    )
    if not np.isfinite(section_gap_inches) or section_gap_inches < 0:
        raise ValueError("Section gap must be finite and nonnegative")
    footer = .55 if difference_units else 0.0
    page_height = PAGE_HEIGHT + section_gap_inches + footer + (.7 if row_xlabels else 0)
    display_scale = 1.0 if wavelength_labels else DISPLAY_SCALE
    fig = plt.figure(figsize=(PAGE_WIDTH, page_height), facecolor="white")

    def y_position(y):
        label_space = (.35 * (int(y >= 2.5) + int(y >= 6.8))) if row_xlabels else 0
        return y + footer + (section_gap_inches if y >= 5.18 else 0.0) + label_space

    def text(x, y, value, **kwargs):
        kwargs.setdefault("fontsize", MIN_FONT)
        return fig.text(x / PAGE_WIDTH, y_position(y) / page_height, value, **kwargs)

    def axes(x, y, w, h):
        return fig.add_axes(
            [x / PAGE_WIDTH, y_position(y) / page_height, w / PAGE_WIDTH, h / page_height]
        )

    def count_box(x, y, values, colors, identity):
        """Keep number colors bound to legend series, with neutral separators."""

        def part(value, color):
            return TextArea(
                value,
                textprops=dict(
                    fontsize=MIN_FONT,
                    color=color,
                    style="italic",
                    family="DejaVu Serif",
                ),
            )

        pieces = []
        for index, (value, color) in enumerate(zip(values, colors, strict=True)):
            if index:
                pieces.append(part("/", "#66747E"))
            pieces.append(part(f"{value:,}", color))
        group = HPacker(children=pieces, align="baseline", pad=0, sep=0)
        box = AnchoredOffsetbox(
            loc="center",
            child=group,
            frameon=False,
            pad=0,
            borderpad=0,
            bbox_to_anchor=(x / PAGE_WIDTH, y_position(y) / page_height),
            bbox_transform=fig.transFigure,
        )
        box.set_gid("sample-counts:" + identity)
        fig.add_artist(box)

    def spectral_axis(ax, first, sparse=False):
        ax.set(xlim=(-0.5, 6.5), ylim=(0, display_scale))
        positions = [0, 2, 4, 6] if sparse else list(range(7))
        labels = ["443", "482", "561", "655", "865", "1609", "2201"] if wavelength_labels else BANDS
        ax.set_xticks(positions, [labels[i] for i in positions], rotation=60 if wavelength_labels else 0)
        if wavelength_labels:
            for label in ax.get_xticklabels():
                label.set_ha("right")
        if sparse:
            ax.set_xticks([1, 3, 5], minor=True)
        ax.set_yticks(np.linspace(0, display_scale, 11))
        ax.tick_params(
            labelleft=first, labelsize=MIN_FONT, length=2, pad=3, colors="#526270"
        )
        ax.spines[["top", "right"]].set_visible(False)
        ax.spines[["left", "bottom"]].set_color("#95a3ac")
        ax.grid(axis="y", color="#e8ecef", linewidth=0.35)
        ax.set_axisbelow(True)
        if first:
            ax.set_ylabel(
                ("Sum-normalized\nreflectance" if wavelength_labels else
                 "B1-B5 sum-normalized\nreflectance (×10,000)" if difference_units else
                 "Normalized reflectance\n(×10,000)"),
                labelpad=5,
                fontweight="normal",
                color="#526270",
            )

    def curve(ax, item, category, color, *, depth):
        x = np.arange(7)
        ax.fill_between(
            x,
            item.q25.loc[category].to_numpy(float) * display_scale,
            item.q75.loc[category].to_numpy(float) * display_scale,
            color=color,
            alpha=0.15,
            lw=0,
            zorder=1 + 0.01 * depth,
        )
        ax.plot(
            x,
            item.median.loc[category].to_numpy(float) * display_scale,
            color=color,
            lw=LINE_WIDTH,
            marker="o",
            ms=3.5,
            zorder=3 + depth,
        )

    gap = sensor_gaps(summary) * display_scale
    within = {
        name: category_gaps(item) * display_scale for name, item in summary.items()
    }
    maximum = max(np.nanmax(gap), *(np.nanmax(v) for v in within.values()))
    step = 0.05 * display_scale
    norm = Normalize(0, max(step, step * np.ceil(maximum / step)))
    cmap = LinearSegmentedColormap.from_list(
        "sensor_gap", ["#F1F6FB", "#91B6D0", "#24476B"]
    ).with_extremes(bad="black")

    def heatmap(ax, data, labels):
        image = ax.imshow(
            data, aspect="auto", cmap=cmap, norm=norm, interpolation="none"
        )
        ax.set_xticks([])
        ax.set_yticks(range(len(data)), labels)
        ax.tick_params(labelsize=MIN_FONT, pad=3)
        style_heatmap_cells(ax, len(data))
        ax.spines[:].set_visible(False)
        return image

    def symbol_pairs(ax, pairs, colors):
        transform = blended_transform_factory(ax.transAxes, ax.transData)
        width = ax.get_position().width * PAGE_WIDTH
        for row, pair in enumerate(pairs):
            for column, name in enumerate(pair):
                start = (-0.53 if column == 0 else -0.27) / width
                xs = [start, start + 0.09 / width, start + 0.18 / width]
                glyph = Line2D(
                    xs,
                    [row] * 3,
                    transform=transform,
                    color=colors[name],
                    lw=LINE_WIDTH,
                    marker="o",
                    markevery=[1],
                    markersize=3.5,
                    clip_on=False,
                    zorder=10,
                )
                glyph.set_gid(f"contrast-symbol:{row}:{name}")
                ax.add_artist(glyph)

    left, right = 1.05, 0.10
    total = PAGE_WIDTH - left - right
    a_gap = 0.12
    a_width = (total - 4 * a_gap) / 5
    text(0.10, 9.15, "A", va="center", color="#66747e")
    handles = [
        Line2D([], [], color=c, marker="o", ms=3.5, lw=LINE_WIDTH, label=n)
        for n, c in SENSORS.items()
    ]
    fig.legend(
        handles=handles,
        loc="center",
        bbox_to_anchor=(3.95 / PAGE_WIDTH, y_position(6.48) / page_height),
        ncol=3,
        frameon=False,
        handlelength=1.2,
        columnspacing=0.8,
        handletextpad=0.4,
    )
    title = {
        "Deciduous": "Deciduous",
        "Evergreen": "Evergreen",
        "Herbaceous": "Herbaceous",
        "Woody shrub": "Woody\nshrub",
        "Non-vegetated & dead": "Non-vegetated\n& dead",
    }
    if pixel_pooled:
        for y in [5.59, 5.42, 5.25]:
            text(0.25, y, "n=", va="center", color="#66747E", style="italic")
    else:
        text(0.25, 5.55, "n=", va="center", color="#66747E", style="italic")
    for i, category in enumerate(CATEGORIES):
        x = left + i * (a_width + a_gap)
        text(
            x + a_width / 2,
            9.15,
            title[category],
            ha="center",
            va="center",
            fontsize=12,
            color="#243B53",
        )
        n = [int(item.count[category]) for item in summary.values()]
        if pixel_pooled:
            for y, value, color in zip([5.59, 5.42, 5.25], n, SENSORS.values(), strict=True):
                count_box(x + a_width / 2, y, [value], [color], f"A:{category}:{y}")
        else:
            count_box(x + a_width / 2, 5.55, n, list(SENSORS.values()), "A:" + category)
        ax = axes(x, 7.15 if wavelength_labels else 6.94, a_width, 1.80)
        for order, (name, color) in enumerate(SENSORS.items()):
            curve(ax, summary[name], category, color, depth=len(SENSORS) - order)
        spectral_axis(ax, i == 0, sparse=True)
        image_a = heatmap(axes(x, 5.78, a_width, 0.24), gap[i], [""] * 3)
        if i == 0:
            sensor_names = list(SENSORS)
            symbol_pairs(
                image_a.axes,
                [
                    (sensor_names[a], sensor_names[b])
                    for a, b in [(0, 2), (1, 2), (0, 1)]
                ],
                SENSORS,
            )
    text(0.10, 5.02 if pixel_pooled else 5.08, "B", va="center", color="#66747e")
    text(
        PAGE_WIDTH / 2, 6.18 if pixel_pooled else 5.31,
        ("Sample size n: pixel observations for all sensors." if pixel_pooled else
         "Sample size n: Landsat pixels; AOP and drone polygons."),
        ha="center", va="center", color="#66747e",
    )
    handles = [
        Line2D([], [], color=c, marker="o", ms=3.5, lw=LINE_WIDTH, label=n)
        for n, c in COLORS.items()
    ]
    fig.legend(
        handles=handles,
        loc="center",
        bbox_to_anchor=(3.76 / PAGE_WIDTH, y_position(2.08) / page_height),
        ncol=5,
        frameon=False,
        handlelength=0.9,
        columnspacing=0.6,
        handletextpad=0.3,
    )
    b_gap = 0.12
    b_width = (total - 2 * b_gap) / 3
    names = ["Landsat", "NEON AOP", "MicaSense drone"]
    subtitles = [
        "(HLS L30 NBAR)",
        "Landsat-like\n(OLI translation)",
        "Landsat-like\n(OLI translation)",
    ]
    if not pixel_pooled:
        text(0.25, 0.67, "n=", va="center", color="#66747E", style="italic")
    for i, (name, item) in enumerate(summary.items()):
        x = left + i * (b_width + b_gap)
        text(
            x + b_width / 2,
            5.02 if pixel_pooled else 5.08,
            names[i],
            ha="center",
            va="center",
            fontsize=12,
            color="#243B53",
        )
        text(
            x + b_width / 2,
            4.73,
            subtitles[i],
            ha="center",
            va="center",
            color="#66747E",
        )
        n = [int(item.count[c]) for c in CATEGORIES]
        if pixel_pooled:
            text(x + b_width / 2, 0.67, "n: pixels (see A)", ha="center", va="center", color="#66747e")
        else:
            count_box(
                x + b_width / 2, 0.67, n, [COLORS[c] for c in CATEGORIES], "B:" + name
            )
            text(x + b_width / 2, 0.47, "pixels" if i == 0 else "polygons",
                 ha="center", va="center", color="#66747e")
        ax = axes(x, 2.76 if wavelength_labels else 2.50, b_width, 1.80)
        for order, (category, color) in enumerate(COLORS.items()):
            curve(ax, item, category, color, depth=len(COLORS) - order)
        spectral_axis(ax, i == 0)
        image = heatmap(axes(x, 0.90, b_width, 0.84), within[name], [""] * 10)
        if i == 0:
            symbol_pairs(image.axes, list(combinations(CATEGORIES, 2)), COLORS)
    bar = fig.colorbar(
        image, cax=axes((PAGE_WIDTH - 2) / 2, 0.26, 2, 0.10), orientation="horizontal"
    )
    bar.set_ticks([0, norm.vmax / 2, norm.vmax])
    bar.ax.tick_params(labelsize=MIN_FONT, length=2, pad=3)
    bar.outline.set_visible(False)
    if difference_units:
        bar.set_label("Absolute median difference\n(unitless normalized reflectance)" if wavelength_labels else
                      "Absolute median difference\n(unitless normalized reflectance ×10,000)",
                      fontsize=MIN_FONT, labelpad=5, color="#526270")
    if row_xlabels:
        text(3.95, 6.74, "Wavelength (nm)", ha="center", va="center", color="#526270")
        text(3.95, 2.37, "Wavelength (nm)", ha="center", va="center", color="#526270")
    elif wavelength_labels:
        text(PAGE_WIDTH/2, .49, "Wavelength (nm)", ha="center", va="center", color="#526270")
    fig.canvas.draw()
    # Cover text created lazily by Matplotlib, including offsets/tick labels.
    for item in fig.findobj(Text):
        if item.get_fontsize() < MIN_FONT:
            item.set_fontsize(MIN_FONT)
    return fig


def draw_page_width(summary, output, *, pixel_pooled=False, section_gap_inches=0.0, difference_units=False, wavelength_labels=False, row_xlabels=False):
    fig = make_page_figure(summary, pixel_pooled=pixel_pooled,
                           section_gap_inches=section_gap_inches, difference_units=difference_units,
                           wavelength_labels=wavelength_labels, row_xlabels=row_xlabels)
    # Deliberately avoid tight cropping: the PDF must remain exactly 7.2 inches wide.
    for ext in ["pdf", "png", "svg"]:
        fig.savefig(output / f"figure_4_pft_spectra.{ext}", dpi=300)
    plt.close(fig)
