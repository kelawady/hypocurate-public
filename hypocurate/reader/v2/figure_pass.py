"""Version 2 figure values (owner, 2026-11-28, fix 5; CLAUDE.md rule 2, Figure Reader version 2). Stage A's figure tool
finds and reads the figures (`figures.locate`, `figures.traces.read_traces`, and version 2's `read_plot` with the
fix 7 changes); this module decides what each reading gives, by version 2's rules:

- **Velocity traces:** the Figure Reader's reading is primary and code's pixel measurement the cross-check. When the
  two differ by more than the profile's threshold (`trace_cross_check.share_of_axis`) the primary value is kept with
  the label `cross-check disagrees`; both readings are recorded, never merged. When code's measurement follows the
  trace, shows no rise after its minimum and agrees with the reading, there is no spall signal: no pullback. When the
  Figure Reader gave no reading, code's measurement (not vetoed, with a rise after the minimum) is used.
  The pullback carries the unloading drop and its duration (peak to minimum), from which code derives a strain rate
  (`strain_rate_from_unloading`) and, with the record's density and bulk sound speed, a spall strength
  (`spall_acoustic`) in `v2/records.derive`.
- **Data plots:** code's measurement stays primary, as in Stage A. Every marker of the paper's own series gives the
  value of the field its y axis shows (and of its x axis's field unless the marker was matched by its x value).
- **Figures code cannot calibrate** are read by the Figure Reader alone (`v2/by_eye.py`), tag `figure_by_eye`, label
  `by eye`.
- **Matching** (owner): a figure point completes an existing record, with the label `from figure`, only when what it
  matches (a printed sample ID, or a printed quantity such as an impact velocity, thickness or temperature, or for a
  plot its x value against the record's stated value) identifies exactly one record (Stage A's rules,
  `figures.plots.match_markers`). A point that matches several records or none becomes a new record with the label
  `possible duplicate`, carrying the values the paper states once for its material's series (`series value`).

Everything a figure gives is a candidate; code's source priority and preferences decide (stated values win).
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Mapping

import numpy as np

from hypocurate.reader import values as V
from hypocurate.reader.client import ReaderClient
from hypocurate.reader.figures import plots as L
from hypocurate.reader.figures import traces as TR
from hypocurate.reader.v2 import by_eye as BE
from hypocurate.reader.v2 import figures as FV2
from hypocurate.scoring.profile_score import material_key

FROM_FIGURE, POSSIBLE_DUPLICATE, BY_EYE, CROSS_CHECK = ("from figure", "possible duplicate", "by eye",
                                                        "cross-check disagrees")
TEXT_TAGS = ("stated", "calculated")


@dataclass
class Item:
    """What one trace or one marker gives: its record (None: a new record), how it matched, and raw values."""
    record: int | None
    how: str
    values: list
    figure: str
    source: str                      # the trace's label, or "series / marker n"
    series: str = ""                 # a plot series' legend name, or "" (used for a new record's material)


@dataclass
class FigureCounts:
    figures: list = field(default_factory=list)

    def add(self, **kw):
        self.figures.append(kw)


# --- the pool of records a figure point can match ------------------------------------------------------------------

def pool(records2: list) -> list:
    """[(record index, {field: value used, stated or calculated}, record label)] from version 2 records."""
    return [(r.index, {f: v.value for f, v in r.used.items() if v.tag in TEXT_TAGS and v.value is not None}, r.label)
            for r in records2]


def material_of(r) -> str:
    v = r.used.get("material")
    return v.text if v is not None else ""


def narrowed(records2: list, series_name: str) -> tuple[list, bool]:
    """Stage A's material pool (`figure_pass.MATERIAL_POOL`): records whose material shares a word with the series'
    legend name, when any does; else all."""
    every = pool(records2)
    words = set(material_key(series_name).split())
    mats = {r.index: material_of(r) for r in records2}
    near = [e for e in every if words & set(material_key(mats[e[0]]).split())]
    return (near, True) if near else (every, False)


def _raw(field_name: str, value: float, unit: str, tag: str, figure: str, page: int, measurement: dict,
         labels: list) -> dict:
    return {"field": field_name, "text": f"{value:.6g}", "unit": unit, "tag": tag, "page": page,
            "location": f"figure {figure}", "quote": None, "figure": figure, "measurement": measurement,
            "labels": sorted(set(labels))}


# --- traces --------------------------------------------------------------------------------------------------------

_ID = re.compile(r"^(?=.*[A-Za-z])(?=.*\d)[A-Za-z0-9.]+$")
_WORD = re.compile(r"^[A-Za-z]{2,}$")
_NUMBER = re.compile(r"^\d+(?:\.\d+)?$")


def _tokens(text: str) -> list:
    return [t for t in re.split(r"[\s\-_–,;/()]+", text or "") if t]


def label_parts(label: str, every: list, rules: Mapping, numbers_as_ids: bool = False) -> tuple | None:
    """Version 2's third matching step (owner, fix 5: what the point matches identifies exactly one record): every
    quantity the label prints with a unit (`label_units`: an impact velocity, a temperature ...) equals the record's
    value within 1%, and every ID-like token it prints (letters and digits, "VA0") and every word of two or more letters
    ("charged") is a token of the record's label.
    A label that prints neither, or matches several records or none, gives no match."""
    if not label:
        return None
    units = sorted(rules.get("label_units", {}).items(), key=lambda kv: -len(kv[0]))
    quantities, rest = [], label
    for u, f_name in units:
        rx = re.compile(r"([-+]?\d+(?:[.,]\d+)?)\s*" + re.escape(u) + r"(?![A-Za-z])", re.IGNORECASE)
        for m in rx.finditer(rest):
            quantities.append((f_name, L.to_field_unit(float(m.group(1).replace(",", ".")), f_name, u, rules)))
        rest = rx.sub(" ", rest)
    # IDs (letters and digits) and, since decision 7 after round 1 (owner, 2026-11-28), words of two or more letters
    # (numbers_as_ids: a bare number is an identifier too, as when pairing two readings' records; owner, before the
    # freeze: "Shot 2" names a shot. The figure-point matcher does not use it.)
    ids = [t.lower() for t in _tokens(rest) if _ID.match(t) or _WORD.match(t)
           or (numbers_as_ids and _NUMBER.match(t))]
    if not quantities and not ids:
        return None
    hits = []
    for rid, vals, rlabel in ((e[0], e[1], e[2] if len(e) > 2 else "") for e in every):
        rtoks = {t.lower() for t in _tokens(rlabel)}
        if not all(t in rtoks for t in ids):
            continue
        if not all(vals.get(f) is not None and abs(vals[f] - q) <= 0.01 * abs(vals[f]) for f, q in quantities):
            continue
        hits.append(rid)
    return (hits[0], "label_parts") if len(hits) == 1 else None


def trace_record(label: str, label_quantity: str, every: list, rules: Mapping) -> tuple | None:
    """A trace's record by its printed label (Stage A's rules): a sample ID, else the quantity the labels state, equal
    within 1% to exactly one record's value."""
    qf = L.axis_field(label_quantity, rules) if label_quantity else None
    m = L.match_markers([{"x": 0.0, "x2": None, "label": label}], every, None, None, 1.0, False)[0]
    if m is None and qf:
        parsed = V.parse(label)
        if parsed is not None:
            val = L.to_field_unit(parsed.value, qf, label_quantity, rules)
            cands = [e[0] for e in every if e[1].get(qf) is not None and abs(e[1][qf] - val) <= 0.01 * abs(e[1][qf])]
            m = (cands[0], "label") if len(cands) == 1 else None
    return m if m is not None else label_parts(label, every, rules)


