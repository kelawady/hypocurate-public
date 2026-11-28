"""Reader version 2, records (owner, 2026-11-28, fix 4): every value kept with its labels; per field the value used by
the source priority and then profile v2's conflict preferences, the others kept as `alternate`; the plain acoustic
spall strength and the back-calculated pullback derived by code, labelled `derived` with their inputs' labels
(inherited). Made-up text only. No model call."""
import pytest

from hypocurate import profiles as P
from hypocurate.reader import records as R
from hypocurate.reader.v2 import quotes as Q
from hypocurate.reader.v2 import records as V2
from hypocurate.reader.v2 import units as U

PROFILE = P.load("spall_strength_v2")
PAGES = [{"page": 1, "text": "The density is 8.93 g/cm3 and the bulk sound speed 3940 m/s. Table 4: spall strength "
                             "1.20 GPa (acoustic) and 1.45 GPa (corrected). The pullback was 68 m/s. "
                             "The strain rate was 3×10^5 s−1 for all shots. Strain rates of 2-4 µs−1."}]
L = Q.Located(R.PaperText(PAGES))


def raw(field, text, unit, quote, tag="stated", location="text"):
    return {"field": field, "text": text, "unit": unit, "tag": tag, "page": 1, "location": location, "quote": quote}


def test_a_value_whose_quote_is_not_found_is_kept_labelled_unverified():
    v = V2.check(raw("initial_density", "8.93", "g/cm³", "a quote that is nowhere"), PROFILE, L)
    assert v.candidate and v.value == pytest.approx(8.93) and Q.UNVERIFIED in v.labels


def test_a_prefixed_reciprocal_unit_and_a_range_midpoint():
    v = V2.check(raw("strain_rate", "2-4", "µs⁻¹", "Strain rates of 2-4 µs−1"), PROFILE, L)
    assert v.candidate and v.value == pytest.approx(3e6) and (v.low, v.high) == (pytest.approx(2e6), pytest.approx(4e6))
    assert V2.RANGE_MIDPOINT in v.labels and U.UNIT_UNVERIFIED not in v.labels


def test_an_out_of_range_value_with_no_single_reread_is_kept_but_not_a_candidate():
    v = V2.check(raw("spall_strength", "900", "furlongs", "Table 4: spall strength"), PROFILE, L)
    assert v.status == "usable" and not v.candidate
    assert U.OUTSIDE_RANGE in v.labels and U.UNIT_UNVERIFIED in v.labels


def test_an_unknown_field_or_tag_is_not_data():
    assert V2.check(raw("colour", "red", "", "x"), PROFILE, L).status == "unknown_field"
    assert V2.check(raw("initial_density", "8.93", "g/cm³", "x", tag="memory"), PROFILE, L).status == "tag_not_allowed"


def test_decision_2a_the_acoustic_spall_strength_is_used_and_the_corrected_one_kept_as_alternate():
    a = V2.check(raw("spall_strength", "1.20", "GPa", "spall strength 1.20 GPa (acoustic)", location="Table 4"),
                 PROFILE, L)
    c = V2.check(raw("spall_strength", "1.45", "GPa", "1.45 GPa (corrected)", location="Table 4"), PROFILE, L)
    assert V2.METHOD_CORRECTED in c.labels and not any(l.startswith("method: ") for l in a.labels)
    used = V2.choose([c, a], PROFILE)
    assert used["spall_strength"] is a
    assert V2.ALTERNATE in c.labels and V2.CONFLICT not in c.labels and V2.ALTERNATE not in a.labels


def test_decision_2b_a_per_shot_value_over_a_series_value():
    s = V2.check(dict(raw("strain_rate", "3×10^5", "s⁻¹", "The strain rate was 3×10^5 s−1 for all shots"),
                      labels=[V2.SERIES]), PROFILE, L)
    p = V2.check(raw("strain_rate", "2-4", "µs⁻¹", "Strain rates of 2-4 µs−1"), PROFILE, L)
    used = V2.choose([s, p], PROFILE)
    assert used["strain_rate"] is p and V2.ALTERNATE in s.labels and V2.SERIES in s.labels


def test_decision_2c_a_table_over_the_text():
    t = V2.check(raw("spall_pullback_velocity", "68", "m/s", "The pullback was 68 m/s", location="text"), PROFILE, L)
    tb = V2.check(raw("spall_pullback_velocity", "70", "m/s", "The pullback was 68 m/s", location="Table 4"), PROFILE, L)
    assert V2.choose([t, tb], PROFILE)["spall_pullback_velocity"] is tb and V2.ALTERNATE in t.labels


