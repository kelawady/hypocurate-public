"""The formula tool (Stage A, A8; owner, 2026-11-27): a fixed library of named formulas. Code does the arithmetic.

The reader chooses a formula by name and gives its inputs, each with the value as written, the unit as written, the
page and an exact quote. No expression the model writes is ever evaluated (CLAUDE.md rule 14): each formula below is a
Python function in this file. A profile only lists which names its reader may use (`reading.formulas`), and every
name a profile lists must exist here (`check_profile`).

**Rules code enforces for every calculation** (`calculate`):
1. Every input is reported in the paper: its quote is found in the paper's text and holds the input's number
   (`reader.records.check_value`, the same checks as a stated value). A refused input refuses the calculation.
2. No input may be the quantity the formula outputs, so a value cannot be derived from what it was itself derived
   from. Inputs are always stated values with their own quotes, never another calculation's result.
3. A spall strength from a pullback (`spall_*`) needs the trace to recover after its minimum: `recovery` must be shown,
   by a quoted sentence (checked like any quote) or by a figure measurement record (A9). Otherwise
   `recovery_not_shown`. (Paper 22, Fig. 2: the 654 °C trace drifts down without recovering; the formula would give
   0.18 GPa where the paper reports under 0.05.)
4. Inputs are converted to the formula's units by `reader.values.convert`; an unconvertible unit refuses.
5. The result is tagged `calculated`, with the formula's name, its inputs as checked, and the value in the profile's
   unit. Nothing is rounded.

**The library** (spall profile; JHU DataExtractor_LLM prompt §E.3 and §H, re-written; Paper 22 for the correction):
- `spall_acoustic`: σ_sp = ½ ρ₀ c_b Δu_pb.
- `spall_acoustic_corrected`: σ_sp = ½ ρ₀ c_b (Δu_pb + δ), with the correction δ either stated by the paper or
  estimated as the paper writes it (Paper 22, Eq. 2): δ = (h/c_b − h/c_l) · |u̇₁ u̇₂| / (|u̇₁| + u̇₂), h the spall plate
  thickness, u̇₁ and u̇₂ the velocity gradients ahead of and at the spall signal.
- `spall_two_sound_speed`: σ_sp = ρ₀ c_l Δu_pb / (1 + c_l/c_b), the inverse of JHU's Δu = σ (1 + c_l/c_b) / (ρ₀ c_l).
- `hel_longitudinal_stress`: σ_HEL = ½ ρ₀ c_l u_HEL (u_HEL the free-surface velocity at the elastic limit).
- `hel_shear_from_sound_speeds`: τ_HEL = (c_s/c_l)² σ_HEL.
- `hel_shear_from_moduli`: τ_HEL = G / (K + 4G/3) · σ_HEL.
- `bulk_sound_speed_from_speeds`: c_b = √(c_l² − 4/3 c_s²).
- `elastic_moduli_from_sound_speeds`: G = ρ₀ c_s², K = ρ₀ (c_l² − 4/3 c_s²), E = 9KG / (3K + G),
  ν = (3K − 2G) / (6K + 2G).
- `strain_rate_from_unloading`: ε̇ = (du/dt) / (2 c_b), du/dt the unloading slope of the free-surface velocity before
  spall (given as a slope, or as a velocity drop over a duration).
"""
from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field
from typing import Callable, Mapping

from hypocurate.reader import records as R
from hypocurate.reader import values as V

# Units of inputs that are not profile fields, and their conversions (written unit, lower-cased -> factor).
EXTRA_UNITS = {
    "m/s/µs": {"m/s/µs": 1.0, "m/s/us": 1.0, "m s-1 µs-1": 1.0, "m/(s·µs)": 1.0, "km/s/µs": 1e3, "m/s/ns": 1e3,
               "m/s^2": 1e-6, "m s-2": 1e-6, "m/s2": 1e-6},
}


@dataclass(frozen=True)
class Input:
    name: str
    unit: str                  # the formula's unit for it
    field: str | None = None   # the profile field it is, when it is one
    optional: bool = False


@dataclass(frozen=True)
class Formula:
    name: str
    outputs: dict              # output name -> profile field
    inputs: tuple
    compute: Callable[[Mapping], dict]
    needs_recovery: bool = False
    modes: tuple = ()          # alternative input sets (each a tuple of input names) when there is more than one


G_CM3_TO_KG_M3 = 1e3
PA_TO_GPA = 1e-9


def _rho(v):
    return v["initial_density"] * G_CM3_TO_KG_M3


def _spall_acoustic(v):
    return {"spall_strength": 0.5 * _rho(v) * v["bulk_sound_speed"] * v["spall_pullback_velocity"] * PA_TO_GPA}


def _correction(v):
    if "correction" in v:
        return v["correction"]
    h = v["spall_plate_thickness"] * 1e-3  # mm -> m
    u1, u2 = v["gradient_ahead"], v["gradient_at_front"]  # m/s/µs; the ratio's units cancel to m/s/µs, see below
    # (h/c_b - h/c_l) [s] × |u1 u2| / (|u1| + u2) [m/s/µs] -> m/s once µs is converted to s.
    return (h / v["bulk_sound_speed"] - h / v["longitudinal_sound_speed"]) * abs(u1 * u2) / (abs(u1) + u2) * 1e6


