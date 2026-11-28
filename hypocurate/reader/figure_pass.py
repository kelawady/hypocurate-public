"""Configuration C, the figure pass (Stage A, A9/A11): a saved reading (the frozen text-only reading, or the formula
pass on it) plus values read from the paper's figures. Code decides everything here; the Figure Reader names, reads
labels and can veto (CLAUDE.md rule 2). Nothing in the base reading is changed: each figure value is appended to its
record as a candidate, and code's source priority (stated > calculated > figure > figure_by_eye) decides later.

For each data plot and velocity trace the locator finds (`figures.locate`):

- data plots (`figures.plots.read_plot`): each marker of the paper's own series, matched to a record only by the
  owner's rules (`plots.match_markers`: a printed sample ID, a printed label equal to one record's stated quantity, or
  its x value within the window; else unmatched and counted). The y value is a figure value of the field the y axis
  shows; the x value too when the marker was matched by its label (matched by x, the x value is the stated one).
  Candidate records are narrowed to the material a series' legend names when it names one (`MATERIAL_POOL`, shown
  in the freeze report for the owner's decision).
- velocity traces (`figures.traces.read_traces`): each trace matched by its printed label (a sample ID, or the
  quantity the labels state); its pullback velocity a figure value when code's measurement is used, the Figure
  Reader's by-eye pullback tagged `figure_by_eye` when the measurement failed or was vetoed (never merged), and no
  value when the trace shows no rise after its minimum. From a used pullback and unloading slope, with the record's
  stated density and bulk sound speed, the named formulas `spall_acoustic` and `strain_rate_from_unloading`
  (`formulas.LIBRARY`) give a spall strength and a strain rate, kept apart under the tag "figure_plain_formula"
  (`PLAIN_FORMULA_TAG`), never a record candidate (owner, 2026-11-27).

Every figure value that has a stated (or calculated) value of the same field on its record is compared with it: both
values and the gap are recorded, and a gap above the profile's scoring tolerance is a disagreement (owner,
2026-11-27: the stated value still wins by the source priority; the count goes in A11).
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Mapping

from hypocurate.reader import formulas as F
from hypocurate.reader import records as R
from hypocurate.reader.client import ReaderClient
from hypocurate.reader.figures import locate as LOC
from hypocurate.reader.figures import plots as L
from hypocurate.reader.figures import traces as TR
from hypocurate.scoring.profile_score import material_key

CONFIGURATION = "text_formulas_figures"
MATERIAL_POOL = True     # a series whose legend names a material is matched among that material's records only
TEXT_TAGS = ("stated", "calculated")
TRACE_FORMULAS = {"spall_pullback_velocity": "spall_acoustic", "unloading_slope": "strain_rate_from_unloading"}
# Formulas from figure inputs never give a record candidate (owner, 2026-11-27, freeze report decision 3): on the
# development papers the plain acoustic form from a figure pullback read 10-30% below several papers' stated spall
# strengths (their own corrected or two-speed forms) and strain rates were 0.64-1.21 of the stated. They are computed
# anyway and kept apart, under PLAIN_FORMULA_TAG, in `FigureResult.plain_formula`: not a tag the profile's source
# priority or the locked plan admits, never among a record's values, so never in the primary set or any sensitivity set.
PLAIN_FORMULA_TAG = "figure_plain_formula"


@dataclass
class FigureResult:
    paper_id: str
    configuration: str
    records: list
    figures: list = field(default_factory=list)        # per figure: what was found, matched, unmatched
    comparisons: list = field(default_factory=list)    # figure value against the stated value of the same field
    plain_formula: list = field(default_factory=list)  # derived from figure inputs; never a record candidate
    cost: float = 0.0
    located: list = field(default_factory=list)

    def as_dict(self) -> dict:
        return {"paper_id": self.paper_id, "configuration": self.configuration,
                "records": [r.as_dict() for r in self.records], "figures": self.figures,
                "comparisons": self.comparisons, "plain_formula": self.plain_formula, "cost": f"{self.cost:.6f}",
                "located": self.located}


def text_values(record: R.CheckedRecord) -> dict:
    """{field: value} of the record's verified stated and calculated values (the first of each field)."""
    out: dict = {}
    for v in record.values:
        if v.status == "verified" and v.tag in TEXT_TAGS and v.value is not None and v.field not in out:
            out[v.field] = v.value
    return out


