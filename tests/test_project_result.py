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
    assert no[0].startswith("Under the plan's rules, the data do not show the effect")   # owner, 2026-11-29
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


def test_the_re_run_tolerance_and_missing_and_non_finite_values():
    """The review of the merge 1 packet, point 6: RERUN_TOLERANCE is relative (absolute below 1); counts are equal only
    when they are the same whole number; a value missing on one side only differs; two missing values agree; a value
    that is not finite never equals anything, itself included, so it is always reported."""
    t = R.RERUN_TOLERANCE
    assert t == 1e-9
    assert R.same(424.9, 424.9 * (1 + 0.5 * t)) and not R.same(424.9, 424.9 * (1 + 2 * t))
    assert R.same(0.001, 0.001 + 0.5 * t) and not R.same(0.001, 0.001 + 2 * t)          # below 1: absolute
    assert R.same(178, 178) and not R.same(179, 178)
    assert R.same(None, None) and not R.same(None, 0.5) and not R.same(0.5, None)
    nan, inf = float("nan"), float("inf")
    assert not R.same(nan, nan) and not R.same(inf, inf) and not R.same(nan, 1.0) and not R.same(1.0, inf)
    base = {"primary": {"eligible": 178, "papers": 17, "materials": 21, "k": -0.0373, "se": 0.1215, "p": 0.6185}}
    beyond = {"primary": {**base["primary"], "k": -0.0373 * (1 + 3 * t) - 3 * t}}
    assert R.compare_spall(base, beyond) == [f"k: stored -0.0373, re-run {beyond['primary']['k']}"]
    within = {"primary": {**base["primary"], "k": -0.0373 + 0.5 * t}}
    assert R.compare_spall(base, within) == []
    missing = {"primary": {**base["primary"], "p": None}}
    assert R.compare_spall(base, missing) == ["p: stored 0.6185, re-run None"]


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



# --- re-run the test --------------------------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def frozen(admin, database_url, template_database):
    from hypocurate.pipeline import analysis
    from pipeline_fixtures import frozen_run
    with frozen_run(admin, database_url, template_database, sources=("mpea", "tamu_fcc")) as (engine, rid):
        analysis.run_statistics(engine, rid)
        yield engine, rid


def test_the_grain_size_re_run_reproduces_every_stored_analysis_of_the_run(frozen):
    """Option 2 (owner, 2026-11-29): rebuilt from the stored records, the same statistics function, every stored
    analysis (pooled, per source, sensitivity) equal."""
    engine, rid = frozen
    out = R.grain_rerun(engine, rid)
    assert out["matches"] and out["differences"] == [] and out["compared"] >= 3


def test_a_grain_size_re_run_that_reads_a_value_differently_is_caught(frozen, monkeypatch):
    """The check is real: a rebuild that reads one quantity differently does not pass as a match."""
    engine, rid = frozen
    import hypocurate.access.fields as F
    real = F._number
    monkeypatch.setattr(F, "_number", lambda v: None if real(v) is None else real(v) * 1.001)
    out = R.grain_rerun(engine, rid)
    assert not out["matches"] and any("estimate" in d for d in out["differences"])


def test_the_re_run_button_stores_a_re_run_and_says_what_differs(own):
    """A re-run never changes the stored result: it is a row of its own. A synthetic stored result is not what the
    frozen test gives on its records, so the screen says what differs."""
    engine, url = own
    load(engine, stored())
    c = signed_in(engine, url)
    from test_web_runs import token
    assert c.post("/projects/spall-test/rerun", data={"csrf_token": "wrong"}).status_code in (400, 403)
    r = c.post("/projects/spall-test/rerun", data={"csrf_token": token(c)})
    assert r.status_code == 303
    from sqlalchemy import text
    with engine.connect() as conn:
        kinds = conn.execute(text("SELECT kind, matches_stored FROM project_result ORDER BY id")).all()
    assert [k.kind for k in kinds] == ["stored", "re_run"] and kinds[1].matches_stored is False
    shown = plain(c.get("/projects/spall-test/result").text)
    # owner, 2026-11-29 (stop 4): the newest re-run is a box beside the button, saying what differs
    assert "Re-run finished: differs from the stored result." in shown and "What differs: " in shown


