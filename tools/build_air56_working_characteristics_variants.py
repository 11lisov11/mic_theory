from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from mic_ai.tools.drive_characteristics_ai import _smooth_xy_curve
from mic_ai.tools.plot_style import apply_vak_style, ensure_matplotlib


@dataclass(frozen=True)
class Variant:
    name: str
    monochrome: bool
    inset: bool
    description: str
    direct_symbols: bool = False
    metric_legend: bool = True
    markers: bool = True


VARIANTS = {
    "bw_letters": Variant(
        name="bw_letters",
        monochrome=True,
        inset=False,
        description="Monochrome, direct Cyrillic curve letters, print-safe markers.",
    ),
    "bw_letters_inset": Variant(
        name="bw_letters_inset",
        monochrome=True,
        inset=True,
        description="Monochrome with a lower-left magnified top-right cluster.",
    ),
    "color_letters_inset": Variant(
        name="color_letters_inset",
        monochrome=False,
        inset=True,
        description="Muted color version with the same print-safe labels and inset.",
    ),
    "bw_direct_symbols": Variant(
        name="bw_direct_symbols",
        monochrome=True,
        inset=False,
        description="Monochrome with direct variable labels on the solid FOC curves.",
        direct_symbols=True,
        metric_legend=False,
        markers=False,
    ),
}


METRICS = {
    "m2": {
        "letter": "а",
        "legend": r"$M_2$",
        "ylabel": r"$M_2$, Н·м",
        "color": "#1f4e79",
        "marker": "o",
        "trend": None,
        "y_min": 0.0,
        "y_max": None,
    },
    "i_rms": {
        "letter": "б",
        "legend": r"$I_1$",
        "ylabel": r"$I_1$, A",
        "color": "#8f5a2a",
        "marker": "s",
        "trend": None,
        "y_min": 0.0,
        "y_max": None,
    },
    "n2_rpm": {
        "letter": "в",
        "legend": r"$n_2$",
        "ylabel": r"$n_2$, об/мин",
        "color": "#2f6b3f",
        "marker": "^",
        "trend": "non_increasing",
        "y_min": None,
        "y_max": None,
    },
    "eta_pct": {
        "letter": "г",
        "legend": r"$\eta$",
        "ylabel": r"$\eta$, %",
        "color": "#7a2f2f",
        "marker": "D",
        "trend": "non_decreasing",
        "y_min": 0.0,
        "y_max": 100.0,
    },
    "cos_phi": {
        "letter": "д",
        "legend": r"$\cos\varphi$",
        "ylabel": r"$\cos\varphi$, о.е.",
        "color": "#5b4b8a",
        "marker": "X",
        "trend": "non_decreasing",
        "y_min": 0.0,
        "y_max": 1.0,
    },
}


def _load_rows(csv_path: Path, max_speed_err_rel: float) -> dict[str, pd.DataFrame]:
    df = pd.read_csv(csv_path)
    required = {"policy", "load_factor", "p2_kw", *METRICS.keys()}
    missing = sorted(required.difference(df.columns))
    if missing:
        raise ValueError(f"Missing required columns in {csv_path}: {missing}")

    clean = df.copy()
    clean = clean[np.isfinite(pd.to_numeric(clean["p2_kw"], errors="coerce"))]
    clean = clean[pd.to_numeric(clean["load_factor"], errors="coerce") > 1e-9]
    if "speed_err_rel" in clean.columns and max_speed_err_rel > 0.0:
        clean = clean[pd.to_numeric(clean["speed_err_rel"], errors="coerce") <= max_speed_err_rel]

    policies: dict[str, pd.DataFrame] = {}
    for source_name, display_name in (("FOC", "FOC"), ("MIC_AI", "MIC")):
        rows = clean[clean["policy"] == source_name].sort_values("p2_kw").reset_index(drop=True)
        if len(rows) < 2:
            raise ValueError(f"Not enough valid rows for {source_name}: {len(rows)}")
        policies[display_name] = rows
    return policies


