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
PLATEAU_BAND = 0.15      # the plateau: points within this share of the drop below the highest point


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


def to_microseconds(t: np.ndarray, title: str) -> np.ndarray:
    """Time in µs: values that are clearly seconds (the axis's multiplier applied, e.g. "10^-6 s") are scaled."""
    return t * 1e6 if len(t) and np.nanmax(np.abs(t)) < 1e-3 else t


def grey_tracks(img: np.ndarray, gray: np.ndarray, frame, colours: list, styles: dict) -> dict:
    """Tracks of black or grey traces in a figure that also has coloured ones: pixels that are a tint of a coloured
    trace are whitened first; what is left is traced by dash style (several grey traces) or by continuity (one)."""
    clean = gray.copy()
    if colours:
        owner = X.tint_owner(img, np.array(colours, float))
        clean[owner >= 0] = 255.0
        clean[(img.max(axis=2).astype(int) - img.min(axis=2).astype(int)) >= 60] = 255.0  # any clearly coloured pixel
    if len(styles) > 1 and len(set(styles.values())) == len(styles):
        out = X.dashed_curves(clean, frame, styles)
        out.pop("__ink__", None)
        return out
    x0, x1, y0, y1 = frame
    mask = np.zeros(clean.shape, bool)
    mask[y0 + 5:y1 - 4, x0 + 5:x1 - 4] = clean[y0 + 5:y1 - 4, x0 + 5:x1 - 4] < 128
    tracks = X.link_tracks(X.column_centres(mask, x0, x1), max_gap=25, max_jump=4)
    long_ = [t for t in tracks if t[-1][0] - t[0][0] >= X.MIN_TRACK_SPAN and len(t) >= X.MIN_TRACK_POINTS]
    return {n: long_ for n in styles} if len(styles) == 1 else {n: [] for n in styles}


def read_traces(crop: L.Crop, client: ReaderClient, paper: str, profile: str, caption: str = "") -> TraceReading:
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
    grey = all(max(d["rgb"]) - min(d["rgb"]) < 40 for d in visible)   # black or grey traces: told apart by style
    black = grey and len({d["style"] for d in visible}) == len(visible) > 1
    if black:
        tracks = X.dashed_curves(gray, cal.frame, {n: d["style"] for n, d in zip(names, visible)})
    else:
        coloured = {n: tuple(d["rgb"]) for n, d in zip(names, visible) if max(d["rgb"]) - min(d["rgb"]) >= 40}
        greys = {n: d["style"] for n, d in zip(names, visible) if n not in coloured}
        tracks = {}
        if coloured:
            tracks, _ = X.coloured_curves(img, cal.frame, coloured)
        if greys:  # black or grey traces among coloured ones: the dark ink the coloured traces do not claim
            tracks.update(grey_tracks(img, gray, cal.frame, list(coloured.values()), greys))
    out = []
    for n, d in zip(names, visible):
        tk = tracks.get(n, [])
        feats = None
        if tk:
            tx, vy = curve_points(tk, cal.fits)
            feats = features(to_microseconds(tx, cal.axes["x"]["title"]), vy)
        out.append({"label": d["label"], "from_this_paper": d["from_this_paper"], "rgb": d["rgb"], "style": d["style"],
                    "n_points": sum(len(t) for t in tk), "features": feats})
    found = sum(1 for o in out if o["features"] is not None)
    return TraceReading(crop.name, "read", "", cal.axes, desc["label_quantity"], out, len(desc["traces"]), found,
                        list(cal.frame), cost)
