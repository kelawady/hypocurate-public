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
    # code's measurement follows the trace and agrees: its steepest unloading slope is the one derived from
    assert du["measurement"]["unloading_slope"] == pytest.approx(595.0)
    assert du["measurement"]["unloading_from"] == "pixel measurement, steepest"
    # no pixel measurement: the reading's average from the peak to the pullback minimum
    nm = new.values[0]["measurement"]
    assert (nm["unloading_velocity_drop"], nm["unloading_duration"]) == (pytest.approx(190.0), pytest.approx(0.6))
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
    assert sr_alt and sr_alt[0].value == pytest.approx(595.0 * 1e6 / (2 * 5380))
    assert new.used["strain_rate"].value == pytest.approx(190 / 0.6 * 1e6 / (2 * 5380))
    # owner, 2026-11-28 (decision 4 after round 1): the average slope is labelled; the steepest slope is not
    assert V2.AVERAGE_SLOPE in new.used["strain_rate"].labels
    assert V2.AVERAGE_SLOPE not in sr_alt[0].labels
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


def test_a_label_printing_an_id_and_a_quantity_matches_only_the_one_record_both_identify():
    every = [(0, {"impact_velocity": 610.0}, "VA0-610"), (1, {"impact_velocity": 610.0}, "VA0.6-610"),
             (2, {"impact_velocity": 470.0}, "VA0-470"), (3, {"impact_velocity": 610.0}, "VA5.5-610")]
    assert FP2.label_parts("VA0 - 610 m/s", every, RULES) == (0, "label_parts")
    assert FP2.label_parts("VA0.6 - 610 m/s", every, RULES) == (1, "label_parts")
    assert FP2.label_parts("610 m/s", every, RULES) is None                 # three records: never by guess
    assert FP2.label_parts("VA0", every, RULES) is None                     # two records
    assert FP2.label_parts("Ref. 8 - 644 m/s", every, RULES) is None        # none
    assert FP2.label_parts("0% pre-strain", every, RULES) is None           # prints neither
    # through the trace rules: Stage A's two steps first, then this one
    assert FP2.trace_record("VA5.5 - 610 m/s", "impact velocity, m/s", every, RULES) == (3, "label_parts")


def test_a_time_axis_in_nanoseconds_is_read_as_such():
    assert FP2.time_factor("Time (ns)") == 1e-3 and FP2.time_factor("t, µs") == 1.0 and FP2.time_factor("Time (ms)") == 1e3
    r = trace_reading(trace("500 m/s", EYE))
    r["axes"]["x"]["title"] = "Time (ns)"
    eye_ns = {**EYE, "t_peak": 800.0, "t_minimum": 1400.0}
    r["traces"][0]["by_eye"] = eye_ns
    items, _ = FP2.trace_items(r, 3, RECS, PROFILE, RULES)
    assert items[0].values[0]["measurement"]["unloading_duration"] == pytest.approx(0.6)      # 600 ns


def test_the_strain_rate_comes_from_the_trace_even_when_a_stated_pullback_is_used():
    rows = [(0, "Shot A", BASE[0][2] + [raw("spall_pullback_velocity", "191", "m/s", "x")], [])]
    recs = V2.assemble_all(rows, PROFILE, LOC)
    items, _ = FP2.trace_items(trace_reading(trace("391 m/s", EYE, FEATS)), 3, recs, PROFILE, RULES)
    after = V2.assemble_all(V2.with_figures(rows, items), PROFILE, LOC)[0]
    assert after.used["spall_pullback_velocity"].tag == "stated"
    assert any(v.formula == "strain_rate_from_unloading" for v in after.values if v.field == "strain_rate")


def test_a_value_derived_from_a_figure_reading_never_outranks_the_paper_s_own_plotted_value():
    # the paper plots its own strain rate for the shot; code derives another from the trace: the plotted one is used
    items, _ = FP2.trace_items(trace_reading(trace("500 m/s", EYE)), 3, RECS, PROFILE, RULES)
    rows = V2.with_figures(BASE, items)
    i, label, raws, seen = rows[-1]
    plotted = {"field": "strain_rate", "text": "2.0e5", "unit": "s⁻¹", "tag": "figure", "page": 5,
               "location": "figure PaperX_fig6", "quote": None, "figure": "PaperX_fig6",
               "measurement": {"kind": "data_plot"}, "labels": [FP2.POSSIBLE_DUPLICATE]}
    rec = V2.assemble(i, label, raws + [plotted], PROFILE, LOC, seen)
    sr = rec.used["strain_rate"]
    assert sr.tag == "figure" and sr.formula is None and sr.value == pytest.approx(2.0e5)
    derived = [v for v in rec.values if v.formula == "strain_rate_from_unloading"][0]
    assert derived.tag == "figure" and V2.ALTERNATE in derived.labels       # ranks with its figure input


