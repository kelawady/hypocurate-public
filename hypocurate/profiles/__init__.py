"""Property profiles (final phase, Stage A; owner, 2026-11-27).

A profile is one settings file per property (`<name>.json` in this folder). It holds everything about a property that
is not code:

- the record fields: name, unit, kind and role;
- the material identity, chosen from coded kinds;
- the test: outcome and predictor with their transformations, the baseline group, the cluster unit, alpha and
  direction, the minimum distinct predictor values per material, the minimums, and the calibration defaults;
- eligibility and sensitivity rules from a coded menu, with their parameters (the plan fixes them at the rules lock);
- reading instructions (a markdown file beside the profile) and the named formulas the reader may use;
- the source priority, the scoring groups and tolerance, and the display words.

The reader, the scorer, the eligibility code and the statistics take a profile as input; nothing outside the profiles
is named after a property. What a profile cannot express is code: a unit not in `UNITS`, a transformation not in
`TRANSFORMATIONS`, a formula not in the reader's library, an identity kind, an eligibility rule or a sensitivity kind
not in the coded menus. Adding one of those is a code change, reviewed as such.

`load(name)` reads and checks a profile and returns it read-only, with its fingerprint (SHA-256 of the canonical
JSON). A profile that breaks a rule is refused as a whole, with the reason; nothing is filled in or corrected.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from types import MappingProxyType
from typing import Any, Mapping

HERE = Path(__file__).resolve().parent
FORMAT_VERSION = 1

# The coded menus. A profile may use only these names.
UNITS = MappingProxyType({  # unit: what it measures (conversions live with the code that converts)
    "GPa": "stress", "MPa": "stress", "m/s": "velocity", "mm": "length", "µm": "length", "K": "temperature",
    "°C": "temperature", "g/cm³": "density", "s⁻¹": "rate", "µs": "time", "mrad": "angle", "HV": "hardness",
    "at.%": "composition", "1": "dimensionless", "text": "text",
})
KINDS = ("number", "text")
ROLES = ("outcome", "predictor", "material", "record_label", "context", "formula_input", "reference")
TRANSFORMATIONS = ("identity", "log10", "inverse_square_root")
IDENTITY_KINDS = ("normalized_label", "composition_key")
CLUSTER_UNITS = ("paper",)
ALTERNATIVES = ("greater", "less")
SUFFICIENCY_OPTIONS = ("fixed_minimum", "use_what_is_available")
MINIMUM_KEYS = ("min_records", "min_materials", "min_groups", "min_resid_df")
ELIGIBILITY_RULES = ("finite_positive", "band", "allowed_values", "floor", "category")
SOURCE_TAGS = ("stated", "calculated", "figure", "figure_by_eye")
# Tags that need an exact quote from the paper (CLAUDE.md rule 2, owner 2026-11-27): a stated value, and every input of
# a calculated value. A figure value carries its figure identifier and measurement record instead; a reading by eye
# carries its figure identifier and the Figure Reader's reading record.
QUOTED_TAGS = ("stated",)
NAME = re.compile(r"^[a-z][a-z0-9_]*$")


class ProfileError(ValueError):
    """A profile breaks a rule of the format; the message says which."""


def canonical(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def fingerprint(profile: Mapping) -> str:
    return hashlib.sha256(canonical(_plain(profile)).encode("utf-8")).hexdigest()


def _plain(obj: Any) -> Any:
    if isinstance(obj, Mapping):
        return {k: _plain(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_plain(v) for v in obj]
    return obj


def _frozen(obj: Any) -> Any:
    if isinstance(obj, dict):
        return MappingProxyType({k: _frozen(v) for k, v in obj.items()})
    if isinstance(obj, list):
        return tuple(_frozen(v) for v in obj)
    return obj


def _need(cond: bool, message: str) -> None:
    if not cond:
        raise ProfileError(message)


def check(p: Mapping) -> None:
    """Every rule of the format. Raises ProfileError with the first broken rule."""
    _need(p.get("format") == FORMAT_VERSION, f"format must be {FORMAT_VERSION}")
    _need(isinstance(p.get("profile"), str) and NAME.match(p["profile"]), "profile: a lower-case name")
    _need(isinstance(p.get("version"), int) and p["version"] >= 1, "version: a positive integer")
    fields = p.get("fields")
    _need(isinstance(fields, list) and fields, "fields: a non-empty list")
    names = [f.get("name") for f in fields]
    _need(len(set(names)) == len(names), "fields: names must be unique")
    by_name = {}
    for f in fields:
        n = f.get("name")
        _need(isinstance(n, str) and NAME.match(n), f"field {n!r}: a lower-case name")
        _need(f.get("unit") in UNITS, f"field {n}: unit {f.get('unit')!r} is not in the unit table")
        _need(f.get("kind") in KINDS, f"field {n}: kind must be one of {KINDS}")
        _need(f.get("role") in ROLES, f"field {n}: role must be one of {ROLES}")
        _need((f["kind"] == "text") == (f["unit"] == "text"), f"field {n}: a text field has unit 'text', no other")
        _need(isinstance(f.get("definition"), str) and f["definition"].strip(), f"field {n}: a definition")
        by_name[n] = f
    for role in ("outcome", "predictor", "material"):
        _need(sum(f["role"] == role for f in fields) == 1, f"fields: exactly one {role} field")

    ident = p.get("material_identity", {})
    _need(ident.get("kind") in IDENTITY_KINDS, f"material_identity.kind must be one of {IDENTITY_KINDS}")
    _need(by_name.get(ident.get("field"), {}).get("role") == "material", "material_identity.field: the material field")

    t = p.get("test", {})
    for side, role in (("outcome", "outcome"), ("predictor", "predictor")):
        v = t.get(side, {})
        _need(by_name.get(v.get("field"), {}).get("role") == role, f"test.{side}.field: the {role} field")
        _need(by_name[v["field"]]["kind"] == "number", f"test.{side}: a number field")
        _need(v.get("transformation") in TRANSFORMATIONS, f"test.{side}.transformation: one of {TRANSFORMATIONS}")
    _need(isinstance(t.get("model"), str) and NAME.match(t["model"]), "test.model: a lower-case name")
    _need(t.get("baseline") == "material", "test.baseline: 'material' (one baseline per material)")
    _need(t.get("cluster") in CLUSTER_UNITS, f"test.cluster: one of {CLUSTER_UNITS}")
    _need(isinstance(t.get("alpha"), float) and 0 < t["alpha"] < 0.5, "test.alpha: a number between 0 and 0.5")
    _need(t.get("alternative") in ALTERNATIVES, f"test.alternative: one of {ALTERNATIVES}")
    _need(isinstance(t.get("min_distinct_predictor_values"), int) and t["min_distinct_predictor_values"] >= 2,
          "test.min_distinct_predictor_values: an integer of at least 2")
    s = t.get("sufficiency", {})
    _need(s.get("option") in SUFFICIENCY_OPTIONS, f"test.sufficiency.option: one of {SUFFICIENCY_OPTIONS}")
    m = s.get("minimums", {})
    _need(set(m) == set(MINIMUM_KEYS) and all(isinstance(m[k], int) and m[k] >= 0 for k in MINIMUM_KEYS),
          f"test.sufficiency.minimums: non-negative integers for exactly {MINIMUM_KEYS}")
    _need("calibration" in t, "test.calibration: the defaults, or null when they are fixed at the rules lock")

    for rule in p.get("eligibility", []):
        _need(rule.get("rule") in ELIGIBILITY_RULES, f"eligibility: rule must be one of {ELIGIBILITY_RULES}")
        for n in rule.get("fields", [rule.get("field")]):
            _need(n in by_name, f"eligibility {rule['rule']}: unknown field {n!r}")
    _need(isinstance(p.get("sensitivity", []), list), "sensitivity: a list")
    cats = p.get("categories")
    if cats is not None:  # coded categories of a text field, and the word rules that map a description to one
        _need(by_name.get(cats.get("field"), {}).get("kind") == "text", "categories.field: a text field")
        names = cats.get("names", {})
        _need(isinstance(names, dict) and names and all(NAME.match(k) and isinstance(v, str) and v.strip()
              for k, v in names.items()), "categories.names: {name: definition}")
        rules = cats.get("description_rules", [])
        _need(isinstance(rules, list) and rules and all(r.get("category") in names and r.get("any_words")
              and all(isinstance(w, str) and w.strip() for w in r["any_words"]) for r in rules),
              "categories.description_rules: [{category, any_words}] naming listed categories")
        _need(isinstance(cats.get("explosively_driven_words"), list) and cats["explosively_driven_words"],
              "categories.explosively_driven_words: a non-empty list")

    r = p.get("reading", {})
    _need(isinstance(r.get("instructions"), str) and (HERE / r["instructions"]).is_file(),
          "reading.instructions: a file beside the profile")
    _need(isinstance(r.get("formulas"), list) and all(isinstance(x, str) and NAME.match(x) for x in r["formulas"]),
          "reading.formulas: a list of formula names")
    order = list(p.get("source_priority", []))
    _need(sorted(order) == sorted(SOURCE_TAGS), f"source_priority: an order of {SOURCE_TAGS}")
    _need(order.index("figure_by_eye") > order.index("figure"),
          "source_priority: a reading by eye ranks below a measured figure value (owner, 2026-11-27)")

    dup = p.get("duplicates")
    if dup is not None:  # the tolerance within which two records' values are the same (a duplicate), when a profile
        # defines duplicates; its own setting, not the scorer's tolerance (owner, 2026-11-27)
        _need(set(dup) == {"tolerance"} and isinstance(dup["tolerance"], float) and 0 < dup["tolerance"] < 1,
              "duplicates: {tolerance: a fraction}")

    sc = p.get("scoring", {})
    _need(isinstance(sc.get("tolerance_relative"), float) and 0 < sc["tolerance_relative"] < 1,
          "scoring.tolerance_relative: a fraction")
    _need(all(isinstance(x, float) and 0 < x < 1 for x in sc.get("side_tolerances", [])), "scoring.side_tolerances")
    groups = sc.get("field_groups", {})
    grouped = [n for g in groups.values() for n in g]
    _need(len(grouped) == len(set(grouped)), "scoring.field_groups: a field in one group only")
    _need(set(grouped) <= set(by_name), f"scoring.field_groups: unknown fields {sorted(set(grouped) - set(by_name))}")
    anchors = sc.get("anchor_fields", [])
    _need(isinstance(anchors, list) and anchors and set(anchors) <= set(by_name),
          "scoring.anchor_fields: a non-empty list of profile fields")
    cols = sc.get("reference_columns", {})
    _need(set(cols.values()) <= set(by_name), "scoring.reference_columns: each column names a profile field")

    d = p.get("display", {})
    _need(all(isinstance(d.get(k), str) and d[k] for k in ("property", "model_words")), "display: property, model_words")


def load(name: str) -> Mapping:
    """The profile `name`, checked and read-only, with `fingerprint` added."""
    _need(bool(NAME.match(name)), f"not a profile name: {name!r}")
    path = HERE / f"{name}.json"
    _need(path.is_file(), f"no profile {name!r}")
    raw = json.loads(path.read_text(encoding="utf-8"))
    check(raw)
    _need(raw["profile"] == name, f"{path.name} names profile {raw['profile']!r}")
    return _frozen({**raw, "fingerprint": fingerprint(raw)})


def field(profile: Mapping, name: str) -> Mapping:
    for f in profile["fields"]:
        if f["name"] == name:
            return f
    raise KeyError(name)


def fields_with_role(profile: Mapping, role: str) -> tuple:
    return tuple(f["name"] for f in profile["fields"] if f["role"] == role)


def instructions(profile: Mapping) -> str:
    return (HERE / profile["reading"]["instructions"]).read_text(encoding="utf-8")
