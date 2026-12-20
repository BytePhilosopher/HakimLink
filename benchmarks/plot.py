"""Static SVG line charts for the benchmark report (no third-party libraries).

Log-log axes: on them a straight line of slope 1 is O(n), slope 2 is O(n^2)
and a flat line is O(1), so the growth rate can be read off the picture.

Owner: Yostina Abera
"""

import math
from html import escape

# Validated default categorical slots 1-2 on a white surface (dataviz palette).
SERIES_COLORS = ["#257de0", "#f47230", "#00b894"]
TEXT_PRIMARY = "#191919"
TEXT_SECONDARY = "#666666"
GRID = "#e6e6e6"
SURFACE = "#ffffff"

WIDTH, HEIGHT = 640, 400
LEFT, RIGHT, TOP, BOTTOM = 72, 64, 70, 56


def _log_ticks(lo, hi):
    ticks = []
    exponent = math.floor(math.log10(lo))
    while 10 ** exponent <= hi * 1.0001:
        for mult in (1, 2, 5):
            value = mult * 10 ** exponent
            if lo / 1.0001 <= value <= hi * 1.0001:
                ticks.append(value)
        exponent += 1
    if len(ticks) > 8:                      # keep powers of ten only
        ticks = [t for t in ticks if math.isclose(math.log10(t), round(math.log10(t)))]
    return ticks


def _fmt(value):
    if value >= 1000:
        return f"{value:,.0f}"
    if value >= 1:
        return f"{value:g}"
    return f"{value:.3g}"


def line_chart(path, title, x_label, y_label, series):
    """Write an SVG chart. series = {name: [(x, y), ...]}; None y values are skipped."""
    clean = {name: [(x, y) for x, y in points if y is not None and y > 0]
             for name, points in series.items()}
    clean = {name: pts for name, pts in clean.items() if pts}
    xs = [x for pts in clean.values() for x, _ in pts]
    ys = [y for pts in clean.values() for _, y in pts]
    x_lo, x_hi = min(xs), max(xs)
    y_lo, y_hi = min(ys) / 1.5, max(ys) * 1.5
    if x_lo == x_hi:
        x_lo, x_hi = x_lo / 2, x_hi * 2

    plot_w = WIDTH - LEFT - RIGHT
    plot_h = HEIGHT - TOP - BOTTOM

    def px(x):
        return LEFT + (math.log(x) - math.log(x_lo)) / (math.log(x_hi) - math.log(x_lo)) * plot_w

    def py(y):
        return TOP + plot_h - (math.log(y) - math.log(y_lo)) / (math.log(y_hi) - math.log(y_lo)) * plot_h

    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" '
        f'viewBox="0 0 {WIDTH} {HEIGHT}" font-family="Helvetica, Arial, sans-serif" role="img" '
        f'aria-label="{escape(title)}">',
        f'<rect width="{WIDTH}" height="{HEIGHT}" fill="{SURFACE}"/>',
        f'<text x="{LEFT}" y="26" font-size="15" font-weight="600" fill="{TEXT_PRIMARY}">{escape(title)}</text>',
    ]
    # Grid and tick labels (recessive).
    for y in _log_ticks(y_lo, y_hi):
        yy = py(y)
        out.append(f'<line x1="{LEFT}" x2="{LEFT + plot_w}" y1="{yy:.1f}" y2="{yy:.1f}" stroke="{GRID}" stroke-width="1"/>')
        out.append(f'<text x="{LEFT - 8}" y="{yy + 4:.1f}" font-size="11" text-anchor="end" fill="{TEXT_SECONDARY}">{_fmt(y)}</text>')
    for x in sorted(set(xs)):
        xx = px(x)
        out.append(f'<text x="{xx:.1f}" y="{TOP + plot_h + 18}" font-size="11" text-anchor="middle" fill="{TEXT_SECONDARY}">{_fmt(x)}</text>')
    out.append(f'<line x1="{LEFT}" x2="{LEFT + plot_w}" y1="{TOP + plot_h}" y2="{TOP + plot_h}" stroke="{TEXT_SECONDARY}" stroke-width="1"/>')
    out.append(f'<text x="{LEFT + plot_w / 2:.1f}" y="{HEIGHT - 14}" font-size="12" text-anchor="middle" fill="{TEXT_SECONDARY}">{escape(x_label)} (log scale)</text>')
    out.append(f'<text transform="translate(18 {TOP + plot_h / 2:.1f}) rotate(-90)" font-size="12" text-anchor="middle" fill="{TEXT_SECONDARY}">{escape(y_label)} (log scale)</text>')

    # Legend, one row under the title.
    lx = LEFT
    for i, name in enumerate(clean):
        ly = 48
        if i:
            lx += 40 + 7 * len(list(clean)[i - 1])
        color = SERIES_COLORS[i % len(SERIES_COLORS)]
        out.append(f'<line x1="{lx}" x2="{lx + 18}" y1="{ly}" y2="{ly}" stroke="{color}" stroke-width="2"/>')
        out.append(f'<circle cx="{lx + 9}" cy="{ly}" r="4" fill="{color}" stroke="{SURFACE}" stroke-width="2"/>')
        out.append(f'<text x="{lx + 24}" y="{ly + 4}" font-size="12" fill="{TEXT_PRIMARY}">{escape(name)}</text>')

    # Lines, markers and an end label (value only, in text ink).
    for i, (name, pts) in enumerate(clean.items()):
        color = SERIES_COLORS[i % len(SERIES_COLORS)]
        coords = " ".join(f"{px(x):.1f},{py(y):.1f}" for x, y in pts)
        out.append(f'<polyline points="{coords}" fill="none" stroke="{color}" stroke-width="2" '
                   f'stroke-linejoin="round" stroke-linecap="round"/>')
        for x, y in pts:
            out.append(f'<circle cx="{px(x):.1f}" cy="{py(y):.1f}" r="4" fill="{color}" '
                       f'stroke="{SURFACE}" stroke-width="2"><title>{escape(name)}: '
                       f'{_fmt(x)} -> {y:.3g}</title></circle>')
        x_end, y_end = pts[-1]
        out.append(f'<text x="{px(x_end) + 8:.1f}" y="{py(y_end) + 4:.1f}" font-size="11" '
                   f'fill="{TEXT_PRIMARY}">{y_end:.3g}</text>')
    out.append("</svg>")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
