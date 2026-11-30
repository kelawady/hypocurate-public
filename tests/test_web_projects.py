"""The project screens (Stage B merge 1, step 4; owner, 2026-11-29): Home lists the examples with their step bar and
result; every step page has the step bar with its current step marked (not by colour alone) and one headline built
from stored numbers; a replaced version is shown as replaced; the earlier pages keep their addresses."""
from __future__ import annotations

import re

import pytest

from hypocurate.db.engine import make_engine
from hypocurate.projects import bundle as B
from hypocurate.projects import view as pv
from test_example_bundle import example
from test_web_runs import plain, signed_in
from hypocurate.db import migrate as _migrate

HEAD = _migrate.head_revision()   # a bundle records the schema of the database it is loaded into (merge 2: 0012)


@pytest.fixture
def own(migrated_database):
    e = make_engine(migrated_database)
    yield e, migrated_database
    e.dispose()


def load(engine, *examples):
    content = B.make(list(examples), HEAD)
    B.load(engine, content, B.sha256(content), by="screen test")


def stored(verdict="not supported under the stated model, in the sources searched", k=-0.037, se=0.122, n=178):
    e = example()
    e["result"]["numbers"] = {"primary": {"k": k, "se": se, "p": 0.62, "eligible": n, "papers": 17, "materials": 21,
                                          "reasons": {"eligible": n, "outside_band": 33}},
                              "decision": {"verdict_wording": verdict, "outcome_wording": "sufficient in the sources searched"}}
    return e


def test_home_lists_the_examples_with_their_result_and_step_bar(own):
    engine, url = own
    load(engine, stored())
    page = signed_in(engine, url).get("/").text
    assert "Example projects (both finished; either can be re-run)" in page
    assert "Result: claim not supported" in plain(page)
    bar = re.search(r'<ol class="stepbar".*?</ol>', page, re.S).group(0)
    assert [plain(x) for x in re.findall(r"<a [^>]*>(.*?)</a>", bar, re.S)] == \
        [f"{i} {name}" for i, (_, name) in enumerate(pv.STEPS, start=1)]


def test_home_says_the_examples_are_being_loaded_when_there_are_none(own):
    engine, url = own
    assert "The examples are being loaded." in signed_in(engine, url).get("/").text


@pytest.mark.parametrize("step", pv.STEP_KEYS)
def test_every_step_page_marks_its_step_and_opens_with_one_headline(own, step):
    engine, url = own
    load(engine, stored())
    page = signed_in(engine, url).get(f"/projects/spall-test/{step}")
    assert page.status_code == 200
    current = re.findall(r'<a href="/projects/spall-test/(\w+)"\s*aria-current="step"', page.text)
    assert current == [step]                                  # exactly one step marked, by aria-current
    assert len(re.findall(r'<h1 class="headline">', page.text)) == 1


def test_the_headlines_come_from_the_stored_numbers(own):
    engine, url = own
    load(engine, stored(k=0.25, se=0.05, n=40, verdict="supported under the stated model, in the sources searched"))
    c = signed_in(engine, url)
    assert "Supported: slope 0.250 ± 0.050 from 40 records." in plain(c.get("/projects/spall-test/result").text)
    assert "40 records entered the test under the plan's rules, from 17 papers." in \
        plain(c.get("/projects/spall-test/dataset").text)


def test_a_plan_written_after_the_data_were_seen_says_so(own):
    engine, url = own
    load(engine, stored())
    text = plain(signed_in(engine, url).get("/projects/spall-test/plan").text)
    assert "after some of the data had been seen" in text


def test_a_finished_example_opens_on_its_result(own):
    engine, url = own
    load(engine, stored())
    r = signed_in(engine, url).get("/projects/spall-test")
    assert r.status_code == 303 and r.headers["location"] == "/projects/spall-test/result"


def test_a_replaced_version_says_so_and_the_project_shows_the_latest(own):
    engine, url = own
    load(engine, stored())
    fixed = stored(k=-0.040)
    fixed.update(version=2, replace_reason="a corrected reading of Paper 1")
    load(engine, fixed)
    c = signed_in(engine, url)
    old = plain(c.get("/projects/spall-test/result?version=1").text)
    assert "Replaced by version 2" in old and "a corrected reading of Paper 1" in old
    assert "slope -0.040" in plain(c.get("/projects/spall-test/result").text)


@pytest.mark.parametrize("path", ["/projects/spall-test/verdict", "/projects/nothing/result"])
def test_an_unknown_step_or_project_is_not_found(own, path):
    engine, url = own
    load(engine, stored())
    assert signed_in(engine, url).get(path).status_code == 404


def test_the_menu_is_projects_assumptions_and_help(own):
    engine, url = own
    page = signed_in(engine, url).get("/projects").text
    nav = re.search(r'<nav class="menu".*?</nav>', page, re.S).group(0)
    assert [plain(x) for x in re.findall(r"<li><a [^>]*>(.*?)</a></li>", nav, re.S)] == ["Projects", "Assumptions", "Help"]