def _curve_data(policies: dict[str, pd.DataFrame]) -> dict[str, dict[str, tuple[np.ndarray, np.ndarray]]]:
    curves: dict[str, dict[str, tuple[np.ndarray, np.ndarray]]] = {}
    for policy, rows in policies.items():
        x = rows["p2_kw"].to_numpy(dtype=float)
        policy_curves: dict[str, tuple[np.ndarray, np.ndarray]] = {}
        for key, spec in METRICS.items():
            y = rows[key].to_numpy(dtype=float)
            xx, yy = _smooth_xy_curve(
                x,
                y,
                points=420,
                trend=spec["trend"],
                pre_smooth_window=3 if spec["trend"] else 1,
                y_min=spec["y_min"],
                y_max=spec["y_max"],
            )
            policy_curves[key] = (np.asarray(xx, dtype=float), np.asarray(yy, dtype=float))
        curves[policy] = policy_curves
    return curves


def _interp(curve: tuple[np.ndarray, np.ndarray], x_value: float) -> float:
    x, y = curve
    order = np.argsort(x)
    return float(np.interp(float(x_value), x[order], y[order]))


def _axis_color(spec: dict[str, Any], monochrome: bool) -> str:
    return "#111111" if monochrome else str(spec["color"])


def _add_axis_arrow(ax: Any, x0: float, y0: float, x1: float, y1: float, color: str) -> None:
    ax.annotate(
        "",
        xy=(x1, y1),
        xytext=(x0, y0),
        xycoords=ax.transAxes,
        textcoords=ax.transAxes,
        arrowprops={
            "arrowstyle": "-|>",
            "color": color,
            "lw": 1.8,
            "mutation_scale": 20,
            "shrinkA": 0.0,
            "shrinkB": 0.0,
        },
        annotation_clip=False,
        zorder=20,
    )


def _spread_display_positions(ax: Any, values: list[float], font_size: float) -> dict[float, float]:
    if not values:
        return {}
    fig = ax.figure
    fig.canvas.draw()
    axis_bottom = float(ax.transAxes.transform((0.0, 0.0))[1]) + 3.0
    axis_top = float(ax.transAxes.transform((0.0, 1.0))[1]) - 3.0
    y_to_px = lambda value: float(ax.transData.transform((0.0, float(value)))[1])
    ordered = sorted({round(float(value), 4) for value in values})
    targets = [y_to_px(value) for value in ordered]
    min_gap = max(12.0, 1.10 * float(font_size) * fig.dpi / 72.0)
    if len(targets) > 1:
        min_gap = min(min_gap, (axis_top - axis_bottom) / float(len(targets) - 1))
    placed = targets[:]
    for idx in range(1, len(placed)):
        placed[idx] = max(placed[idx], placed[idx - 1] + min_gap)
    if placed:
        overflow = placed[-1] - axis_top
        if overflow > 0.0:
            placed = [value - overflow for value in placed]
        underflow = axis_bottom - placed[0]
        if underflow > 0.0:
            placed = [value + underflow for value in placed]
    return {
        float(data_y): float((placed_y - y_to_px(data_y)) * 72.0 / fig.dpi)
        for data_y, placed_y in zip(ordered, placed)
    }


