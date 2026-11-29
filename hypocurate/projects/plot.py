"""The Result screen's one plot (Stage B merge 1, step 5; owner, 2026-11-29): the records the plan's test used, the
plan's fitted line, and the line without the plan's rules drawn lighter, each labelled on the plot.

Each fit has one baseline per material, so a fit is not one line in the data's own terms. Each is drawn as one line
with the fit's slope through the middle (the mean point) of the records that fit used, and labelled with its slope.
Points the plan's test did not use are drawn faint and small, only when there are not too many to read."""
from __future__ import annotations

from typing import Mapping, Sequence

from markupsafe import Markup, escape

W, H = 1080, 540              # about the card's width on a wide screen, so text drawn at 17 units reads as body text
LEFT, RIGHT, TOP, BOTTOM = 88, 24, 18, 112   # the line labels sit in a key under the x-axis title, not at the right
KEY_GAP = 300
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


def svg_text(s: str) -> Markup:
    """Escaped text for SVG with each exponent after '^' raised as a superscript (owner, 2026-11-29: a readable unit;
    SVG text cannot use <sup>, and Unicode superscript digits are too small to read)."""
    import re
    parts, last = [], 0
    for m in re.finditer(r"\^(-?[0-9.]+(?:/[0-9]+)?)", s):
        parts.append(str(escape(s[last:m.start()])))
        parts.append(f'<tspan baseline-shift="super" font-size="80%">{escape(m.group(1).replace("-", "−"))}</tspan>')
        last = m.end()
    parts.append(str(escape(s[last:])))
    return Markup("".join(parts))


def svg(used: Sequence[tuple[float, float]], lines: Sequence[Mapping], x_title: str, y_title: str,
        faint: Sequence[tuple[float, float]] = (), x_from_zero: bool = False) -> Markup:
    """`lines`: [{"k", "x0", "y0", "label", "light"}] - slope k through (x0, y0)."""
    pts = list(used) + (list(faint) if len(faint) <= FAINT_LIMIT else [])
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    x_lo, x_hi = (0.0 if x_from_zero else min(xs)), max(xs)
    y_lo, y_hi = min(ys), max(ys)
    pad_y = (y_hi - y_lo) * 0.08 or 1.0
    y_lo, y_hi = y_lo - pad_y, y_hi + pad_y
    pw, ph = W - LEFT - RIGHT, H - TOP - BOTTOM
    sx = lambda x: LEFT + (x - x_lo) / ((x_hi - x_lo) or 1) * pw  # noqa: E731
    sy = lambda y: TOP + ph - (y - y_lo) / ((y_hi - y_lo) or 1) * ph  # noqa: E731
    out = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{escape(y_title)} against {escape(x_title)}" '
           f'class="result-plot">']
    for t in _ticks(y_lo, y_hi):
        out.append(f'<line x1="{LEFT}" x2="{LEFT + pw}" y1="{sy(t):.1f}" y2="{sy(t):.1f}" class="grid"/>'
                   f'<text x="{LEFT - 8}" y="{sy(t) + 4:.1f}" class="tick" text-anchor="end">{t:g}</text>')
    for t in _ticks(x_lo, x_hi):
        out.append(f'<text x="{sx(t):.1f}" y="{TOP + ph + 24}" class="tick" text-anchor="middle">{t:g}</text>')
    out.append(f'<line x1="{LEFT}" x2="{LEFT}" y1="{TOP}" y2="{TOP + ph}" class="axis"/>'
               f'<line x1="{LEFT}" x2="{LEFT + pw}" y1="{TOP + ph}" y2="{TOP + ph}" class="axis"/>')
    if len(faint) <= FAINT_LIMIT:
        out += [f'<circle cx="{sx(x):.1f}" cy="{sy(y):.1f}" r="2" class="faint"/>' for x, y in faint]
    out += [f'<circle cx="{sx(x):.1f}" cy="{sy(y):.1f}" r="3.5" class="used"/>' for x, y in used]
    key_y = H - 18
    for i, ln in enumerate(lines):
        y_at = lambda x: ln["y0"] + ln["k"] * (x - ln["x0"])  # noqa: E731
        x1, x2 = x_lo, x_hi
        cls = "fit light" if ln.get("light") else "fit"
        kx = LEFT + i * KEY_GAP
        out.append(f'<line x1="{sx(x1):.1f}" y1="{sy(y_at(x1)):.1f}" x2="{sx(x2):.1f}" y2="{sy(y_at(x2)):.1f}" '
                   f'class="{cls}"/><line x1="{kx}" x2="{kx + 32}" y1="{key_y - 5}" y2="{key_y - 5}" class="{cls}"/>'
                   f'<text x="{kx + 40}" y="{key_y}" class="fit-label{" light" if ln.get("light") else ""}">'
                   f'{escape(ln["label"])}</text>')
    out.append(f'<text x="{LEFT + pw / 2:.1f}" y="{TOP + ph + 56}" class="axis-title" text-anchor="middle">'
               f'{svg_text(x_title)}</text>'
               f'<text transform="translate(22 {TOP + ph / 2:.1f}) rotate(-90)" class="axis-title" '
               f'text-anchor="middle">{svg_text(y_title)}</text></svg>')
    return Markup("".join(out))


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
