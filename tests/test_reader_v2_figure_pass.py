"""Reader version 2, figures (owner, 2026-11-28, fix 5): traces read by vision first with the pixel measurement as the
cross-check; figures code cannot calibrate read by eye; a figure point completes a record only when it matches exactly
one, else it becomes a new record labelled "possible duplicate" carrying its material's series values; a strain rate
derived from a trace's unloading. Made-up readings and text. No model call."""
import pytest

from hypocurate import profiles as P
from hypocurate.reader import records as R
from hypocurate.reader.figures import plots as L
from hypocurate.reader.v2 import by_eye as BE
from hypocurate.reader.v2 import figure_pass as FP2
from hypocurate.reader.v2 import quotes as Q
from hypocurate.reader.v2 import records as V2
from tests.test_profiles import DIRECTION

PROFILE = P.load("spall_strength_v2")
RULES = L.figure_rules(PROFILE)
TEXT = ("Aluminium AD1 was tested. Density 2.71 g/cm3, bulk sound speed 5380 m/s, for all shots. Shot A: impact "
        "velocity 391 m/s, strain rate 1.0×10^5 s−1. Shot B: impact velocity 620 m/s, strain rate 3.0×10^5 s−1.")
LOC = Q.Located(R.PaperText([{"page": 1, "text": TEXT}]))


def raw(field, text, unit, quote, labels=()):
    return {"field": field, "text": text, "unit": unit, "tag": "stated", "page": 1, "location": "p. 1",
            "quote": quote, "figure": None, "labels": list(labels)}


SERIES = [raw("material", "aluminium AD1", "", "Aluminium AD1 was tested", ["series value"]),
          raw("initial_density", "2.71", "g/cm³", "Density 2.71 g/cm3", ["series value"]),
          raw("bulk_sound_speed", "5380", "m/s", "bulk sound speed 5380 m/s", ["series value"])]
BASE = [(0, "Shot A", SERIES + [raw("impact_velocity", "391", "m/s", "impact velocity 391 m/s"),
                                raw("strain_rate", "1.0×10^5", "s⁻¹", "strain rate 1.0×10^5 s−1")], []),
        (1, "Shot B", SERIES + [raw("impact_velocity", "620", "m/s", "impact velocity 620 m/s"),
                                raw("strain_rate", "3.0×10^5", "s⁻¹", "strain rate 3.0×10^5 s−1")], [])]
RECS = V2.assemble_all(BASE, PROFILE, LOC)


def trace(label, eye, feats=None, follows=True):
    return {"label": label, "from_this_paper": True, "features": feats, "by_eye": eye,
            "inspection": {"follows": follows, "problem": ""} if feats else None}


EYE = {"peak": 390.0, "t_peak": 0.8, "minimum": 200.0, "t_minimum": 1.4, "pullback": 190.0}
FEATS = {"peak": 389.0, "t_peak": 0.91, "minimum": 198.0, "t_minimum": 1.41, "pullback": 191.0, "recovery": 160.0,
         "recovers_after_minimum": True, "unloading_slope": 595.0}


def test_trace_choice_vision_first_pixel_as_cross_check():
    assert FP2.trace_choice(trace("a", EYE, FEATS), 600.0, 0.05)[:3:2] == ("vision", [])
    far = {**FEATS, "minimum": 150.0}                                # 48 m/s apart on a 600 m/s axis: > 5%
    use, got, labels = FP2.trace_choice(trace("a", EYE, far), 600.0, 0.05)
    assert (use, got, labels) == ("vision", EYE, [FP2.CROSS_CHECK])
    flat = {**FEATS, "recovers_after_minimum": False}                # code: no rise after the minimum, and they agree
    assert FP2.trace_choice(trace("a", EYE, flat), 600.0, 0.05)[0] == "no_recovery"
    assert FP2.trace_choice(trace("a", None, FEATS), 600.0, 0.05)[:2] == ("measured", FEATS)
    assert FP2.trace_choice(trace("a", None, FEATS, follows=False), 600.0, 0.05)[0] == "none"   # vetoed, no vision
    assert FP2.trace_choice(trace("a", EYE, FEATS, follows=False), 600.0, 0.05)[:3:2] == ("vision", [])


def trace_reading(*traces, status="read"):
    return {"name": "PaperX_fig4", "status": status, "label_quantity": "Impact velocity (m/s)",
            "axes": {"x": {"title": "Time (µs)", "a": 0.0, "b": 0.01}, "y": {"title": "Free-surface velocity (m/s)",
                                                                            "a": 600.0, "b": -1.0}},
            "frame": [0, 400, 0, 600], "traces": list(traces)}


def test_a_trace_matching_one_record_completes_it_and_the_others_become_possible_duplicates():
    items, counts = FP2.trace_items(trace_reading(trace("391 m/s", EYE, FEATS), trace("500 m/s", EYE)), 3, RECS,
                                    PROFILE, RULES)
    assert counts["matched"] == 1 and counts["new_records"] == 1
    a, new = items
    assert a.record == 0 and a.how == "label"
    du = a.values[0]
    assert du["field"] == "spall_pullback_velocity" and du["tag"] == "figure" and float(du["text"]) == 190.0
    assert du["labels"] == [FP2.FROM_FIGURE]
    assert du["measurement"]["unloading_velocity_drop"] == pytest.approx(190.0)
    assert du["measurement"]["unloading_duration"] == pytest.approx(0.6)
    assert du["measurement"]["pixel"] == FEATS and du["measurement"]["vision"] == EYE      # both readings kept
    assert new.record is None and [v["field"] for v in new.values] == ["spall_pullback_velocity", "impact_velocity"]
    assert all(FP2.POSSIBLE_DUPLICATE in v["labels"] for v in new.values)