def _characteristic_guides(
    axes: dict[str, Any],
    policies: dict[str, pd.DataFrame],
    curves: dict[str, dict[str, tuple[np.ndarray, np.ndarray]]],
    x_right: float,
    x_span: float,
    has_inset: bool,
) -> list[float]:
    from matplotlib.transforms import blended_transform_factory

    ax_main = axes["m2"]
    ax_eta = axes["eta_pct"]
    eta_levels: list[float] = []
    for load_factor in (0.5, 1.0):
        x_values: list[float] = []
        for policy_rows in policies.values():
            idx = int(np.nanargmin(np.abs(policy_rows["load_factor"].to_numpy(dtype=float) - load_factor)))
            x_values.append(float(policy_rows.iloc[idx]["p2_kw"]))
        x_mid = float(np.mean(x_values))
        ax_main.axvline(x_mid, color="0.48", linestyle=":", linewidth=1.4, zorder=1)
        label_y = 0.47 if has_inset and load_factor < 0.75 else 0.025
        ax_main.text(
            x_mid + 0.005 * x_span,
            label_y,
            rf"{load_factor:.1f}$M_{{\mathrm{{ном}}}}$".replace(".", ","),
            rotation=90,
            color="0.25",
            fontsize=24,
            ha="left",
            va="bottom",
            transform=blended_transform_factory(ax_main.transData, ax_main.transAxes),
            bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.88, "pad": 0.8},
            clip_on=False,
            zorder=10,
        )
        for policy in ("FOC", "MIC"):
            eta = _interp(curves[policy]["eta_pct"], x_mid)
            if any(abs(eta - existing) <= 0.12 for existing in eta_levels):
                continue
            eta_levels.append(eta)
            ax_eta.plot(
                [x_mid, x_right],
                [eta, eta],
                color="0.50",
                linestyle=":",
                linewidth=1.3,
                zorder=1,
            )
            ax_eta.scatter([x_mid], [eta], s=35, color="black", zorder=12)

    offsets = _spread_display_positions(ax_eta, eta_levels, font_size=22)
    scale_transform = blended_transform_factory(ax_eta.transAxes, ax_eta.transData)
    for eta in sorted(eta_levels):
        ax_eta.plot(
            [1.0, 1.035],
            [eta, eta],
            color="#111111",
            linewidth=1.3,
            transform=scale_transform,
            clip_on=False,
            zorder=12,
        )
        ax_eta.annotate(
            f"{eta:.1f}".replace(".", ","),
            xy=(1.035, eta),
            xycoords=scale_transform,
            xytext=(4.0, offsets.get(round(float(eta), 4), 0.0)),
            textcoords="offset points",
            fontsize=22,
            color="#111111",
            ha="left",
            va="center",
            bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.92, "pad": 0.5},
            clip_on=False,
            zorder=13,
        )
    return eta_levels


def _annotate_curve_letters(
    axes: dict[str, Any],
    curves: dict[str, dict[str, tuple[np.ndarray, np.ndarray]]],
    x_left: float,
    x_span: float,
    monochrome: bool,
) -> None:
    positions = {
        "m2": (0.57, (0, 18)),
        "i_rms": (0.72, (0, -24)),
        "n2_rpm": (0.22, (0, 19)),
        "eta_pct": (0.37, (-4, 19)),
        "cos_phi": (0.48, (0, -25)),
    }
    for key, (fraction, offset) in positions.items():
        spec = METRICS[key]
        x_value = float(x_left + fraction * x_span)
        y_value = _interp(curves["FOC"][key], x_value)
        color = _axis_color(spec, monochrome)
        axes[key].annotate(
            str(spec["letter"]),
            xy=(x_value, y_value),
            xytext=offset,
            textcoords="offset points",
            fontsize=24,
            fontweight="bold",
            color=color,
            ha="center",
            va="center",
            bbox={
                "boxstyle": "circle,pad=0.16",
                "facecolor": "white",
                "edgecolor": color,
                "linewidth": 1.4,
                "alpha": 0.96,
            },
            arrowprops={"arrowstyle": "-", "color": color, "lw": 1.2},
            zorder=30,
        )


def _annotate_curve_symbols(
    axes: dict[str, Any],
    curves: dict[str, dict[str, tuple[np.ndarray, np.ndarray]]],
    x_left: float,
    x_span: float,
) -> None:
    # Keep every label in the less crowded left half and attach it only to FOC.
    positions = {
        "n2_rpm": (0.17, (0, 18)),
        "eta_pct": (0.15, (-18, 20)),
        "m2": (0.24, (-4, 18)),
        "cos_phi": (0.33, (12, -22)),
        "i_rms": (0.41, (10, -24)),
    }
    for key, (fraction, offset) in positions.items():
        spec = METRICS[key]
        x_value = float(x_left + fraction * x_span)
        y_value = _interp(curves["FOC"][key], x_value)
        axes[key].annotate(
            str(spec["legend"]),
            xy=(x_value, y_value),
            xytext=offset,
            textcoords="offset points",
            fontsize=26,
            color="#111111",
            ha="center",
            va="center",
            bbox={
                "boxstyle": "square,pad=0.08",
                "facecolor": "white",
                "edgecolor": "none",
                "alpha": 0.94,
            },
            arrowprops={"arrowstyle": "-", "color": "#111111", "lw": 1.2},
            zorder=30,
        )