def _spall_corrected(v):
    delta = _correction(v)
    return {"spall_strength": 0.5 * _rho(v) * v["bulk_sound_speed"] * (v["spall_pullback_velocity"] + delta) * PA_TO_GPA}


def _spall_two_speed(v):
    cl, cb = v["longitudinal_sound_speed"], v["bulk_sound_speed"]
    return {"spall_strength": _rho(v) * cl * v["spall_pullback_velocity"] / (1 + cl / cb) * PA_TO_GPA}


def _hel_stress(v):
    return {"longitudinal_stress_hel": 0.5 * _rho(v) * v["longitudinal_sound_speed"] * v["free_surface_velocity_hel"]
            * PA_TO_GPA}


def _shear_speeds(v):
    return {"shear_stress_hel": (v["shear_sound_speed"] / v["longitudinal_sound_speed"]) ** 2
            * v["longitudinal_stress_hel"]}


def _shear_moduli(v):
    g, k = v["shear_modulus"], v["bulk_modulus"]
    return {"shear_stress_hel": g / (k + 4 * g / 3) * v["longitudinal_stress_hel"]}


def _bulk_speed(v):
    inside = v["longitudinal_sound_speed"] ** 2 - 4 / 3 * v["shear_sound_speed"] ** 2
    if not inside > 0:
        raise ValueError("c_l² - 4/3 c_s² is not positive")
    return {"bulk_sound_speed": math.sqrt(inside)}


def _moduli(v):
    rho, cl, cs = _rho(v), v["longitudinal_sound_speed"], v["shear_sound_speed"]
    g = rho * cs ** 2
    k = rho * (cl ** 2 - 4 / 3 * cs ** 2)
    if not (g > 0 and k > 0):
        raise ValueError("the sound speeds give a non-positive modulus")
    return {"shear_modulus": g * PA_TO_GPA, "bulk_modulus": k * PA_TO_GPA, "youngs_modulus": 9 * k * g / (3 * k + g)
            * PA_TO_GPA, "poissons_ratio": (3 * k - 2 * g) / (6 * k + 2 * g)}


def _strain_rate(v):
    slope = v["unloading_slope"] if "unloading_slope" in v else v["unloading_velocity_drop"] / v["unloading_duration"]
    return {"strain_rate": slope * 1e6 / (2 * v["bulk_sound_speed"])}  # (m/s)/µs -> m/s² ; / (m/s) -> 1/s


RHO, CB, CL, CS = (Input("initial_density", "g/cm³", "initial_density"), Input("bulk_sound_speed", "m/s",
                   "bulk_sound_speed"), Input("longitudinal_sound_speed", "m/s", "longitudinal_sound_speed"),
                   Input("shear_sound_speed", "m/s", "shear_sound_speed"))
DU = Input("spall_pullback_velocity", "m/s", "spall_pullback_velocity")

LIBRARY = {f.name: f for f in (
    Formula("spall_acoustic", {"spall_strength": "spall_strength"}, (RHO, CB, DU), _spall_acoustic, True),
    Formula("spall_acoustic_corrected", {"spall_strength": "spall_strength"},
            (RHO, CB, DU, Input("correction", "m/s", optional=True), Input("spall_plate_thickness", "mm", optional=True),
             Input("longitudinal_sound_speed", "m/s", "longitudinal_sound_speed", optional=True),
             Input("gradient_ahead", "m/s/µs", optional=True), Input("gradient_at_front", "m/s/µs", optional=True)),
            _spall_corrected, True,
            modes=(("initial_density", "bulk_sound_speed", "spall_pullback_velocity", "correction"),
                   ("initial_density", "bulk_sound_speed", "spall_pullback_velocity", "spall_plate_thickness",
                    "longitudinal_sound_speed", "gradient_ahead", "gradient_at_front"))),
    Formula("spall_two_sound_speed", {"spall_strength": "spall_strength"}, (RHO, CB, CL, DU), _spall_two_speed, True),
    Formula("hel_longitudinal_stress", {"longitudinal_stress_hel": "longitudinal_stress_hel"},
            (RHO, CL, Input("free_surface_velocity_hel", "m/s", "free_surface_velocity_hel")), _hel_stress),
    Formula("hel_shear_from_sound_speeds", {"shear_stress_hel": "shear_stress_hel"},
            (CS, CL, Input("longitudinal_stress_hel", "GPa", "longitudinal_stress_hel")), _shear_speeds),
    Formula("hel_shear_from_moduli", {"shear_stress_hel": "shear_stress_hel"},
            (Input("shear_modulus", "GPa", "shear_modulus"), Input("bulk_modulus", "GPa", "bulk_modulus"),
             Input("longitudinal_stress_hel", "GPa", "longitudinal_stress_hel")), _shear_moduli),
    Formula("bulk_sound_speed_from_speeds", {"bulk_sound_speed": "bulk_sound_speed"}, (CL, CS), _bulk_speed),
    Formula("elastic_moduli_from_sound_speeds", {"shear_modulus": "shear_modulus", "bulk_modulus": "bulk_modulus",
                                                 "youngs_modulus": "youngs_modulus", "poissons_ratio": "poissons_ratio"},
            (RHO, CL, CS), _moduli),
    Formula("strain_rate_from_unloading", {"strain_rate": "strain_rate"},
            (CB, Input("unloading_slope", "m/s/µs", optional=True),
             Input("unloading_velocity_drop", "m/s", optional=True), Input("unloading_duration", "µs", optional=True)),
            _strain_rate, modes=(("bulk_sound_speed", "unloading_slope"),
                                 ("bulk_sound_speed", "unloading_velocity_drop", "unloading_duration"))),
)}

