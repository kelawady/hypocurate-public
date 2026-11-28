"""Measuring curves on a figure image by code (Stage A, A9). Arrays in, numbers out; no model, no file.

Re-written from the owner's reference extractor (CS329Z HW2, `figure-reading-reference/solve.sh`, section 7 of
`figure-reading-findings.md`), which read all 320 values of four realistic synthetic velocity-trace charts with a
worst error of 1.3% of the y range. Its thresholds were tuned on those four charts; they are kept here as named
constants. What differs: the tick labels' values come from the Figure Reader (a model that sees the image) instead
of OCR, and are paired in order with the label positions code finds; if the counts differ, the calibration is
refused. Everything else is the reference's method:

1. the plot frame: the longest unbroken dark vertical runs (`find_frames`);
2. the axis calibration: label positions found by code, values read by the Figure Reader, a consensus line fit so one
   misread label is outvoted (`calibrate`);
3. the tint model: each pixel belongs to the curve colour it is a tint of (pixel = white − a·(white − colour)),
   0.5 ≤ a ≤ 1.15, residual ≤ 6 on a 0–255 scale (`tint_owner`);
4. continuity: pixels linked column by column into tracks, short tracks (text) dropped (`link_tracks`);
5. dash styles for curves of one colour (`dash_kind`, `dashed_curves`);
6. a curve with no track at an x is hidden under another: read the curve it runs along (`read_curves`).
"""
from __future__ import annotations

import numpy as np
from scipy.optimize import linear_sum_assignment

DARK = 110             # frame lines are darker than this (0-255 grey)
FRAME_SHARE = 0.97     # a frame line is at least this share of the longest dark vertical run
INK = 150              # label ink is darker than this
TINT_A = (0.5, 1.15)   # coverage range of a curve pixel in the tint model
TINT_RESIDUAL = 6.0    # largest residual of a curve pixel, 0-255 scale
MIN_TRACK_SPAN = 40    # a curve track covers at least this many columns ...
MIN_TRACK_POINTS = 12  # ... with at least this many points (shorter tracks are text in the curve's colour)
LABEL_MIN = 8          # a line or column of tick labels is at least this many pixels tall or wide


class FigureError(ValueError):
    """The image cannot be measured as asked (no frame, labels and values that do not pair, no colour)."""


def longest_run(col: np.ndarray) -> tuple[int, int]:
    idx = np.where(col)[0]
    if len(idx) == 0:
        return 0, 0
    groups = np.split(idx, np.where(np.diff(idx) > 1)[0] + 1)
    g = max(groups, key=len)
    return len(g), int(g[0])


def find_frames(gray: np.ndarray, n_panels: int = 1) -> list[tuple[int, int, int, int]]:
    """(x0, x1, y0, y1) of each panel, left to right."""
    dark = gray < DARK
    runs = [longest_run(dark[:, c]) for c in range(dark.shape[1])]
    length = np.array([r[0] for r in runs])
    if length.max() == 0:
        raise FigureError("no dark vertical line: no plot frame")
    cols = np.where(length >= FRAME_SHARE * length.max())[0]
    groups = np.split(cols, np.where(np.diff(cols) > 3)[0] + 1)
    xs = [int(round(g.mean())) for g in groups]
    if len(xs) != 2 * n_panels:
        raise FigureError(f"expected {2 * n_panels} frame lines, found {len(xs)}")
    out = []
    for k in range(n_panels):
        x0, x1 = xs[2 * k], xs[2 * k + 1]
        ln, st = runs[x0]
        out.append((x0, x1, st, st + ln - 1))
    return out


def clusters(flags: np.ndarray, gap: int) -> list[tuple[int, int]]:
    idx = np.where(flags)[0]
    if len(idx) == 0:
        return []
    return [(int(g[0]), int(g[-1]) + 1) for g in np.split(idx, np.where(np.diff(idx) > gap)[0] + 1)]


