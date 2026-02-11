# saxs_waxs_v3.py
# This will be plotting more than one samples per plot which is good.

from __future__ import annotations

import numpy as np
import pandas as pd
from pathlib import Path
import plotly.graph_objects as go

# ==========================================================
# USER HANDLES
# ==========================================================
FILE = Path("UniLvr_AllSamples_BNLData.xlsx")
SAMPLE = "C12"  # name or 0-based index, OR list/tuple of these
X_SPLIT = 1.0
X_MIN = None
X_MAX = None

# SAXS axes
X_SCALE = "log"  # "log" or "linear"
Y_SCALE = "log"  # "log" or "linear"

# WAXS axes
WAXS_X_SCALE = "linear"
WAXS_Y_SCALE = "linear"

# Output
SAVE_IMAGE = False
OUT_DIR = Path("./plots_out")
DPI_SCALE = 2

# Remove extra whitespace
TIGHTEN = True
XPAD = 0.02
YPAD = 0.05

# Peak markers (optional)
SHOW_PEAKS = True
SAXS_PROM_FRAC = 2e-7
WAXS_PROM_FRAC = 0.02


# ==========================================================
# COLORS (PURES = dull, MIXTURES = vivid)
# ==========================================================
PURE_COLOR_MAP = {
    "C12":  "#6B8FB8",  # muted blue-gray
    "C18":  "#B8896B",  # muted orange-brown
    "C181": "#6F9A84",  # muted green-gray
}

MIX_COLOR_MAP = {
    # Ternary mixes (numeric headers)
    "8515.0": "#D55E00",  # vivid orange
    "7030.0": "#0072B2",  # vivid blue
    "6040.0": "#009E73",  # vivid green
    "5050.0": "#CC79A7",  # vivid magenta
    "1090.0": "#56B4E9",  # vivid cyan

    # Binary mixes (string headers)
    "C12C181_5050": "#E69F00",  # amber
    "C12C18_5050":  "#332288",  # deep indigo
    "C12C18_8515":  "#117733",  # deep green
    "C12C18_8020":  "#882255",  # wine
    "C12C18_2674":  "#44AA99",  # teal
    "C18C181_5050": "#000000",  # black
}

DEFAULT_MIX_COLOR = "#999999"


def norm_name(name) -> str:
    """Normalize names so float-ish headers map consistently (e.g., 8515 -> 8515.0)."""
    s = str(name).strip()
    try:
        # handle things like "8515", "8515.0", 8515.0
        return f"{float(s):.1f}" if s.replace(".", "", 1).isdigit() else s
    except Exception:
        return s


def get_style_for_sample(sample_name: str) -> tuple[str, int, float]:
    """
    Returns: (color, line_width, opacity)
    Pures are dull + thinner + slightly transparent.
    Mixtures are vivid + thicker + opaque.
    """
    key = norm_name(sample_name)

    if key in PURE_COLOR_MAP:
        return PURE_COLOR_MAP[key], 3, 0.60

    return MIX_COLOR_MAP.get(key, DEFAULT_MIX_COLOR), 5, 1.0


# ==========================================================
# Multiploting in one figure
# ==========================================================
def normalize_samples(sample) -> list[str | int]:
    # allow: "C12" or 0 or ["C12","C18"] or (0,1,2)
    if isinstance(sample, (list, tuple)):
        return list(sample)
    return [sample]


# ==========================================================
# NICE STYLE (your favorite look)
# ==========================================================
def style_common(fig: go.Figure) -> None:
    fig.update_layout(
        xaxis_title=dict(
            text="q (Å⁻¹)",
            font=dict(size=34, family="Arial Black", color="black"),
        ),
        yaxis_title=dict(
            text="Intensity (a.u.)",
            font=dict(size=34, family="Arial Black", color="black"),
        ),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        template="plotly_white",
        width=900,
        height=600,
        margin=dict(l=80, r=40, t=40, b=80),
        showlegend=True,
        legend=dict(
            x=0.57,
            y=0.98,
            bgcolor="rgba(0, 0, 0, 0)",
            font=dict(size=22, family="Arial Black", color="black"),
        ),
        title=None,
    )


def finalize_axes(fig: go.Figure, xscale: str, yscale: str, hide_y_ticklabels: bool = False) -> None:
    fig.update_xaxes(
        type=("log" if xscale == "log" else "linear"),
        showline=True,
        mirror=True,
        linewidth=3,
        linecolor="black",
        tickfont=dict(size=36, family="Arial Black", color="black"),
        showgrid=False,
        zeroline=False,
    )
    fig.update_yaxes(
        type=("log" if yscale == "log" else "linear"),
        showline=True,
        mirror=True,
        linewidth=3,
        linecolor="black",
        tickfont=dict(size=36, family="Arial Black", color="black"),
        showgrid=False,
        zeroline=False,
        showticklabels=(not hide_y_ticklabels),
    )


