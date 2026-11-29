"""The Records screen (Stage B merge 1, step 6; owner, 2026-11-29): decision 2's four tags from stored labels, a
trace strain rate shown as an estimate, the known-issues list matched by code, possible duplicates hidden by default
with their count, series values in a line above the table, and grain size's used records with their sources."""
from __future__ import annotations

import copy

import pytest

from hypocurate.projects import records as RC
from test_example_bundle import example
from test_web_projects import load, own  # noqa: F401
from test_web_runs import plain, signed_in


@pytest.mark.parametrize("raw, expected", [
    ({"tag": "stated", "labels": []}, []),
    ({"tag": "stated", "labels": ["series value"]}, []),
    ({"tag": "calculated", "labels": []}, ["C"]),
    ({"tag": "figure", "labels": ["derived", "from figure"], "formula": "spall_acoustic"}, ["C", "F"]),
    ({"tag": "figure_by_eye", "labels": ["by eye", "cross-check disagrees"]}, ["F", "!"]),
    ({"tag": "reference", "labels": ["reference value"]}, ["A"]),
    ({"tag": "assumed", "labels": ["assumed room temperature"]}, ["A"]),
    ({"tag": "stated", "labels": ["unit unverified"]}, ["!"]),
    ({"tag": "stated", "labels": ["alternate", "average slope", "method: corrected"]}, []),
])
def test_the_four_tags_follow_decision_2(raw, expected):
    assert RC.tags(raw) == expected


def test_a_trace_strain_rate_is_an_estimate_and_nothing_else_is():
    assert RC.is_estimate({"field": "strain_rate", "formula": "strain_rate_from_unloading"})
    assert not RC.is_estimate({"field": "strain_rate", "tag": "stated"})
    assert not RC.is_estimate({"field": "spall_strength", "formula": "strain_rate_from_unloading"})


def test_the_known_issues_are_matched_by_paper_field_and_source():
    model = RC.issues_for("Paper 10", {"field": "strain_rate", "quote": "than the imposed strain rate of 104 s"})
    assert [e["item"] for e in model] == [21]
    assert RC.issues_for("Paper 11", {"field": "strain_rate", "quote": "than the imposed strain rate of 104 s"}) == []
    assert [e["item"] for e in RC.issues_for("Paper 29", {"field": "strain_rate", "figure": "Paper29_fig16a"})] == [21]
    assert [e["item"] for e in RC.issues_for("Paper 3", {"field": "spall_pullback_velocity", "figure": "Paper3_fig6"})] == [25]
    assert RC.issues_for("Paper 3", {"field": "spall_strength", "figure": "Paper3_fig6"}) == []


def bundle_with_a_duplicate_and_a_series_value():
    e = example()
    reading = e["papers"][0]["reading"]
    first = reading["records"][0]
    first["values"].append({"position": 2, "used": True, "raw": {
        "field": "strain_rate", "text": "1.1e5", "unit": "s^-1", "value": 1.1e5, "tag": "stated", "status": "usable",
        "labels": ["series value"], "page": 12, "location": "text", "quote": "approximately 1.1×10^5/s", "figure": None}})
    dup = copy.deepcopy(first)
    dup.update(position=1, label="Paper1_fig4: point 2", possible_duplicate=True)
    reading["records"].append(dup)
    return e


def test_possible_duplicates_are_hidden_by_default_with_their_count_and_a_control(own):
    engine, url = own
    load(engine, bundle_with_a_duplicate_and_a_series_value())
    c = signed_in(engine, url)
    hidden = plain(c.get("/projects/spall-test/records?paper=1").text)
    assert "1 possible duplicates" in hidden and "Show them" in hidden and "Paper1_fig4: point 2" not in hidden
    shown = plain(c.get("/projects/spall-test/records?paper=1&duplicates=1").text)
    assert "Paper1_fig4: point 2" in shown and "Hide them" in shown


def bundle_with_shared_series_values():
    """Two shots sharing a series temperature (a group value) and a series strain rate (not a group value)."""
    e = example()
    reading = e["papers"][0]["reading"]
    first = reading["records"][0]
    first["values"] += [
        {"position": 2, "used": True, "raw": {
            "field": "strain_rate", "text": "1.1e5", "unit": "s^-1", "value": 1.1e5, "tag": "stated",
            "status": "usable", "labels": ["series value"], "page": 12, "location": "text",
            "quote": "approximately 1.1×10^5/s", "figure": None}},
        {"position": 3, "used": True, "raw": {
            "field": "initial_temperature", "text": "296", "unit": "K", "value": 296.0, "tag": "stated",
            "status": "usable", "labels": ["series value"], "page": 3, "location": "text",
            "quote": "at room temperature (296 K)", "figure": None}}]
    second = copy.deepcopy(first)
    second.update(position=1, label="AGA2")
    reading["records"].append(second)
    return e


