"""Inline SVG, server-side. No JS, no chart library."""
from datetime import date
from html import escape


def series_svg(points, strikes, start, end, w=640, h=186, label="30-day probability"):
    """points: [(date, p)] ; strikes: [date] ; draws p over [start, end] with strike days as ticks."""
    pad_l, pad_r, pad_t, pad_b = 54, 8, 12, 30  # room for axis text enlarged on phones (style.css)
    span = max((end - start).days, 1)
    x = lambda d: pad_l + (d - start).days / span * (w - pad_l - pad_r)
    y = lambda p: pad_t + (1 - p) * (h - pad_t - pad_b)
    pts = [(d, p) for d, p in points if start <= d <= end]
    summary = f"{label} over time" + (f", latest {round(pts[-1][1] * 100)}% on {pts[-1][0]:%d %b}" if pts else ", no forecasts yet")
    out = [f'<svg class="series" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(summary)}">']
    for p in (0, 0.25, 0.5, 0.75, 1):
        out.append(f'<line class="grid" x1="{pad_l}" x2="{w - pad_r}" y1="{y(p):.1f}" y2="{y(p):.1f}"/>'
                   f'<text class="axis" x="{pad_l - 6}" y="{y(p):.1f}" text-anchor="end" dominant-baseline="central">{int(p * 100)}%</text>')
    m = date(start.year, start.month, 1)
    while m <= end:
        if m >= start and m.month in (1, 4, 7, 10):
            out.append(f'<text class="axis" x="{x(m):.1f}" y="{h - 6}" text-anchor="middle">{m:%b %y}</text>')
        m = date(m.year + (m.month == 12), m.month % 12 + 1, 1)
    for s in strikes:
        if start <= s <= end:
            out.append(f'<line class="strike" x1="{x(s):.1f}" x2="{x(s):.1f}" y1="{h - pad_b}" y2="{h - pad_b + 5}"/>')
    if pts:
        path = " ".join(f"{'M' if i == 0 else 'L'}{x(d):.1f},{y(p):.1f}" for i, (d, p) in enumerate(pts))
        out.append(f'<path class="line" d="{path}"/>')
        d, p = pts[-1]
        out.append(f'<circle class="now" cx="{x(d):.1f}" cy="{y(p):.1f}" r="3.5"/>')
    out.append("</svg>")
    return "".join(out)
