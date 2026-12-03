"""The Papers and Reading steps (Stage B merge 1, step 7; owner, 2026-11-29): each paper's title, first author, year,
journal and DOI, from data/papers/paper_info.json, which covers every stored spall paper and the grain-size example's
ten papers; shown read-only, with a DOI link."""
from __future__ import annotations

import json
import re
from pathlib import Path

from test_example_bundle import example
from test_web_projects import load, own  # noqa: F401
from test_web_runs import plain, signed_in

REPO = Path(__file__).resolve().parent.parent
INFO = json.loads((REPO / "data/papers/paper_info.json").read_text())["papers"]
MANIFEST = json.loads((REPO / "data/papers/manifest.json").read_text())["papers"]
DOI = re.compile(r"^10\.\d{4,9}/\S+$")


def test_every_stored_paper_has_its_details_and_each_is_well_formed():
    assert set(MANIFEST) <= set(INFO)
    assert sum(k.startswith("doi:") for k in INFO) == 10
    for key, e in INFO.items():
        assert e["title"].strip() and e["first_author"].strip() and e["journal"], key
        assert 1900 <= e["year"] <= 2100 and DOI.match(e["doi"]) and e["doi"] == e["doi"].lower(), key
        if key.startswith("doi:"):
            assert key == "doi:" + e["doi"], key


def test_the_dois_are_distinct():
    dois = [e["doi"] for e in INFO.values()]
    assert len(dois) == len(set(dois))


def test_the_papers_step_shows_title_first_author_journal_year_and_a_doi_link(own):
    engine, url = own
    e = example()
    e["papers"][0].update(title="Plastic flow in shock-loaded silver", first_author="E. B. Zaretsky", year=2011,
                          journal="Journal of Applied Physics", doi="10.1063/1.3642989")
    load(engine, e)
    c = signed_in(engine, url)
    page = c.get("/projects/spall-test/papers").text
    assert 'href="https://doi.org/10.1063/1.3642989"' in page
    text = plain(page)
    assert ("Paper 1 Plastic flow in shock-loaded silver First author E. B. Zaretsky; Journal of Applied Physics, 2011. "
            "doi:10.1063/1.3642989") in text
    # Stage B merge 2 (step 4): re-reading exists now; the screen says what a re-read does (the earlier sentence said
    # it came later)
    assert "A re-read sends one paper through the agent again" in text and ">Re-read</button>" in page
    assert "Plastic flow in shock-loaded silver" in plain(c.get("/projects/spall-test/reading").text)


def test_a_paper_without_details_shows_its_label_only(own):
    engine, url = own
    load(engine, example())
    text = plain(signed_in(engine, url).get("/projects/spall-test/papers").text)
    assert "Paper 1" in text and "First author" not in text and "doi.org" not in text
