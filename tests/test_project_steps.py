"""The Claim, Plan, Dataset and Export steps (Stage B merge 1, step 8; owner, 2026-11-29): the spall plan's rules in a
plain table written from the locked plan itself; the Dataset step's counts first, adding up; the spall records as a
CSV, one row per record kept, with spreadsheet formulas neutralised."""
from __future__ import annotations

import copy
import csv
import io
import json

from hypocurate import profiles as P
from hypocurate.offline import plan as PL
from hypocurate.projects import steps as ST
from test_example_bundle import PROFILE, example
from test_web_projects import load, own, stored  # noqa: F401
from test_web_runs import plain, signed_in


def spall_plan():
    return PL.load(PROFILE, P.load(PROFILE))


def test_the_spall_plan_rows_are_written_from_the_locked_plan():
    rows = {r["part"]: r["setting"] for r in ST.spall_plan_rows(spall_plan())}
    assert list(rows) == ["The question as tested", "Which records count", "Which values count", "Possible duplicates",
                          "The model", "The test", "Enough data", "Sensitivity sets"]
    assert "initial temperature 290–300 K" in rows["Which records count"]
    assert "taken as 295 K" in rows["Which records count"] and "fixed list of 15 descriptions" in rows["Which records count"]
    assert rows["The model"].startswith("log₁₀ of spall strength = a baseline for each material + k × log₁₀ of strain rate")
    assert "k > 0 at the 0.05 level" in rows["The test"] and "grouped by paper" in rows["The test"]
    assert rows["Enough data"].startswith("30 records, 5 materials, 10 informative papers")
    assert rows["Sensitivity sets"].startswith(f"{len(spall_plan()['sensitivity'])} sets")


def test_a_changed_plan_changes_its_rows_so_no_number_is_written_in_code():
    plan = copy.deepcopy(spall_plan())
    band = next(r for r in plan["eligibility"] if r["rule"] == "band")
    band.update(low=280, high=310)
    plan["model"]["alpha"] = 0.01
    plan["sufficiency"]["minimums"]["min_records"] = 40
    rows = {r["part"]: r["setting"] for r in ST.spall_plan_rows(plan)}
    assert "initial temperature 280–310 K" in rows["Which records count"]
    assert "at the 0.01 level" in rows["The test"] and rows["Enough data"].startswith("40 records")


def test_the_plan_step_shows_the_rules_table_and_the_sets(own):
    engine, url = own
    load(engine, stored())
    text = plain(signed_in(engine, url).get("/projects/spall-test/plan").text)
    assert "Part of the plan Setting The question as tested" in text
    assert "Which records count spall strength and strain rate both present and above zero" in text
    assert f"The {len(spall_plan()['sensitivity'])} sensitivity sets" in text


def test_the_dataset_step_leads_with_counts_that_add_up(own):
    engine, url = own
    e = stored()
    e["result"]["numbers"]["primary"]["reasons"] = {"eligible": 178, "outside_band": 33,
                                                    "outcome_or_predictor_missing": 604}
    load(engine, e)
    text = plain(signed_in(engine, url).get("/projects/spall-test/dataset").text)
    counts = text[text.index("The counts"):]
    assert counts.index("Entered the test 178") < counts.index("fingerprint")
    assert "Records kept from the reading" in counts and " 815 " in counts
    assert counts.index("no spall strength or no strain rate 604") < counts.index("outside the plan's band 33")


def test_the_dataset_counts_sum_to_the_records_kept():
    p = {"run": None, "stored": {"numbers": {"primary": {"eligible": 5, "papers": 2, "materials": 2,
                                                         "reasons": {"eligible": 5, "outside_band": 3, "new_reason": 2}}}}}
    c = ST.dataset_counts(p)
    assert c["kept"] == 10 and c["entered"] == 5
    assert {x["why"] for x in c["left_out"]} == {"initial temperature outside the plan's band", "new reason"}


def test_the_spall_csv_has_one_row_per_record_and_neutralises_formulas(own):
    engine, url = own
    e = example()
    rec = e["papers"][0]["reading"]["records"][0]
    rec["values"].append({"position": 2, "used": True, "raw": {
        "field": "material", "text": "=HYPERLINK(1)", "unit": "", "value": None, "tag": "stated", "labels": [],
        "status": "usable", "page": 1, "location": "title", "quote": "=HYPERLINK(1)", "figure": None}})
    dup = copy.deepcopy(rec)
    dup.update(position=1, label="Paper1_fig4: point 2", possible_duplicate=True)
    e["papers"][0]["reading"]["records"].append(dup)
    load(engine, e)
    r = signed_in(engine, url).get("/projects/spall-test/export/records.csv")
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/csv")
    rows = list(csv.DictReader(io.StringIO(r.text)))
    assert [x["shot"] for x in rows] == ["AGA1", "Paper1_fig4: point 2"]
    assert [x["possible duplicate"] for x in rows] == ["no", "yes"]
    assert rows[0]["spall_strength"] == "0.97" and rows[0]["spall_strength tags"] == "C F"
    assert rows[0]["material"] == "'=HYPERLINK(1)"


def test_the_export_step_links_the_csv(own):
    engine, url = own
    load(engine, stored())
    page = signed_in(engine, url).get("/projects/spall-test/export").text
    assert 'href="/projects/spall-test/export/records.csv"' in page
    assert "Take the records away as a file." in plain(page)


def test_help_links_the_projects_and_the_pages_that_left_the_menu(own):
    engine, url = own
    page = signed_in(engine, url).get("/help").text
    for href in ("/projects", "/queries", "/runs", "/review", "/sources", "/agents", "/pilot/h2"):
        assert f'href="{href}"' in page, href


def test_the_plan_caution_is_in_plain_words_with_the_plans_own_account_folded(own):
    """Owner, 2026-11-29 (stop 4, fix 3): the caution a newcomer can follow, chosen by code from plan_after_data; the
    plan's own account stays in the folded part. The numbers agree with the locked plan's own text."""
    from hypocurate import profiles as P
    from hypocurate.offline import plan as PL
    from hypocurate.projects import steps as ps
    words = ps.AFTER_DATA_WORDS["spall_strength_v2_1"]
    assert words == ("This plan was written after the reader's results on 14 of the 30 papers were known, and before "
                     "the other 16 were read. So this test is not blind.")
    plan = PL.load("spall_strength_v2_1", P.load("spall_strength_v2_1"))
    account = plan["drafted"]["written_after"]
    assert "14 development and diagnosed papers" in account and "before any held-out paper was read" in account
    raw = (PL.PLANS / "spall_strength_v2_1.json").read_text() if hasattr(PL, "PLANS") else json.dumps(plan)
    assert "The 16 held-out papers" in raw and "all 30 papers" in raw
    engine, url = own
    load(engine, stored())
    page = signed_in(engine, url).get("/projects/spall-test/plan").text
    caution = plain(page[page.index('class="caution"'):][:page[page.index('class="caution"'):].index("</p>")])
    assert words in caution.replace("&#39;", "'") and "development round" not in caution and "held-out" not in caution
    assert "<summary>How the plan came to be written</summary>" in page and account in plain(page).replace("&#39;", "'")
    assert ps.after_data_words(None) == ps.AFTER_DATA_GENERAL
