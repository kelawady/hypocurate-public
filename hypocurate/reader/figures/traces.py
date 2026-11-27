"""Reading velocity traces (Stage A, A9; developed on the 8 development papers only).

`read_traces(crop, ...)`: the same calibration as data plots (`plots.calibrate_crop`); the Figure Reader names each
trace with its printed label, colour, style and whether it is this paper's data, and says what the labels state
(`reader_model.describe_traces`); code follows each trace (`pixels.coloured_curves` by colour, or
`pixels.dashed_curves` by dash style when all are black) and measures it (`features`):

- `peak`: the highest velocity of the trace (median-smoothed over `SMOOTH` columns), and when it is reached;
- `minimum`: the first minimum after the peak that the trace rises from by at least `RECOVERY_SHARE` of the drop
  from the peak (the pullback minimum); when there is none, the lowest point after the peak, with
  `recovers_after_minimum` false;
- `pullback`: peak - minimum;
- `recovery`: how far the trace rises after the minimum (its highest point after the minimum, minus the minimum);
- `recovers_after_minimum`: recovery ≥ `RECOVERY_SHARE` × pullback;
- `unloading_slope`: a straight-line fit of velocity against time over the middle 60% of the fall from the peak to
  the minimum (m/s per µs, as a positive number), with the fit's points.

`RECOVERY_SHARE` is developed on Paper 22's Fig. 2 against its Table I (owner, 2026-11-27) and stated in the freeze
report. Everything is code's measurement; the Figure Reader only names and describes.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Mapping

import numpy as np

from hypocurate.reader.client import ReaderClient
from hypocurate.reader.figures import pixels as X
from hypocurate.reader.figures import plots as L
from hypocurate.reader.figures import reader_model as M

SMOOTH = 7
RECOVERY_SHARE = 0.3     # the trace must rise again by at least this share of the pullback
MIN_PROMINENCE = 0.02    # a pullback minimum is at least this share of the highest velocity deep ...
NOISE_FACTOR = 8         # ... and at least this many times the trace's noise
PLATEAU_BAND = 0.0       # the peak: the highest smoothed point (development round 5; 0.15, a plateau median, read 2-9% low)

# Following a trace from the Figure Reader's anchor, ported from the owner's prototype (Paper 22 Fig. 2, 2026-11-26):
# its pixel sizes, given here in its own pixels, are scaled by the frame's width over its frame's width (661 px).
PROTO_FRAME = 661.0
FOLLOW_TOL, RUN_MAX, ERASE, EDGE = 7, 14, 4, 16
GAP = {"solid": 20, "dashed": 34, "dash-dot": 34, "dotted": 14}     # missed columns allowed (the style's gaps)
WIDEN = {"solid": 0.3, "dashed": 0.3, "dash-dot": 0.3, "dotted": 0.3}  # tolerance added per missed column, px
SNAP = 0.05              # an anchor is taken to the nearest ink within this share of the frame's width
UNDER = 2                # a trace starting within the erase band + UNDER px of an erased trace came out from under it
CROSSING = 12            # at most this many columns of a crossing line stepped over at a time
BY_EYE_FLAG = 0.05       # code's and the Figure Reader's readings further apart than this share of the axis: flagged
DOT = 8                  # the largest dot of a dotted trace; a dashed trace ignores ink this small when a dotted one shares its colour

@dataclass
class TraceReading:
    name: str
    status: str
    detail: str = ""
    axes: dict = field(default_factory=dict)
    label_quantity: str = ""
    traces: list = field(default_factory=list)   # [{label, from_this_paper, rgb, style, points, features}]
    expected: int = 0
    found: int = 0
    frame: list = field(default_factory=list)
    cost: float = 0.0

    def as_dict(self) -> dict:
        return asdict(self)


def curve_points(tracks: list, cal: dict) -> tuple[np.ndarray, np.ndarray]:
    """One curve's (time, velocity) from its tracks: for each column the longest covering track's row."""
    by_col: dict[int, tuple[int, float]] = {}
    for t in tracks:
        for c, r in t:
            if c not in by_col or len(t) > by_col[c][0]:
                by_col[c] = (len(t), r)
    cols = np.array(sorted(by_col), float)
    rows = np.array([by_col[int(c)][1] for c in cols], float)
    tx = np.array([X.to_value(cal["x"][:2] + (cal["x"][3],), c) for c in cols])
    vy = np.array([X.to_value(cal["y"][:2] + (cal["y"][3],), r) for r in rows])
    return tx, vy


def _smooth(v: np.ndarray) -> np.ndarray:
    from scipy.ndimage import median_filter
    return median_filter(v, size=SMOOTH, mode="nearest") if len(v) >= SMOOTH else v


def features(t: np.ndarray, v: np.ndarray) -> dict | None:
    """The trace's spall features (see the module docstring). The pullback minimum is the first minimum after the
    rise whose prominence is at least `MIN_PROMINENCE` of the trace's highest velocity and at least `NOISE_FACTOR` times
    its noise (the median absolute difference between neighbouring smoothed points); the peak is the highest velocity
    between the rise and that minimum."""
    from scipy.signal import find_peaks

    if len(t) < 3 * SMOOTH:
        return None
    s = _smooth(v)
    top = float(s.max())
    if top <= 0:
        return None
    rise = int(np.argmax(s >= 0.5 * top))          # the shock's arrival: first point at half the highest velocity
    noise = float(np.median(np.abs(np.diff(s)))) if len(s) > 2 else 0.0
    need = max(MIN_PROMINENCE * top, NOISE_FACTOR * noise)
    mins, props = find_peaks(-s[rise:], prominence=need)
    if len(mins):
        j = rise + int(mins[0])
        recovered_shape = True
    else:
        j = rise + int(np.argmin(s[rise:]))         # no prominent minimum: the lowest point after the rise
        recovered_shape = False
    i_top = rise + int(np.argmax(s[rise:j + 1]))
    highest, minimum = float(s[i_top]), float(s[j])
    # the peak is the plateau's median, not its noisiest point: the points between the rise and the minimum within
    # PLATEAU_BAND of the drop below the highest point
    seg = s[rise:j + 1]
    plateau = seg >= highest - PLATEAU_BAND * (highest - minimum)
    peak = float(np.median(seg[plateau])) if plateau.any() else highest
    i_peak = rise + int(np.where(plateau)[0][-1]) if plateau.any() else i_top   # the plateau's end: the fall starts
    pullback = peak - minimum
    if len(mins) > 1:                               # recovery: the highest point before the next prominent minimum
        k = rise + int(mins[1])
    else:
        k = len(s) - 1
    recovery = float(s[j:k + 1].max() - minimum)
    seg_t, seg_v = t[i_peak:j + 1], s[i_peak:j + 1]
    slope, used = None, 0
    if pullback > 0 and len(seg_t) >= 3:
        hi, lo = peak - 0.2 * pullback, minimum + 0.2 * pullback
        keep = (seg_v <= hi) & (seg_v >= lo)
        used = int(keep.sum())
        if used >= 3:
            slope = float(-np.polyfit(seg_t[keep], seg_v[keep], 1)[0])
    return {"peak": peak, "t_peak": float(t[i_peak]), "minimum": minimum, "t_minimum": float(t[j]),
            "pullback": pullback, "recovery": recovery,
            "recovers_after_minimum": bool(recovered_shape and recovery >= RECOVERY_SHARE * pullback),
            "unloading_slope": slope, "slope_points": used, "noise": noise}


GREY_SPREAD = 40         # a colour whose channels differ by less than this is black or grey
TRACE_TINT_RESIDUAL = 24 # a trace pixel's largest residual from its colour's tint (shades vary along a trace)


def colour_groups(rgb: dict, present: np.ndarray) -> tuple[dict, dict]:
    """({group: [names]}, {group: its colour}): black and grey traces in the group "grey"; each coloured trace with
    the colour present in the plot (`pixels.present_colours`, not black or grey) nearest the colour the Figure Reader
    gave it, so traces drawn in one colour share a group whatever their estimates."""
    coloured = np.array([c for c in present if c.max() - c.min() >= GREY_SPREAD], float)
    groups: dict[str, list] = {}
    colours: dict[str, tuple] = {}
    for n, c in rgb.items():
        if max(c) - min(c) < GREY_SPREAD or not len(coloured):
            groups.setdefault("grey", []).append(n)
            continue
        k = int(np.argmin(((coloured - np.array(c, float)) ** 2).sum(axis=1)))
        g = f"colour {k}"
        groups.setdefault(g, []).append(n)
        colours[g] = tuple(int(v) for v in coloured[k])
    return groups, colours

def to_microseconds(t: np.ndarray, title: str) -> np.ndarray:
    """Time in µs: values that are clearly seconds (the axis's multiplier applied, e.g. "10^-6 s") are scaled."""
    return t * 1e6 if len(t) and np.nanmax(np.abs(t)) < 1e-3 else t


def _px(v: float, scale: float, least: float = 2.0) -> float:
    return max(least, v * scale / PROTO_FRAME)


def _runs(mask: np.ndarray, col: int) -> list:
    idx = np.flatnonzero(mask[:, col])
    if not len(idx):
        return []
    return [(float(g.mean()), len(g)) for g in np.split(idx, np.flatnonzero(np.diff(idx) > 1) + 1)]


def follow(mask: np.ndarray, anchor: tuple, scale: float, lo: int, hi: int, style: str = "solid") -> list:
    """A trace from its anchor, column by column in both directions: in each column the ink run nearest the position
    predicted from the last few columns, within the tolerance widened by `WIDEN[style]` px per missed column, up to
    `GAP[style]` missed columns (a dashed or dotted trace's gaps). Runs taller than `RUN_MAX` (a steep rise, text, a
    crossing) are not taken."""
    tol, runmax = _px(FOLLOW_TOL, scale), _px(RUN_MAX, scale, 6)
    maxgap, widen = int(round(_px(GAP[style], scale))), WIDEN[style]
    snap, (ac, ar) = SNAP * scale, anchor
    best = None
    for c in range(max(lo, int(ac - snap)), min(hi, int(ac + snap)) + 1):
        for r, n in _runs(mask, c):
            d = abs(c - ac) + abs(r - ar)
            if n <= runmax and d <= snap and (best is None or d < best[0]):
                best = (d, c, r, n)
    if best is None:
        return []
    out: dict[int, float] = {}
    most_crossing = int(round(_px(CROSSING, scale)))
    for step in (1, -1):
        y, slope, gap, x, crossing = best[2], 0.0, 0, best[1], 0
        heights = [best[3]]
        while lo <= x <= hi:
            pred = y + slope * (gap + 1)
            runs = _runs(mask, x)
            reach = tol + widen * gap + 0.5 * abs(slope)   # a steep stretch can turn by about its slope
            cand = [r for r in runs if abs(r[0] - pred) <= reach]
            near = min(cand, key=lambda r: abs(r[0] - pred)) if cand else None
            usual = float(np.median(heights[-50:]))
            steep = _steep(runs, y, tol) if gap == 0 else None
            if near is not None and near[1] <= min(runmax, 2 * usual + 2):
                r = near[0]
                if gap == 0:
                    slope = 0.6 * slope + 0.4 * float(np.clip(r - y, -4, 4))
                y, gap, out[x], crossing = r, 0, r, 0
                heights.append(near[1])
            elif steep is not None:  # the trace's own steep stretch (from its last row on, one way): its centre,
                centre = steep       # and the slope from the last column's
                out[x], slope, y, gap, crossing = centre, centre - y, centre, 0, 0
            elif crossing < most_crossing and any(abs(r[0] - pred) <= r[1] / 2 + 1 and r[1] > 2 * usual + 2
                                                  for r in runs):
                crossing += 1        # a run much taller than the trace through the predicted position: another
                #                      line crossing it (or a steep rise); stepped over, no point recorded
            else:
                gap += 1
                if gap > maxgap:
                    break
            x += step
    return [(c, out[c]) for c in sorted(out)]


def _steep(runs: list, y: float, tol: float) -> float | None:
    """The centre of a tall run that starts at the trace's last row and runs away from it one way (a steep stretch of
    the trace; a line crossing it reaches well past the trace on both sides)."""
    for centre, n in runs:
        top, bottom = centre - (n - 1) / 2, centre + (n - 1) / 2
        if (abs(top - y) <= tol and bottom > y + tol) or (abs(bottom - y) <= tol and top < y - tol):
            return centre
    return None


def _without_dots(mask: np.ndarray, largest: float) -> np.ndarray:
    """The mask without its pieces no wider or taller than `largest` (the dots of a dotted trace)."""
    from scipy import ndimage

    lab, _ = ndimage.label(mask, structure=np.ones((3, 3)))
    keep = mask.copy()
    for i, sl in enumerate(ndimage.find_objects(lab), 1):
        if sl is not None and max(sl[0].stop - sl[0].start, sl[1].stop - sl[1].start) <= largest:
            keep[sl][lab[sl] == i] = False
    return keep


def _erase(mask: np.ndarray, col: int, row: float) -> None:
    """Remove a read trace's ink in one column: the whole run of ink at its row (a steep stretch is a tall run), and
    1 px either side."""
    idx = np.flatnonzero(mask[:, col])
    if not len(idx):
        return
    groups = np.split(idx, np.flatnonzero(np.diff(idx) > 1) + 1)
    g = min(groups, key=lambda g: 0 if g[0] <= row <= g[-1] else min(abs(g[0] - row), abs(g[-1] - row)))
    if g[0] - 2 <= row <= g[-1] + 2:
        mask[max(0, g[0] - 1):g[-1] + 2, col] = False


def _own_anchor(ink: np.ndarray, frame) -> tuple | None:
    """The middle point of the longest track in a colour's pixels, or None when it has no track long enough."""
    tk = X.link_tracks(X.column_centres(ink, frame[0], frame[1]), max_gap=25, max_jump=4)
    tk = [t for t in tk if t[-1][0] - t[0][0] >= X.MIN_TRACK_SPAN and len(t) >= X.MIN_TRACK_POINTS]
    if not tk:
        return None
    t = max(tk, key=len)
    c, r = t[len(t) // 2]
    return float(c), float(r)


def dark_ink(img: np.ndarray, gray: np.ndarray, frame, colours: list) -> np.ndarray:
    """The dark ink inside the frame that no coloured trace claims (black and grey traces, frame and text)."""
    x0, x1, y0, y1 = frame
    clean = gray.copy()
    if colours:
        clean[X.tint_owner(img, np.array(colours, float)) >= 0] = 255.0
    clean[(img.max(axis=2).astype(int) - img.min(axis=2).astype(int)) >= 60] = 255.0
    mask = np.zeros(clean.shape, bool)
    mask[y0 + 4:y1 - 3, x0 + 4:x1 - 3] = clean[y0 + 4:y1 - 3, x0 + 4:x1 - 3] < 128
    return mask


def anchored_tracks(ink: np.ndarray, frame, traces: dict) -> dict:
    """Traces of one colour (black, grey, or a colour) from the Figure Reader's anchors (`traces`: {name: (style,
    (col, row))}), on `ink`, the mask of that colour's pixels: solid traces first, then dashed, dash-dot and dotted,
    each followed (`follow`) and erased once read. Where a trace starts on an erased trace (they coincided until
    there), its earlier part is read from that covering trace and counted as `hidden`. {name: (tracks, method,
    hidden)}."""
    x0, x1, y0, y1 = frame
    scale = float(x1 - x0)
    edge = int(round(_px(EDGE, scale)))
    lo, hi = x0 + edge, x1 - edge
    mask = np.zeros(ink.shape, bool)
    mask[y0 + 4:y1 - 3, lo:hi + 1] = ink[y0 + 4:y1 - 3, lo:hi + 1]
    order = {"solid": 0, "dashed": 1, "dash-dot": 2, "dotted": 3}
    out, read = {}, []
    erase = int(round(_px(ERASE, scale)))
    dotted = any(style == "dotted" for style, _ in traces.values())
    for name, (style, anchor) in sorted(traces.items(), key=lambda kv: order[kv[1][0]]):
        pts = follow(_without_dots(mask, _px(DOT, scale)) if dotted and style in ("dashed", "dash-dot") else mask,
                     anchor, scale, lo, hi, style)
        hidden = 0
        if pts:
            c0, r0 = pts[0]
            for earlier in read:
                under = dict(earlier)
                if any(c in under and abs(under[c] - r0) <= erase + UNDER for c in (c0, c0 - 1)):
                    # its ink was erased where it lay under the covering trace: the covering trace's points from
                    # here back, for as long as the covering trace stays within the erase band of this trace's start
                    before = []
                    for c, r in reversed([p for p in earlier if p[0] < c0]):
                        if abs(r - r0) > erase + UNDER or (before and before[-1][0] - c > 2):
                            break
                        before.append((c, r))
                    before.reverse()
                    hidden = len(before)
                    pts = before + pts
                    break
            for c, r in pts[hidden:]:
                _erase(mask, c, r)
            read.append(pts)
        out[name] = ([pts] if pts else [], f"anchor, {style} followed", hidden)
    return out


def track_traces(img: np.ndarray, gray: np.ndarray, frame, described: dict) -> tuple[dict, dict, dict]:
    """Code's pixel work for the traces the Figure Reader described (`described`: {name: its description}): traces
    grouped by colour (`colour_groups`), each group's pixels (a colour's tint, or the dark ink no colour claims), and
    each trace followed from its anchor on its group's pixels. A trace without an anchor is read by its colour alone
    when its colour is its own (the colour's long tracks), else not read. ({name: tracks}, {name: method},
    {name: hidden points})."""
    h, w = gray.shape
    present = X.present_colours(img, frame, len(described) + 10)
    groups, coloured = colour_groups({n: d["rgb"] for n, d in described.items()}, present)
    masks = {}
    if coloured:
        x0, x1, y0, y1 = frame
        owner = X.tint_owner(img, np.array(list(coloured.values()), float), TRACE_TINT_RESIDUAL)
        inside = np.zeros(img.shape[:2], bool)
        inside[y0 + 5:y1 - 4, x0 + 5:x1 - 4] = True
        masks = {g: (owner == k) & inside for k, g in enumerate(coloured)}
    tracks, method, hidden = {}, {}, {}
    for g, members in groups.items():
        ink = masks[g] if g != "grey" else dark_ink(img, gray, frame, list(coloured.values()))
        anchored = {}
        own = _own_anchor(ink, frame) if g != "grey" and len(members) == 1 else None
        for n in members:
            a = described[n].get("anchor")
            if own is not None:          # a colour of its own: the middle of its longest track (code's anchor)
                anchored[n] = (described[n]["style"], own)
            elif a is not None:
                anchored[n] = (described[n]["style"], (a["x"] * w, a["y"] * h))
            elif g != "grey" and len(members) == 1:
                tk = X.link_tracks(X.column_centres(ink, frame[0], frame[1]), max_gap=25, max_jump=4)
                tracks[n] = [t for t in tk if t[-1][0] - t[0][0] >= X.MIN_TRACK_SPAN and len(t) >= X.MIN_TRACK_POINTS]
                method[n] = "colour, no anchor"
            else:
                tracks[n], method[n] = [], "no anchor"
        for n, (tk, how, hid) in anchored_tracks(ink, frame, anchored).items():
            tracks[n], method[n], hidden[n] = tk, how, hid
    return tracks, method, hidden


def read_traces(crop: L.Crop, client: ReaderClient, paper: str, profile: str, caption: str = "",
                inspect: bool = True) -> TraceReading:
    png, img = crop.render(L.FIRST_DPI)
    gray = img.astype(float).mean(axis=2)
    cal, status, detail = L.calibrate_crop(crop, png, gray, client, paper, profile)
    if status != "read":
        return TraceReading(crop.name, status, detail, cost=cal.cost if cal else 0.0)
    desc, r = M.describe_traces(client, png, paper, profile, caption=caption, note=crop.name,
                                paper_head=L.paper_head(crop.pdf))
    cost = cal.cost + float(r.cost)
    visible = [d for d in desc["traces"] if d["visible"]]
    if not visible:
        return TraceReading(crop.name, "no_traces", "", cal.axes, desc["label_quantity"], [], len(desc["traces"]), 0,
                            list(cal.frame), cost)
    names = [f"{i}:{d['label']}" for i, d in enumerate(visible)]
    tracks, method, hidden = track_traces(img, gray, cal.frame, dict(zip(names, visible)))
    x0, x1, y0, y1 = cal.frame
    y_range = abs(X.to_value(cal.fits["y"][:2] + (cal.fits["y"][3],), y0)
                  - X.to_value(cal.fits["y"][:2] + (cal.fits["y"][3],), y1))
    out = []
    for n, d in zip(names, visible):
        tk = tracks.get(n, [])
        feats = None
        if tk:
            tx, vy = curve_points(tk, cal.fits)
            feats = features(to_microseconds(tx, cal.axes["x"]["title"]), vy)
        eye = by_eye(d.get("by_eye"), cal.answer, cal.axes["x"]["title"])
        out.append({"label": d["label"], "from_this_paper": d["from_this_paper"], "rgb": d["rgb"], "style": d["style"],
                    "n_points": sum(len(t) for t in tk), "method": method.get(n, ""), "hidden": hidden.get(n, 0),
                    "anchor": d.get("anchor"), "features": feats, "by_eye": eye,
                    "cross_check": cross_check(feats, eye, y_range),
                    "pixels": [[int(c), round(float(r), 1)] for t in tk for c, r in t]})
    if inspect:
        cost += _inspect(crop, png, out, client, paper, profile)
    for o in out:
        o["use"] = use(o)
    found = sum(1 for o in out if o["features"] is not None)
    return TraceReading(crop.name, "read", "", cal.axes, desc["label_quantity"], out, len(desc["traces"]), found,
                        list(cal.frame), cost)


def use(trace: Mapping) -> str:
    """Which reading of a trace the figure pass uses:
    - "measured": code's measurement, not vetoed, not flagged, with a minimum the trace rises from again;
    - "no_recovery": code's measurement, not vetoed, with no rise after the minimum: no pullback, recorded as such;
    - "flagged_not_used": code's measurement, not vetoed, but the cross-check with the reading by eye flags it: withheld,
      and the reading by eye is not used either (the two disagree); both are kept and counted (owner, 2026-11-27);
    - "by_eye": code's measurement failed or was vetoed: the Figure Reader's reading, tagged "figure_by_eye";
    - else "none"."""
    f = trace["features"]
    if f is not None and trace.get("inspection", {}).get("follows", True):
        if not f["recovers_after_minimum"]:
            return "no_recovery"
        if (trace.get("cross_check") or {}).get("flagged"):
            return "flagged_not_used"
        return "measured"
    return "by_eye" if trace["by_eye"] is not None else "none"


def by_eye(reading: dict | None, answer: Mapping, x_title: str) -> dict | None:
    """The Figure Reader's own reading of a trace, on the calibration's scales (each axis's printed multiplier applied,
    time in µs). Kept apart from code's measurement: a cross-check, and the fallback tagged "figure_by_eye"."""
    if not reading:
        return None
    ym, xm = float(answer.get("y_multiplier") or 1), float(answer.get("x_multiplier") or 1)
    t = to_microseconds(np.array([reading["t_peak"] * xm, reading["t_minimum"] * xm]), x_title)
    peak, minimum = reading["peak"] * ym, reading["minimum"] * ym
    return {"peak": peak, "t_peak": float(t[0]), "minimum": minimum, "t_minimum": float(t[1]),
            "pullback": peak - minimum}


def cross_check(feats: dict | None, eye: dict | None, y_range: float) -> dict | None:
    """Code's measurement against the reading by eye: the gaps in peak and minimum, flagged when either is more than
    `BY_EYE_FLAG` of the y axis's range. The flag is recorded; it changes no value."""
    if feats is None or eye is None or not y_range:
        return None
    gaps = {k: abs(feats[k] - eye[k]) for k in ("peak", "minimum")}
    return {"peak_gap": gaps["peak"], "minimum_gap": gaps["minimum"],
            "flagged": any(g > BY_EYE_FLAG * y_range for g in gaps.values())}


def _inspect(crop: L.Crop, png: Path, out: list, client: ReaderClient, paper: str, profile: str) -> float:
    """Each measured trace drawn over the faded figure, shown to the Figure Reader, whose verdict can only veto it."""
    import json

    items = []
    for i, o in enumerate(out):
        if o["features"] is None:
            continue
        pj, op = crop.scratch / f"{crop.name}_trace{i}.json", crop.scratch / f"{crop.name}_trace{i}.png"
        pj.write_text(json.dumps({"points": o["pixels"]}))
        L.worker("faded", str(png), str(pj), str(op))
        items.append((i, o["label"], op))
    if not items:
        return 0.0
    ans, r = M.inspect_traces(client, [(label, op) for _, label, op in items], paper, profile, note=crop.name)
    verdicts = {v["image"]: v for v in ans["overlays"]}
    for k, (i, _, _) in enumerate(items, 1):
        v = verdicts.get(k)
        out[i]["inspection"] = ({"follows": bool(v["follows"]), "problem": v["problem"]} if v else
                                {"follows": True, "problem": "no verdict"})
    return float(r.cost)