def test_the_re_run_result_box_sits_under_the_button_side_by_side_and_earlier_ones_are_folded(own):
    """Owner, 2026-11-29 (stop 4, fix 1): after a re-run the page opens at a result box directly under the button,
    "Re-run finished", with the stored and re-run slope, uncertainty and records side by side, styled for a match or
    a difference; the button says it is working and cannot be clicked twice; earlier re-runs are folded, newest first."""
    import re as re_
    from test_web_runs import token
    engine, url = own
    load(engine, stored())
    c = signed_in(engine, url)
    for _ in range(3):
        r = c.post("/projects/spall-test/rerun", data={"csrf_token": token(c)})
        assert r.status_code == 303 and r.headers["location"] == "/projects/spall-test/result#rerun-result"
    page = c.get("/projects/spall-test/result").text
    box = page[page.index('id="rerun-result"') - 60:]
    box = box[:box.index("</div>")]
    assert 'class="rerun-result differs"' in box and "Re-run finished" in box
    assert page.index("Re-run the test</button>") < page.index('id="rerun-result"')      # directly under the button
    cells = re_.findall(r"<td>([^<]*)</td>", box)
    assert cells[:3] == ["Slope", "-0.037", cells[2]] and cells[3] == "Uncertainty (one standard error)"
    assert cells[6] == "Records" and cells[7] == "178"
    assert 'data-working="Re-running… (a few seconds)"' in page and 'class="rerun-form"' in page
    assert '<script src="/static/rerun.js" defer></script>' in page
    assert "Earlier re-runs: 2" in plain(page)
    # the flag is shown once: a later visit says "Latest re-run", not "Re-run finished"
    again = plain(c.get("/projects/spall-test/result").text)
    assert "Latest re-run, " in again and "Re-run finished" not in again


def test_the_re_run_script_disables_the_button_while_it_works():
    from pathlib import Path
    js = (Path(__file__).resolve().parent.parent / "hypocurate/web/static/rerun.js").read_text()
    assert "button.disabled = true" in js and "data-working" in js and "event.preventDefault()" in js


def test_back_is_at_the_left_and_next_at_the_right():
    """Owner, 2026-11-29 (stop 4, fix 2): restored after step 7's style change removed it."""
    css = REPO_STYLE.read_text()
    assert re.search(r"\.step-nav\s*\{[^}]*display:\s*flex[^}]*justify-content:\s*space-between", css)


REPO_STYLE = __import__("pathlib").Path(__file__).resolve().parent.parent / "hypocurate/web/static/style.css"


def test_the_baselines_are_removed_so_the_shared_slope_is_the_line():
    from hypocurate.projects import plot as PP
    pts = [("a", 1.0, 10.0), ("a", 2.0, 12.0), ("b", 1.0, 20.0), ("b", 3.0, 24.0)]
    assert PP.baselines_removed(pts, 2.0) == [(1.0, 2.0), (2.0, 4.0), (1.0, 2.0), (3.0, 6.0)]
    assert PP.sup("1/√(grain size), µm^-0.5") == "1/√(grain size), µm⁻⁰·⁵" and PP.sup("MPa·µm^0.5") == "MPa·µm⁰·⁵"


def test_the_plots_text_is_page_text_at_body_size_so_it_cannot_shrink_with_the_drawing():
    # owner, 2026-11-29: the plot's text was smaller on screen than the body text because text inside an SVG is scaled
    # with the drawing. Every word and number is now HTML outside the SVG, and the stylesheet sets it to 1rem, the
    # body size, with nothing scaling it.
    import re
    from hypocurate.projects import plot as PP
    out = str(PP.svg([(0.1, 1.0), (0.3, 2.0)], [{"k": 5.0, "x0": 0.2, "y0": 1.5, "label": "Slope 5.0"},
                                               {"k": 4.0, "x0": 0.2, "y0": 1.5, "label": "Without the plan", "light": True}],
                     "1/√(grain size), µm^-0.5", "Yield strength, MPa"))
    drawings = re.findall(r"<svg.*?</svg>", out, flags=re.S)
    assert drawings and not any(re.search(r"<(text|tspan|foreignObject)\b", d) for d in drawings)
    outside = re.sub(r"<svg.*?</svg>", "", out, flags=re.S)
    assert "µm<sup>−0.5</sup>" in outside and "Yield strength, MPa" in outside
    assert "Slope 5.0" in outside and "Without the plan" in outside
    assert re.findall(r'class="plot-tick"[^>]*>0.1<', outside) or "0.1<" in outside
    css = (REPO_STYLE).read_text()
    body = re.search(r"body \{[^}]*font: (1rem)/", css)
    assert body
    for rule in (".result-figure {", ".plot-y-ticks, .plot-x-ticks {", ".plot-y-title, .plot-x-title {", ".plot-key {"):
        block = css[css.index(rule):css.index("}", css.index(rule))]
        assert "font-size: 1rem" in block, rule
    plot_rules = [m.group(0) for m in re.finditer(r"\.(?:plot-(?:y|x|tick|key|grid)|result-figure)[^{]*\{[^}]*\}", css)]
    assert not any(re.search(r"transform:\s*scale|zoom|font-size:(?!\s*1rem\b)", r) for r in plot_rules), plot_rules