def _value(field_name: str, value: float, tag: str, figure: str, page: int, measurement: dict,
           fields: Mapping) -> R.CheckedValue:
    raw = {"field": field_name, "text": f"{value:.10g}", "unit": fields[field_name]["unit"], "tag": tag, "page": page,
           "location": figure, "quote": None, "figure": figure, "measurement": measurement}
    return R.check_value(raw, fields, (tag,), R.PaperText([]))


def compare(record: R.CheckedRecord, added: R.CheckedValue, tolerance: float) -> dict | None:
    """The figure value against the record's stated (or calculated) value of the same field, or None."""
    stated = text_values(record).get(added.field)
    if stated is None or added.value is None:
        return None
    gap = abs(added.value - stated)
    rel = gap / abs(stated) if stated else None
    return {"record": record.index, "field": added.field, "figure": added.figure, "tag": added.tag,
            "figure_value": added.value, "stated_value": stated, "gap": gap, "relative_gap": rel,
            "disagrees": rel is None or rel > tolerance}


def _pool(records: list, series_name: str) -> tuple[list, bool]:
    """The candidate records for a series: (id, {field: value}, sample ID) of those whose material the series' name
    shares a word with, when `MATERIAL_POOL` and any does; else all."""
    every = [(r.index, text_values(r), r.label) for r in records]
    if not MATERIAL_POOL:
        return every, False
    words = set(material_key(series_name).split())
    mats = {r.index: next((v.text for v in r.values if v.field == "material" and v.status == "verified"), "")
            for r in records}
    narrowed = [e for e in every if words & set(material_key(mats[e[0]]).split())]
    return (narrowed, True) if narrowed else (every, False)


def _field_span(reading, axis: str, f_name: str, title: str, rules: Mapping) -> dict:
    """The axis's range across the frame, in the field's unit (a log axis: in decades, `log` true)."""
    a = reading.axes[axis]
    x0, x1, y0, y1 = reading.frame
    lo, hi = (x0, x1) if axis == "x" else (y1, y0)
    if a["log"]:
        return {"range": abs(a["b"] * (hi - lo)), "log": True}
    v0, v1 = a["a"] + a["b"] * lo, a["a"] + a["b"] * hi
    return {"range": abs(L.to_field_unit(v1, f_name, title, rules) - L.to_field_unit(v0, f_name, title, rules)),
            "log": False}


def plot_values(reading: L.PlotReading, page: int, records: list, profile: Mapping, rules: Mapping) -> tuple[list, dict]:
    """[(record index, CheckedValue)] and the figure's counts."""
    fields = {f["name"]: f for f in profile["fields"]}
    counts = {"kind": "data_plot", "status": reading.status, "expected": reading.expected_markers,
              "found": reading.found_markers, "matched": {}, "unmatched": 0, "other_source": 0, "values": 0}
    out: list = []
    if reading.status != "read":
        return out, counts
    xt = reading.axes["x"]["title"]
    xf = L.axis_field(xt, rules)
    for s in reading.series:
        if not s["from_this_paper"]:
            counts["other_source"] += len(s["points"])
            continue
        yt = reading.axes[s["axis"]]["title"]
        yf = L.axis_field(yt, rules)
        pool, narrowed = _pool(records, s["name"])
        pts = [{**q, "x": L.to_field_unit(q["x"], xf, xt, rules) if xf else q["x"],
                "x2": L.to_field_unit(q["x2"], xf, xt, rules) if xf and q["x2"] is not None else q["x2"]}
               for q in s["points"]]
        lab = next((L.label_field(q["label"], rules) for q in pts if q.get("label")
                    and L.label_field(q["label"], rules)), None)
        matches = L.match_markers(pts, pool, xf, lab, L.axis_range(reading, "x"), reading.axes["x"]["log"])
        for q, m in zip(pts, matches):
            if m is None:
                counts["unmatched"] += 1
                continue
            rid, how = m
            counts["matched"][how] = counts["matched"].get(how, 0) + 1
            meas = {"kind": "data_plot", "series": s["name"], "marker": q["n"], "match": how,
                    "material_pool": narrowed, "pixel": [q["col"], q["row"]],
                    "second_reading": [q["x2"], q["y2"]], "axis_range": {"x": L.axis_range(reading, "x"),
                                                                         "y": L.axis_range(reading, s["axis"])}}
            wanted = [(yf, L.to_field_unit(q["y"], yf, yt, rules) if yf else None, s["axis"], yt)]
            if how != "x":
                wanted.append((xf, q["x"], "x", xt))
            for f_name, val, axis, title in wanted:
                if f_name and f_name in fields and val is not None:
                    span = _field_span(reading, axis, f_name, title, rules)
                    out.append((rid, _value(f_name, val, "figure", reading.name, page, {**meas, "field_axis_range": span},
                                            fields)))
                    counts["values"] += 1
    return out, counts


