"""Reader version 2, units (owner, 2026-11-28: fix 1; decision 3): prefixed reciprocal units, a multiplier after the
unit, a lost caret, a unit code cannot read kept with a label, and the plausible range with the single-reread rule.
No model call."""
import pytest

from hypocurate import profiles as P
from hypocurate.reader import values as V
from hypocurate.reader.v2 import units as U

PROFILE = P.load("spall_strength_v2")


def read(text, unit, field, target, reader_unit=None):
    c = U.read_unit(V.parse(text), unit, target, reader_unit)
    return U.check_range(c, field, unit, target, text, PROFILE)


@pytest.mark.parametrize("text, unit, expected", [
    ("0.0075", "µs^-1", 7500.0),            # Paper 11's "initial damage rate" in µs⁻¹
    ("0.0075", "us-1", 7500.0),
    ("2", "1/µs", 2e6),
    ("5.7 ± .3", "s−1 × 10^4", 57000.0),    # Paper 17: a multiplier after the unit
    ("4.4", "s^-1 (x10^5)", 4.4e5),
    ("1.2", "s⁻¹", 1.2),                    # Stage A's own units still read as before (no label)
])
def test_strain_rate_units_are_read_without_a_label(text, unit, expected):
    c = U.read_unit(V.parse(text), unit, "s⁻¹")
    assert c.value.value == pytest.approx(expected) and c.labels == []


def test_a_lost_caret_is_read_and_labelled_unless_the_reader_wrote_it():
    c = U.read_unit(V.parse("0.75"), "105 s−1", "s⁻¹")                 # Paper 25: "10⁵ s⁻¹" without its caret
    assert c.value.value == pytest.approx(75000.0) and c.labels == [U.UNIT_UNVERIFIED]
    c = U.read_unit(V.parse("0.75"), "105 s−1", "s⁻¹", reader_unit="10^5 s^-1")
    assert c.value.value == pytest.approx(75000.0) and c.labels == []


def test_a_unit_code_cannot_read_keeps_the_value_with_a_label():
    c = U.read_unit(V.parse("3"), "furlongs", "GPa")
    assert c.value.value == 3.0 and c.labels == [U.UNIT_UNVERIFIED]


def test_exactly_one_reread_in_range_is_used_and_the_printed_value_kept():
    c = read("10.472 ± 0.005", "kg/m3", "initial_density", "g/cm³")       # Paper 1
    assert c.value.value == pytest.approx(10.472) and c.labels == [U.UNIT_REINTERPRETED]
    assert c.printed == ("10.472 ± 0.005", "kg/m3") and c.unit_read == "g/cm³"
    c = read("8904", "kg/m3", "initial_density", "g/cm³")                 # in range as printed: unchanged
    assert c.value.value == pytest.approx(8.904) and c.labels == [] and c.printed is None


def test_two_units_giving_one_value_count_as_one_reread():
    c = read("4.61", "m/s", "bulk_sound_speed", "m/s")                    # km/s and mm/µs both give 4,610 m/s
    assert c.value.value == pytest.approx(4610.0) and c.labels == [U.UNIT_REINTERPRETED]


def test_no_reread_in_range_keeps_the_value_outside_the_range():
    c = read("0.0001", "g/cm3", "initial_density", "g/cm³")
    assert c.value.value == pytest.approx(0.0001) and c.labels == [U.OUTSIDE_RANGE]
    c = read("90", "GPa", "spall_strength", "GPa")                         # MPa gives 0.09: in range, one reread
    assert c.labels == [U.UNIT_REINTERPRETED]