def test_the_comparison_without_the_plan_counts_and_fits_what_the_rules_say(frozen):
    """Register 'result_comparison_without_plan' (owner, 2026-11-29): every record of the frozen pool that gives both
    values, with the plan's rules switched off; only the model's own requirement (two distinct grain sizes per alloy)
    stays on. Each scope rule of the locked plan also alone, and the temperature rule needs a number stated. Counted
    here independently from the run's records CSV; a comparison, with no p-value and no verdict."""
    import csv
    import io
    from hypocurate.pipeline import narrowing, statistics as st, workbook
    engine, rid = frozen
    body = workbook.records_csv(engine, rid)
    rows = [r for r in csv.DictReader(io.StringIO("\n".join(x for x in body.splitlines() if not x.startswith("#"))))
            if r.get("grain_size") and r.get("yield_strength")]

    def used(rs):
        sizes = {}
        for r in rs:
            sizes.setdefault(r["alloy"], set()).add(float(r["grain_size"]))
        return sum(1 for r in rs if len(sizes[r["alloy"]]) >= 2)

    out = R.grain_comparison(engine, rid)
    no = out["no_plan"]
    assert no["records_given"] == len(rows) and no["records_used"] == used(rows) and len(no["points"]) == used(rows)
    assert no["label"] == st.DESCRIPTIVE_LABEL and "p" not in no and "verdict" not in no
    assert no["k"] is not None and no["se"] is not None

    def temperature(r):
        return r["test_temperature"] != "" and narrowing.RT_MIN <= float(r["test_temperature"]) <= narrowing.RT_MAX
    by_rule = {x["rule"]: x for x in out["per_rule"]}
    assert set(by_rule) == {"Phase", "Test type", "Temperature"}
    assert by_rule["Temperature"]["records_given"] == sum(1 for r in rows if temperature(r))
    assert by_rule["Temperature"]["words"] == f"room temperature only ({narrowing.RT_MIN:g} to {narrowing.RT_MAX:g} °C, a number stated)"
    assert by_rule["Phase"]["records_given"] == sum(1 for r in rows if r["phase_class"] == "FCC")
    assert by_rule["Test type"]["records_given"] == sum(1 for r in rows if r["test_type"] == "tension")
    every = [r for r in rows if temperature(r) and r["phase_class"] == "FCC" and r["test_type"] == "tension"]
    assert out["all_rules"]["records_given"] == len(every) and out["all_rules"]["records_used"] == used(every)


def test_the_comparison_groups_each_record_as_the_test_does_texas_am_as_one_dataset(frozen):
    """Owner, 2026-11-29 (option A): each record's group in the comparison is the test's own under the locked plan's
    grouping for its source. In this run (MPEA and Texas A&M), MPEA's records are grouped by paper and every Texas A&M
    record falls in the one group of the whole dataset, never one group per record."""
    import csv
    import io
    from hypocurate.pipeline import eligibility, workbook
    from hypocurate.sources.normalize import doi_group_key
    from sqlalchemy import text
    engine, rid = frozen
    with engine.connect() as c:
        plan = c.execute(text("SELECT content FROM plan WHERE run_id = :r"), dict(r=rid)).scalar_one()
    grouping = eligibility.settings(plan).grouping
    assert grouping["tamu_fcc"] == "dataset" and grouping["mpea"] == "paper"
    body = workbook.records_csv(engine, rid)
    rows = [r for r in csv.DictReader(io.StringIO("\n".join(x for x in body.splitlines() if not x.startswith("#"))))
            if r.get("grain_size") and r.get("yield_strength")]
    tamu = [r for r in rows if r["source"] == "tamu_fcc"]
    assert len(tamu) >= 2                                       # the run holds Texas A&M records to group
    assert {R.comparison_group(r, grouping) for r in tamu} == {"dataset:tamu_fcc"}
    for r in rows:
        if r["source"] == "mpea" and r["paper DOI"]:
            assert R.comparison_group(r, grouping) == f"paper:{doi_group_key(r['paper DOI'])}"
    # the fit's group count is the test's: MPEA's papers plus the one Texas A&M dataset, counted independently here
    sizes = {}
    for r in rows:
        sizes.setdefault(r["alloy"], set()).add(float(r["grain_size"]))
    kept = [r for r in rows if len(sizes[r["alloy"]]) >= 2]
    expected = {f"paper:{doi_group_key(r['paper DOI'])}" if r["source"] == "mpea" and r["paper DOI"]
                else "dataset:tamu_fcc" if r["source"] == "tamu_fcc" else f"record:{r['record']}" for r in kept}
    assert R.grain_comparison(engine, rid)["no_plan"]["groups"] == len(expected)
    assert any(r["source"] == "tamu_fcc" for r in kept)
