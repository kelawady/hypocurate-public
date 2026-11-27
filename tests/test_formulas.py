"""The formula tool (hypocurate/reader/formulas.py; Stage A, A8): each named formula against hand-worked numbers, and
every rule code enforces (quoted inputs, no circular input, recovery shown, units, the profile's list). Made-up paper
text only."""
import inspect
import math

import pytest

from hypocurate import profiles as P
from hypocurate.reader import formulas as F
from hypocurate.reader import records as R

PROFILE = P.load("spall_strength")
TEXT = R.PaperText([{"page": 2, "text": (
    "The density of the copper was 8.93 g/cm3. The bulk sound speed is 3.94 km/s and the longitudinal sound speed "
    "4.76 km/s; the shear sound speed is 2.33 km/s. The pullback velocity was 200 m/s for shot 4. The free surface "
    "velocity at the HEL was 40 m/s. The HEL stress was 0.9 GPa. The shear modulus is 48 GPa and the bulk modulus "
    "is 137 GPa. The unloading rate was 0.5 m/s/ns. The velocity fell by 150 m/s in 0.12 µs. The correction was "
    "estimated as 18 m/s. The spall plate was 0.8 mm thick, with gradients of 0.9 m/s/ns ahead and 1.6 m/s/ns at "
    "the front. The free-surface velocity recovers after the pullback minimum and rises again in every shot.")}])


def given(text, unit, quote):
    return {"text": text, "unit": unit, "page": 2, "location": "p. 2", "quote": quote}


RHO = given("8.93", "g/cm3", "density of the copper was 8.93 g/cm3")
CB = given("3.94", "km/s", "bulk sound speed is 3.94 km/s")
CL = given("4.76", "km/s", "longitudinal sound speed 4.76 km/s")
CS = given("2.33", "km/s", "shear sound speed is 2.33 km/s")
DU = given("200", "m/s", "pullback velocity was 200 m/s")
RECOVERS = {"quote": "The free-surface velocity recovers after the pullback minimum", "page": 2}


def calc(formula, recovery=RECOVERS, **inputs):
    return F.calculate({"formula": formula, "inputs": inputs, "recovery": recovery}, TEXT, PROFILE)


def test_every_formula_the_profile_lists_is_in_the_library():
    F.check_profile(PROFILE)
    assert set(PROFILE["reading"]["formulas"]) == set(F.LIBRARY)


def test_no_formula_evaluates_text():
    """CLAUDE.md rule 14: named formulas only; nothing a model writes is evaluated."""
    source = inspect.getsource(F)
    for forbidden in ("eval(", "exec(", "compile(", "ast."):
        assert forbidden not in source


def test_spall_acoustic():
    c = calc("spall_acoustic", initial_density=RHO, bulk_sound_speed=CB, spall_pullback_velocity=DU)
    assert c.status == "verified"
    assert c.outputs["spall_strength"] == pytest.approx(0.5 * 8930 * 3940 * 200 * 1e-9)  # 3.518 GPa


def test_spall_acoustic_with_a_stated_correction():
    c = calc("spall_acoustic_corrected", initial_density=RHO, bulk_sound_speed=CB, spall_pullback_velocity=DU,
             correction=given("18", "m/s", "correction was estimated as 18 m/s"))
    assert c.outputs["spall_strength"] == pytest.approx(0.5 * 8930 * 3940 * 218 * 1e-9)


def test_spall_acoustic_with_the_correction_estimated_as_paper_22_writes_it():
    c = calc("spall_acoustic_corrected", initial_density=RHO, bulk_sound_speed=CB, spall_pullback_velocity=DU,
             longitudinal_sound_speed=CL, spall_plate_thickness=given("0.8", "mm", "spall plate was 0.8 mm thick"),
             gradient_ahead=given("0.9", "m/s/ns", "gradients of 0.9 m/s/ns ahead"),
             gradient_at_front=given("1.6", "m/s/ns", "1.6 m/s/ns at the front"))
    u1, u2 = 900.0, 1600.0  # m/s/µs
    delta = (0.8e-3 / 3940 - 0.8e-3 / 4760) * (u1 * u2) / (u1 + u2) * 1e6
    assert c.status == "verified"
    assert c.outputs["spall_strength"] == pytest.approx(0.5 * 8930 * 3940 * (200 + delta) * 1e-9)


def test_spall_two_sound_speed():
    c = calc("spall_two_sound_speed", initial_density=RHO, bulk_sound_speed=CB, longitudinal_sound_speed=CL,
             spall_pullback_velocity=DU)
    assert c.outputs["spall_strength"] == pytest.approx(8930 * 4760 * 200 / (1 + 4760 / 3940) * 1e-9)


