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


def plan():
    return draft.build("Spall strength rises with strain rate.", PROPOSAL, PROFILE)


def test_a_built_plan_passes_the_checks():
    PL.check(plan(), PROFILE)
    json.dumps(plan())  # plain JSON throughout


BROKEN = {
    "other profile version": lambda p: p.update(profile_fingerprint="0" * 64),
    "no positivity rule": lambda p: p["eligibility"].pop(0),
    "positivity without the predictor": lambda p: p["eligibility"][0].update(fields=["spall_strength"]),
    "band upside down": lambda p: p["eligibility"][1].update(low=400, high=300),
    "assigned value outside the band": lambda p: p["eligibility"][1].update(
        unstated="assign_by_decision", assigned_value=350, assigned_when="no temperature"),
    "assigned without saying when": lambda p: p["eligibility"][1].update(unstated="assign_by_decision",
                                                                         assigned_value=295),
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
