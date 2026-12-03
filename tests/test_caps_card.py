"""Stage B merge 2, step 11: the caps on screen (merge 2 plan, section 1, step 11; owner's decisions 4 and 5 of
2026-11-29; the history on the Papers screen, not /assumptions, plan finding 8).

The spall example's Papers screen, signed in, carries a card for live readings: what a reading costs here (from the
finished readings' model calls) and the per-paper limit, the readings left on this visit, the total left for all live
readings, the month's cap left, and the history of the cap values the services recorded. When a cap is reached, every
Re-read button and the upload button are turned off and say why. No model is called."""
from __future__ import annotations

import re
from decimal import Decimal

import pytest
from sqlalchemy import text

from hypocurate.reading import caps
from hypocurate.reading import child as CH
from hypocurate.reading import freeze as FZ
from hypocurate.reading import jobs as J
from test_web_projects import load, own, stored  # noqa: F401 (fixture)
from test_web_runs import make_client, plain, signed_in, token

SLUG = "spall-test"


@pytest.fixture(autouse=True)
def published(monkeypatch):
    from hypocurate.web import app as A
    monkeypatch.setattr(A, "OPEN_PROJECT_SLUGS", frozenset({SLUG}))


def card(c) -> str:
    page = c.get(f"/projects/{SLUG}/papers").text
    return re.search(r'<section class="card caps-card".*?</section>', page, re.S).group(0)


def reread(c, position=1):
    resp = c.post(f"/projects/{SLUG}/papers/{position}/reread", data={"csrf_token": token(c)}, follow_redirects=False)
    return int(re.search(r"job=(\d+)$", resp.headers["location"]).group(1))


def call(engine, j, cost=None, max_cost="0.40"):
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO model_call (reading_job_id, role, model, price_table_version, max_cost) "
                          "VALUES (:j, 'reader', 'claude-sonnet-5-5', 'anthropic-2026-09-25', :m)"),
                     dict(j=j, m=Decimal(max_cost)))
        if cost is not None:
            conn.execute(text("UPDATE model_call SET status = 'succeeded', finished_at = now(), cost = :c, "
                              "input_tokens = 1, output_tokens = 1, cached_tokens = 0 WHERE reading_job_id = :j AND status = 'started'"),
                         dict(c=Decimal(cost), j=j))


def test_the_caps_card_shows_the_limits_and_what_is_left_signed_in_only(own):
    engine, url = own
    load(engine, stored())
    c = signed_in(engine, url)
    s = plain(card(c))
    assert "Live readings" in s
    assert "No reading has finished here yet." in s and "A reading stops if its next request could take it over the per-paper limit of $3.00." in s
    assert "3 of 3 readings left on this visit (re-reads and uploads count together)." in s
    assert "$15.00 of $15.00 left for all live readings." in s
    assert "$50.00 of the $50 monthly cap left this month." in s
    assert "caps-card" not in make_client(engine, url).get(f"/projects/{SLUG}/papers").text


def test_what_is_left_counts_this_visit_s_readings_and_every_reading_s_calls(own):
    engine, url = own
    load(engine, stored())
    c = signed_in(engine, url)
    j = reread(c)
    J.claim_next(engine, "worker-1")
    call(engine, j, cost="1.25")
    call(engine, j)                                        # unfinished: counted at its reservation, $0.40
    s = plain(card(c))
    assert "2 of 3 readings left on this visit" in s
    assert "$13.35 of $15.00 left for all live readings." in s
    assert "3 of 3 readings left on this visit" in plain(card(signed_in(engine, url)))   # another sign-in: a new visit


def test_the_cost_line_comes_from_finished_readings(own):
    engine, url = own
    load(engine, stored())
    c = signed_in(engine, url)
    for cost in ("0.60", "1.90", "2.10"):
        j = reread(c, 1)
        J.claim_next(engine, "worker-1")
        call(engine, j, cost=cost)
        with engine.connect() as conn:
            job = conn.execute(text("SELECT * FROM reading_job WHERE id = :j"), dict(j=j)).one()
        CH.store(engine, job, {"paper": {}, "records": []}, "read", FZ.V2_FROZEN, "b" * 64)
    s = plain(card(signed_in(engine, url)))
    assert "3 finished readings here cost $0.60 to $2.10; the middle one $1.90." in s


@pytest.mark.parametrize("which", ["per_visit", "total_cap", "month_cap"])
def test_when_a_cap_is_reached_every_button_is_off_and_says_why(own, monkeypatch, which):
    engine, url = own
    load(engine, stored())
    c = signed_in(engine, url)
    if which == "per_visit":
        monkeypatch.setenv("HYPOCURATE_CAP_PER_VISIT", "1")
        J.end(engine, reread(c), "stopped", "visitor")       # ended, so the paper shows its button again
        words = "This visit has used its 1 reading; re-reads and uploads count together."
    elif which == "total_cap":
        monkeypatch.setenv("HYPOCURATE_CAP_TOTAL_USD", "0.30")
        j = reread(signed_in(engine, url))
        J.claim_next(engine, "worker-1")
        call(engine, j, cost="0.35")
        J.end(engine, j, "stopped", "visitor")
        words = "The total for all live readings is reached, so no new reading can start."
    else:
        from hypocurate.pipeline.agents import spend
        monkeypatch.setattr(spend, "month_total", lambda conn: Decimal("50"))
        words = "The site's monthly spending cap is reached, so no new reading can start."
    page = c.get(f"/projects/{SLUG}/papers").text
    assert f"No new reading can start: {words}" in plain(card(c))
    assert "reread-form" not in page and 'action="/projects/spall-test/upload"' not in page
    buttons = re.findall(r"<button[^>]*>Re-read</button>", page)
    assert buttons and all("disabled" in b for b in buttons)
    upload = re.search(r'<section class="card upload-card".*?</section>', page, re.S).group(0)
    assert re.search(r"<button[^>]*disabled[^>]*>Read this paper</button>", upload) and words in plain(upload)


