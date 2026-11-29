"""The Result screen's one plot (Stage B merge 1, step 5; owner, 2026-11-29): the records the plan's test used, the
plan's fitted line, and the line without the plan's rules drawn lighter, each labelled on the plot.

Each fit has one baseline per material, so a fit is not one line in the data's own terms. Each is drawn as one line
with the fit's slope through the middle (the mean point) of the records that fit used, and labelled with its slope.
Points the plan's test did not use are drawn faint and small, only when there are not too many to read. All text is
HTML at the page's body size (see svg)."""
from __future__ import annotations

from typing import Mapping, Sequence

from markupsafe import Markup, escape

W, H = 1000, 460              # the drawing's own units: lines and points only
PAD = 10                      # room inside the drawing so edge points are not cut
FAINT_LIMIT = 400


def _ticks(lo: float, hi: float, n: int = 5) -> list[float]:
    import math
    span = hi - lo or 1.0
    raw = span / n
    step = 10 ** math.floor(math.log10(raw))
    for m in (1, 2, 2.5, 5, 10):
        if raw <= m * step:
            step *= m
            break
    first = math.ceil(lo / step) * step
    return [round(first + i * step, 10) for i in range(int((hi - first) / step) + 1)]


def html_text(s: str) -> Markup:
    """Escaped text with each exponent after '^' as <sup> (owner, 2026-11-29: a readable unit)."""
    import re
    parts, last = [], 0
    for m in re.finditer(r"\^(-?[0-9.]+(?:/[0-9]+)?)", s):
        parts.append(str(escape(s[last:m.start()])))
        parts.append(f"<sup>{escape(m.group(1).replace('-', '−'))}</sup>")
        last = m.end()
    parts.append(str(escape(s[last:])))
    return Markup("".join(parts))


def svg(used: Sequence[tuple[float, float]], lines: Sequence[Mapping], x_title: str, y_title: str,
        faint: Sequence[tuple[float, float]] = (), x_from_zero: bool = False) -> Markup:
    """One plot. `lines`: [{"k", "x0", "y0", "label", "light"}] - slope k through (x0, y0).

    Every word and number of the plot (tick values, axis titles, the key) is page text in HTML around the drawing, at
    the page's body size, placed by percentages of the drawing's size (owner, 2026-11-29: text inside an SVG shrinks
    with the drawing when it is scaled to the card). The SVG holds only the grid, axes, points and lines."""
    pts = list(used) + (list(faint) if len(faint) <= FAINT_LIMIT else [])
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    x_lo, x_hi = (0.0 if x_from_zero else min(xs)), max(xs)
    y_lo, y_hi = min(ys), max(ys)
    pad_y = (y_hi - y_lo) * 0.08 or 1.0
    y_lo, y_hi = y_lo - pad_y, y_hi + pad_y
    pw, ph = W - 2 * PAD, H - 2 * PAD
    sx = lambda x: PAD + (x - x_lo) / ((x_hi - x_lo) or 1) * pw  # noqa: E731
    sy = lambda y: PAD + ph - (y - y_lo) / ((y_hi - y_lo) or 1) * ph  # noqa: E731
    y_ticks = [t for t in _ticks(y_lo, y_hi)]
    x_ticks = [t for t in _ticks(x_lo, x_hi)]
    g = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{escape(y_title)} against {escape(x_title)}" '
         f'class="result-plot">']
    for t in y_ticks:
        g.append(f'<line x1="{PAD}" x2="{PAD + pw}" y1="{sy(t):.1f}" y2="{sy(t):.1f}" class="grid"/>')
    g.append(f'<line x1="{PAD}" x2="{PAD}" y1="{PAD}" y2="{PAD + ph}" class="axis"/>'
             f'<line x1="{PAD}" x2="{PAD + pw}" y1="{PAD + ph}" y2="{PAD + ph}" class="axis"/>')
    if len(faint) <= FAINT_LIMIT:
        g += [f'<circle cx="{sx(x):.1f}" cy="{sy(y):.1f}" r="2.5" class="faint"/>' for x, y in faint]
    g += [f'<circle cx="{sx(x):.1f}" cy="{sy(y):.1f}" r="4" class="used"/>' for x, y in used]
    for ln in lines:
        y_at = lambda x: ln["y0"] + ln["k"] * (x - ln["x0"])  # noqa: E731
        cls = "fit light" if ln.get("light") else "fit"
        g.append(f'<line x1="{sx(x_lo):.1f}" y1="{sy(y_at(x_lo)):.1f}" x2="{sx(x_hi):.1f}" y2="{sy(y_at(x_hi)):.1f}" '
                 f'class="{cls}"/>')
    g.append("</svg>")
    yt = "".join(f'<span class="plot-tick" style="top:{sy(t) / H * 100:.2f}%">{t:g}</span>' for t in y_ticks)
    xt = "".join(f'<span class="plot-tick" style="left:{sx(t) / W * 100:.2f}%">{t:g}</span>' for t in x_ticks)
    key = "".join(f'<li><svg class="plot-swatch" viewBox="0 0 32 10" aria-hidden="true"><line x1="0" x2="32" y1="5" '
                  f'y2="5" class="{"fit light" if ln.get("light") else "fit"}"/></svg>{escape(ln["label"])}</li>'
                  for ln in lines)
    return Markup(f'<div class="result-figure"><p class="plot-y-title">{html_text(y_title)}</p><div class="plot-grid">'
                  f'<div class="plot-y-ticks">{yt}</div>{"".join(g)}<div></div><div class="plot-x-ticks">{xt}</div>'
                  f'</div><p class="plot-x-title">{html_text(x_title)}</p><ul class="plot-key">{key}</ul></div>')


def mean_point(points: Sequence[tuple[float, float]]) -> tuple[float, float]:
    return (sum(p[0] for p in points) / len(points), sum(p[1] for p in points) / len(points))


SUPERSCRIPT = str.maketrans("0123456789-.", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻·")


def sup(text: str) -> str:
    """'µm^-0.5' as 'µm⁻⁰·⁵': an exponent after '^' in Unicode superscripts (SVG text cannot use <sup>)."""
    import re
    return re.sub(r"\^(-?[0-9.]+)", lambda m: m.group(1).translate(SUPERSCRIPT), text)


def baselines_removed(points, k: float) -> list:
    """Each (material, x, y) as (x, y - its material's fitted baseline): the baseline is mean(y) - k * mean(x) over the
    material's own points, as least squares with one baseline per material gives it. The shared slope is then the line
    y = k * x."""
    by: dict = {}
    for m, x, y in points:
        by.setdefault(m, []).append((x, y))
    base = {m: sum(y for _, y in v) / len(v) - k * sum(x for x, _ in v) / len(v) for m, v in by.items()}
    return [(x, y - base[m]) for m, x, y in points]
