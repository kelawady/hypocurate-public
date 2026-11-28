"""Reading a data plot (Stage A, A9; developed on the 8 development papers only): markers of one quantity against
another, with values that code measures and the Figure Reader identifies.

`read_plot(crop, client, paper, profile)`:
1. code finds the frame (`pixels.find_plot_frame`), the tick candidates on the bottom, left and right edges;
2. the Figure Reader says which numbered candidates are ticks and their values (`reader_model.read_ticks`);
3. code fits each axis by consensus (left and, if present, right);
4. code finds compact blobs (`pixels.markers`); the Figure Reader says which numbered blobs are data markers, of which
   series and axis, with any printed label (`reader_model.identify_markers`);
5. code converts each identified marker's centre to values on its axes;
6. a second reading: the same figure cropped at `SECOND_DPI`, code's ticks and markers found again and mapped to the
   first reading's by position (no further model call); each value's spread is the difference between the two.

Every value is tagged `figure` with the figure's identifier and its measurement record: the axis fits (how many ticks
agree), the marker's pixel centre, both readings and their spread. Nothing is assigned to a record here; matching is
`match_markers`, and only through a quantity the paper states (owner, 2026-11-27).
"""
from __future__ import annotations

import json
import subprocess
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Mapping

import numpy as np

from hypocurate.reader.client import ReaderClient
from hypocurate.reader.figures import pixels as X
from hypocurate.reader.figures import reader_model as M

PARSE_PYTHON = "/tmp/hc-parse/venv/bin/python"
WORKER = Path(__file__).resolve().parent / "figure_worker.py"
FIRST_DPI, SECOND_DPI = 300, 220


def worker(*args: str) -> None:
    subprocess.run([PARSE_PYTHON, "-I", str(WORKER), *args], check=True, capture_output=True)


@dataclass
class Crop:
    name: str
    pdf: Path
    page: int
    box: list            # PDF points
    scratch: Path

    def render(self, dpi: int) -> tuple[Path, np.ndarray]:
        png = self.scratch / f"{self.name}_{dpi}.png"
        npy = self.scratch / f"{self.name}_{dpi}.npy"
        if not npy.exists():
            worker("crop", str(self.pdf), str(self.page), ",".join(f"{v:.1f}" for v in self.box), str(dpi), str(png),
                   str(npy))
        return png, np.load(npy)


@dataclass
class PlotReading:
    name: str
    status: str
    detail: str = ""
    axes: dict = field(default_factory=dict)
    series: list = field(default_factory=list)   # [{name, axis, marker, points: [{n, col, row, x, y, label, x2, y2}]}]
    expected_markers: int = 0
    found_markers: int = 0
    frame: list = field(default_factory=list)
    cost: float = 0.0

    def as_dict(self) -> dict:
        return asdict(self)


def _axes(gray, frame, ticks, ans):
    xs, xv, ys, yv = M.apply_ticks(ans, ticks)
    out = {"x": X.fit_axis(xs, xv, ans["x_log"]), "y": X.fit_axis(ys, yv, ans["y_log"])}
    rs, rv = M.apply_right(ans, ticks.get("y2", []))
    if len(rs) >= 2:
        out["y2"] = X.fit_axis(rs, rv, ans["y2_log"])
    return out


def _value(axis, px):
    a, b, _, log = axis
    return X.to_value((a, b, log), px)


def paper_head(pdf: Path, chars: int = 500) -> str:
    """The first characters of the paper's first page (title and authors), from its text layer."""
    import os

    done = subprocess.run([PARSE_PYTHON, "-I", str(Path(__file__).resolve().parents[1] / "pdf_worker.py"), "text",
                           str(pdf)], capture_output=True, check=True, env={**os.environ})
    first = json.loads(done.stdout)["pages"][0]["text"]
    return " ".join(first.split())[:chars]


@dataclass
class Calibration:
    frame: tuple
    fits: dict          # axis -> (a, b, agreeing, log)
    axes: dict          # axis -> {a, b, agreeing, log, title}
    answer: dict        # the Figure Reader's tick reading
    snapped: dict       # axis -> (positions, values)
    cost: float