def _add_inset(
    ax_main: Any,
    axes: dict[str, Any],
    curves: dict[str, dict[str, tuple[np.ndarray, np.ndarray]]],
    x_left: float,
    x_right: float,
    monochrome: bool,
) -> None:
    from matplotlib.patches import ConnectionPatch, Rectangle

    x_span = float(x_right - x_left)
    zoom_left = float(x_left + 0.66 * x_span)
    y_low = 0.66
    y_high = 1.025
    main_position = ax_main.get_position()
    inset = ax_main.figure.add_axes(
        [
            main_position.x0 + 0.035 * main_position.width,
            main_position.y0 + 0.055 * main_position.height,
            0.46 * main_position.width,
            0.39 * main_position.height,
        ],
        zorder=100,
    )
    inset.set_facecolor("white")
    inset.patch.set_alpha(1.0)
    for spine in inset.spines.values():
        spine.set_visible(True)
        spine.set_linewidth(1.4)
        spine.set_color("#111111")

    for policy, line_style, marker_offset in (("FOC", "-", 0), ("MIC", "--", 25)):
        for key, spec in METRICS.items():
            x, y = curves[policy][key]
            y_axis_min, y_axis_max = axes[key].get_ylim()
            y_norm = (y - y_axis_min) / max(y_axis_max - y_axis_min, 1e-12)
            mask = x >= zoom_left
            color = _axis_color(spec, monochrome)
            inset.plot(
                x[mask],
                y_norm[mask],
                color=color,
                linestyle=line_style,
                linewidth=2.2,
                marker=str(spec["marker"]),
                markevery=(marker_offset, 52),
                markersize=7.0,
                markerfacecolor="white",
                markeredgecolor=color,
                markeredgewidth=1.2,
                zorder=5,
            )

    inset.set_xlim(zoom_left, x_right)
    inset.set_ylim(y_low, y_high)
    inset.set_yticks([])
    inset.tick_params(axis="x", labelsize=20, width=1.1, length=5)
    inset.set_xlabel(r"$P_2$, кВт", fontsize=22, labelpad=2)
    inset.set_title("Увеличенный фрагмент", fontsize=22, pad=5)
    inset.grid(True, color="0.82", linestyle=":", linewidth=0.9)

    label_positions = {
        "n2_rpm": 0.10,
        "eta_pct": 0.31,
        "cos_phi": 0.48,
        "m2": 0.68,
        "i_rms": 0.86,
    }
    for key, fraction in label_positions.items():
        spec = METRICS[key]
        x_value = float(zoom_left + fraction * (x_right - zoom_left))
        y_value = _interp(curves["FOC"][key], x_value)
        y_axis_min, y_axis_max = axes[key].get_ylim()
        y_norm = (y_value - y_axis_min) / max(y_axis_max - y_axis_min, 1e-12)
        if y_low <= y_norm <= y_high:
            color = _axis_color(spec, monochrome)
            inset.annotate(
                str(spec["letter"]),
                xy=(x_value, y_norm),
                xytext=(0, 12),
                textcoords="offset points",
                fontsize=20,
                fontweight="bold",
                color=color,
                ha="center",
                va="center",
                bbox={
                    "boxstyle": "circle,pad=0.12",
                    "facecolor": "white",
                    "edgecolor": color,
                    "linewidth": 1.0,
                },
                zorder=20,
            )

    zoom_fraction = float((zoom_left - x_left) / max(x_span, 1e-12))
    source_box = Rectangle(
        (zoom_fraction, y_low),
        1.0 - zoom_fraction,
        y_high - y_low,
        transform=ax_main.transAxes,
        fill=False,
        edgecolor="#111111",
        linestyle=(0, (4, 3)),
        linewidth=1.4,
        clip_on=False,
        zorder=25,
    )
    ax_main.add_patch(source_box)
    connector = ConnectionPatch(
        xyA=(1.0, 1.0),
        coordsA=inset.transAxes,
        xyB=(zoom_fraction, y_low),
        coordsB=ax_main.transAxes,
        color="0.35",
        linewidth=1.0,
        linestyle=":",
        zorder=35,
    )
    ax_main.figure.add_artist(connector)