def test_with_no_cap_reached_the_buttons_are_on(own):
    engine, url = own
    load(engine, stored())
    page = signed_in(engine, url).get(f"/projects/{SLUG}/papers").text
    assert "reread-form" in page and 'action="/projects/spall-test/upload"' in page
    assert not re.findall(r"<button[^>]*disabled", page)
    assert "No new reading can start" not in plain(page)


def test_the_card_shows_the_caps_history_from_both_services(own, monkeypatch):
    engine, url = own
    load(engine, stored())
    caps.record_seen(engine, "web", {})
    caps.record_seen(engine, "worker", {"HYPOCURATE_CAP_PER_PAPER_USD": "4"})
    s = plain(card(signed_in(engine, url)))
    assert "The caps' history" in s
    assert re.search(r"\d+ \w+ \d{4}, \d\d:\d\d UTC worker per paper \$4\.00 set", s)
    assert re.search(r"\d+ \w+ \d{4}, \d\d:\d\d UTC web per paper \$3\.00 the default", s)
    assert re.search(r"web readings per visit 3 the default", s) and re.search(r"web total \$15\.00 the default", s)
    assert "The values above are the web service's" in s


def test_the_card_uses_the_set_values(own, monkeypatch):
    engine, url = own
    load(engine, stored())
    monkeypatch.setenv("HYPOCURATE_CAP_PER_PAPER_USD", "4")
    monkeypatch.setenv("HYPOCURATE_CAP_PER_VISIT", "5")
    monkeypatch.setenv("HYPOCURATE_CAP_TOTAL_USD", "20")
    s = plain(card(signed_in(engine, url)))
    assert "per-paper limit of $4.00" in s and "5 of 5 readings left" in s and "$20.00 of $20.00 left" in s


# --- readings queued or running, across projects (owner, 2026-12-03, option a: the reading check before a deploy, a
# change of settings or a rollback; packet section 7.3a) ---------------------------------------------------------------

def open_rows(c) -> list[str]:
    section = re.search(r'<div class="readings-open".*?</div>', card(c), re.S)
    assert section, "the card has no list of readings queued or running"
    return [plain(r) for r in re.findall(r'<tr class="open-reading".*?</tr>', section.group(0), re.S)]


def stop(c, slug, j):
    assert c.post(f"/projects/{slug}/readings/{j}/stop", data={"csrf_token": token(c)},
                  follow_redirects=False).status_code == 303


def test_the_card_lists_every_reading_queued_or_running_and_says_none_when_there_are_none(own):
    from test_uploads import made, upload
    from test_web_runs import NAME
    engine, url = own
    load(engine, stored())
    c = signed_in(engine, url)
    assert open_rows(c) == []
    assert "None: no reading is queued or running." in plain(card(c))

    running = reread(c, 1)
    J.claim_next(engine, "worker-1")                        # paper 1's re-read is now running
    queued = reread(c, 1)                                   # a second re-read of the example's one paper waits
    up_slug, up_job = made(upload(c))                       # an upload's first reading, another project, waits
    other = signed_in(engine, url)                          # another visit; its reading is stopped while queued
    gone = reread(other, 1)
    stop(other, SLUG, gone)

    page = card(c)
    rows = open_rows(c)
    assert len(rows) == 3, rows                             # the stopped one is not listed
    assert "None: no reading is queued or running." not in plain(page)
    for j, slug, state in ((running, SLUG, "running"), (queued, SLUG, "queued"), (up_job, up_slug, "queued")):
        assert f'href="/projects/{slug}/reading?job={j}"' in page, (j, slug)
        row = next(r for r in rows if r.startswith(f"#{j} "))
        assert NAME in row and state in row, row
    assert [r.startswith(f"#{j} ") for r, j in zip(rows, (running, queued, up_job))] == [True] * 3   # oldest first
    assert "re-read of paper 1" in rows[0] and "re-read of paper 1" in rows[1] and "upload" in rows[2]
    assert f"job={gone}" not in page

    # a running reading whose stop was asked stays listed, and says so, until it ends
    stop(c, SLUG, running)
    assert "running, stop asked" in open_rows(c)[0]
    J.end(engine, running, "stopped", "visitor")
    stop(c, SLUG, queued)
    stop(c, up_slug, up_job)
    assert open_rows(c) == []
    assert "None: no reading is queued or running." in plain(card(c))
    # signed out there is no card, and so no list
    assert "readings-open" not in make_client(engine, url).get(f"/projects/{SLUG}/papers").text