def tighten_view(fig: go.Figure, x, y, xscale="log", yscale="log", xpad=None, ypad=None) -> None:
    x = np.asarray(x)
    y = np.asarray(y)

    m = np.isfinite(x) & np.isfinite(y)
    if xscale == "log":
        m &= x > 0
    if yscale == "log":
        m &= y > 0

    x = x[m]
    y = y[m]
    if x.size == 0:
        return

    # If None -> no padding
    xpad = 0.0 if xpad is None else float(xpad)
    ypad = 0.0 if ypad is None else float(ypad)

    if xscale == "log":
        lx0, lx1 = np.log10(x.min()), np.log10(x.max())
        dx = lx1 - lx0 if lx1 > lx0 else 1.0
        fig.update_xaxes(range=[lx0 - xpad * dx, lx1 + xpad * dx])
    else:
        x0, x1 = x.min(), x.max()
        dx = x1 - x0 if x1 > x0 else 1.0
        fig.update_xaxes(range=[x0 - xpad * dx, x1 + xpad * dx])

    if yscale == "log":
        ly0, ly1 = np.log10(y.min()), np.log10(y.max())
        dy = ly1 - ly0 if ly1 > ly0 else 1.0
        fig.update_yaxes(range=[ly0 - ypad * dy, ly1 + ypad * dy])
    else:
        y0, y1 = y.min(), y.max()
        dy = y1 - y0 if y1 > y0 else 1.0
        fig.update_yaxes(range=[y0 - ypad * dy, y1 + ypad * dy])


# ==========================================================
# LOADER: col0=q shared, then (I, dI) pairs
# ==========================================================
def load_excel_series(file: Path) -> tuple[list[str], list[tuple[np.ndarray, np.ndarray, np.ndarray]]]:
    df = pd.read_excel(file, header=None)
    arr = df.to_numpy()

    q_all = pd.to_numeric(pd.Series(arr[1:, 0]), errors="coerce").to_numpy()

    names: list[str] = []
    series: list[tuple[np.ndarray, np.ndarray, np.ndarray]] = []

    ncols = arr.shape[1]
    for icol in range(1, ncols, 2):  # I columns: 1,3,5,...
        dicol = icol + 1             # dI columns: 2,4,6,...
        if dicol >= ncols:
            break

        name = arr[0, icol]
        if pd.isna(name) or str(name).strip() == "":
            name = f"sample_{len(names)+1}"
        name = str(name).strip()

        I = pd.to_numeric(pd.Series(arr[1:, icol]), errors="coerce").to_numpy()
        dI = pd.to_numeric(pd.Series(arr[1:, dicol]), errors="coerce").to_numpy()

        m = np.isfinite(q_all) & np.isfinite(I)
        q = q_all[m]
        I = I[m]
        dI = dI[m]
        dI = np.where(np.isfinite(dI), dI, np.nan)

        if q.size:
            # IMPORTANT: sort by q so lines don't "tilt"
            order = np.argsort(q)
            q, I, dI = q[order], I[order], dI[order]

            names.append(name)
            series.append((q, I, dI))

    if not series:
        raise ValueError("No series found. Check Excel format.")
    return names, series


def pick_sample(names, series, sample: str | int):
    if isinstance(sample, int):
        idx = sample
        if idx < 0 or idx >= len(names):
            raise IndexError(f"Sample index {idx} out of range (0..{len(names)-1}).")
    else:
        if sample in names:
            idx = names.index(sample)
        else:
            lower_map = {n.lower(): i for i, n in enumerate(names)}
            key = str(sample).strip().lower()
            if key not in lower_map:
                raise ValueError("Sample not found. Available:\n" + "\n".join(names))
            idx = lower_map[key]
    return names[idx], *series[idx]


# ==========================================================
# Optional peak markers (same vibe as your code)
# ==========================================================
def peak_diagnostics_q(q, y, prominence_frac: float):
    from scipy.signal import find_peaks, peak_widths
    if q.size == 0:
        return []

    # use d-space for width calculation like your code
    d = 2 * np.pi / q
    idx = np.argsort(d)
    d = d[idx]
    y = y[idx]

    prom_abs = prominence_frac * np.max(y)
    peaks, props = find_peaks(y, prominence=prom_abs)
    if len(peaks) == 0:
        return []

    widths = peak_widths(y, peaks, rel_height=0.5)
    dd = np.mean(np.diff(d))
    fwhm_d = widths[0] * dd

    out = []
    for i, p in enumerate(peaks):
        d_peak = float(d[p])
        q_peak = float(2 * np.pi / d_peak)
        out.append(
            dict(
                d_peak=d_peak,
                q_peak=q_peak,
                I_peak=float(y[p]),
                prominence=float(props["prominences"][i]),
                FWHM_d=float(fwhm_d[i]),
            )
        )
    return out


