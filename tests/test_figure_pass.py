"""The figure pass (hypocurate/reader/figure_pass.py; Stage A, configuration C) on made-up readings: figure values
appended as candidates with their measurement record, matched only by the owner's rules, the by-eye fallback under
its own tag, no value without a recovery, figure-input formulas, and every comparison with a stated value recorded.
No model call."""
import pytest

from hypocurate import profiles as P
from hypocurate.reader import figure_pass as FP
from hypocurate.reader import records as R
from hypocurate.reader.figures import plots as L
from hypocurate.reader.figures import traces as TR

PROFILE = P.load("spall_strength")
RULES = L.figure_rules(PROFILE)


def stated(field, value, unit):
    return R.CheckedValue(field=field, text=str(value), unit=unit, tag="stated", page=1, location="Table 1",
                          quote=str(value), figure=None, status="verified", value=value)


def record(index, label, **values):
    units = {f["name"]: f["unit"] for f in PROFILE["fields"]}
    return R.CheckedRecord(index, label, [stated(k, v, units[k]) for k, v in values.items()])


def trace(label, use, pullback=300.0, slope=1000.0, eye=None, follows=True):
    feats = {"pullback": pullback, "unloading_slope": slope, "recovery": 0.8 * pullback,
             "recovers_after_minimum": use != "no_recovery"}
    return {"label": label, "from_this_paper": True, "rgb": [0, 0, 0], "style": "solid", "n_points": 900,
            "method": "anchor, solid followed", "hidden": 0, "anchor": None,
            "features": None if use == "by_eye" and not follows is False else feats, "by_eye": eye,
            "cross_check": None, "inspection": {"follows": follows, "problem": ""}, "use": use, "pixels": []}


def reading(traces, label_quantity="sample name"):
    axes = {"x": {"a": 0.0, "b": 0.01, "log": False, "title": "time (µs)"},
            "y": {"a": 0.8, "b": -0.002, "log": False, "title": "velocity (km/s)"}}   # 0.8 km/s at row 0, 0 at 400
    return TR.TraceReading("P_fig4", "read", "", axes, label_quantity, traces, len(traces), len(traces),
                           [0, 300, 0, 400], 0.0)


def test_by_default_a_trace_gives_its_pullback_only():
    recs = [record(0, "FY16-47", initial_density=7.85, bulk_sound_speed=4570.0)]
    vals, _ = FP.trace_values(reading([trace("FY16-47", "measured", pullback=0.301, slope=1.0)]), 5, recs, PROFILE,
                              RULES)
    assert [v.field for _, v in vals] == ["spall_pullback_velocity"]
    assert vals[0][1].measurement["unloading_slope_m_s_per_us"] == pytest.approx(1000.0)


def test_a_measured_trace_gives_its_pullback_and_the_formulas_from_it(monkeypatch):
    monkeypatch.setattr(FP, "FIGURE_FORMULAS", True)
    recs = [record(0, "FY16-47", initial_density=7.85, bulk_sound_speed=4570.0, spall_pullback_velocity=298.0,
                   spall_strength=5.5)]
    vals, counts = FP.trace_values(reading([trace("FY16-47", "measured", pullback=0.301, slope=1.0)]), 5, recs,
                                   PROFILE, RULES)
    got = {v.field: v for _, v in vals}
    assert counts["matched"] == {"sample_label": 1} and counts["values"] == 3
    assert got["spall_pullback_velocity"].value == pytest.approx(301.0)            # km/s on the axis -> m/s
    assert got["spall_pullback_velocity"].tag == "figure" and got["spall_pullback_velocity"].status == "verified"
    assert got["spall_pullback_velocity"].measurement["match"] == "sample_label"
    assert got["spall_strength"].value == pytest.approx(0.5 * 7850 * 4570 * 301.0 * 1e-9)
    assert got["spall_strength"].measurement["formula"] == "spall_acoustic"
    assert got["strain_rate"].value == pytest.approx(1000.0 * 1e6 / (2 * 4570))     # 1 km/s per µs
    assert {v.figure for _, v in vals} == {"P_fig4"}
    assert got["spall_pullback_velocity"].measurement["field_axis_range"] == {"range": pytest.approx(800.0),
                                                                               "log": False}