def test_hel_and_shear_formulas():
    hel = calc("hel_longitudinal_stress", initial_density=RHO, longitudinal_sound_speed=CL,
               free_surface_velocity_hel=given("40", "m/s", "velocity at the HEL was 40 m/s"))
    assert hel.outputs["longitudinal_stress_hel"] == pytest.approx(0.5 * 8930 * 4760 * 40 * 1e-9)
    s = given("0.9", "GPa", "HEL stress was 0.9 GPa")
    by_speeds = calc("hel_shear_from_sound_speeds", shear_sound_speed=CS, longitudinal_sound_speed=CL,
                     longitudinal_stress_hel=s)
    assert by_speeds.outputs["shear_stress_hel"] == pytest.approx((2330 / 4760) ** 2 * 0.9)
    by_moduli = calc("hel_shear_from_moduli", shear_modulus=given("48", "GPa", "shear modulus is 48 GPa"),
                     bulk_modulus=given("137", "GPa", "bulk modulus is 137 GPa"), longitudinal_stress_hel=s)
    assert by_moduli.outputs["shear_stress_hel"] == pytest.approx(48 / (137 + 4 * 48 / 3) * 0.9)


def test_sound_speed_and_moduli():
    cb = calc("bulk_sound_speed_from_speeds", longitudinal_sound_speed=CL, shear_sound_speed=CS)
    assert cb.outputs["bulk_sound_speed"] == pytest.approx(math.sqrt(4760 ** 2 - 4 / 3 * 2330 ** 2))
    m = calc("elastic_moduli_from_sound_speeds", initial_density=RHO, longitudinal_sound_speed=CL,
             shear_sound_speed=CS).outputs
    g, k = 8930 * 2330 ** 2, 8930 * (4760 ** 2 - 4 / 3 * 2330 ** 2)
    assert m["shear_modulus"] == pytest.approx(g * 1e-9) and m["bulk_modulus"] == pytest.approx(k * 1e-9)
    assert m["youngs_modulus"] == pytest.approx(9 * k * g / (3 * k + g) * 1e-9)
    assert m["poissons_ratio"] == pytest.approx((3 * k - 2 * g) / (6 * k + 2 * g))


def test_strain_rate_from_the_unloading_slope_either_way():
    by_slope = calc("strain_rate_from_unloading", bulk_sound_speed=CB,
                    unloading_slope=given("0.5", "m/s/ns", "unloading rate was 0.5 m/s/ns"))
    assert by_slope.outputs["strain_rate"] == pytest.approx(500 * 1e6 / (2 * 3940))   # 6.35e4 s⁻¹
    by_drop = calc("strain_rate_from_unloading", bulk_sound_speed=CB,
                   unloading_velocity_drop=given("150", "m/s", "velocity fell by 150 m/s"),
                   unloading_duration=given("0.12", "µs", "in 0.12 µs"))
    assert by_drop.outputs["strain_rate"] == pytest.approx(150 / 0.12e-6 / (2 * 3940))


def test_an_input_not_found_in_the_paper_refuses_the_calculation():
    c = calc("spall_acoustic", initial_density=RHO, bulk_sound_speed=CB,
             spall_pullback_velocity=given("250", "m/s", "pullback velocity was 250 m/s"))
    assert c.status == "input_refused" and "quote_not_found" in c.detail and c.outputs == {}
    no_quote = calc("spall_acoustic", initial_density={**RHO, "quote": None}, bulk_sound_speed=CB,
                    spall_pullback_velocity=DU)
    assert no_quote.status == "input_refused" and "missing_quote" in no_quote.detail


def test_an_input_that_is_the_output_is_refused():
    c = calc("bulk_sound_speed_from_speeds", longitudinal_sound_speed=CL, shear_sound_speed=CS, bulk_sound_speed=CB)
    assert c.status == "circular_input"


def test_a_pullback_formula_needs_the_trace_to_recover():
    """Owner, 2026-11-27: Paper 22's 654 °C trace drifts down without recovering."""
    args = dict(initial_density=RHO, bulk_sound_speed=CB, spall_pullback_velocity=DU)
    assert calc("spall_acoustic", recovery=None, **args).status == "recovery_not_shown"
    assert calc("spall_acoustic", recovery={"quote": "the trace recovers nicely", "page": 2},
                **args).status == "recovery_not_shown"   # a quote not in the paper
    shown = calc("spall_acoustic", recovery={"figure": "Fig. 2", "measurement": {"recovers_after_minimum": True}},
                 **args)
    assert shown.status == "verified"
    drifts = calc("spall_acoustic", recovery={"figure": "Fig. 2", "measurement": {"recovers_after_minimum": False}},
                  **args)
    assert drifts.status == "recovery_not_shown"


def test_incomplete_or_unknown_requests():
    assert calc("spall_acoustic", initial_density=RHO, bulk_sound_speed=CB).status == "inputs_incomplete"
    assert calc("spall_acoustic", initial_density=RHO, bulk_sound_speed=CB, spall_pullback_velocity=DU,
                colour=RHO).status == "inputs_incomplete"
    assert calc("einstein").status == "unknown_formula"


def test_an_unconvertible_unit_refuses():
    c = calc("spall_acoustic", initial_density=RHO, bulk_sound_speed={**CB, "unit": "furlongs"},
             spall_pullback_velocity=DU)
    assert c.status == "input_refused" and "unit_not_convertible" in c.detail