# ==========================================================
# PLOT
# ==========================================================
def plot_samples_split() -> None:
    names, series = load_excel_series(FILE)

    sample_list = normalize_samples(SAMPLE)

    # shared figures for ALL samples
    fig_saxs = go.Figure()
    fig_waxs = go.Figure()

    for s in sample_list:
        sample_name, q, I, dI = pick_sample(names, series, s)

        qmin = float(np.nanmin(q)) if X_MIN is None else float(X_MIN)
        qmax = float(np.nanmax(q)) if X_MAX is None else float(X_MAX)

        m = (q >= qmin) & (q <= qmax)
        q, I, dI = q[m], I[m], dI[m]

        # split
        msaxs = q <= X_SPLIT
        mwaxs = q >= X_SPLIT

        q_saxs, I_saxs, dI_saxs = q[msaxs], I[msaxs], dI[msaxs]
        q_waxs, I_waxs, dI_waxs = q[mwaxs], I[mwaxs], dI[mwaxs]

        has_err_saxs = bool(np.any(np.isfinite(dI_saxs)))
        has_err_waxs = bool(np.any(np.isfinite(dI_waxs)))

        color, lw, op = get_style_for_sample(sample_name)

        if q_saxs.size:
            fig_saxs.add_trace(
                go.Scatter(
                    x=q_saxs,
                    y=I_saxs,
                    mode="lines",
                    name=f"{sample_name}_SAXS",
                    line=dict(width=lw, color=color),
                    opacity=op,
                    error_y=dict(type="data", array=dI_saxs, visible=has_err_saxs),
                )
            )

        if q_waxs.size:
            fig_waxs.add_trace(
                go.Scatter(
                    x=q_waxs,
                    y=I_waxs,
                    mode="lines",
                    name=f"{sample_name}_WAXS",
                    line=dict(width=lw, color=color),
                    opacity=op,
                    error_y=dict(type="data", array=dI_waxs, visible=has_err_waxs),
                )
            )

        # optional peaks per sample (adds markers onto the same figures)
        if SHOW_PEAKS:
            saxs_peaks = peak_diagnostics_q(q_saxs, I_saxs, SAXS_PROM_FRAC) if q_saxs.size else []
            waxs_peaks = peak_diagnostics_q(q_waxs, I_waxs, WAXS_PROM_FRAC) if q_waxs.size else []

            for p in saxs_peaks:
                fig_saxs.add_trace(
                    go.Scatter(
                        x=[p["q_peak"]],
                        y=[p["I_peak"]],
                        mode="markers",
                        marker=dict(symbol="triangle-down", size=14, color="black"),
                        showlegend=False,
                    )
                )
            for p in waxs_peaks:
                fig_waxs.add_trace(
                    go.Scatter(
                        x=[p["q_peak"]],
                        y=[p["I_peak"]],
                        mode="markers",
                        marker=dict(symbol="triangle-down", size=14, color="black"),
                        showlegend=False,
                    )
                )

    # style + axes ONCE
    style_common(fig_saxs)
    finalize_axes(fig_saxs, X_SCALE, Y_SCALE)

    style_common(fig_waxs)
    finalize_axes(fig_waxs, WAXS_X_SCALE, WAXS_Y_SCALE)

    # tighten: do it using ALL line data shown in each figure
    if TIGHTEN and len(fig_saxs.data) > 0:
        xs = np.concatenate([np.asarray(tr.x) for tr in fig_saxs.data if getattr(tr, "mode", "") == "lines"])
        ys = np.concatenate([np.asarray(tr.y) for tr in fig_saxs.data if getattr(tr, "mode", "") == "lines"])
        tighten_view(fig_saxs, xs, ys, xscale=X_SCALE, yscale=Y_SCALE, xpad=None, ypad=None)

    if TIGHTEN and len(fig_waxs.data) > 0:
        xs = np.concatenate([np.asarray(tr.x) for tr in fig_waxs.data if getattr(tr, "mode", "") == "lines"])
        ys = np.concatenate([np.asarray(tr.y) for tr in fig_waxs.data if getattr(tr, "mode", "") == "lines"])
        tighten_view(fig_waxs, xs, ys, xscale=WAXS_X_SCALE, yscale=WAXS_Y_SCALE, xpad=None, ypad=None)

    fig_saxs.show()
    fig_waxs.show()

    # style + axes

    if SAVE_IMAGE:
        OUT_DIR.mkdir(parents=True, exist_ok=True)

        sample_list = normalize_samples(SAMPLE)

        def clean_tag(s):
            s = str(s).strip()
            return "".join(ch if (ch.isalnum() or ch in "._-") else "_" for ch in s)

        tag = "_".join(clean_tag(s) for s in sample_list)
        if len(tag) > 120:
            tag = tag[:120] + "_etc"

        subfolder = OUT_DIR / "multi_sample_plots"
        subfolder.mkdir(parents=True, exist_ok=True)

        qmin = "auto" if X_MIN is None else f"{float(X_MIN):g}"
        qmax = "auto" if X_MAX is None else f"{float(X_MAX):g}"
        split = f"{float(X_SPLIT):g}"

        png1 = subfolder / f"{tag}_SAXS_q.png"
        png2 = subfolder / f"{tag}_WAXS_q.png"

        fig_saxs.write_image(str(png1), scale=DPI_SCALE)
        fig_waxs.write_image(str(png2), scale=DPI_SCALE)

        print("Saved:")
        print(png1)
        print(png2)

    return None
    
  


# ==========================================================
# JUPYTER / SCRIPT ENTRY
# ==========================================================
if __name__ == "__main__":
    plot_samples_split()
