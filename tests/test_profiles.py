"""Property profiles (hypocurate/profiles; final phase, Stage A, owner 2026-11-27): the format's rules, refusal of a
broken profile as a whole, the fingerprint, and the reading text's blinding (CLAUDE.md rule 2: the reader is not told
the claim or its direction)."""
import copy
import json
import re

import pytest

from hypocurate import profiles as P

SPALL = json.loads((P.HERE / "spall_strength.json").read_text(encoding="utf-8"))


def test_the_spall_profile_loads_read_only_with_its_fingerprint():
    p = P.load("spall_strength")
    assert p["fingerprint"] == P.fingerprint(SPALL)
    assert re.fullmatch(r"[0-9a-f]{64}", p["fingerprint"])
    with pytest.raises(TypeError):
        p["test"]["alpha"] = 0.1


def test_the_spall_test_is_log_spall_strength_against_log_strain_rate():
    t = P.load("spall_strength")["test"]
    assert (t["outcome"]["field"], t["outcome"]["transformation"]) == ("spall_strength", "log10")
    assert (t["predictor"]["field"], t["predictor"]["transformation"]) == ("strain_rate", "log10")
    assert (t["baseline"], t["cluster"], t["alpha"], t["alternative"]) == ("material", "paper", 0.05, "greater")
    assert dict(t["sufficiency"]["minimums"]) == {"min_records": 30, "min_materials": 5, "min_groups": 10,
                                                  "min_resid_df": 10}


def test_every_column_of_the_curated_table_maps_to_one_field():
    p = P.load("spall_strength")
    cols = p["scoring"]["reference_columns"]
    assert len(cols) == 36 and len(set(cols.values())) == 36
    assert set(cols.values()) == {f["name"] for f in p["fields"]}


def test_every_field_is_in_one_scoring_group():
    p = P.load("spall_strength")
    grouped = [n for g in p["scoring"]["field_groups"].values() for n in g]
    assert sorted(grouped) == sorted(f["name"] for f in p["fields"] if f["role"] != "record_label")


def test_the_fingerprint_changes_with_any_value():
    changed = copy.deepcopy(SPALL)
    changed["test"]["sufficiency"]["minimums"]["min_records"] = 31
    assert P.fingerprint(changed) != P.fingerprint(SPALL)


BROKEN = {
    "unknown unit": lambda p: p["fields"][4].update(unit="furlong"),
    "two outcomes": lambda p: p["fields"][4].update(role="outcome"),
    "duplicate field": lambda p: p["fields"].append(dict(p["fields"][0])),
    "text with a unit": lambda p: p["fields"][0].update(unit="mm"),
    "unknown transformation": lambda p: p["test"]["outcome"].update(transformation="cube_root"),
    "outcome not the outcome field": lambda p: p["test"]["outcome"].update(field="strain_rate"),
    "missing minimum": lambda p: p["test"]["sufficiency"]["minimums"].pop("min_resid_df"),
    "alpha too large": lambda p: p["test"].update(alpha=0.6),
    "one distinct value": lambda p: p["test"].update(min_distinct_predictor_values=1),
    "unknown eligibility rule": lambda p: p["eligibility"].append({"rule": "vibes", "field": "material"}),
    "eligibility on unknown field": lambda p: p["eligibility"].append({"rule": "floor", "field": "colour"}),
    "missing instructions file": lambda p: p["reading"].update(instructions="nowhere.md"),
    "unknown source tag": lambda p: p.update(source_priority=["stated", "recalled", "figure", "figure_by_eye"]),
    "by eye above measured": lambda p: p.update(source_priority=["stated", "calculated", "figure_by_eye", "figure"]),
    "field in two groups": lambda p: p["scoring"]["field_groups"]["other"].append("spall_strength"),
    "column to unknown field": lambda p: p["scoring"]["reference_columns"].update({"X": "colour"}),
    "anchor not a field": lambda p: p["scoring"]["anchor_fields"].append("colour"),
    "no calibration key": lambda p: p["test"].pop("calibration"),
    "wrong format": lambda p: p.update(format=2),
}