def trace_choice(t: Mapping, y_range: float | None, share: float) -> tuple[str, dict | None, list]:
    """(what is used, the reading used as {peak, t_peak, minimum, t_minimum, pullback} or None, labels)."""
    f, eye = t.get("features"), t.get("by_eye")
    follows = f is not None and (t.get("inspection") or {}).get("follows", True)
    disagree = False
    if follows and eye is not None and y_range:
        disagree = any(abs(f[k] - eye[k]) > share * y_range for k in ("peak", "minimum"))
    if eye is not None and eye.get("pullback") is not None:
        if follows and not f["recovers_after_minimum"] and not disagree:
            return "no_recovery", None, []
        if eye.get("recovers") is False and not follows:
            return "no_recovery", None, []
        return "vision", eye, [CROSS_CHECK] if disagree else []
    if follows and f["recovers_after_minimum"]:
        return "measured", f, []
    return "none", None, []


def time_factor(title: str) -> float:
    """µs per unit of the time axis, by the unit its title prints (Stage A's `to_microseconds` rescales only seconds)."""
    t = L.fold(title).replace(" ", "")
    if "ns" in t or "nanosec" in t:
        return 1e-3
    if "ms" in t and "µs" not in t and "μs" not in t:
        return 1e3
    return 1.0


def unloading(t: Mapping, got: Mapping, use: str, labels: list, unit: float, tf: float) -> dict:
    """The unloading a strain rate is derived from (`strain_rate_from_unloading`): code's measured slope (its steepest
    fit) when code's measurement follows the trace and agrees with the reading used; else the reading's average from
    the peak to the pullback minimum. Which one is recorded."""
    f = t.get("features")
    follows = f is not None and (t.get("inspection") or {}).get("follows", True)
    if follows and CROSS_CHECK not in labels and f.get("unloading_slope"):
        return {"unloading_slope": f["unloading_slope"] * unit / tf, "unloading_from": "pixel measurement, steepest"}
    drop, dur = got["peak"] - got["minimum"], (got["t_minimum"] - got["t_peak"]) * tf
    if drop > 0 and dur > 0:
        return {"unloading_velocity_drop": drop * unit, "unloading_duration": dur,
                "unloading_from": "reading, peak to pullback minimum (average)"}
    return {"unloading_from": None}


