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


# Plan v2 (reader version 2), locked before any version 2 reading (owner, 2026-11-28: approved with two edits).
SPALL_PLAN_V2 = "16c24bbd30661cd3636d0d212b3b83b9d1bc261b794a1962d0e8f28b67f0a786"
PROFILE_V2 = P.load("spall_strength_v2")


def test_the_locked_spall_plan_v2_is_unchanged():
    locked = PL.load("spall_strength_v2", PROFILE_V2)
    assert PL.fingerprint(locked) == SPALL_PLAN_V2
    assert locked["profile_fingerprint"] == PROFILE_V2["fingerprint"]


def test_plan_v2_keeps_plan_v1_s_model_eligibility_and_minimums():
    v1, v2 = PL.load("spall_strength_v1", PROFILE), PL.load("spall_strength_v2", PROFILE_V2)
    for key in ("claim", "question_as_tested", "eligibility", "model", "sufficiency", "calibration", "runs"):
        assert v2[key] == v1[key], key


def test_plan_v2_s_labels_and_sensitivity_sets():
    v2 = PL.load("spall_strength_v2", PROFILE_V2)
    assert "outside plausible range" not in v2["labels_in_primary"] and "alternate" not in v2["labels_in_primary"]
    assert set(v2["labels_in_primary"]) | {"outside plausible range", "alternate"} == set(PROFILE_V2["labels"])
    dropped = {lab for s in v2["sensitivity"] if s["kind"] == "drop_labels" for lab in s["labels"]}
    assert dropped == set(v2["labels_in_primary"])           # every primary label has a set that drops it
    kinds = {s["kind"] for s in v2["sensitivity"]}
    assert {"add_labels", "keep_possible_duplicates", "without_most_influential_paper"} <= kinds
    assert v2["label_inheritance"] is True and v2["duplicate_rule"]["tolerance"] == 0.02
    assert v2["human_records"]["labels"] == "none"
    g = v2["paper_groups"]
    assert (len(g["development"]), len(g["diagnosed"]), len(g["held_out"])) == (8, 6, 16)


@pytest.mark.parametrize("change, message", [
    (lambda p: (p["labels_in_primary"].append("outside plausible range"),
                p.update(sensitivity=[s for s in p["sensitivity"] if s["kind"] != "add_labels"])), "never enters"),
    (lambda p: p["labels_in_primary"].append("no such label"), "labels_in_primary"),
    (lambda p: p.update(label_inheritance=False), "label_inheritance"),
    (lambda p: p["duplicate_rule"].update(tolerance=0.05), "duplicate_rule"),
    (lambda p: p["human_records"].update(labels="some"), "human_records"),
    (lambda p: p["paper_groups"]["held_out"].append("Paper3"), "paper_groups"),
    (lambda p: p["sensitivity"].append({"name": "bad", "kind": "add_labels", "labels": ["derived"]}), "not in the primary"),
])
def test_a_broken_format_2_plan_is_refused(change, message):
    plan = copy.deepcopy(PL.load("spall_strength_v2", PROFILE_V2))
    change(plan)
    with pytest.raises(PL.PlanError, match=message):
        PL.check(plan, PROFILE_V2)


def test_format_2_kinds_are_refused_in_a_format_1_plan():
    plan = copy.deepcopy(PL.load("spall_strength_v1", PROFILE))
    plan["sensitivity"].append({"name": "x", "kind": "drop_labels", "labels": ["derived"]})
    with pytest.raises(PL.PlanError, match="kind must be one of"):
        PL.check(plan, PROFILE)


def test_the_plan_v2_1_draft_differs_from_plan_v2_only_as_listed():
    # owner, 2026-11-28 (after round 1): a draft beside the locked plan v2, not locked; the claim, model, eligibility
    # rules, minimums and the human-records statement are plan v2's (and plan v1's)
    p21 = P.load("spall_strength_v2_1")
    v2, v21 = PL.load("spall_strength_v2", PROFILE_V2), PL.load("spall_strength_v2_1", p21)
    for same in ("claim", "question_as_tested", "eligibility", "tags_in_primary", "model", "sufficiency",
                 "calibration", "runs", "human_records", "paper_groups", "claims_by_group", "minimums_review",
                 "record_rules", "label_inheritance"):
        assert v21[same] == v2[same], same
    changed = {k for k in set(v2) | set(v21) if v2.get(k) != v21.get(k)}
    assert changed == {"profile", "profile_fingerprint", "labels_in_primary", "duplicate_rule", "label_sets_scope",
                       "sensitivity", "drafted", "approved", "changes_from_plan_v2"}
    assert v21["approved"]["by"] == "owner" and "LOCKED" in v21["drafted"]["status"]
    assert set(v21["labels_in_primary"]) - set(v2["labels_in_primary"]) == {"readings disagree",
                                                                             "assumed room temperature"}
    assert "average slope" not in v21["labels_in_primary"]
    names2 = [s["name"] for s in v2["sensitivity"]]
    assert [s["name"] for s in v21["sensitivity"]] == names2 + ["drop_readings_disagree", "add_average_slope"]
    # profile v2.1 = profile v2 plus two labels and two optional preferences
    import json as _json
    a = _json.loads((P.HERE / "spall_strength_v2.json").read_text(encoding="utf-8"))
    b = _json.loads((P.HERE / "spall_strength_v2_1.json").read_text(encoding="utf-8"))
    assert {k for k in set(a) | set(b) if a.get(k) != b.get(k)} == {"profile", "version", "description", "labels",
                                                                    "conflict_preferences", "record_rules"}
    assert b["labels"] == a["labels"] + ["readings disagree", "average slope", "assumed room temperature"]
    assert b["record_rules"]["assumed_room_temperature"]["value"] == 295
    assert [x["kind"] for x in b["conflict_preferences"]][-2:] == ["narrower_series", "not_strictly_last"]
    assert PL.fingerprint(v2) == SPALL_PLAN_V2                      # plan v2 stays as locked


SPALL_PLAN_V2_1 = "1c37574019371d5d368a69fcefe7b5af63a1ce435320de0e4fc1683c94c1c783"
PROFILE_V2_1 = "f8f231450673c27de06dc7e93ae02538ecfd56eb74bab9c17c20782b63224f69"


def test_the_locked_spall_plan_v2_1_and_profile_v2_1_are_unchanged():
    # locked by the owner, 2026-11-28, after development round 1 and before any held-out paper was read by version 2
    p21 = P.load("spall_strength_v2_1")
    assert p21["fingerprint"] == PROFILE_V2_1
    assert PL.fingerprint(PL.load("spall_strength_v2_1", p21)) == SPALL_PLAN_V2_1