def calibrate_crop(crop: Crop, png: Path, gray: np.ndarray, client: ReaderClient, paper: str,
                   profile: str) -> tuple[Calibration | None, str, str]:
    """Frame, tick candidates, the Figure Reader's tick labels snapped to them, and each axis fitted by consensus.
    Returns (calibration, status, detail); status "read", "no_frame" or "no_calibration"."""
    try:
        frame = X.find_plot_frame(gray)
    except X.FigureError as e:
        return None, "no_frame", str(e)
    ticks = X.tick_candidates(gray, frame)
    labels = X.label_positions(gray, frame, 0, gray.shape[1])
    ticks["x_labels"], ticks["y_labels"] = labels["x"], labels["y"]
    mj, mp = crop.scratch / f"{crop.name}_marks.json", crop.scratch / f"{crop.name}_marks.png"
    mj.write_text(json.dumps({"x": ticks["x"], "y": ticks["y"], "y2": ticks["y2"], "frame": list(frame)}))
    worker("marks", str(png), str(mj), str(mp))
    ans, r = M.read_ticks(client, mp, paper, profile, note=crop.name)
    cost = float(r.cost)
    snapped = M.apply_snapped(ans, ticks, gray.shape[1], gray.shape[0])
    try:
        fits = {"x": X.fit_axis(*snapped["x"], ans["x_log"]), "y": X.fit_axis(*snapped["y"], ans["y_log"])}
        if len(snapped["y2"][0]) >= 2:
            fits["y2"] = X.fit_axis(*snapped["y2"], ans["y2_log"])
    except X.FigureError as e:
        cal = Calibration(frame, {}, {}, ans, snapped, cost)
        return cal, "no_calibration", (f"{e} (labels snapped: x {len(snapped['x'][0])}, "
                                       f"y {len(snapped['y'][0])})")
    axes = {k: {"a": v[0], "b": v[1], "agreeing": v[2], "log": ans[f"{k}_log"], "title": ans[f"{k}_title"]}
            for k, v in fits.items()}
    fitsl = {k: (v[0], v[1], v[2], ans[f"{k}_log"]) for k, v in fits.items()}
    return Calibration(frame, fitsl, axes, ans, snapped, cost), "read", ""


def read_plot(crop: Crop, client: ReaderClient, paper: str, profile: str) -> PlotReading:
    png, img = crop.render(FIRST_DPI)
    gray = img.astype(float).mean(axis=2)
    cal, status, detail = calibrate_crop(crop, png, gray, client, paper, profile)
    if status != "read":
        return PlotReading(crop.name, status, detail, cost=cal.cost if cal else 0.0)
    frame, fitsl, axes, ans, snapped, cost = cal.frame, cal.fits, cal.axes, cal.answer, cal.snapped, cal.cost
    cands = X.markers(img, frame)
    pj, pp = crop.scratch / f"{crop.name}_points.json", crop.scratch / f"{crop.name}_numbered.png"
    pj.write_text(json.dumps({"points": [[m[0], m[1]] for m in cands]}))
    worker("numbered", str(png), str(pj), str(pp))
    ident, r = M.identify_markers(client, pp, paper, profile, note=crop.name, paper_head=paper_head(crop.pdf))
    cost += float(r.cost)
    # the second reading: code only, mapped by position
    png2, img2 = crop.render(SECOND_DPI)
    g2 = img2.astype(float).mean(axis=2)
    scale = SECOND_DPI / FIRST_DPI
    second = None
    try:
        f2 = X.find_plot_frame(g2)
        t2 = X.tick_candidates(g2, f2)

        def remap(first, cands2):
            return [min(cands2, key=lambda c: abs(c - p * scale)) for p in first] if cands2 else []
        fit2 = {k: X.fit_axis(remap(snapped[k][0], t2[k]), snapped[k][1], ans[f"{k}_log"])
                for k in ("x", "y", "y2") if len(snapped[k][0]) >= 2}
        second = ({k: (v[0], v[1], v[2], ans[f"{k}_log"]) for k, v in fit2.items()}, X.markers(img2, f2))
    except (X.FigureError, ValueError, np.linalg.LinAlgError):
        second = None
    series, found, expected = [], 0, 0
    for s in ident["series"]:
        axis = "y2" if s["axis"] == "right" and "y2" in fitsl else "y"
        labels = {lb["number"]: lb["label"] for lb in s["labels"]}
        points = []
        for n in s["markers"]:
            if not 1 <= n <= len(cands):
                continue
            col, row = cands[n - 1][0], cands[n - 1][1]
            p = {"n": n, "col": col, "row": row, "x": _value(fitsl["x"], col), "y": _value(fitsl[axis], row),
                 "label": labels.get(n), "x2": None, "y2": None}
            if second is not None and second[1]:
                c2 = min(second[1], key=lambda m: (m[0] - col * scale) ** 2 + (m[1] - row * scale) ** 2)
                if ((c2[0] - col * scale) ** 2 + (c2[1] - row * scale) ** 2) ** 0.5 <= 4:
                    p["x2"], p["y2"] = _value(second[0]["x"], c2[0]), _value(second[0][axis], c2[1])
            points.append(p)
        found += len(points)
        expected += len(points) + s["uncircled_markers"]
        series.append({"name": s["name"], "from_this_paper": s["from_this_paper"], "axis": axis, "marker": s["marker"],
                       "points": points})
    return PlotReading(crop.name, "read", "", axes, series, expected, found, list(frame), cost)