STATUSES = ("verified", "unknown_formula", "not_allowed_by_profile", "inputs_incomplete", "input_refused",
            "circular_input", "recovery_not_shown", "not_computable")


def check_profile(profile: Mapping) -> None:
    unknown = [n for n in profile["reading"]["formulas"] if n not in LIBRARY]
    if unknown:
        raise ValueError(f"the profile lists formulas the library does not have: {unknown}")


@dataclass
class Calculation:
    formula: str
    status: str
    detail: str = ""
    inputs: list = field(default_factory=list)     # each input as checked (CheckedValue as a dict, with its name)
    outputs: dict = field(default_factory=dict)    # profile field -> value in the profile's unit
    recovery: dict | None = None

    def as_dict(self) -> dict:
        return asdict(self)


def _convert(parsed, unit_written: str, unit: str):
    if unit in EXTRA_UNITS:
        key = V.unit_key(unit_written).replace(" ", "")
        for k, factor in EXTRA_UNITS[unit].items():
            if k.replace(" ", "") == key:
                return parsed.scaled(factor)
        return None
    return V.convert(parsed, unit_written, unit)


def _check_input(spec: Input, raw: Mapping, text: R.PaperText, profile_fields: Mapping) -> R.CheckedValue:
    """An input is checked as a stated value: quote found, number in the quote, unit converted to the formula's."""
    as_value = {**raw, "field": spec.field or "_input", "tag": "stated"}
    fields = dict(profile_fields)
    if spec.field is None:  # not a profile field: checked as a number with the formula's own unit
        fields["_input"] = {"name": "_input", "kind": "number", "unit": "1"}
    v = R.check_value(as_value, fields, ("stated",), text)
    if v.status in ("verified", "unit_not_convertible"):
        parsed = V.parse(v.text)
        converted = None if parsed is None else _convert(parsed, v.unit, spec.unit)
        if converted is None:
            v.status, v.value = "unit_not_convertible", None
        else:
            v.status, v.value, v.uncertainty = "verified", converted.value, converted.uncertainty
    return v


def calculate(request: Mapping, text: R.PaperText, profile: Mapping) -> Calculation:
    """`request`: {"formula": name, "inputs": {input name: {text, unit, page, location, quote}}, "recovery":
    {"quote", "page"} or {"figure", "measurement"} or None}."""
    name = request.get("formula")
    f = LIBRARY.get(name)
    if f is None:
        return Calculation(str(name), "unknown_formula")
    if name not in profile["reading"]["formulas"]:
        return Calculation(name, "not_allowed_by_profile")
    given = dict(request.get("inputs") or {})
    specs = {i.name: i for i in f.inputs}
    out_fields = set(f.outputs.values())
    for key in given:
        if key in out_fields or (key in specs and specs[key].field in out_fields):
            return Calculation(name, "circular_input", f"{key} is what {name} computes")
        if key not in specs:
            return Calculation(name, "inputs_incomplete", f"{key} is not an input of {name}")
    modes = f.modes or (tuple(i.name for i in f.inputs if not i.optional),)
    mode = next((m for m in modes if all(k in given for k in m)), None)
    if mode is None:
        return Calculation(name, "inputs_incomplete", f"needs one of {[list(m) for m in modes]}")
    fields = {x["name"]: x for x in profile["fields"]}
    checked, values = [], {}
    for key in mode:
        v = _check_input(specs[key], given[key], text, fields)
        checked.append({"input": key, **asdict(v)})
        if v.status != "verified":
            return Calculation(name, "input_refused", f"{key}: {v.status}", checked)
        values[key] = v.value
    recovery = request.get("recovery")
    if f.needs_recovery:
        ok = False
        if recovery and recovery.get("quote"):
            ok = text.find(recovery["quote"]) is not None
        elif recovery and recovery.get("figure") and recovery.get("measurement", {}).get("recovers_after_minimum"):
            ok = True
        if not ok:
            return Calculation(name, "recovery_not_shown", "", checked, recovery=recovery)
    try:
        result = f.compute(values)
    except (ValueError, ZeroDivisionError) as error:
        return Calculation(name, "not_computable", str(error), checked, recovery=recovery)
    if not all(math.isfinite(x) and x > 0 for x in result.values()):
        return Calculation(name, "not_computable", "a result is not finite and positive", checked, recovery=recovery)
    return Calculation(name, "verified", "", checked, {f.outputs[k]: x for k, x in result.items()}, recovery)
