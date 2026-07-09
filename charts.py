"""Small inline-SVG charts for the HTML report.

Everything here returns an SVG string. Nothing is written to disk and there is
no plotting dependency, so the report stays a single self-contained file.
"""
from __future__ import annotations

import numpy as np

INK = "#F5F5F5"
MUTED = "#8a8a8a"
GRID = "rgba(255,255,255,0.15)"
BAR = "#D9D9D9"
SERIES_A = "#F5F5F5"
SERIES_B = "#777777"

W, H = 620, 240
PAD_L, PAD_R, PAD_T, PAD_B = 24, 16, 22, 34


def _x(v, lo, hi):
    span = hi - lo or 1
    return PAD_L + (v - lo) / span * (W - PAD_L - PAD_R)


def histogram(counts, edges, markers=None, color=BAR) -> str:
    counts = np.asarray(counts, dtype=float)
    lo, hi = float(edges[0]), float(edges[-1])
    top = counts.max() or 1
    base = H - PAD_B
    bars = []
    for i, c in enumerate(counts):
        x0 = _x(edges[i], lo, hi)
        x1 = _x(edges[i + 1], lo, hi)
        h = (c / top) * (H - PAD_T - PAD_B)
        bars.append(
            f'<rect x="{x0:.1f}" y="{base - h:.1f}" width="{max(x1 - x0 - 1, 0.5):.1f}" '
            f'height="{h:.1f}" fill="{color}" opacity="0.85"/>'
        )

    lines = [f'<line x1="{PAD_L}" y1="{base}" x2="{W - PAD_R}" y2="{base}" stroke="{GRID}"/>']
    labels = [_axis_label(lo, base + 20, MUTED), _axis_label(hi, base + 20, MUTED, anchor="end")]

    if markers:
        for i, (name, value) in enumerate(markers):
            mx = _x(value, lo, hi)
            ly = 9 if i % 2 == 0 else 19
            lines.append(
                f'<line x1="{mx:.1f}" y1="{PAD_T}" x2="{mx:.1f}" y2="{base}" '
                f'stroke="{INK}" stroke-dasharray="3 3" opacity="0.5"/>'
            )
            labels.append(
                f'<text x="{mx:.1f}" y="{ly}" fill="{INK}" font-size="10" '
                f'text-anchor="middle">{name} {value:g}</text>'
            )

    return _wrap(bars + lines + labels)


def cdf_overlay(series) -> str:
    """series is a list of (label, color, pull array). Draws a CDF for each."""
    allv = np.concatenate([np.asarray(s[2]) for s in series])
    lo, hi = float(allv.min()), float(allv.max())
    base = H - PAD_B
    top = PAD_T
    parts = [
        f'<line x1="{PAD_L}" y1="{base}" x2="{W - PAD_R}" y2="{base}" stroke="{GRID}"/>',
        f'<line x1="{PAD_L}" y1="{top}" x2="{PAD_L}" y2="{base}" stroke="{GRID}"/>',
        _axis_label(lo, base + 20, MUTED),
        _axis_label(hi, base + 20, MUTED, anchor="end"),
    ]
    legend_y = top + 4
    for idx, (label, color, arr) in enumerate(series):
        arr = np.sort(np.asarray(arr))
        ys = np.arange(1, arr.size + 1) / arr.size
        step = max(arr.size // 200, 1)
        pts = " ".join(
            f"{_x(arr[i], lo, hi):.1f},{base - ys[i] * (base - top):.1f}"
            for i in range(0, arr.size, step)
        )
        dash = ' stroke-dasharray="6 4"' if idx % 2 else ""
        parts.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="2"{dash}/>')
        parts.append(
            f'<rect x="{W - PAD_R - 150}" y="{legend_y}" width="10" height="10" fill="{color}"/>'
            f'<text x="{W - PAD_R - 136}" y="{legend_y + 9}" fill="{INK}" font-size="11">{label}</text>'
        )
        legend_y += 16
    return _wrap(parts)


def _axis_label(value, y, color, anchor="start"):
    x = PAD_L if anchor == "start" else W - PAD_R
    return f'<text x="{x}" y="{y}" fill="{color}" font-size="10" text-anchor="{anchor}">{value:g}</text>'


def _wrap(parts) -> str:
    return (
        f'<svg viewBox="0 0 {W} {H}" width="100%" xmlns="http://www.w3.org/2000/svg" '
        f'font-family="Space Mono, ui-monospace, monospace">{"".join(parts)}</svg>'
    )