@pytest.mark.parametrize("name", sorted(BROKEN))
def test_a_broken_profile_is_refused(name):
    p = copy.deepcopy(SPALL)
    BROKEN[name](p)
    with pytest.raises(P.ProfileError):
        P.check(p)


def test_an_unknown_profile_name_is_refused():
    for name in ("no_such_property", "../spall_strength", "Spall"):
        with pytest.raises(P.ProfileError):
            P.load(name)


# Words that would tell the reader the claim or its direction (CLAUDE.md rule 2).
DIRECTION = re.compile(r"\b(hypothes\w*|claims?|verdict|increas\w*|decreas\w*|rises?|rising|falls?|higher|lower|"
                       r"depend\w*|sensitiv\w*|correlat\w*|trend\w*|slope of)\b", re.IGNORECASE)


@pytest.mark.parametrize("name", ["spall_strength", "spall_strength_v2"])
def test_the_reading_text_does_not_state_the_claim_or_its_direction(name):
    p = P.load(name)
    text = P.instructions(p) + " ".join(f["definition"] for f in p["fields"]) + p["description"]
    assert DIRECTION.findall(text) == []


def test_profile_v2_holds_the_owner_s_decisions():
    """Reader version 2 (owner, 2026-11-28): labels, plausible ranges, unit rereads, conflict preferences, the
    duplicate tolerance and the trace cross-check threshold, checked as format 2; profile v1 is unchanged."""
    v1, v2 = P.load("spall_strength"), P.load("spall_strength_v2")
    assert v1["fingerprint"].startswith("1dd3cdb5") and v2["format"] == 2 and v2["version"] == 2
    assert v2["plausible_ranges"]["initial_density"] == (0.5, 23.0)
    assert v2["plausible_ranges"]["spall_strength"] == (0.01, 50.0)
    prefs = {x["kind"]: x["prefer"] for x in v2["conflict_preferences"]}
    assert prefs["spall_strength_two_methods"] == "acoustic" and prefs["trace_vision_vs_pixel"] == "vision"
    assert v2["duplicates"]["tolerance"] == 0.02 and v2["trace_cross_check"]["share_of_axis"] == 0.05
    assert ("g/cm³", "kg/m³") in v2["unit_reread_groups"]
    assert {f["name"] for f in v2["fields"]} == {f["name"] for f in v1["fields"]}


@pytest.mark.parametrize("change, message", [
    (lambda p: p.pop("labels"), "missing"),
    (lambda p: p["plausible_ranges"].update(spall_strength=[5.0, 1.0]), "low < high"),
    (lambda p: p["plausible_ranges"].update(material=[1.0, 2.0]), "not a number field"),
    (lambda p: p["conflict_preferences"].pop(), "exactly one entry"),
    (lambda p: p["labels"].remove("derived"), "required"),
])
def test_a_broken_format_2_profile_is_refused(change, message):
    import json
    raw = json.loads((P.HERE / "spall_strength_v2.json").read_text(encoding="utf-8"))
    change(raw)
    with pytest.raises(P.ProfileError, match=message):
        P.check(raw)


def test_the_marsh_reference_table_records_name_value_unit_and_page_for_every_value():
    # Decision 4 (owner, 2026-11-28): Marsh (1980) only; density and c0 only; each value with Marsh's name, the value,
    # the unit and the page; a material Marsh does not cover (or a c0 Marsh does not print) gets nothing.
    import json
    from hypocurate.reader import values as V
    t = json.loads((P.HERE / "spall_strength_v2.reference.json").read_text(encoding="utf-8"))
    assert "ISBN 0-520-04008-2" in t["source"] and t["fields"] == ["initial_density", "bulk_sound_speed"]
    seen = set()
    for m in t["materials"]:
        assert m["marsh_name"] and m["for_materials"]
        for v in m["values"]:
            assert v["field"] in t["fields"] and isinstance(v["page"], int) and 13 <= v["page"] <= 658
            assert v["unit"] in ("g/cm³", "km/s") and V.parse(v["text"]) is not None
            seen.add((m["marsh_name"], v["field"]))
        for name in m["for_materials"]:
            assert name not in t["not_in_marsh"]
    assert ("IRON", "initial_density") in seen and ("IRON", "bulk_sound_speed") not in seen   # no fit printed
    assert len(t["materials"]) == 13