def test_derived_tags_follow_the_weakest_input():
    mk = lambda tag: V2.Value2("x", "1", "", tag, None, "", None, None, value=1.0)   # noqa: E731
    assert V2.derived_tag([mk("stated"), mk("stated")]) == "calculated"
    assert V2.derived_tag([mk("stated"), mk("figure")]) == "figure"
    assert V2.derived_tag([mk("figure_by_eye"), mk("stated")]) == "figure_by_eye"
    assert V2.derived_tag([mk("stated"), mk(V2.REFERENCE_TAG)]) == V2.REFERENCE_TAG


def test_formula_pass_values_are_labelled_derived_with_their_method():
    calc = {"field": "spall_strength", "text": "6.8", "unit": "GPa", "tag": "calculated", "page": None,
            "location": "formula pass", "quote": None, "figure": None,
            "measurement": {"calculation": "calc-1", "formula": "spall_acoustic_corrected", "inputs": []}}
    v = V2.check(calc, PROFILE, LOC)
    assert {V2.DERIVED, V2.METHOD_CORRECTED} <= set(v.labels) and v.formula == "spall_acoustic_corrected"
    v = V2.check({**calc, "measurement": {"formula": "spall_acoustic"}}, PROFILE, LOC)
    assert v.labels == [V2.DERIVED]


def test_within_one_tag_the_reported_value_wins_over_the_derived_one():
    plotted = V2.Value2("strain_rate", "2.0e5", "s⁻¹", "figure", 5, "fig 6", None, "fig6", value=2.0e5,
                        measurement={"kind": "data_plot"})
    derived = V2.Value2("strain_rate", "5.5e4", "s⁻¹", "figure", None, "derived", None, None, value=5.5e4,
                        labels=[V2.DERIVED], formula="strain_rate_from_unloading")
    assert V2.choose([derived, plotted], PROFILE)["strain_rate"] is plotted
    assert V2.ALTERNATE in derived.labels and V2.CONFLICT not in plotted.labels


def test_an_axis_naming_two_quantities_gives_a_field_only_through_the_legend():
    # Paper 12's fig. 5a (owner, 2026-11-28): "stress at HEL σHEL and spall strength σsp, GPa"
    title = "stress at HEL σHEL and spall strength σsp, GPa"
    assert {"spall_strength", "longitudinal_stress_hel"} <= FP2.axis_fields(title, RULES)   # ("σh" also: peak stress)
    assert FP2.series_field(title, "12.1 GPa", RULES) == (None, "axis names several quantities")
    assert FP2.series_field(title, "σHEL (filled)", RULES)[0] is None            # names HEL and, by "σh", peak stress
    assert FP2.series_field(title, "spall strength (triangles)", RULES) == ("spall_strength", "legend")
    assert FP2.series_field("Spall strength (GPa)", "anything", RULES) == ("spall_strength", "axis")
    reading = {"name": "PaperX_fig5a", "status": "by_eye", "frame": [],
               "axes": {"x": {"title": "strain rate, s^-1", "log": False}, "y": {"title": title, "log": False}},
               "series": [{"name": "12.1 GPa", "from_this_paper": True, "axis": "y",
                           "points": [{"n": 1, "x": 3e6, "y": 4.3, "label": None}]},
                          {"name": "spall strength (triangles)", "from_this_paper": True, "axis": "y",
                           "points": [{"n": 1, "x": 7e6, "y": 2.4, "label": None}]}]}
    items, counts = FP2.plot_items(reading, 5, RECS, PROFILE, RULES, by_eye=True)
    assert counts["no_field"] == 1
    assert sorted(v["field"] for it in items for v in it.values) == ["spall_strength", "strain_rate"]
    assert [float(v["text"]) for it in items for v in it.values if v["field"] == "spall_strength"] == [2.4]


def test_labels_match_by_their_words_too_paper_10():
    # owner, 2026-11-28 (decision 7 after round 1): Paper 10's traces "1st H-charged" against records "H-charged, 1st"
    every = [(0, {}, "H-free, 1st"), (1, {}, "H-charged, 1st"), (2, {}, "H-free, 2nd"), (3, {}, "H-charged, 2nd")]
    assert FP2.label_parts("1st H-charged", every, RULES) == (1, "label_parts")
    assert FP2.label_parts("2nd H-free", every, RULES) == (2, "label_parts")
    assert FP2.label_parts("1st", every, RULES) is None                 # two records
    assert FP2.label_parts("1st H-charged sample", every, RULES) is None  # a word no record label carries