def _plot_variant(
    policies: dict[str, pd.DataFrame],
    out_base: Path,
    variant: Variant,
    formats: tuple[str, ...],
) -> None:
    import matplotlib.ticker as mticker
    from matplotlib.lines import Line2D

    plt = apply_vak_style(ensure_matplotlib())
    # Exactly twice the original article font settings: 15/17/14/14 -> 30/34/28/28 pt.
    plt.rcParams.update(
        {
            "font.size": 30,
            "axes.labelsize": 34,
            "axes.titlesize": 34,
            "legend.fontsize": 28,
            "xtick.labelsize": 28,
            "ytick.labelsize": 28,
        }
    )
    figure_size = (20.0, 9.6) if not variant.metric_legend else (20.0, 11.2)
    fig, ax_m2 = plt.subplots(1, 1, figsize=figure_size)
    axes = {
        "m2": ax_m2,
        "i_rms": ax_m2.twinx(),
        "n2_rpm": ax_m2.twinx(),
        "eta_pct": ax_m2.twinx(),
        "cos_phi": ax_m2.twinx(),
    }

    left_positions = {"i_rms": -0.18, "n2_rpm": -0.37}
    right_positions = {"eta_pct": 1.055, "cos_phi": 1.25}
    for key, axis in axes.items():
        axis.set_frame_on(True)
        axis.patch.set_visible(key == "m2")
        axis.grid(False)
    for key, position in left_positions.items():
        axis = axes[key]
        axis.spines["right"].set_visible(False)
        axis.spines["left"].set_visible(True)
        axis.spines["left"].set_position(("axes", position))
        axis.yaxis.set_label_position("left")
        axis.yaxis.set_ticks_position("left")
    for key, position in right_positions.items():
        axis = axes[key]
        axis.spines["right"].set_visible(True)
        axis.spines["right"].set_position(("axes", position))
        axis.yaxis.set_label_position("right")
        axis.yaxis.set_ticks_position("right")

    curves = _curve_data(policies)
    all_x = np.concatenate([rows["p2_kw"].to_numpy(dtype=float) for rows in policies.values()])
    x_min = float(np.nanmin(all_x))
    x_max = float(np.nanmax(all_x))
    x_pad = max(0.002, 0.045 * max(x_max - x_min, 1e-6))
    x_left = x_min - x_pad
    x_right = x_max + x_pad
    x_span = float(x_right - x_left)

    for policy, line_style, marker_offset in (("FOC", "-", 0), ("MIC", "--", 28)):
        for key, spec in METRICS.items():
            x, y = curves[policy][key]
            color = _axis_color(spec, variant.monochrome)
            marker = str(spec["marker"]) if variant.markers else None
            markevery = (marker_offset, 64) if variant.markers else None
            axes[key].plot(
                x,
                y,
                color=color,
                linestyle=line_style,
                linewidth=3.0,
                marker=marker,
                markevery=markevery,
                markersize=8.0,
                markerfacecolor="white",
                markeredgecolor=color,
                markeredgewidth=1.5,
                zorder=5,
            )

    m2_values = np.concatenate([rows["m2"].to_numpy(dtype=float) for rows in policies.values()])
    i1_values = np.concatenate([rows["i_rms"].to_numpy(dtype=float) for rows in policies.values()])
    n2_values = np.concatenate([rows["n2_rpm"].to_numpy(dtype=float) for rows in policies.values()])
    eta_values = np.concatenate([rows["eta_pct"].to_numpy(dtype=float) for rows in policies.values()])
    cos_values = np.concatenate([rows["cos_phi"].to_numpy(dtype=float) for rows in policies.values()])

    ax_m2.set_xlim(x_left, x_right)
    ax_m2.set_ylim(0.0, float(max(np.nanmax(m2_values) * 1.06, 1e-3)))
    i1_lo, i1_hi = float(np.nanmin(i1_values)), float(np.nanmax(i1_values))
    i1_pad = max(0.02, 0.08 * max(i1_hi - i1_lo, 1e-6))
    axes["i_rms"].set_ylim(max(0.0, i1_lo - i1_pad), i1_hi + i1_pad)
    n2_lo, n2_hi = float(np.nanmin(n2_values)), float(np.nanmax(n2_values))
    n2_pad = max(8.0, 0.12 * max(n2_hi - n2_lo, 1.0))
    axes["n2_rpm"].set_ylim(n2_lo - n2_pad, n2_hi + n2_pad)
    eta_lo, eta_hi = float(np.nanmin(eta_values)), float(np.nanmax(eta_values))
    eta_pad = max(1.0, 0.10 * max(eta_hi - eta_lo, 1.0))
    axes["eta_pct"].set_ylim(max(0.0, eta_lo - eta_pad), eta_hi + eta_pad)
    cos_lo, cos_hi = float(np.nanmin(cos_values)), float(np.nanmax(cos_values))
    cos_pad = max(0.01, 0.08 * max(cos_hi - cos_lo, 1e-6))
    axes["cos_phi"].set_ylim(max(0.0, cos_lo - cos_pad), min(1.0, cos_hi + cos_pad))

    for key, axis in axes.items():
        spec = METRICS[key]
        color = _axis_color(spec, variant.monochrome)
        axis.set_ylabel(str(spec["ylabel"]), color=color, fontsize=34, labelpad=17)
        axis.tick_params(axis="y", colors=color, labelsize=28, width=1.5, length=7, pad=8)
        axis.yaxis.set_major_locator(mticker.MaxNLocator(nbins=5, min_n_ticks=3))
        visible_spine = "left" if key in {"m2", "i_rms", "n2_rpm"} else "right"
        axis.spines[visible_spine].set_color(color)
        axis.spines[visible_spine].set_linewidth(1.5)
    axes["n2_rpm"].yaxis.set_major_formatter(mticker.FormatStrFormatter("%.0f"))
    ax_m2.xaxis.set_major_locator(mticker.MaxNLocator(nbins=5))
    ax_m2.tick_params(axis="x", labelsize=28, width=1.5, length=7, pad=9)
    ax_m2.set_xlabel(r"$P_2$, кВт", fontsize=34, labelpad=14)
    ax_m2.spines["bottom"].set_linewidth(1.5)

    top_margin = 0.84 if not variant.metric_legend else 0.78
    fig.subplots_adjust(left=0.30, right=0.72, top=top_margin, bottom=0.19)
    eta_levels = _characteristic_guides(
        axes,
        policies,
        curves,
        x_right=x_right,
        x_span=x_span,
        has_inset=variant.inset,
    )
    eta_axis = axes["eta_pct"]
    eta_axis.set_yticks(
        [
            float(tick)
            for tick in eta_axis.get_yticks()
            if all(abs(float(tick) - float(level)) > 2.0 for level in eta_levels)
        ]
    )
    if variant.direct_symbols:
        _annotate_curve_symbols(axes, curves, x_left=x_left, x_span=x_span)
    else:
        _annotate_curve_letters(axes, curves, x_left=x_left, x_span=x_span, monochrome=variant.monochrome)
    if variant.inset:
        _add_inset(
            ax_main=ax_m2,
            axes=axes,
            curves=curves,
            x_left=x_left,
            x_right=x_right,
            monochrome=variant.monochrome,
        )

    metric_handles = []
    for key, spec in METRICS.items():
        color = _axis_color(spec, variant.monochrome)
        metric_handles.append(
            Line2D(
                [0],
                [0],
                color=color,
                linewidth=3.0,
                marker=str(spec["marker"]),
                markerfacecolor="white",
                markeredgecolor=color,
                markersize=8.0,
                label=f"{spec['letter']}: {spec['legend']}",
            )
        )
    policy_handles = [
        Line2D([0], [0], color="#111111", linewidth=3.0, linestyle="-", label="FOC: сплошная"),
        Line2D([0], [0], color="#111111", linewidth=3.0, linestyle="--", label="MIC: штриховая"),
    ]
    if variant.metric_legend:
        metric_legend = fig.legend(
            handles=metric_handles,
            loc="upper center",
            ncol=5,
            frameon=False,
            bbox_to_anchor=(0.5, 0.985),
            handlelength=2.0,
            handletextpad=0.55,
            columnspacing=1.25,
            fontsize=28,
        )
        fig.add_artist(metric_legend)
    fig.legend(
        handles=policy_handles,
        loc="upper center",
        ncol=2,
        frameon=False,
        bbox_to_anchor=(0.5, 0.965 if not variant.metric_legend else 0.91),
        handlelength=3.2,
        columnspacing=2.2,
        fontsize=27,
    )

    _add_axis_arrow(ax_m2, 0.975, 0.0, 1.025, 0.0, "#111111")
    _add_axis_arrow(ax_m2, 0.0, 0.965, 0.0, 1.035, _axis_color(METRICS["m2"], variant.monochrome))
    _add_axis_arrow(
        axes["i_rms"],
        left_positions["i_rms"],
        0.965,
        left_positions["i_rms"],
        1.035,
        _axis_color(METRICS["i_rms"], variant.monochrome),
    )
    _add_axis_arrow(
        axes["n2_rpm"],
        left_positions["n2_rpm"],
        0.965,
        left_positions["n2_rpm"],
        1.035,
        _axis_color(METRICS["n2_rpm"], variant.monochrome),
    )
    _add_axis_arrow(
        axes["eta_pct"],
        right_positions["eta_pct"],
        0.965,
        right_positions["eta_pct"],
        1.035,
        _axis_color(METRICS["eta_pct"], variant.monochrome),
    )
    _add_axis_arrow(
        axes["cos_phi"],
        right_positions["cos_phi"],
        0.965,
        right_positions["cos_phi"],
        1.035,
        _axis_color(METRICS["cos_phi"], variant.monochrome),
    )

    out_base.parent.mkdir(parents=True, exist_ok=True)
    for fmt in formats:
        fig.savefig(out_base.with_suffix(f".{fmt}"), bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description="Build large-font AIR56 working-characteristic figure variants.")
    parser.add_argument(
        "--csv",
        default="outputs/article_air56_20260302/load_characteristics.csv",
        help="Source load-characteristics CSV.",
    )
    parser.add_argument(
        "--out-dir",
        default="paper/pgups_2026/fig/working_characteristics_variants",
        help="Directory for PNG/PDF/SVG variants.",
    )
    parser.add_argument(
        "--variants",
        default=",".join(VARIANTS),
        help=f"Comma-separated variants: {', '.join(VARIANTS)}",
    )
    parser.add_argument("--formats", default="png,pdf,svg")
    parser.add_argument("--max-speed-err-rel", type=float, default=0.2)
    args = parser.parse_args()

    csv_path = Path(args.csv)
    if not csv_path.is_absolute():
        csv_path = ROOT / csv_path
    out_dir = Path(args.out_dir)
    if not out_dir.is_absolute():
        out_dir = ROOT / out_dir

    variant_names = [item.strip() for item in str(args.variants).split(",") if item.strip()]
    unknown = sorted(set(variant_names).difference(VARIANTS))
    if unknown:
        raise ValueError(f"Unknown variants: {unknown}")
    formats = tuple(
        item.strip().lower().lstrip(".")
        for item in str(args.formats).split(",")
        if item.strip().lower().lstrip(".") in {"png", "pdf", "svg"}
    )
    if not formats:
        raise ValueError("No valid output formats requested.")

    policies = _load_rows(csv_path.resolve(), max_speed_err_rel=float(args.max_speed_err_rel))
    artifacts: list[str] = []
    for name in variant_names:
        variant = VARIANTS[name]
        out_base = out_dir / f"working_characteristics_air56_{variant.name}"
        _plot_variant(policies=policies, out_base=out_base, variant=variant, formats=formats)
        artifacts.extend(str(out_base.with_suffix(f".{fmt}").resolve()) for fmt in formats)

    manifest = {
        "source_csv": str(csv_path.resolve()),
        "font_scale_vs_original": 2.0,
        "curve_key": {
            str(spec["letter"]): str(spec["legend"])
            for spec in METRICS.values()
        },
        "policy_key": {"FOC": "solid", "MIC": "dashed"},
        "variants": [asdict(VARIANTS[name]) for name in variant_names],
        "artifacts": artifacts,
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
