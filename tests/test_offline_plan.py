"""The offline plan (hypocurate/offline; Stage A, A5): the format's rules, refusal as a whole, and what the Planner is
given (counts only). The locked plan's fingerprint is pinned here once the owner has approved it."""
import copy
import json

import pytest

from hypocurate import profiles as P
from hypocurate.offline import draft
from hypocurate.offline import plan as PL
from hypocurate.scoring.reference_table import Cell, ReferenceRecord

PROFILE = P.load("spall_strength")
PROPOSAL = {"question_as_tested": "Does log10 spall strength increase with log10 strain rate at 290-300 K?",
            "temperature_band": {"low_K": 290, "high_K": 300, "unstated": "exclude", "reason": "r"},
            "experiment_types": {"words": ["impact"], "reason": "r"},
            "tags_in_primary": ["stated", "calculated", "figure"],
            "sensitivity": [{"name": "without_most_influential_paper", "kind": "without_most_influential_paper",
                             "description": "d"}],
            "open_questions": []}


LABELS = {"Planar Impact": {"category": "flyer_plate_impact", "explosively_driven": False, "why": "w"},
          "Explosive": {"category": "flyer_plate_impact", "explosively_driven": True, "why": "w"}}


def plan():
    return draft.build("Spall strength rises with strain rate.", PROPOSAL, PROFILE, LABELS)


def test_a_built_plan_passes_the_checks():
    PL.check(plan(), PROFILE)
    json.dumps(plan())  # plain JSON throughout


BROKEN = {
    "other profile version": lambda p: p.update(profile_fingerprint="0" * 64),
    "no positivity rule": lambda p: p["eligibility"].pop(0),
    "positivity without the predictor": lambda p: p["eligibility"][0].update(fields=["spall_strength"]),
    "band upside down": lambda p: p["eligibility"][1].update(low=400, high=300),
    "assigned value outside the band": lambda p: p["eligibility"][1].update(
        unstated="assign_if_paper_states_none", assigned_value=350, assigned_when="no temperature"),
    "assigned without saying when": lambda p: p["eligibility"][1].update(unstated="assign_if_paper_states_none",
                                                                         assigned_value=295),
    "category not in the profile": lambda p: p["eligibility"][2].update(categories=["tea_ceremony"]),
    "label mapped to an unknown category": lambda p: p["eligibility"][2]["label_map"].update(
        {"X": {"category": "nope", "explosively_driven": False, "why": "w"}}),
    "label mapped without a reason": lambda p: p["eligibility"][2]["label_map"].update(
        {"X": {"category": "laser_driven", "explosively_driven": False, "why": ""}}),
    "unmapped kept": lambda p: p["eligibility"][2].update(unmapped="keep"),
    "unknown rule": lambda p: p["eligibility"].append({"name": "vibes", "rule": "vibes"}),
    "duplicate rule name": lambda p: p["eligibility"].append(dict(p["eligibility"][2])),
    "a different model": lambda p: p["model"].update(alpha=0.1),
    "a different transformation": lambda p: p["model"]["predictor"].update(transformation="identity"),
    "unknown tag": lambda p: p.update(tags_in_primary=["stated", "recalled"]),
    "missing minimum": lambda p: p["sufficiency"]["minimums"].pop("min_groups"),
    "calibration neither way": lambda p: p.update(calibration={"methods": []}),
    "dropping the positivity rule": lambda p: p["sensitivity"].append(
        {"name": "x", "kind": "drop_rule", "rule": "outcome_and_predictor_positive"}),
    "sensitivity on no rule": lambda p: p["sensitivity"].append({"name": "x", "kind": "drop_rule", "rule": "nope"}),
    "pooled runs": lambda p: p.update(runs=["all_records_together"]),
    "three runs only": lambda p: p.update(runs=p["runs"][:3]),
}


@pytest.mark.parametrize("name", sorted(BROKEN))
def test_a_broken_plan_is_refused(name):
    p = plan()
    BROKEN[name](p)
    with pytest.raises(PL.PlanError):
        PL.check(p, PROFILE)