def _trace_record(t: Mapping, label_quantity: str, records: list, rules: Mapping) -> tuple | None:
    """A trace's record by its printed label: a sample ID, else the quantity the labels state (the owner's rules)."""
    every = [(r.index, text_values(r), r.label) for r in records]
    qf = L.axis_field(label_quantity, rules) if label_quantity else None
    pt = {"x": 0.0, "x2": None, "label": t["label"]}
    m = L.match_markers([pt], every, None, None, 1.0, False)[0]
    if m is None and qf:
        from hypocurate.reader import values as V

        parsed = V.parse(t["label"])
        if parsed is not None:
            val = L.to_field_unit(parsed.value, qf, label_quantity, rules)
            cands = [e[0] for e in every if e[1].get(qf) is not None and abs(e[1][qf] - val) <= 0.01 * abs(e[1][qf])]
            m = (cands[0], "label") if len(cands) == 1 else None
    return m


def trace_values(reading: TR.TraceReading, page: int, records: list, profile: Mapping,
                 rules: Mapping) -> tuple[list, dict, list]:
    fields = {f["name"]: f for f in profile["fields"]}
    allowed = set(profile.get("reading", {}).get("formulas", []))
    counts = {"kind": "velocity_trace", "status": reading.status, "expected": reading.expected, "found": reading.found,
              "matched": {}, "unmatched": 0, "other_source": 0, "values": 0, "use": {}, "vetoed": 0, "flagged": 0}
    out: list = []
    plain: list = []
    if reading.status != "read":
        return out, counts, plain
    yt = reading.axes["y"]["title"]
    unit = L.to_field_unit(1.0, "spall_pullback_velocity", yt, rules)   # the y axis's unit in m/s
    by_index = {r.index: r for r in records}
    for t in reading.traces:
        counts["use"][t["use"]] = counts["use"].get(t["use"], 0) + 1
        counts["vetoed"] += int(not t.get("inspection", {}).get("follows", True))
        counts["flagged"] += int(bool((t.get("cross_check") or {}).get("flagged")))
        if not t["from_this_paper"]:
            counts["other_source"] += 1
            continue
        m = _trace_record(t, reading.label_quantity, records, rules)
        if m is None:
            counts["unmatched"] += 1
            continue
        rid, how = m
        counts["matched"][how] = counts["matched"].get(how, 0) + 1
        meas = {"kind": "velocity_trace", "trace": t["label"], "match": how, "method": t["method"],
                "field_axis_range": _field_span(reading, "y", "spall_pullback_velocity", yt, rules),
                "hidden_points": t["hidden"], "points": t["n_points"], "inspection": t.get("inspection"),
                "cross_check": t.get("cross_check"), "use": t["use"]}
        if t["use"] == "measured":
            f = t["features"]
            got = {"spall_pullback_velocity": f["pullback"] * unit,
                   "unloading_slope": None if f["unloading_slope"] is None else f["unloading_slope"] * unit}
            meas = {**meas, "unloading_slope_m_s_per_us": got["unloading_slope"], "recovery_m_s": f["recovery"] * unit}
            tag = "figure"
        elif t["use"] == "by_eye":
            got, tag = {"spall_pullback_velocity": t["by_eye"]["pullback"] * unit, "unloading_slope": None}, \
                "figure_by_eye"
        else:
            continue
        if got["spall_pullback_velocity"] is not None:
            out.append((rid, _value("spall_pullback_velocity", got["spall_pullback_velocity"], tag, reading.name, page,
                                    meas, fields)))
            counts["values"] += 1
        stated = text_values(by_index[rid])
        for inp, name in TRACE_FORMULAS.items():
            if got.get(inp) is None or name not in allowed:
                continue
            formula = F.LIBRARY[name]
            needed = [i.name for i in formula.inputs if not i.optional and i.name != inp]
            if not all(stated.get(n) is not None for n in needed):
                continue
            inputs = {n: stated[n] for n in needed}
            inputs[inp] = got[inp]
            if any(i.field and i.name in inputs and fields.get(i.field, {}).get("unit") != i.unit
                   for i in formula.inputs):
                continue   # stated values are in the profile's units; a formula wanting other units is not used here
            try:
                result = formula.compute(inputs)
            except (ValueError, ZeroDivisionError, KeyError):
                continue
            for out_name, f_name in formula.outputs.items():
                plain.append({"record": rid, "field": f_name, "value": result[out_name], "unit": fields[f_name]["unit"],
                              "tag": PLAIN_FORMULA_TAG, "input_tag": tag, "figure": reading.name, "page": page,
                              "formula": name, "inputs": inputs, "stated_value": stated.get(f_name),
                              "measurement": meas})
                counts["plain_formula"] = counts.get("plain_formula", 0) + 1
    return out, counts, plain


