"""The plot reader's mapping and matching (hypocurate/reader/figures/plots.py; Stage A, A9): axis titles to profile
fields, units, and the owner's matching rule (2026-11-27): a marker is assigned to a record only through a quantity
the paper states for that record (its printed label, or its x value within the reading's window), never by guess."""
import pytest

from hypocurate import profiles as P
from hypocurate.reader.figures import plots as L

PROFILE = P.load("spall_strength")
RULES = L.figure_rules(PROFILE)


@pytest.mark.parametrize("title,field", [("Spall Strength (GPa)", "spall_strength"), ("σsp (GPa)", "spall_strength"),
                                         ("Strain Rate (x10⁴ s⁻¹)", "strain_rate"), ("ε̇ (s⁻¹)", "strain_rate"),
                                         ("Pulse Duration (µs)", "pulse_duration"), ("Shock Stress (GPa)", "peak_stress"),
                                         ("Pullback Velocity (Km/s)", "spall_pullback_velocity"),
                                         ("Initial Temperature, °C", "initial_temperature"),
                                         ("Particle velocity (km/s)", None), ("Intensity (counts)", None)])
def test_axis_titles_map_to_profile_fields_or_to_none(title, field):
    assert L.axis_field(title, RULES) == field


def test_units_written_in_the_title_are_applied():
    assert L.to_field_unit(0.18, "spall_pullback_velocity", "Pullback Velocity (Km/s)", RULES) == pytest.approx(180)
    assert L.to_field_unit(20, "initial_temperature", "Initial Temperature, °C", RULES) == pytest.approx(293.15)
    assert L.label_field("0.58 μs", RULES) == "pulse_duration" == L.label_field("0.58 µs", RULES)  # two µ letters


def pt(x, label=None, x2=None):
    return {"x": x, "y": 1.0, "label": label, "x2": x2, "y2": None}


RECORDS = [("r1", {"peak_stress": 4.0, "pulse_duration": 0.58}), ("r2", {"peak_stress": 8.3, "pulse_duration": 0.83}),
           ("r3", {"peak_stress": 8.35}), ("r4", {"peak_stress": 12.0})]


def test_a_marker_matches_by_its_x_value_within_the_window():
    m = L.match_markers([pt(4.05), pt(12.08)], RECORDS, "peak_stress", None, x_range=20.0, x_log=False)
    assert m == [("r1", "x"), ("r4", "x")]


def test_two_stated_values_in_the_window_leave_the_marker_unmatched():
    assert L.match_markers([pt(8.32)], RECORDS, "peak_stress", None, x_range=20.0, x_log=False) == [None]


def test_nothing_near_leaves_the_marker_unmatched():
    assert L.match_markers([pt(6.0)], RECORDS, "peak_stress", None, x_range=20.0, x_log=False) == [None]


def test_a_printed_label_matches_its_stated_quantity():
    m = L.match_markers([pt(7.6, "0.83 µs"), pt(5.4, "1.17 µs")], RECORDS, None, "pulse_duration", 3.0, False)
    assert m == [("r2", "label"), None]   # 1.17 µs is stated for no record


def test_two_markers_never_share_a_record():
    m = L.match_markers([pt(4.1), pt(3.95)], RECORDS, "peak_stress", None, x_range=20.0, x_log=False)
    assert m == [None, ("r1", "x")]


def test_the_window_widens_with_the_reading_s_spread():
    assert L.match_markers([pt(4.5, x2=4.3)], RECORDS, "peak_stress", None, x_range=20.0, x_log=False) == [None]
    assert L.match_markers([pt(4.5, x2=4.0)], RECORDS, "peak_stress", None, 20.0, False) == [("r1", "x")]


IDS = [("r1", {"peak_stress": 4.0}, "B1150"), ("r2", {"peak_stress": 8.3}, "B-1143"), ("r3", {}, "b 1143")]


def test_a_printed_sample_id_matches_exactly_one_record():
    """Owner, 2026-11-27: spaces, case and hyphens normalized; no match or several stays unmatched."""
    m = L.match_markers([pt(9.9, "b1150"), pt(9.9, "B1143"), pt(9.9, "B1199")], IDS, "peak_stress", None, 20.0, False)
    assert m == [("r1", "sample_label"), None, None]   # B1143 equals two records' IDs; B1199 none