def test_the_fingerprint_follows_every_change():
    a, b = plan(), plan()
    b["eligibility"][1]["high"] = 300.5
    assert PL.fingerprint(a) == PL.fingerprint(copy.deepcopy(a)) != PL.fingerprint(b)


def test_the_planner_is_given_counts_only():
    """CLAUDE.md rule 2: the Planner sees counts, never an outcome or predictor value."""
    refs = [ReferenceRecord("P1", "S1", 3, {"material": Cell("Cu"), "spall_strength": Cell("1.234567", 1.234567),
                                            "strain_rate": Cell("765432.1", 765432.1),
                                            "initial_temperature": Cell("298", 298.0),
                                            "experiment_type": Cell("Planar Impact")}),
            ReferenceRecord("P1", "S2", 4, {"material": Cell("Cu"), "spall_strength": Cell("1.987654", 1.987654),
                                            "strain_rate": Cell("123456.7", 123456.7),
                                            "initial_temperature": Cell("296", 296.0),
                                            "experiment_type": Cell("Planar Impact")})]
    n = draft.counts(refs, PROFILE)
    request = draft.planner_request("Spall strength rises with strain rate.", PROFILE, n)
    for planted in ("1.234567", "765432", "1.987654", "123456", "298", "296"):
        assert planted not in request, planted
    assert n["materials_with_two_or_more_distinct_predictor_values_at_290_300_K"] == 1


from hypocurate.offline.categories import classify  # noqa: E402


@pytest.mark.parametrize("text,want", [
    ("Planar Impact", ("flyer_plate_impact", False)),                       # the plan's label map
    ("explosive", ("flyer_plate_impact", True)),                            # label, any case
    ("aluminium flyer plate launched by an explosive lens", ("flyer_plate_impact", True)),
    ("flyer fired from a single-stage gas gun", ("flyer_plate_impact", False)),
    ("laser-launched flyer", ("flyer_plate_impact", False)),                # whatever launches the flyer
    ("direct laser ablation of the target", ("laser_driven", False)),
    ("explosive charge in contact with the sample", ("direct_explosive_loading", True)),
    ("Hopkinson bar", None),                                                # scope not confirmed
    ("", None),
])
def test_an_experiment_is_mapped_to_a_category_or_not_at_all(text, want):
    assert classify(text, plan()["eligibility"][2], PROFILE) == want


# --- The rules lock (CLAUDE.md rule 3; owner's approval of 2026-11-27) --------------------------------------------
# The spall plan was locked before any reader record was gathered. Changing the plan file changes this fingerprint
# and fails this test: a new plan is a new file (v2) with its own approval, never an edit of v1.
SPALL_PLAN_V1 = "94b4ecc6542a9b37ece5da8f006bb9eba0f0086b8ed267557b0d921925b58d63"


def test_the_locked_spall_plan_is_unchanged():
    locked = PL.load("spall_strength_v1", PROFILE)
    assert PL.fingerprint(locked) == SPALL_PLAN_V1


def test_the_locked_plan_maps_every_label_of_the_curated_table_to_flyer_plate_impact():
    rule = PL.load("spall_strength_v1", PROFILE)["eligibility"][2]
    assert len(rule["label_map"]) == 15
    for label, entry in rule["label_map"].items():
        assert classify(label, rule, PROFILE) == ("flyer_plate_impact", label == "Explosive")


def test_the_locked_plan_has_four_separate_runs_and_the_owner_s_temperature_rule():
    locked = PL.load("spall_strength_v1", PROFILE)
    assert locked["runs"] == list(PL.RUNS) and len(PL.RUNS) == 4
    band = locked["eligibility"][1]
    assert (band["low"], band["high"], band["unstated"], band["assigned_value"]) == (290, 300,
                                                                                     "assign_if_paper_states_none", 295.0)
    names = [s["name"] for s in locked["sensitivity"]]
    assert "drop_explosively_driven" in names and "exclude_assigned_temperature" in names
    assert "add_explosive" not in names