def label_positions(gray: np.ndarray, frame, left: int, right: int) -> dict:
    """The tick labels' centres found by code: x labels on the first text line under the frame (columns, left to
    right), y labels in the text column nearest the frame on its left (rows, top to bottom)."""
    x0, x1, y0, y1 = frame
    ink = gray < INK
    h = gray.shape[0]
    band = ink[y1 + 4:min(y1 + 90, h), :]
    # the first line of text under the frame at least `LABEL_MIN` tall (short ink just below the axis is tick stubs)
    lo, hi = max(left, x0 - 25), min(right, x1 + 25)
    xs = []
    for a, b in clusters(band.any(axis=1), 2):
        if b - a < LABEL_MIN:
            continue
        r0, r1 = a + y1 + 4, b + y1 + 4
        groups = clusters(ink[r0:r1, lo:hi].any(axis=0), max(6, (r1 - r0) // 2))
        if any(c1 - c0 > 0.5 * (x1 - x0) for c0, c1 in groups):   # a stroke across the frame: a line, not labels
            continue
        xs = [lo + (c0 + c1 - 1) / 2 for c0, c1 in groups]
        break
    ys = []
    band = ink[max(y0 - 12, 0):y1 + 12, left:x0 - 4]
    cols = [c for c in clusters(band.any(axis=0), 6) if c[1] - c[0] >= LABEL_MIN]
    if cols:
        c0, c1 = cols[-1][0] + left, cols[-1][1] + left
        top = max(y0 - 12, 0)
        ys = [top + (r0 + r1 - 1) / 2 for r0, r1 in clusters(ink[top:y1 + 12, c0:c1].any(axis=1), 3)]
    return {"x": xs, "y": ys}


TICK_MIN, TICK_MAX = 3, 12   # a tick mark is a stub at least TICK_MIN long, at most max(TICK_MAX, 4% of the frame)
TICK_INK = 215               # a tick is any ink darker than this attached to the frame (ticks are often thin grey)


def _attached_run(line: np.ndarray) -> int:
    """Length of the dark run that starts at the first pixel (next to the frame)."""
    if not line.size or not line[0]:
        return 0
    off = np.where(~line)[0]
    return int(off[0]) if off.size else int(line.size)


def frame_level(gray: np.ndarray, frame) -> float:
    """How dark the frame's own lines are, plus a margin: the threshold for its tick marks."""
    x0, x1, y0, y1 = frame
    return min(float(np.median(gray[y0:y1, x0])) + 40, 200.0)


def tick_marks(gray: np.ndarray, frame) -> dict:
    """The tick marks on the frame's bottom and left edges, found by code: dark stubs attached to the frame and
    perpendicular to it, `TICK_MIN`-`TICK_MAX` pixels long (text below or beside the frame is not attached, so it is
    not a tick). Ticks pointing out are looked for first, then ticks pointing in. Positions in pixels (x: columns
    left to right; y: rows top to bottom), each the centre of a group of adjacent stub lines."""
    x0, x1, y0, y1 = frame
    longest = max(TICK_MAX, int(0.04 * (y1 - y0)))
    levels = (max(DARK, frame_level(gray, frame)), TICK_INK)   # the frame's own darkness first, then any ink
    dark = gray < levels[0]

    def find(lengths, offset):
        flags = (lengths >= TICK_MIN) & (lengths <= longest)
        return [offset + (a + b - 1) / 2 for a, b in clusters(flags, 1)]

    def bottom(direction):
        rows = range(y1 + 1, min(y1 + 3 + longest, dark.shape[0])) if direction > 0 else range(y1 - 1, y1 - 3 - longest, -1)
        strip = dark[list(rows), x0 + 2:x1 - 1]
        return find(np.array([_attached_run(strip[:, c]) for c in range(strip.shape[1])]), x0 + 2)

    def left(direction):
        cols = range(x0 - 1, max(x0 - 3 - longest, -1), -1) if direction > 0 else range(x0 + 1, x0 + 3 + longest)
        strip = dark[y0 + 2:y1 - 1, list(cols)]
        return find(np.array([_attached_run(strip[r, :]) for r in range(strip.shape[0])]), y0 + 2)

    def best(side):  # a direction counts only with at least two ticks
        out_, in_ = side(1), side(-1)
        return out_ if len(out_) >= 2 else (in_ if len(in_) >= 2 else max(out_, in_, key=len))

    xs, ys = best(bottom), best(left)
    if len(xs) < 2 or len(ys) < 2:   # thin grey ticks: look again with any ink
        dark = gray < levels[1]
        xs = xs if len(xs) >= 2 else best(bottom)
        ys = ys if len(ys) >= 2 else best(left)
    return {"x": xs, "y": ys}


def fit_axis(px, values, log: bool = False) -> tuple[float, float, int]:
    """value = a + b·px (or log10(value) for a log axis), by consensus: the line through two labels that most others
    agree with (within 2% of the axis's span), then least squares on those. Returns (a, b, labels agreeing)."""
    px = np.array(px, float)
    val = np.log10(np.array(values, float)) if log else np.array(values, float)
    if len(px) < 2 or len(px) != len(val):
        raise FigureError("an axis needs at least two labels, each with its value")
    best = None
    for i in range(len(px)):
        for j in range(i + 1, len(px)):
            if px[j] == px[i]:
                continue
            b = (val[j] - val[i]) / (px[j] - px[i])
            a = val[i] - b * px[i]
            ok = np.abs(a + b * px - val) < 0.02 * abs(b) * (px.max() - px.min()) + 1e-9
            if best is None or ok.sum() > best.sum():
                best = ok
    b, a = np.polyfit(px[best], val[best], 1)
    return float(a), float(b), int(best.sum())


def calibrate(positions: dict, x_values: list, y_values: list, x_log: bool = False, y_log: bool = False) -> dict:
    """Pairs the Figure Reader's tick values with code's tick positions (`tick_marks`), in order. Refused when the
    counts differ: nothing is paired by guess."""
    if len(positions["x"]) != len(x_values) or len(positions["y"]) != len(y_values):
        raise FigureError(f"labels found {len(positions['x'])} x / {len(positions['y'])} y, values read "
                          f"{len(x_values)} x / {len(y_values)} y: they do not pair")
    ax, bx, nx = fit_axis(positions["x"], x_values, x_log)
    ay, by, ny = fit_axis(positions["y"], y_values, y_log)
    return {"x": (ax, bx, x_log), "y": (ay, by, y_log), "agreeing": {"x": nx, "y": ny},
            "labels": {"x": len(x_values), "y": len(y_values)}}


def to_value(cal: tuple, px: float) -> float:
    a, b, log = cal
    v = a + b * px
    return float(10 ** v) if log else float(v)


def to_pixel(cal: tuple, value: float) -> float:
    a, b, log = cal
    v = np.log10(value) if log else value
    return float((v - a) / b)


def link_tracks(points_by_col: dict, max_gap: int, max_jump: float, loose: float = 1.5, tight: float = 1.5,
                need: int = 8) -> list:
    """Link {column: [row centres]} into tracks by continuity; each open track predicts its next row from its recent
    slope; matching is one to one within a column. Returns tracks as lists of (column, row)."""
    tracks, active = [], []
    for c in sorted(points_by_col):
        ys = list(points_by_col[c])
        active = [t for t in active if c - t[-1][0] <= max_gap]
        used, cand = set(), []
        for ti, t in enumerate(active):
            gap = c - t[-1][0]
            k = min(len(t), 10)
            known = k >= need and t[-1][0] - t[-k][0] >= need
            slope = (t[-1][1] - t[-k][1]) / (t[-1][0] - t[-k][0]) if known else 0.0
            pred = t[-1][1] + np.clip(slope, -3, 3) * gap
            allow = max_jump + ((tight if tight >= 1 else 0.25 + tight * min(abs(slope), 1.5)) if known else loose) * gap
            for yi, y in enumerate(ys):
                if abs(y - pred) <= allow:
                    cand.append((abs(y - pred), ti, yi))
        taken = set()
        for _, ti, yi in sorted(cand):
            if ti in taken or yi in used:
                continue
            active[ti].append((c, ys[yi]))
            taken.add(ti)
            used.add(yi)
        for yi, y in enumerate(ys):
            if yi not in used:
                t = [(c, y)]
                tracks.append(t)
                active.append(t)
    return tracks


def column_centres(mask: np.ndarray, x0: int, x1: int) -> dict:
    out = {}
    for c in range(x0, x1 + 1):
        idx = np.where(mask[:, c])[0]
        if len(idx):
            out[c] = [float(g.mean()) for g in np.split(idx, np.where(np.diff(idx) > 1)[0] + 1)]
    return out


def read_track(track: list, col: float) -> float:
    t = np.array(track)
    return float(np.interp(col, t[:, 0], t[:, 1]))


def value_at(tracks: list, col: float, reach: float) -> float | None:
    """Row of a curve at a column from the longest track covering it (within `reach` columns), else None."""
    best = None
    for t in tracks:
        if t[0][0] - reach <= col <= t[-1][0] + reach and (best is None or len(t) > len(best)):
            best = t
    return None if best is None else read_track(best, col)


PRESENT_MERGE = 24   # exact colours this close (RGB, Euclidean) to a more common one are shades of it


def present_colours(img: np.ndarray, frame, n: int) -> np.ndarray:
    """The colours used most inside the frame (not near-white): exact colours, most common first, each counted with
    the less common shades within `PRESENT_MERGE` of it (a line drawn in slightly varying shades is one colour), and
    represented by its own exact value."""
    x0, x1, y0, y1 = frame
    inside = img[y0 + 5:y1 - 4, x0 + 5:x1 - 4].reshape(-1, 3).astype(int)
    inside = inside[inside.min(axis=1) < 236]
    if len(inside) == 0:
        raise FigureError("no ink inside the frame")
    codes, counts = np.unique(inside[:, 0] * 65536 + inside[:, 1] * 256 + inside[:, 2], return_counts=True)
    order = np.argsort(-counts)
    rgb = np.stack([codes[order] >> 16, (codes[order] >> 8) & 255, codes[order] & 255], axis=1).astype(float)
    kept: list = []
    totals: list = []
    for c, k in zip(rgb, counts[order]):
        if kept:
            d = np.sqrt(((np.array(kept) - c) ** 2).sum(axis=1))
            j = int(np.argmin(d))
            if d[j] <= PRESENT_MERGE:
                totals[j] += int(k)
                continue
        kept.append(c)
        totals.append(int(k))
    top = np.argsort(-np.array(totals), kind="stable")[:n]
    return np.array([kept[i] for i in top], float)


def tint_owner(img: np.ndarray, colours: np.ndarray, residual: float = TINT_RESIDUAL) -> np.ndarray:
    """Per pixel, the index of the colour it is a tint of, or -1 (section 7.2 of the findings)."""
    v = 255.0 - img.astype(float)
    c = 255.0 - colours
    a = np.einsum("hwk,nk->hwn", v, c) / (c * c).sum(axis=1)
    resid = np.sqrt(((v[:, :, None, :] - a[..., None] * c[None, None]) ** 2).sum(axis=3))
    resid[(a < TINT_A[0]) | (a > TINT_A[1])] = 1e9
    best = resid.argmin(axis=2)
    return np.where(resid.min(axis=2) <= residual, best, -1)


def colour_masks(img: np.ndarray, frame, nominal: dict, residual: float = TINT_RESIDUAL) -> tuple[dict, dict]:
    """{name: mask of the pixels inside the frame that are a tint of its colour}, {name: the exact colour}. `nominal`
    gives each name's approximate RGB (from the Figure Reader); each is matched one to one to an exact colour present
    in the plot."""
    x0, x1, y0, y1 = frame
    names = list(nominal)
    present = present_colours(img, frame, len(names) + 10)
    want = np.array([nominal[n] for n in names], float)
    cost = np.sqrt(((want[:, None, :] - present[None, :, :]) ** 2).sum(axis=2))
    rows, cols = linear_sum_assignment(cost)
    owner = tint_owner(img, present[cols], residual)
    inside = np.zeros(img.shape[:2], bool)
    inside[y0 + 5:y1 - 4, x0 + 5:x1 - 4] = True
    masks, matched = {}, {}
    for k, j in enumerate(cols):
        masks[names[rows[k]]] = (owner == k) & inside
        matched[names[rows[k]]] = [int(x) for x in present[j]]
    return masks, matched


def coloured_curves(img: np.ndarray, frame, nominal: dict) -> tuple[dict, dict]:
    """{curve name: long tracks} for curves told apart by colour (see `colour_masks`)."""
    x0, x1 = frame[0], frame[1]
    masks, matched = colour_masks(img, frame, nominal)
    out = {}
    for name, mask in masks.items():
        tracks = link_tracks(column_centres(mask, x0, x1), max_gap=25, max_jump=4)
        out[name] = [t for t in tracks if t[-1][0] - t[0][0] >= MIN_TRACK_SPAN and len(t) >= MIN_TRACK_POINTS]
    return out, matched


def read_curves(tracks: dict, cal: dict, requests: dict) -> dict:
    """{curve: [(x, y or None, how)]} at the requested x values. A curve with no track at an x is read from the curve
    whose track it runs along (hidden under it), when one is within 8 pixels of its visible points (median)."""
    out = {}
    for name, xs in requests.items():
        rows = [value_at(tracks.get(name, []), to_pixel(cal["x"], x), 3) for x in xs]
        out[name] = [[x, r, "track" if r is not None else None] for x, r in zip(xs, rows)]
    for name, xs in requests.items():
        miss = [i for i, row in enumerate(out[name]) if row[1] is None]
        if not miss:
            continue
        pts = [p for t in tracks.get(name, []) for p in t]
        best, cover = 1e9, None
        for other in requests:
            if other == name or not tracks.get(other):
                continue
            d = [abs(value_at(tracks[other], c, 3) - r) for c, r in pts[::7] if value_at(tracks[other], c, 3) is not None]
            if len(d) >= 3 and np.median(d) < best:
                best, cover = float(np.median(d)), other
        for i in miss:
            col = to_pixel(cal["x"], xs[i])
            r = value_at(tracks[cover], col, 3) if cover is not None and best < 8 else None
            how = f"hidden under {cover}" if r is not None else None
            if r is None:
                r = value_at(tracks.get(name, []), col, 60)
                how = "bridged" if r is not None else None
            out[name][i][1:] = [r, how]
    return {n: [(x, None if r is None else to_value(cal["y"], r), how) for x, r, how in rows]
            for n, rows in out.items()}


# --- Curves of one colour told apart by dash style (the reference's method) ---------------------------------------

DASH_STYLES = ("dotted", "dashed", "dash-dot", "solid")   # from shortest inked run to longest


def dash_kind(track: list) -> str | None:
    """A black track piece's dash style from its inked runs (measured along the line): solid (unbroken), dotted
    (short runs), dashed (medium runs), dash-dot (long runs with short ones between); None when too short to judge or
    perfectly straight (a decoration, not data)."""
    t = np.array(track)
    cols, rows = t[:, 0], t[:, 1]
    span = cols[-1] - cols[0] + 1
    if span < 45 or rows.std() < 0.05:
        return None
    cut = np.where(np.diff(cols) > 1)[0] + 1
    on = [np.hypot(len(c), r[-1] - r[0]) for c, r in zip(np.split(cols, cut), np.split(rows, cut))]
    if len(cols) / span > 0.93 or max(on) >= 30:
        return "solid"
    on = np.array(on[1:-1] if len(on) > 4 else on)
    total = on.sum()
    long_, mid, short = on[on >= 8.6].sum() / total, on[(on >= 4.4) & (on < 8.6)].sum() / total, on[on < 4.4].sum() / total
    if short >= 0.75:
        return "dotted"
    if long_ >= 0.5 and (on < 4.4).sum() >= 2:
        return "dash-dot"
    if mid >= 0.7 and long_ < 0.2:
        return "dashed"
    return None


def decoration_boxes(tracks: list) -> list:
    """Regions to ignore: perfectly straight horizontal strokes are box edges or legend samples."""
    flat = [t for t in tracks if t[-1][0] - t[0][0] >= 60 and np.std([p[1] for p in t]) < 0.05]
    boxes = [(t[0][0] - 6, t[-1][0] + 140, t[0][1] - 14, t[0][1] + 14) for t in flat]
    for a in flat:
        for b in flat:
            if a is not b and abs(a[0][0] - b[0][0]) <= 2 and abs(a[-1][0] - b[-1][0]) <= 2 and a[0][1] < b[0][1]:
                boxes.append((a[0][0] - 3, a[-1][0] + 3, a[0][1] - 3, b[0][1] + 3))
    return boxes


def dashed_curves(gray: np.ndarray, frame, styles: dict) -> dict:
    """{curve name: track pieces} for black curves told apart by dash style; `styles` gives each curve's style (from
    the Figure Reader). Pass 1 links ink strictly and keeps solid, dashed and dash-dot pieces; pass 2 erases them and
    links what is left loosely to find the dots. '__ink__' is the cleaned ink mask, for reading by elimination."""
    x0, x1, y0, y1 = frame
    ink = gray < 128
    mask = np.zeros_like(ink)
    mask[y0 + 5:y1 - 4, x0 + 5:x1 - 4] = ink[y0 + 5:y1 - 4, x0 + 5:x1 - 4]
    tracks = link_tracks(column_centres(mask, x0, x1), max_gap=10, max_jump=1.8, loose=0.6, tight=0.6, need=3)
    boxes = decoration_boxes(tracks)
    out = {name: [] for name in styles}
    by_style = {style: name for name, style in styles.items()}
    rest = mask.copy()
    for c0, c1, r0, r1 in boxes:
        rest[int(max(r0, 0)):int(r1) + 1, int(max(c0, 0)):int(c1) + 1] = False
    for t in tracks:
        mc, mr = np.mean([p[0] for p in t]), np.mean([p[1] for p in t])
        if any(c0 <= mc <= c1 and r0 <= mr <= r1 for c0, c1, r0, r1 in boxes):
            continue
        k = dash_kind(t)
        if k in ("solid", "dashed", "dash-dot"):
            if k in by_style:
                out[by_style[k]].append(t)
            for c, r in t:
                rest[max(int(r) - 3, 0):int(r) + 4, c] = False
    if "dotted" in by_style:
        for t in link_tracks(column_centres(rest, x0, x1), max_gap=12, max_jump=2.5, loose=1.2, tight=1.2, need=4):
            tt = np.array(t)
            cols, rws = tt[:, 0], tt[:, 1]
            if cols[-1] - cols[0] < 30 or rws.std() < 0.05:
                continue
            cut = np.where(np.diff(cols) > 1)[0] + 1
            on = np.array([np.hypot(len(c), r[-1] - r[0]) for c, r in zip(np.split(cols, cut), np.split(rws, cut))])
            if on[on < 4.4].sum() / on.sum() >= 0.6 and on.max() < 9:
                out[by_style["dotted"]].append(t)
    clean = mask.copy()
    for c0, c1, r0, r1 in boxes:
        clean[int(max(r0, 0)):int(r1) + 1, int(max(c0, 0)):int(c1) + 1] = False
    clean[:y0 + 12, :] = False
    clean[y1 - 11:, :] = False
    out["__ink__"] = clean
    return out


def by_elimination(ink: np.ndarray, col: float, known_rows: list, n_missing: int, rank: int) -> float | None:
    """Near this column, the lines the traced curves do not account for; if there are exactly as many as untraced
    curves, tell them apart by the length of their inked runs and return the wanted one's row."""
    c = int(round(col))
    rows = np.where(ink[:, c - 5:c + 6].any(axis=1))[0]
    if len(rows) == 0:
        return None
    groups = [g for g in np.split(rows, np.where(np.diff(rows) > 3)[0] + 1)
              if all(abs(g.mean() - o) > 3.0 for o in known_rows)]
    if len(groups) != n_missing:
        return None

    def longest(g):
        band = ink[max(int(g.mean()) - 4, 0):int(g.mean()) + 5, c - 14:c + 15].any(axis=0)
        idx = np.where(band)[0]
        return max(len(r) for r in np.split(idx, np.where(np.diff(idx) > 1)[0] + 1)) if len(idx) else 0

    groups.sort(key=longest)
    return float(groups[rank].mean())


def flat_hold(tracks: list, col: float, reach: float) -> float | None:
    """The value of a piece ending within `reach` columns, if that end is level (a plateau)."""
    best = None
    for t in tracks:
        end = t[-1] if col > t[-1][0] else t[0]
        d = abs(col - end[0])
        near = [p for p in t if abs(p[0] - end[0]) <= 30]
        if d <= reach and len(near) >= 8 and abs(np.polyfit([p[0] for p in near], [p[1] for p in near], 1)[0]) < 0.05:
            if best is None or d < best[0]:
                best = (d, float(np.mean([p[1] for p in near[-8:]])))
    return None if best is None else best[1]


def read_dashed(tracks: dict, styles: dict, cal: dict, requests: dict) -> dict:
    """{curve: [(x, y or None, how)]} for curves told apart by dash style (the reference's fallbacks, in order: a
    piece ending just short of here; a level piece a little further; by elimination among unaccounted lines; bridging
    between the curve's own pieces)."""
    out = {}
    for name, xs in requests.items():
        own = np.array(sorted(p for t in tracks[name] for p in t)) if tracks[name] else np.zeros((0, 2))
        rows = []
        for x in xs:
            col = to_pixel(cal["x"], x)
            r, how = value_at(tracks[name], col, 3), "track"
            if r is None:
                r, how = value_at(tracks[name], col, 14), "near piece"
            if r is None:
                r, how = flat_hold(tracks[name], col, 60), "level piece"
            if r is None:
                seen = {o: value_at(tracks[o], col, 14) for o in requests}
                unseen = sorted((o for o in requests if seen[o] is None),
                                key=lambda o: DASH_STYLES.index(styles[o]))
                r, how = by_elimination(tracks["__ink__"], col, [v for v in seen.values() if v is not None],
                                        len(unseen), unseen.index(name)), "by elimination"
            if r is None and len(own):
                r, how = float(np.interp(col, own[:, 0], own[:, 1])), "bridged"
            rows.append((x, None if r is None else to_value(cal["y"], r), how if r is not None else None))
        out[name] = rows
    return out


# --- Data plots: axes, a right-hand axis, markers (A9, development papers only) ------------------------------------

LIGHT_FRAME = 185   # a second try for frames drawn in light grey (spreadsheet-style plots)


def find_plot_frame(gray: np.ndarray, dark_level: float | None = None) -> tuple[int, int, int, int]:
    """The plot's frame in a crop of one panel: a box (two long vertical lines), or an L of a left axis and a bottom
    axis. (x0, x1, y0, y1). Frames drawn in light grey: when the frame found at `DARK` covers less than 40% of the
    crop's height or width (a legend box, not the frame), it is looked for again at `LIGHT_FRAME`."""
    if dark_level is None:
        try:
            f = find_plot_frame(gray, DARK)
            if f[3] - f[2] >= 0.4 * gray.shape[0] and f[1] - f[0] >= 0.4 * gray.shape[1]:
                return f
        except FigureError:
            pass
        return find_plot_frame(gray, LIGHT_FRAME)
    dark = gray < dark_level
    runs = [longest_run(dark[:, c]) for c in range(dark.shape[1])]
    length = np.array([r[0] for r in runs])
    if length.max() < 0.25 * gray.shape[0]:
        raise FigureError("no axis line")
    cols = np.where(length >= 0.9 * length.max())[0]
    groups = [g for g in np.split(cols, np.where(np.diff(cols) > 3)[0] + 1)]
    xs = [int(round(g.mean())) for g in groups]
    left = xs[0]
    ln, top = runs[left]
    bottom = top + ln - 1
    if len(xs) >= 2 and xs[-1] - left > 0.3 * gray.shape[1]:
        return left, xs[-1], top, bottom
    row = dark[bottom, left:]
    right = left + longest_run(row)[0] - 1          # an L: the bottom axis runs right from the corner
    if right - left < 0.3 * gray.shape[1]:
        raise FigureError("no bottom axis")
    return left, right, top, bottom


def right_ticks(gray: np.ndarray, frame) -> list:
    """Tick marks on the frame's right edge (a second y axis), pointing out, then in."""
    x0, x1, y0, y1 = frame
    dark = gray < TICK_INK
    longest = max(TICK_MAX, int(0.04 * (y1 - y0)))
    for cols in (range(x1 + 1, min(x1 + 3 + longest, dark.shape[1])), range(x1 - 1, x1 - 3 - longest, -1)):
        strip = dark[y0 + 2:y1 - 1, list(cols)]
        lengths = np.array([_attached_run(strip[r, :]) for r in range(strip.shape[0])])
        flags = (lengths >= TICK_MIN) & (lengths <= longest)
        found = [y0 + 2 + (a + b - 1) / 2 for a, b in clusters(flags, 1)]
        if len(found) >= 2:
            return found
    return []


def markers(img: np.ndarray, frame, max_markers: int = 200) -> list:
    """Candidate markers inside the frame: compact blobs of non-white ink after holes are filled (hollow markers) and
    thin strokes (lines, error bars, text) are opened away. [(col, row, area, rgb)], largest first."""
    from scipy import ndimage as ndi

    x0, x1, y0, y1 = frame
    sub = img[y0 + 3:y1 - 2, x0 + 3:x1 - 2].astype(int)
    ink = sub.min(axis=2) < 200
    filled = ndi.binary_fill_holes(ink)
    opened = ndi.binary_opening(filled, structure=np.ones((3, 3)), iterations=2)
    labels, n = ndi.label(opened)
    out = []
    for i, sl in enumerate(ndi.find_objects(labels), 1):
        if sl is None:
            continue
        h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
        area = int((labels[sl] == i).sum())
        if area < 12 or not (0.4 <= h / max(w, 1) <= 2.5) or area < 0.35 * h * w:
            continue
        rows, cols = np.nonzero(labels[sl] == i)
        r, c = rows.mean() + sl[0].start, cols.mean() + sl[1].start
        pix = sub[sl][labels[sl] == i]
        rgb = [int(v) for v in np.median(pix, axis=0)]
        out.append((float(c + x0 + 3), float(r + y0 + 3), area, rgb))
    out.sort(key=lambda m: -m[2])
    return out[:max_markers]


def tick_candidates(gray: np.ndarray, frame) -> dict:
    """Every tick candidate on the bottom, left and right edges: pointing out and in, at the frame's darkness and at
    any ink, merged (candidates within 2 px are one). The Figure Reader then says which carry a printed value."""
    x0, x1, y0, y1 = frame
    longest = max(TICK_MAX, int(0.04 * (y1 - y0)))
    out = {"x": [], "y": [], "y2": []}
    for level in (max(DARK, frame_level(gray, frame)), TICK_INK):
        dark = gray < level
        for direction in (1, -1):
            rows = (range(y1 + 1, min(y1 + 3 + longest, dark.shape[0])) if direction > 0
                    else range(y1 - 1, y1 - 3 - longest, -1))
            strip = dark[list(rows), x0 + 2:x1 - 1]
            lengths = np.array([_attached_run(strip[:, c]) for c in range(strip.shape[1])])
            out["x"] += [x0 + 2 + (a + b - 1) / 2 for a, b in clusters((lengths >= TICK_MIN) & (lengths <= longest), 1)]
            for key, cols in (("y", range(x0 - 1, max(x0 - 3 - longest, -1), -1) if direction > 0
                               else range(x0 + 1, x0 + 3 + longest)),
                              ("y2", range(x1 + 1, min(x1 + 3 + longest, dark.shape[1])) if direction > 0
                               else range(x1 - 1, x1 - 3 - longest, -1))):
                strip = dark[y0 + 2:y1 - 1, list(cols)]
                lengths = np.array([_attached_run(strip[r, :]) for r in range(strip.shape[0])])
                out[key] += [y0 + 2 + (a + b - 1) / 2
                             for a, b in clusters((lengths >= TICK_MIN) & (lengths <= longest), 1)]
    for key in out:
        merged = []
        for v in sorted(out[key]):
            if merged and v - merged[-1] <= 2:
                continue
            merged.append(v)
        out[key] = merged
    return out


def snap(position_px: float, candidates: list, mark: int | None, extent: float) -> float | None:
    """A printed label's tick: its numbered mark if that mark lies within 3% of the stated position, else the nearest
    candidate within 1.5%, else None (the label is not used). `extent`: the image's width (x) or height (y)."""
    if mark is not None and 0 <= mark < len(candidates) and abs(candidates[mark] - position_px) <= 0.03 * extent:
        return candidates[mark]
    near = [c for c in candidates if abs(c - position_px) <= 0.015 * extent]
    return min(near, key=lambda c: abs(c - position_px)) if near else None