def trace_items(reading: Mapping, page: int, records2: list, profile: Mapping, rules: Mapping,
                by_eye: bool = False) -> tuple[list, dict]:
    """Items from one trace figure (a saved `TraceReading.as_dict()`, or a reading by eye in the same shape)."""
    share = profile["trace_cross_check"]["share_of_axis"]
    counts = {"kind": "velocity_trace", "status": reading["status"], "by_eye": by_eye, "traces": 0, "use": {},
              "matched": 0, "new_records": 0, "other_source": 0}
    items: list = []
    if reading["status"] not in ("read", "by_eye"):
        return items, counts
    yt = reading["axes"]["y"]["title"]
    unit = L.to_field_unit(1.0, "spall_pullback_velocity", yt, rules)
    y_range = None
    if not by_eye and reading.get("frame") and reading["axes"]["y"].get("b") is not None:
        x0, x1, y0, y1 = reading["frame"]
        y_range = abs(reading["axes"]["y"]["b"] * (y1 - y0))
    every = pool(records2)
    for t in reading["traces"]:
        counts["traces"] += 1
        if not t.get("from_this_paper", True):
            counts["other_source"] += 1
            continue
        use, got, labels = trace_choice(t, y_range, share)
        counts["use"][use] = counts["use"].get(use, 0) + 1
        if got is None:
            continue
        tag = "figure_by_eye" if by_eye else "figure"
        labels = labels + ([BY_EYE] if by_eye else [])
        meas = {"kind": "velocity_trace", "trace": t["label"], "use": use, "by_eye_figure": by_eye,
                "vision": t.get("by_eye"), "pixel": t.get("features"), "inspection": t.get("inspection"),
                **unloading(t, got, use, labels, unit, time_factor(reading["axes"]["x"]["title"]))}
        m = trace_record(t["label"], reading.get("label_quantity", ""), every, rules)
        vals = [_raw("spall_pullback_velocity", got["pullback"] * unit, "m/s", tag, reading["name"], page, meas,
                     labels + ([FROM_FIGURE] if m else [POSSIBLE_DUPLICATE]))]
        if m is None:
            qf = L.axis_field(reading.get("label_quantity", ""), rules)
            parsed = V.parse(t["label"])
            if qf and parsed is not None:   # the quantity printed as the trace's label, for the new record
                vals.append(_raw(qf, L.to_field_unit(parsed.value, qf, reading["label_quantity"], rules),
                                 _unit(profile, qf), tag, reading["name"], page, {"kind": "trace_label",
                                 "label": t["label"]}, [POSSIBLE_DUPLICATE] + ([BY_EYE] if by_eye else [])))
            counts["new_records"] += 1
        else:
            counts["matched"] += 1
        items.append(Item(None if m is None else m[0], "new" if m is None else m[1], vals, reading["name"],
                          t["label"]))
    return items, counts


