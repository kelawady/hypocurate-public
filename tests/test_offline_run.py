"""The offline evidence run (hypocurate/offline/run.py; Stage A, A7): each eligibility rule and its reason, the
owner's temperature rule, the categories, the tag restriction per set, the freeze, and the test through the app's own
statistics helpers. Made-up records only."""
import copy

import pytest

from hypocurate import profiles as P
from hypocurate.offline import plan as PL
from hypocurate.offline import run as RUN
from hypocurate.pipeline import statistics as st
from hypocurate.reader import records as R

PROFILE = P.load("spall_strength")
PLAN = PL.load("spall_strength_v1", PROFILE)


def cv(field, value, tag="stated", text=None):
    return R.CheckedValue(field, text or str(value), "", tag, 1, "", "q", None, "verified", value)


def rec(paper, i, *values, info=None, material="Cu"):
    checked = R.CheckedRecord(i, f"S{i}", [cv("material", None, text=material), *values])
    vals = RUN._values_from_choice(R.chosen(checked, PROFILE))
    return RUN.Rec(f"reader|{paper}|{i:04d}", "reader", paper, f"S{i}", material, vals, checked, info or {})


def base(paper, i, rate=1e5, spall=1.5, temp=None, exp="copper flyer fired from a gas gun", tag="stated",
         info=None, material="Cu"):
    values = [cv("strain_rate", rate, tag), cv("spall_strength", spall, tag),
              cv("experiment_type", None, text=exp)]
    if temp is not None:
        values.append(cv("initial_temperature", temp))
    return rec(paper, i, *values, info=info or {"non_ambient_tests": "no"}, material=material)


def reasons(records, rules=None, tags=("stated", "calculated", "figure")):
    return {k: v[0] for k, v in RUN.decide(records, rules or PLAN["eligibility"], tags, PROFILE).items()}


def test_a_complete_record_at_room_temperature_is_eligible():
    assert set(reasons([base("P1", 0, temp=295.0)]).values()) == {"eligible"}


def test_missing_or_non_positive_outcome_or_predictor():
    missing = rec("P1", 0, cv("spall_strength", 1.2), cv("experiment_type", None, text="gas gun flyer"))
    zero = base("P1", 1, rate=0.0, temp=295.0)
    got = reasons([missing, zero])
    assert got["reader|P1|0000"] == "outcome_or_predictor_missing"
    assert got["reader|P1|0001"] == "not_finite_positive"


def test_outside_the_band():
    assert reasons([base("P1", 0, temp=600.0)])["reader|P1|0000"] == "outside_band"


def test_295_k_is_assigned_only_when_the_paper_states_none_and_reports_no_non_ambient_test():
    """Owner, 2026-11-27."""
    quiet = RUN.decide([base("P1", 0), base("P1", 1)], PLAN["eligibility"], PLAN["tags_in_primary"], PROFILE)
    assert all(r == "eligible" and u["assigned"] == {"initial_temperature": 295.0} for r, u in quiet.values())
    # the paper states a temperature for another record: the unstated one is scope not confirmed
    some = reasons([base("P2", 0, temp=296.0), base("P2", 1)])
    assert some == {"reader|P2|0000": "eligible", "reader|P2|0001": "scope_not_confirmed"}
    # the paper reports a heated test (the reader's answer): scope not confirmed
    heated = reasons([base("P3", 0, info={"non_ambient_tests": "yes"})])
    assert heated["reader|P3|0000"] == "scope_not_confirmed"


def test_experiment_categories():
    got = reasons([base("P1", 0, temp=295.0, exp="direct laser ablation of the target"),
                   base("P1", 1, temp=295.0, exp="Hopkinson bar"),
                   base("P1", 2, temp=295.0, exp="aluminium flyer launched by an explosive lens")])
    assert got == {"reader|P1|0000": "category_excluded", "reader|P1|0001": "scope_not_confirmed",
                   "reader|P1|0002": "eligible"}
    no_explosive = [s["with"] for s in PLAN["sensitivity"] if s["name"] == "drop_explosively_driven"][0]
    rules = [no_explosive if r["name"] == "experiment_category" else r for r in PLAN["eligibility"]]
    assert reasons([base("P1", 2, temp=295.0, exp="aluminium flyer launched by an explosive lens")],
                   rules)["reader|P1|0002"] == "explosively_driven_excluded"


def test_a_set_s_tags_restrict_which_values_count():
    figure_only = base("P1", 0, temp=295.0, tag="figure_by_eye")
    assert reasons([figure_only])["reader|P1|0000"] == "outcome_or_predictor_missing"
    assert reasons([figure_only], tags=("stated", "figure_by_eye"))["reader|P1|0000"] == "eligible"


def test_the_freeze_changes_with_any_member_or_value():
    a = [st.Observation("x", "cu", "P1", 1e5, 1.5)]
    b = [st.Observation("x", "cu", "P1", 1e5, 1.5000001)]
    assert RUN.freeze("f", "r", "primary", a) == RUN.freeze("f", "r", "primary", list(a)) != RUN.freeze("f", "r",
                                                                                                         "primary", b)


def _many():
    out, i = [], 0
    for paper in range(12):
        for m in ("Cu", "Ta", "Ni", "Fe", "Mo", "Nb"):  # at least the 5 materials of the minimums
            for rate in (1e4, 1e5, 1e6):
                out.append(base(f"P{paper}", i, rate=rate, spall=1.0 + 0.05 * (paper % 3) + 0.1 * (rate > 5e4),
                                temp=295.0, material=m))
                i += 1
    return out


def test_the_test_uses_the_app_s_statistics_and_decision():
    result = RUN.test(_many(), PLAN, PROFILE, "made_up")
    primary = result["sets"]["primary"]
    obs = RUN.observations(_many(), RUN.decide(_many(), PLAN["eligibility"], PLAN["tags_in_primary"], PROFILE))
    f = st.fit(st.design(obs, "log10", "log10"))
    assert primary["analysis"]["estimate"] == f.estimate and primary["analysis"]["p_value"] == f.p_value
    assert primary["decision"]["state"] == "sufficient" and primary["decision"]["verdict"] == "supported"
    assert primary["calibration"]["status"] == "unavailable"
    assert set(result["sets"]) == {"primary", *(s["name"] for s in PLAN["sensitivity"])}


def test_below_the_minimums_everything_is_withheld():
    few = _many()[:9]  # one paper
    primary = RUN.test(few, PLAN, PROFILE, "few")["sets"]["primary"]
    assert primary["analysis"]["withheld"] and primary["analysis"]["estimate"] is None
    assert primary["decision"]["state"] == "below_minimums" and primary["decision"]["verdict"] is None


def test_without_the_plan_is_descriptive_and_gives_no_verdict():
    out = RUN.descriptive(_many(), PLAN, PROFILE, "made_up")
    assert out["descriptive"]["label"] == "descriptive; not the plan's test"
    assert "verdict" not in out["descriptive"] and "p_value" not in out["descriptive"]
