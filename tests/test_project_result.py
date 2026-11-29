"""The Result screen (Stage B merge 1, step 5; owner, 2026-11-29): plain verdict sentences chosen by code, at most
three cautions chosen by code from stored facts in a fixed order, the slope's unit or meaning, the re-run comparison,
Back and Next on every step, and the spending line in dollars and cents."""
from __future__ import annotations

import re

import pytest

from hypocurate.projects import results as R
from hypocurate.projects import view as pv
from test_web_projects import load, own, stored  # noqa: F401  (fixtures and builders)
from test_web_runs import plain, signed_in


def test_the_verdict_sentences_are_chosen_from_the_verdict():
    assert R.plain_verdict("Supported", False) == [
        "Under the plan fixed before the data were read, the slope is clearly above zero, as the claim says."]
    no = R.plain_verdict("Not supported", True)
    assert no[0].startswith("Under the plan fixed before the test, the data do not show the effect")
    assert no[1] == "This is not evidence that the effect is absent."
    assert R.plain_verdict(None, False) == ["No verdict was reached."]


def project(after=True, k=-0.037, drop=0.067, shares=None):
    return {"plan_after_data": after, "run_id": None,
            "stored": {"numbers": {"primary": {"k": k}, "sets": {"without_most_influential_paper": {"k": drop}},
                                   "slope_shares": shares if shares is not None else {"Paper22": 0.39}}}}


def test_the_cautions_come_from_stored_facts_in_order_and_at_most_three():
    assert R.cautions(None, project()) == [
        "The plan was written after some of the data had been seen, so this test is not blind.",
        "Leaving out the most influential paper turns the slope from -0.037 to +0.067.",
        "One paper or dataset carries 39% of the information about the slope."]
    assert R.cautions(None, project(after=False, drop=-0.01, shares={"a": 0.2})) == []


def test_a_share_below_the_threshold_is_not_a_caution():
    assert all("information about the slope" not in c for c in R.cautions(None, project(shares={"a": 0.29})))


def test_the_slope_says_its_unit_or_what_it_is():
    assert R.slope_words({"run_id": 1})["unit"] == "MPa·µm^0.5"
    spall = R.slope_words({"run_id": None})
    assert spall["unit"] == "" and spall["what"] == "the exponent in a log-log fit of spall strength against strain rate"
    assert R.slope_words({"run_id": 1})["groups_word"] == "papers or datasets"


def test_a_re_run_that_differs_says_what_differs():
    base = {"primary": {"eligible": 178, "papers": 17, "materials": 21, "k": -0.0373, "se": 0.1215, "p": 0.6185}}
    assert R.compare_spall(base, base) == []
    other = {"primary": {**base["primary"], "eligible": 184, "k": -0.0377}}
    assert R.compare_spall(base, other) == ["eligible: stored 178, re-run 184", "k: stored -0.0373, re-run -0.0377"]


def test_the_result_page_for_a_not_supported_example(own):
    engine, url = own
    load(engine, stored())
    text = plain(signed_in(engine, url).get("/projects/spall-test/result").text)
    assert "This is not evidence that the effect is absent." in text
    assert "the exponent in a log-log fit of spall strength against strain rate" in text
    assert "to keep in mind" in text and "this test is not blind" in text
    assert "Without the plan's rules" not in text          # the spall comparison is stored, not shown (owner)


@pytest.mark.parametrize("step", pv.STEP_KEYS)
def test_every_step_has_back_and_next_except_at_the_ends(own, step):
    engine, url = own
    load(engine, stored())
    page = signed_in(engine, url).get(f"/projects/spall-test/{step}").text
    nav = re.search(r'<nav class="step-nav".*?</nav>', page, re.S).group(0)
    back, forward = pv.neighbours(step)
    assert (f"Back: {back[1]}" in nav) if back else ("Back:" not in nav)
    assert (f"Next: {forward[1]}" in nav) if forward else ("Next:" not in nav)


def test_the_spending_line_shows_dollars_and_cents(own):
    engine, url = own
    load(engine, stored())
    text = plain(signed_in(engine, url).get("/projects/spall-test/result").text)
    assert re.search(r"Model spending this month: \$\d+\.\d\d of the \$50 monthly cap", text)
    assert "per run" not in text.split("Model spending this month")[1]