def _unit(profile: Mapping, f_name: str) -> str:
    return next(f["unit"] for f in profile["fields"] if f["name"] == f_name)


def trace_reading_by_eye(answer: Mapping, name: str) -> dict:
    """A reading by eye in the shape of `TraceReading.as_dict()` (no frame, no pixel measurement)."""
    ym, xm = float(answer.get("y_multiplier") or 1), float(answer.get("x_multiplier") or 1)
    traces = []
    for t in answer["traces"]:
        eye = None
        if None not in (t["peak"], t["minimum"], t["t_peak"], t["t_minimum"]):
            ts = TR.to_microseconds(np.array([t["t_peak"] * xm, t["t_minimum"] * xm]), answer["x_title"])
            eye = {"peak": t["peak"] * ym, "t_peak": float(ts[0]), "minimum": t["minimum"] * ym,
                   "t_minimum": float(ts[1]), "pullback": (t["peak"] - t["minimum"]) * ym, "recovers": t["recovers"]}
        traces.append({"label": t["label"], "from_this_paper": t["from_this_paper"], "features": None,
                       "by_eye": eye, "inspection": None})
    return {"name": name, "status": "by_eye", "axes": {"x": {"title": answer["x_title"]},
                                                       "y": {"title": answer["y_title"]}},
            "label_quantity": answer.get("label_quantity", ""), "traces": traces, "frame": []}


# --- data plots ----------------------------------------------------------------------------------------------------

def axis_fields(title: str, rules: Mapping) -> set:
    """Every profile field whose title rule matches the axis title (Stage A's `axis_field` takes the first)."""
    t = L.fold(title)
    return {r["field"] for r in rules["axis_titles"] if all(L.fold(w) in t for w in r["words"])}


def series_field(title: str, series_name: str, rules: Mapping) -> tuple[str | None, str]:
    """The field an axis gives a series' values (owner, 2026-11-28, Paper 12's fig. 5a): an axis title that names one
    field gives that field; one that names more than one gives a field only when the series' legend name names exactly
    one of them; otherwise none. (The caption is not available to code here.)"""
    names = axis_fields(title, rules)
    if len(names) <= 1:
        return L.axis_field(title, rules), "axis"
    own = axis_fields(series_name, rules) & names
    return (own.pop(), "legend") if len(own) == 1 else (None, "axis names several quantities")