def axis_range(reading: "PlotReading", axis: str) -> float:
    """The axis's range in values across the frame (for errors as a fraction of the axis range; for a log axis, in
    decades)."""
    a = reading.axes[axis]
    x0, x1, y0, y1 = reading.frame
    lo, hi = (x0, x1) if axis == "x" else (y1, y0)
    v0, v1 = a["a"] + a["b"] * lo, a["a"] + a["b"] * hi
    return abs(v1 - v0)


# --- From axes to profile fields, and markers to records (owner, 2026-11-27) ---------------------------------------

def figure_rules(profile: Mapping) -> dict:
    from hypocurate import profiles as P
    return json.loads((P.HERE / f"{profile['profile']}.figures.json").read_text(encoding="utf-8"))


def axis_field(title: str, rules: Mapping) -> str | None:
    t = fold(title)
    for r in rules["axis_titles"]:
        if all(fold(w) in t for w in r["words"]):
            return r["field"]
    return None


def fold(text: str) -> str:
    """Case folded and NFKC-normalized (the micro sign µ and the Greek μ become one letter)."""
    import unicodedata
    return unicodedata.normalize("NFKC", text or "").casefold()


def label_field(label: str, rules: Mapping) -> str | None:
    """The profile field a printed marker label states, by the unit written in it."""
    t = fold(label)
    return next((f for u, f in rules.get("label_units", {}).items() if fold(u) in t), None)


def to_field_unit(value: float, field_name: str, title: str, rules: Mapping) -> float:
    """A value read on an axis, in the profile field's unit, by the unit written in the axis title."""
    t = fold(title).replace(" ", "")
    for unit, factor, *kind in rules.get("units", {}).get(field_name, []):
        if fold(unit).replace(" ", "") in t:
            return value + factor if kind and kind[0] == "offset" else value * factor
    return value


def match_markers(points: list, records: list, x_field: str | None, label_field: str | None, x_range: float,
                  x_log: bool) -> list:
    """Each marker's record and how it was matched, or None (owner, 2026-11-27):
    - by its printed label as a sample ID: the label, normalized (spaces, case, hyphens: `label_key`), equals exactly
      one record's sample ID in the paper (`records` entries may carry the ID as a third element);
    - by its printed label as a quantity, when the label holds a number equal (within 1%) to exactly one record's stated
      `label_field` value;
    - or by its x value, when exactly one record's stated `x_field` value lies within the window
      max(2 × the reading's spread, 1% of the axis range) (in decades on a log axis).
    A marker with no such record, or with several, is unmatched (never assigned by guess); two markers claiming one
    record: the closer keeps it, the other is unmatched. `records`: [(record id, {field: stated value}[, sample ID])].
    The method ("sample_label", "label" or "x") is kept with each match."""
    from hypocurate.reader import values as V

    from hypocurate.scoring.profile_score import label_key

    claims = []
    for i, p in enumerate(points):
        hit = None
        if p.get("label") and any(len(r) > 2 for r in records):  # a printed sample ID (owner, 2026-11-27)
            ids = [r[0] for r in records if len(r) > 2 and r[2] and label_key(r[2]) == label_key(p["label"])]
            hit = (ids[0], 0.0, "sample_label") if len(ids) == 1 else None
        if hit is None and label_field and p.get("label"):
            parsed = V.parse(p["label"])
            if parsed is not None:
                cands = [r[0] for r in records if r[1].get(label_field) is not None
                         and abs(r[1][label_field] - parsed.value) <= 0.01 * abs(r[1][label_field])]
                hit = (cands[0], 0.0, "label") if len(cands) == 1 else None
        if hit is None and x_field:
            xr = p["x"]
            spread = abs(p["x2"] - xr) if p.get("x2") is not None else 0.0
            if x_log:
                spread = abs(np.log10(p["x2"]) - np.log10(xr)) if p.get("x2") else 0.0
            window = max(2 * spread, 0.01 * x_range)
            dist = [(r[0], abs((np.log10(r[1][x_field]) - np.log10(xr)) if x_log else (r[1][x_field] - xr)))
                    for r in records if r[1].get(x_field) is not None and (not x_log or r[1][x_field] > 0)]
            near = [(rid, d) for rid, d in dist if d <= window]  # (rid, distance)
            hit = (near[0][0], near[0][1], "x") if len(near) == 1 else None
        claims.append(hit)
    best: dict = {}
    for i, h in enumerate(claims):
        if h and (h[0] not in best or h[1] < claims[best[h[0]]][1]):
            best[h[0]] = i
    return [(h[0], h[2]) if h and best.get(h[0]) == i else None for i, h in enumerate(claims)]
