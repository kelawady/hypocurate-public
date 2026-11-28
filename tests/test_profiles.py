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


def test_the_reading_text_does_not_state_the_claim_or_its_direction():
    p = P.load("spall_strength")
    text = P.instructions(p) + " ".join(f["definition"] for f in p["fields"]) + p["description"]
    assert DIRECTION.findall(text) == []