def plot_items(reading: Mapping, page: int, records2: list, profile: Mapping, rules: Mapping,
               by_eye: bool = False) -> tuple[list, dict]:
    """Items from one data plot (`PlotReading.as_dict()`, or a reading by eye in the same shape)."""
    fields = {f["name"]: f for f in profile["fields"]}
    counts = {"kind": "data_plot", "status": reading["status"], "by_eye": by_eye, "points": 0, "matched": 0,
              "new_records": 0, "other_source": 0, "no_field": 0}
    items: list = []
    if reading["status"] not in ("read", "by_eye"):
        return items, counts
    tag = "figure_by_eye" if by_eye else "figure"
    xt = reading["axes"]["x"]["title"]
    xf = series_field(xt, "", rules)[0]
    x_log = bool(reading["axes"]["x"].get("log"))
    x_range = _range(reading, "x")
    for s in reading["series"]:
        if not s["from_this_paper"]:
            counts["other_source"] += len(s["points"])
            continue
        yt = reading["axes"][s["axis"]]["title"]
        yf, how_field = series_field(yt, s["name"], rules)
        if yf is None and len(axis_fields(yt, rules)) > 1:
            counts["no_field"] += len(s["points"])      # set aside and counted: which quantity it shows is not known
            continue
        cands, near = narrowed(records2, s["name"])
        pts = [{**q, "x": L.to_field_unit(q["x"], xf, xt, rules) if xf else q["x"],
                "x2": (L.to_field_unit(q["x2"], xf, xt, rules) if xf and q.get("x2") is not None else q.get("x2"))}
               for q in s["points"]]
        lab = next((L.label_field(q["label"], rules) for q in pts if q.get("label")
                    and L.label_field(q["label"], rules)), None)
        matches = L.match_markers(pts, cands, xf, lab, x_range, x_log)
        taken = {m[0] for m in matches if m is not None}
        for k, (q, m) in enumerate(zip(pts, matches)):          # the third step, for labelled markers left unmatched
            if m is None and q.get("label"):
                lp = label_parts(q["label"], cands, rules)
                if lp is not None and lp[0] not in taken:
                    matches[k] = lp
                    taken.add(lp[0])
        for q, m in zip(pts, matches):
            counts["points"] += 1
            meas = {"kind": "data_plot", "series": s["name"], "marker": q.get("n"), "match": None if m is None else
                    m[1], "material_pool": near, "pixel": [q.get("col"), q.get("row")],
                    "second_reading": [q.get("x2"), q.get("y2")], "by_eye_figure": by_eye}
            base = [BY_EYE] if by_eye else []
            labels = base + ([FROM_FIGURE] if m else [POSSIBLE_DUPLICATE])
            wanted = [(yf, L.to_field_unit(q["y"], yf, yt, rules) if yf else None)]
            if m is None or m[1] != "x":
                wanted.append((xf, q["x"]))
            vals = [_raw(f, val, fields[f]["unit"], tag, reading["name"], page, meas, labels)
                    for f, val in wanted if f and f in fields and val is not None]
            if not vals:
                continue
            if m is None:
                counts["new_records"] += 1
            else:
                counts["matched"] += 1
            items.append(Item(None if m is None else m[0], "new" if m is None else m[1], vals, reading["name"],
                              f"{s['name']} / marker {q.get('n')}", s["name"]))
    return items, counts


def _range(reading: Mapping, axis: str) -> float:
    a = reading["axes"][axis]
    if reading.get("frame") and a.get("b") is not None:
        return L.axis_range(L.PlotReading(**{k: reading[k] for k in ("name", "status")}, axes=reading["axes"],
                                          frame=reading["frame"]), axis)
    # a reading by eye has no frame: the range the points span (in decades on a log axis, as Stage A's windows are)
    xs = [q["x"] for s in reading["series"] for q in s["points"]] if axis == "x" else []
    if a.get("log"):
        xs = [float(np.log10(x)) for x in xs if x and x > 0]
    return (max(xs) - min(xs)) if len(xs) > 1 and max(xs) > min(xs) else 1.0