def test_by_eye_is_its_own_tag_and_no_recovery_gives_no_value():
    recs = [record(0, "A", spall_pullback_velocity=300.0), record(1, "B", spall_pullback_velocity=300.0)]
    eye = {"peak": 0.7, "minimum": 0.4, "pullback": 0.3, "t_peak": 0.1, "t_minimum": 0.4}
    vals, counts = FP.trace_values(reading([trace("A", "by_eye", eye=eye, follows=False),
                                            trace("B", "no_recovery")]), 5, recs, PROFILE, RULES)
    assert [(rid, v.tag, v.value) for rid, v in vals] == [(0, "figure_by_eye", pytest.approx(300.0))]
    assert counts["use"] == {"by_eye": 1, "no_recovery": 1} and counts["vetoed"] == 1


def test_a_trace_matching_no_record_or_two_is_unmatched():
    recs = [record(0, "A"), record(1, "B")]
    vals, counts = FP.trace_values(reading([trace("C", "measured")]), 5, recs, PROFILE, RULES)
    assert vals == [] and counts["unmatched"] == 1
    recs = [record(0, "x", impact_velocity=500.0), record(1, "y", impact_velocity=500.0)]
    vals, counts = FP.trace_values(reading([trace("500 m/s", "measured")], "impact velocity, m/s"), 5, recs, PROFILE,
                                   RULES)
    assert vals == [] and counts["unmatched"] == 1


def test_a_trace_matches_by_its_labelled_quantity():
    recs = [record(0, "x", impact_velocity=500.0), record(1, "y", impact_velocity=700.0)]
    vals, counts = FP.trace_values(reading([trace("700 m/s", "measured")], "impact velocity, m/s"), 5, recs, PROFILE,
                                   RULES)
    assert counts["matched"] == {"label": 1} and {rid for rid, _ in vals} == {1}


def test_every_comparison_is_kept_with_both_values_and_the_gap():
    rec = record(0, "A", spall_pullback_velocity=95.0)
    v = FP._value("spall_pullback_velocity", 126.5, "figure", "P3_fig6", 5, {"kind": "velocity_trace"},
                  {f["name"]: f for f in PROFILE["fields"]})
    c = FP.compare(rec, v, 0.02)
    assert c["figure_value"] == pytest.approx(126.5) and c["stated_value"] == 95.0
    assert c["gap"] == pytest.approx(31.5) and c["disagrees"] is True
    close = FP._value("spall_pullback_velocity", 95.5, "figure", "P3_fig6", 5, {"kind": "velocity_trace"},
                      {f["name"]: f for f in PROFILE["fields"]})
    assert FP.compare(rec, close, 0.02)["disagrees"] is False
    assert FP.compare(record(1, "B"), v, 0.02) is None


def test_a_figure_value_without_its_measurement_record_is_refused():
    v = FP._value("spall_pullback_velocity", 120.0, "figure", "P_fig4", 5, None,
                  {f["name"]: f for f in PROFILE["fields"]})
    assert v.status == "missing_figure"


def test_a_stated_value_still_wins_by_the_source_priority():
    rec = record(0, "A", spall_pullback_velocity=95.0)
    rec.values.append(FP._value("spall_pullback_velocity", 126.5, "figure", "f", 5, {"kind": "velocity_trace"},
                                {f["name"]: f for f in PROFILE["fields"]}))
    chosen = R.chosen(rec, PROFILE)["spall_pullback_velocity"]
    assert chosen["status"] == "used" and chosen["value"].tag == "stated" and chosen["candidates"] == 2


def test_plot_markers_are_matched_by_the_owner_s_rules_and_counted():
    recs = [record(0, "s1", strain_rate=1.0e5, spall_strength=2.0), record(1, "s2", strain_rate=3.0e5)]
    pts = [{"n": 1, "col": 10, "row": 10, "x": 1.0e5, "y": 2.1, "label": None, "x2": 1.0e5, "y2": 2.1},
           {"n": 2, "col": 20, "row": 20, "x": 2.0e5, "y": 2.5, "label": None, "x2": 2.0e5, "y2": 2.5}]
    rd = L.PlotReading("P_fig5", "read", "", {"x": {"a": 4.0, "b": 0.01, "log": True, "title": "strain rate (s-1)"},
                                              "y": {"a": 0.0, "b": 0.01, "log": False, "title": "spall strength (GPa)"}},
                       [{"name": "this work", "from_this_paper": True, "axis": "y", "marker": "o", "points": pts},
                        {"name": "Smith 2010", "from_this_paper": False, "axis": "y", "marker": "s",
                         "points": pts[:1]}], 3, 3, [0, 200, 0, 300], 0.0)
    vals, counts = FP.plot_values(rd, 4, recs, PROFILE, RULES)
    assert counts["matched"] == {"x": 1} and counts["unmatched"] == 1 and counts["other_source"] == 1
    assert [(rid, v.field, v.value) for rid, v in vals] == [(0, "spall_strength", pytest.approx(2.1))]