def test_records_with_figures_derive_spall_strength_and_strain_rate_with_inherited_labels():
    items, _ = FP2.trace_items(trace_reading(trace("391 m/s", EYE, FEATS), trace("500 m/s", EYE)), 3, RECS,
                               PROFILE, RULES)
    recs = V2.assemble_all(V2.with_figures(BASE, items), PROFILE, LOC)
    a, new = recs[0], recs[2]
    sp = a.used["spall_strength"]
    assert sp.formula == "spall_acoustic" and sp.value == pytest.approx(0.5 * 2710 * 5380 * 190 * 1e-9)
    assert set(sp.labels) == {V2.DERIVED, FP2.FROM_FIGURE, "series value"}
    assert a.used["strain_rate"].tag == "stated"                       # the stated strain rate wins
    sr_alt = [v for v in a.values if v.field == "strain_rate" and v.formula == "strain_rate_from_unloading"]
    assert sr_alt and sr_alt[0].value == pytest.approx(190 / 0.6 * 1e6 / (2 * 5380))
    # the new record: the material's series values carried, the trace's own values, a derived spall strength and rate
    assert new.label == "PaperX_fig4: 500 m/s"
    assert {"material", "initial_density", "bulk_sound_speed", "spall_pullback_velocity", "impact_velocity",
            "spall_strength", "strain_rate"} <= set(new.used)
    assert all(FP2.POSSIBLE_DUPLICATE in v.labels for v in new.used.values())
    assert new.used["strain_rate"].formula == "strain_rate_from_unloading"
    assert not any(v.field == "impact_velocity" and v.text == "391" for v in new.values)    # nothing per shot copied


def plot_reading(points, status="by_eye", name="AD1"):
    return {"name": "PaperX_fig6", "status": status, "frame": [],
            "axes": {"x": {"title": "Strain rate (s^-1)", "log": True}, "y": {"title": "Spall strength (GPa)",
                                                                          "log": False}},
            "series": [{"name": name, "from_this_paper": True, "axis": "y", "points": points}]}


def test_plot_points_by_eye_match_by_x_or_become_new_records():
    pts = [{"n": 1, "x": 1.0e5, "y": 1.10, "label": None, "x2": None, "y2": None},
           {"n": 2, "x": 7.0e6, "y": 1.60, "label": None, "x2": None, "y2": None}]
    items, counts = FP2.plot_items(plot_reading(pts), 5, RECS, PROFILE, RULES, by_eye=True)
    assert counts["matched"] == 1 and counts["new_records"] == 1
    m, new = items
    assert m.record == 0 and m.how == "x" and [v["field"] for v in m.values] == ["spall_strength"]
    assert m.values[0]["tag"] == "figure_by_eye" and set(m.values[0]["labels"]) == {FP2.BY_EYE, FP2.FROM_FIGURE}
    assert sorted(v["field"] for v in new.values) == ["spall_strength", "strain_rate"]
    assert all({FP2.BY_EYE, FP2.POSSIBLE_DUPLICATE} <= set(v["labels"]) for v in new.values)


def test_a_point_matching_two_records_is_never_assigned_by_guess():
    rec2 = V2.assemble_all([(0, "A", BASE[0][2], []), (1, "A again", BASE[0][2], [])], PROFILE, LOC)
    items, counts = FP2.plot_items(plot_reading([{"n": 1, "x": 1.0e5, "y": 1.1, "label": None}]), 5, rec2,
                                   PROFILE, RULES, by_eye=True)
    assert counts["new_records"] == 1 and items[0].record is None


def test_readings_by_eye_in_the_stage_a_shape():
    t = FP2.trace_reading_by_eye({"x_title": "Time (µs)", "y_title": "Velocity (km/s)", "x_multiplier": 1,
                                  "y_multiplier": 1, "label_quantity": "", "traces": [
                                      {"label": "s1", "from_this_paper": True, "peak": 0.4, "t_peak": 1.0,
                                       "minimum": 0.25, "t_minimum": 1.5, "recovers": True}]}, "f")
    assert t["status"] == "by_eye" and t["traces"][0]["by_eye"]["pullback"] == pytest.approx(0.15)
    items, _ = FP2.trace_items(t, 1, RECS, PROFILE, RULES, by_eye=True)
    assert float(items[0].values[0]["text"]) == pytest.approx(150.0)              # km/s to m/s
    assert items[0].values[0]["tag"] == "figure_by_eye"
    assert set(items[0].values[0]["labels"]) == {FP2.BY_EYE, FP2.POSSIBLE_DUPLICATE}
    p = FP2.plot_reading_by_eye({"x_title": "x", "y_title": "y", "y2_title": "", "x_multiplier": 1e4,
                                 "y_multiplier": 1, "y2_multiplier": 1, "x_log": False, "y_log": False,
                                 "series": [{"name": "s", "from_this_paper": True, "axis": "right",
                                             "points": [{"x": 2, "y": 3, "label": None}]}]}, "g")
    assert p["series"][0]["axis"] == "y" and p["series"][0]["points"][0]["x"] == 2e4   # no right axis printed


def test_the_by_eye_requests_do_not_state_a_claim_or_direction():
    assert DIRECTION.findall(BE.TRACES_ASK + BE.PLOT_ASK) == []