def test_decision_2d_stated_over_calculated_by_the_source_priority():
    s = V2.check(raw("spall_strength", "1.20", "GPa", "spall strength 1.20 GPa (acoustic)"), PROFILE, L)
    d = V2.Value2("spall_strength", "1.5", "GPa", "calculated", None, "derived", None, None, value=1.5,
                  labels=[V2.DERIVED])
    used = V2.choose([d, s], PROFILE)
    assert used["spall_strength"] is s and V2.ALTERNATE in d.labels


def test_decision_2f_two_same_kind_values_the_first_used_both_labelled_conflict():
    a = V2.check(raw("initial_density", "8.93", "g/cm³", "The density is 8.93 g/cm3"), PROFILE, L)
    b = V2.check(raw("initial_density", "8.50", "g/cm³", "The density is 8.93 g/cm3"), PROFILE, L)
    used = V2.choose([a, b], PROFILE)
    assert used["initial_density"] is a
    assert V2.CONFLICT in a.labels and {V2.CONFLICT, V2.ALTERNATE} <= set(b.labels) and V2.ALTERNATE not in a.labels


def test_agreeing_candidates_are_not_labelled():
    a = V2.check(raw("initial_density", "8.93", "g/cm³", "The density is 8.93 g/cm3"), PROFILE, L)
    b = V2.check(raw("initial_density", "8.94", "g/cm³", "The density is 8.93 g/cm3"), PROFILE, L)
    V2.choose([a, b], PROFILE)
    assert not ({V2.ALTERNATE, V2.CONFLICT} & (set(a.labels) | set(b.labels)))


def test_the_acoustic_spall_strength_is_derived_with_inherited_labels():
    rho = V2.check(raw("initial_density", "8.93", "g/cm³", "nowhere"), PROFILE, L)          # unverified
    cb = V2.check(raw("bulk_sound_speed", "3940", "m/s", "the bulk sound speed 3940 m/s"), PROFILE, L)
    du = V2.check(dict(raw("spall_pullback_velocity", "68", "m/s", "The pullback was 68 m/s"), labels=["by eye"]),
                  PROFILE, L)
    (d,) = V2.derive({"initial_density": rho, "bulk_sound_speed": cb, "spall_pullback_velocity": du}, PROFILE)
    assert d.field == "spall_strength" and d.tag == "calculated" and d.formula == "spall_acoustic"
    assert d.value == pytest.approx(0.5 * 8930 * 3940 * 68 * 1e-9)
    assert d.inputs == {"initial_density": pytest.approx(8.93), "bulk_sound_speed": 3940, "spall_pullback_velocity": 68}
    assert set(d.labels) == {V2.DERIVED, Q.UNVERIFIED, "by eye"}


def test_the_pullback_is_back_calculated_from_an_acoustic_spall_strength_only():
    rho = V2.check(raw("initial_density", "8.93", "g/cm³", "The density is 8.93 g/cm3"), PROFILE, L)
    cb = V2.check(raw("bulk_sound_speed", "3940", "m/s", "the bulk sound speed 3940 m/s"), PROFILE, L)
    sp = V2.check(raw("spall_strength", "1.20", "GPa", "spall strength 1.20 GPa (acoustic)"), PROFILE, L)
    (d,) = V2.derive({"initial_density": rho, "bulk_sound_speed": cb, "spall_strength": sp}, PROFILE)
    assert d.field == "spall_pullback_velocity" and d.value == pytest.approx(2 * 1.20e9 / (8930 * 3940))
    assert d.labels == [V2.DERIVED]
    corrected = V2.check(raw("spall_strength", "1.45", "GPa", "1.45 GPa (corrected)"), PROFILE, L)
    assert V2.derive({"initial_density": rho, "bulk_sound_speed": cb, "spall_strength": corrected}, PROFILE) == []


def test_nothing_is_derived_without_all_inputs():
    rho = V2.check(raw("initial_density", "8.93", "g/cm³", "The density is 8.93 g/cm3"), PROFILE, L)
    du = V2.check(raw("spall_pullback_velocity", "68", "m/s", "The pullback was 68 m/s"), PROFILE, L)
    assert V2.derive({"initial_density": rho, "spall_pullback_velocity": du}, PROFILE) == []