def test_only_shared_group_values_are_stated_once_above_the_table_and_the_rest_are_folded(own):
    # owner, 2026-11-29 (Records fix 3): the line above the table holds only values that group the shots (material,
    # temperature); other values stated once for several shots are folded under it.
    engine, url = own
    load(engine, bundle_with_shared_series_values())
    text = plain(signed_in(engine, url).get("/projects/spall-test/records?paper=1").text)
    line = text[text.index("Stated once for a group of shots:"):]
    line = line[:line.index(".")]
    assert "temperature 296 K (2 shots)" in line and "strain rate" not in line
    folded = text[text.index("Other values the paper states once for a series"):]
    assert "Strain rate 1.1 × 10⁵" in folded[:300]


def test_numbers_are_shown_to_three_significant_figures_with_powers_of_ten():
    # owner, 2026-11-29 (Records fix 1): never more digits than the paper printed, at most three; strain rates as a
    # power of ten
    assert RC.shown({"field": "strain_rate", "tag": "stated", "text": "308000", "value": 308000.0}) == "3.08 × 10⁵"
    assert RC.shown({"field": "strain_rate", "tag": "stated", "text": "1e4", "value": 1e4}) == "10⁴"
    assert RC.shown({"field": "spall_strength", "tag": "stated", "text": "2.1534", "value": 2.1534}) == "2.15"
    assert RC.shown({"field": "spall_strength", "tag": "stated", "text": "1.1", "value": 1.1}) == "1.1"


def test_the_side_panel_says_where_a_value_came_from(own):
    engine, url = own
    load(engine, example())
    from sqlalchemy import text as sql
    with engine.connect() as conn:
        vid = conn.execute(sql("SELECT id FROM reader_value WHERE used")).scalar_one()
    page = plain(signed_in(engine, url).get(f"/projects/spall-test/records?paper=1&value={vid}").text)
    assert "Where this value came from" in page and "Read-only here" in page
    # the used value of the example is derived from a figure reading: its tags and its source are shown
    assert "Labels: derived." in page


def test_grain_size_records_are_the_runs_used_records_with_their_sources(admin, database_url, template_database):
    from hypocurate.pipeline import analysis
    from pipeline_fixtures import frozen_run
    with frozen_run(admin, database_url, template_database, sources=("mpea", "tamu_fcc")) as (engine, rid):
        analysis.run_statistics(engine, rid)
        rows = RC.grain_records(engine, rid)
        from sqlalchemy import text as sql
        with engine.connect() as conn:
            n = conn.execute(sql("SELECT n_records FROM run_snapshot WHERE run_id = :r"), dict(r=rid)).scalar_one()
        assert len(rows) == n and all(r["source"] and r["grain_size"] and r["yield_strength"] for r in rows)


def test_records_with_neither_main_value_are_folded_with_their_count_and_the_headline_counts_shown_records(own):
    # owner, 2026-11-29 (Records fixes 4 and 5)
    engine, url = own
    e = example()
    reading = e["papers"][0]["reading"]
    reading["records"].append({"position": 1, "label": "AGA9", "possible_duplicate": False, "seen_only_in_figures": [],
                               "values": [{"position": 0, "used": True, "raw": {
                                   "field": "material", "text": "silver", "unit": "", "value": None, "tag": "stated",
                                   "labels": [], "status": "usable", "page": 2, "location": "text",
                                   "quote": "silver", "figure": None}}]})
    load(engine, e)
    c = signed_in(engine, url)
    text = plain(c.get("/projects/spall-test/records?paper=1").text)
    assert "1 more records with neither a spall strength nor a strain rate" in text
    table = text[text.index("Shot"):text.index("1 more records")]
    assert "AGA1" in table and "AGA9" not in table
    head = plain(c.get("/projects/spall-test/records").text)
    assert "1 paper, 2 records shown; 0 values need a look." in head
    assert "1 have a spall strength or a strain rate and are in the papers' tables; the other 1 have neither" in head
