"""The figure tool's Stage A bugs, fixed in version 2 (owner, 2026-11-28, fix 7; diagnosis
`docs/reviews/stageA_a9_diagnosis.md`). The frozen Stage A tool (`reader/figures/`) is not changed; these are version 2's
own calibration and plot reading, built on its measuring code.

- `fit_axis`: an axis whose snapped labels all sit at one position is refused (`FigureError`: "no calibration"), not
  passed on to a fit that crashes (Stage A: "TypeError: expected 1D vector for x", five test figures).
- `read_plot`: a series the Figure Reader puts on a right-hand axis that was not calibrated (a crop that cut the axis
  off, Paper 25 Fig. 8) is not read on the left axis; it is set aside and counted (`series_uncalibrated_axis`).
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from hypocurate.reader.client import ReaderClient
from hypocurate.reader.figures import pixels as X
from hypocurate.reader.figures import plots as L
from hypocurate.reader.figures import reader_model as M


def fit_axis(px, values, log: bool = False):
    """Stage A's consensus fit, refusing an axis whose labels do not sit at two or more different positions."""
    if len({round(float(x), 6) for x in px}) < 2:
        raise X.FigureError("an axis needs labels at two or more different positions")
    return X.fit_axis(px, values, log)


def calibrate_crop(crop: L.Crop, png: Path, gray: np.ndarray, client: ReaderClient, paper: str,
                   profile: str) -> tuple:
    """Stage A's `plots.calibrate_crop`, with `fit_axis` above."""
    try:
        frame = X.find_plot_frame(gray)
    except X.FigureError as e:
        return None, "no_frame", str(e)
    ticks = X.tick_candidates(gray, frame)
    labels = X.label_positions(gray, frame, 0, gray.shape[1])
    ticks["x_labels"], ticks["y_labels"] = labels["x"], labels["y"]
    mj, mp = crop.scratch / f"{crop.name}_marks.json", crop.scratch / f"{crop.name}_marks.png"
    mj.write_text(json.dumps({"x": ticks["x"], "y": ticks["y"], "y2": ticks["y2"], "frame": list(frame)}))
    L.worker("marks", str(png), str(mj), str(mp))
    ans, r = M.read_ticks(client, mp, paper, profile, note=crop.name)
    cost = float(r.cost)
    snapped = M.apply_snapped(ans, ticks, gray.shape[1], gray.shape[0])
    try:
        fits = {"x": fit_axis(*snapped["x"], ans["x_log"]), "y": fit_axis(*snapped["y"], ans["y_log"])}
        if len(snapped["y2"][0]) >= 2:
            try:
                fits["y2"] = fit_axis(*snapped["y2"], ans["y2_log"])
            except X.FigureError:
                pass                       # a right axis that cannot be fitted is simply not calibrated
    except X.FigureError as e:
        cal = L.Calibration(frame, {}, {}, ans, snapped, cost)
        return cal, "no_calibration", (f"{e} (labels snapped: x {len(snapped['x'][0])}, "
                                       f"y {len(snapped['y'][0])})")
    axes = {k: {"a": v[0], "b": v[1], "agreeing": v[2], "log": ans[f"{k}_log"], "title": ans[f"{k}_title"]}
            for k, v in fits.items()}
    fitsl = {k: (v[0], v[1], v[2], ans[f"{k}_log"]) for k, v in fits.items()}
    return L.Calibration(frame, fitsl, axes, ans, snapped, cost), "read", ""


def series_axis(series_axis_name: str, fits: dict) -> str | None:
    """The axis a series is read on: "y" for a left-axis series; "y2" for a right-axis series when the right axis was
    calibrated; None (not read) for a right-axis series without one (Stage A read it on the left: a bug)."""
    if series_axis_name == "right":
        return "y2" if "y2" in fits else None
    return "y"


def read_plot(crop: L.Crop, client: ReaderClient, paper: str, profile: str) -> L.PlotReading:
    """Stage A's `plots.read_plot` (generated from it, with only these changes): version 2's calibration, and a series on
    an uncalibrated right axis set aside and counted, not read on the left axis."""
    png, img = crop.render(L.FIRST_DPI)
    gray = img.astype(float).mean(axis=2)
    cal, status, detail = calibrate_crop(crop, png, gray, client, paper, profile)
    if status != "read":
        return L.PlotReading(crop.name, status, detail, cost=cal.cost if cal else 0.0)
    frame, fitsl, axes, ans, snapped, cost = cal.frame, cal.fits, cal.axes, cal.answer, cal.snapped, cal.cost
    cands = X.markers(img, frame)
    pj, pp = crop.scratch / f"{crop.name}_points.json", crop.scratch / f"{crop.name}_numbered.png"
    pj.write_text(json.dumps({"points": [[m[0], m[1]] for m in cands]}))
    L.worker("numbered", str(png), str(pj), str(pp))
    ident, r = M.identify_markers(client, pp, paper, profile, note=crop.name, paper_head=L.paper_head(crop.pdf))
    cost += float(r.cost)
    # the second reading: code only, mapped by position
    png2, img2 = crop.render(L.SECOND_DPI)
    g2 = img2.astype(float).mean(axis=2)
    scale = L.SECOND_DPI / L.FIRST_DPI
    second = None
    try:
        f2 = X.find_plot_frame(g2)
        t2 = X.tick_candidates(g2, f2)

        def remap(first, cands2):
            return [min(cands2, key=lambda c: abs(c - p * scale)) for p in first] if cands2 else []
        fit2 = {k: fit_axis(remap(snapped[k][0], t2[k]), snapped[k][1], ans[f"{k}_log"])
                for k in ("x", "y", "y2") if len(snapped[k][0]) >= 2}
        second = ({k: (v[0], v[1], v[2], ans[f"{k}_log"]) for k, v in fit2.items()}, X.markers(img2, f2))
    except (X.FigureError, ValueError, np.linalg.LinAlgError):
        second = None
    series, found, expected, uncalibrated = [], 0, 0, 0
    for s in ident["series"]:
        axis = series_axis(s["axis"], fitsl)
        if axis is None:                       # a right-axis series without a calibrated right axis: not read
            uncalibrated += len(s["markers"])
            continue
        labels = {lb["number"]: lb["label"] for lb in s["labels"]}
        points = []
        for n in s["markers"]:
            if not 1 <= n <= len(cands):
                continue
            col, row = cands[n - 1][0], cands[n - 1][1]
            p = {"n": n, "col": col, "row": row, "x": L._value(fitsl["x"], col), "y": L._value(fitsl[axis], row),
                 "label": labels.get(n), "x2": None, "y2": None}
            if second is not None and second[1]:
                c2 = min(second[1], key=lambda m: (m[0] - col * scale) ** 2 + (m[1] - row * scale) ** 2)
                if ((c2[0] - col * scale) ** 2 + (c2[1] - row * scale) ** 2) ** 0.5 <= 4:
                    p["x2"], p["y2"] = L._value(second[0]["x"], c2[0]), L._value(second[0][axis], c2[1])
            points.append(p)
        found += len(points)
        expected += len(points) + s["uncircled_markers"]
        series.append({"name": s["name"], "from_this_paper": s["from_this_paper"], "axis": axis, "marker": s["marker"],
                       "points": points})
    reading = L.PlotReading(crop.name, "read", "", axes, series, expected, found, list(frame), cost)
    reading.series_uncalibrated_axis = uncalibrated
    return reading