def plot_reading_by_eye(answer: Mapping, name: str) -> dict:
    """A reading by eye in the shape of `PlotReading.as_dict()` (no frame, no pixels)."""
    mult = {"left": float(answer.get("y_multiplier") or 1), "right": float(answer.get("y2_multiplier") or 1)}
    xm = float(answer.get("x_multiplier") or 1)
    series = []
    for s in answer["series"]:
        axis = "y2" if s["axis"] == "right" and answer.get("y2_title") else "y"
        series.append({"name": s["name"], "from_this_paper": s["from_this_paper"], "axis": axis,
                       "points": [{"n": i + 1, "x": p["x"] * xm, "y": p["y"] * mult[s["axis"]], "label": p["label"],
                                   "x2": None, "y2": None} for i, p in enumerate(s["points"])]})
    axes = {"x": {"title": answer["x_title"], "log": answer["x_log"]}, "y": {"title": answer["y_title"],
                                                                           "log": answer["y_log"]}}
    if answer.get("y2_title"):
        axes["y2"] = {"title": answer["y2_title"], "log": False}
    return {"name": name, "status": "by_eye", "axes": axes, "series": series, "frame": []}


# --- one paper -----------------------------------------------------------------------------------------------------

def read_figures(pdf: Path, paper_id: str, profile: Mapping, client: ReaderClient, located: list, scratch: Path,
                 saved_traces: Path | None = None, save_to: Path | None = None) -> tuple[list, list, float]:
    """[(figure, kind, page, reading dict, by_eye)], failures, cost. A trace figure's saved reading is reused when
    `saved_traces` holds it (the A11 run saved both readings of every trace); every reading made here is saved to
    `save_to` when given. A figure code cannot calibrate is read by eye."""
    out, failures, cost = [], [], 0.0
    head = L.paper_head(pdf)
    for fig in located:
        crop = L.Crop(fig["name"], pdf, fig["page"], fig["bbox_pt"], scratch)
        try:
            saved = saved_traces / f"{fig['name']}.json" if saved_traces else None
            if fig["kind"] == "velocity_trace":
                if saved is not None and saved.exists():
                    reading = json.loads(saved.read_text())
                else:
                    r = TR.read_traces(crop, client, paper_id, profile["profile"])
                    reading, cost = r.as_dict(), cost + r.cost
            else:
                r = FV2.read_plot(crop, client, paper_id, profile["profile"])
                reading, cost = r.as_dict(), cost + r.cost
            eye = False
            if reading["status"] != "read":
                png, _ = crop.render(L.FIRST_DPI)
                if fig["kind"] == "velocity_trace":
                    ans, rep = BE.read_traces(client, png, paper_id, profile["profile"], note=fig["name"],
                                              paper_head=head)
                    reading = {**trace_reading_by_eye(ans, fig["name"]), "calibration": reading["status"]}
                else:
                    ans, rep = BE.read_plot(client, png, paper_id, profile["profile"], note=fig["name"],
                                            paper_head=head)
                    reading = {**plot_reading_by_eye(ans, fig["name"]), "calibration": reading["status"]}
                cost += float(rep.cost)
                eye = True
            if save_to is not None:
                save_to.mkdir(parents=True, exist_ok=True)
                (save_to / f"{fig['name']}.json").write_text(json.dumps(reading, indent=1, default=str))
            out.append((fig["name"], fig["kind"], fig["page"], reading, eye))
        except Exception as e:      # recorded, not fixed and re-read (as Stage A)
            if type(e).__name__ == "BudgetExceeded":
                raise
            failures.append({"figure": fig["name"], "kind": fig["kind"], "error": f"{type(e).__name__}: {e}"[:300]})
    return out, failures, cost


def items_for(readings: list, records2: list, profile: Mapping) -> tuple[list, list]:
    rules = L.figure_rules(profile)
    items, counts = [], []
    for name, kind, page, reading, eye in readings:
        if kind == "velocity_trace":
            got, c = trace_items(reading, page, records2, profile, rules, eye)
        else:
            got, c = plot_items(reading, page, records2, profile, rules, eye)
        items += got
        counts.append({"figure": name, **c})
    return items, counts