def figure_pass(pdf: Path, paper_id: str, profile: Mapping, client: ReaderClient, base: Mapping, scratch: Path,
                located: list | None = None) -> FigureResult:
    """Configuration C on one paper. `base`: a saved reading (its records are kept as they are). `located`: the
    locator's output when it was already run (it is run here otherwise)."""
    rules = L.figure_rules(profile)
    records = R.from_saved(base["records"])
    cost = 0.0
    if located is None:
        located, cost = LOC.locate_figures(pdf, paper_id, profile["profile"], client, scratch)
    tolerance = profile["scoring"]["tolerance_relative"]
    by_index = {r.index: r for r in records}
    result = FigureResult(paper_id, CONFIGURATION, records, located=located)
    for fig in located:
        crop = L.Crop(fig["name"], pdf, fig["page"], fig["bbox_pt"], scratch)
        try:
            if fig["kind"] == "data_plot":
                reading = L.read_plot(crop, client, paper_id, profile["profile"])
                values, counts = plot_values(reading, fig["page"], records, profile, rules)
            else:
                reading = TR.read_traces(crop, client, paper_id, profile["profile"])
                values, counts, plain = trace_values(reading, fig["page"], records, profile, rules)
                result.plain_formula.extend(plain)
            cost += reading.cost
        except Exception as e:  # a figure that breaks the code is recorded as a failure, not fixed and re-read
            result.figures.append({"name": fig["name"], "kind": fig["kind"], "status": "error",
                                   "detail": f"{type(e).__name__}: {e}"[:300]})
            continue
        result.figures.append({"name": fig["name"], **counts, "detail": getattr(reading, "detail", "")})
        for rid, v in values:
            by_index[rid].values.append(v)
            c = compare(by_index[rid], v, tolerance)
            if c is not None:
                result.comparisons.append(c)
    result.cost = cost
    return result


def save(result: FigureResult, directory: Path) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{result.paper_id}_{CONFIGURATION}.json"
    path.write_text(json.dumps(result.as_dict(), indent=1, default=str), encoding="utf-8")
    return path


__all__ = ["figure_pass", "save", "FigureResult", "compare", "plot_values", "trace_values", "asdict"]
