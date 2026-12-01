"""Stage B merge 2, step 4: re-reading a paper from the Papers screen, the Reading screen of a live reading, and Stop
(merge 2 plan, sections 3 and 4).

Signed in, each paper of the spall example has a Re-read button; it queues a reading job (with the per-paper limit in
force, the visit's hash and the visitor's name) and opens the Reading screen, whose state is built only from the job,
its events and its model calls, and is polled until the reading ends. Stop ends a queued reading at once and asks a
running one to stop. Without signing in nothing of this shows, and every new address needs sign-in. A stored re-read
never changes what the example shows: its papers, records, counts, stored CSV and re-run of the test."""
from __future__ import annotations

import re

import pytest
from sqlalchemy import text

from hypocurate.projects import bundle as B
from hypocurate.projects import live as lv
from hypocurate.projects import records as rc
from hypocurate.projects import view as pv
from hypocurate.reading import caps
from hypocurate.reading import child as CH
from hypocurate.reading import freeze as FZ
from hypocurate.reading import jobs as J
from test_web_projects import load, own, stored  # noqa: F401 (fixture)
from test_web_runs import make_client, plain, signed_in, token

SLUG = "spall-test"


@pytest.fixture(autouse=True)
def published(monkeypatch):
    """The test example published for reading without signing in, as the open-pages tests do."""
    from hypocurate.web import app as A
    monkeypatch.setattr(A, "OPEN_PROJECT_SLUGS", frozenset({SLUG}))


def one(engine, sql, **kw):
    with engine.connect() as c:
        return c.execute(text(sql), kw).scalar()


def reread(c, position=1):
    return c.post(f"/projects/{SLUG}/papers/{position}/reread", data={"csrf_token": token(c)}, follow_redirects=False)


def job_id(resp) -> int:
    return int(re.search(r"job=(\d+)$", resp.headers["location"]).group(1))


def add_event(engine, j, kind, stage=None, **detail):
    import json
    with engine.begin() as c:
        c.execute(text("INSERT INTO reading_event (job_id, kind, stage, detail) VALUES (:j, :k, :s, CAST(:d AS jsonb))"),
                  dict(j=j, k=kind, s=stage, d=json.dumps(detail)))


# --- the button, the job, the screen ----------------------------------------------------------------------------------

def test_signed_in_each_paper_has_a_re_read_button_and_signed_out_none(own):
    engine, url = own
    load(engine, stored())
    page = signed_in(engine, url).get(f"/projects/{SLUG}/papers").text
    assert f'action="/projects/{SLUG}/papers/1/reread"' in page and ">Re-read</button>" in page
    out = make_client(engine, url).get(f"/projects/{SLUG}/papers").text
    assert "/reread" not in out and "Sign in</a> to re-read a paper" in out


def test_re_read_queues_a_job_with_the_limit_the_visit_and_the_name_and_opens_its_reading_screen(own):
    engine, url = own
    load(engine, stored())
    c = signed_in(engine, url)
    resp = reread(c)
    assert resp.status_code == 303 and resp.headers["location"].startswith(f"/projects/{SLUG}/reading?job=")
    j = job_id(resp)
    with engine.connect() as conn:
        row = conn.execute(text("SELECT * FROM reading_job WHERE id = :j"), dict(j=j)).one()
    assert (row.status, row.kind, row.paper_position, row.profile, row.reader_fingerprint) == \
           ("queued", "re_read", 1, FZ.PROFILE, FZ.V2_FROZEN)
    assert row.per_paper_limit_usd == caps.PER_PAPER_USD and len(row.visit_sha256) == 64
    assert row.requested_by and one(engine, "SELECT kind FROM reading_event WHERE job_id = :j", j=j) == "queued"
    page = plain(c.get(resp.headers["location"]).text)
    assert "Re-reading Paper 1: waiting to start" in page and "Stop this reading" in page
    assert "The stored records are not changed by a re-read." in page
    assert "$0.00 of a $3.00 limit" in page
    # the papers screen shows it as being re-read, with a link to watch it
    assert f"/projects/{SLUG}/reading?job={j}" in c.get(f"/projects/{SLUG}/papers").text


def test_the_same_visit_keeps_its_visit_and_a_new_sign_in_starts_another(own):
    engine, url = own
    load(engine, stored())
    c = signed_in(engine, url)
    a, b = job_id(reread(c)), job_id(reread(c))
    d = job_id(reread(signed_in(engine, url)))
    visits = {j: one(engine, "SELECT visit_sha256 FROM reading_job WHERE id = :j", j=j) for j in (a, b, d)}
    assert visits[a] == visits[b] != visits[d]


def test_the_reading_screen_shows_the_stages_from_the_events_and_polls_until_the_end(own):
    engine, url = own
    load(engine, stored())
    c = signed_in(engine, url)
    j = job_id(reread(c))
    J.claim_next(engine, "worker-1")
    for kind, stage, d in [("stage_started", 1, {}), ("stage_finished", 1, {"outcome": "read", "values": 31}),
                           ("stage_started", 2, {}), ("stage_finished", 2, {"outcome": "read", "values": 30}),
                           ("stage_started", 3, {}), ("stage_finished", 3, {"outcome": "read"}),
                           ("stage_started", 4, {}), ("figures_located", 4, {"figures": 3}),
                           ("figure_finished", 4, {"figure": "Paper1_fig2", "done": 1, "of": 3, "read": 1})]:
        add_event(engine, j, kind, stage, **d)
    state = c.get(f"/projects/{SLUG}/readings/{j}/state")
    assert state.status_code == 200 and f'data-poll="/projects/{SLUG}/readings/{j}/state"' in state.text
    s = plain(state.text)
    assert "step 4 of 5" in s and "31 values found" in s and "30 values found" in s and "Figure 1 of 3" in s
    assert s.count("Done") == 3 and "Working" in s and s.count("Waiting") == 1
    J.end(engine, j, "failed", "worker_restarted", "the worker restarted")
    ended = c.get(f"/projects/{SLUG}/readings/{j}/state").text
    assert 'data-ended="true"' in ended and "data-poll" not in ended
    assert "never resumed" in plain(ended) and "Ended here" in plain(ended)


def test_a_practice_reading_says_so_by_code(own):
    engine, url = own
    load(engine, stored())
    c = signed_in(engine, url)
    j = job_id(reread(c))
    J.claim_next(engine, "worker-1")
    add_event(engine, j, "stage_started", 1, practice=True)
    assert lv.PRACTICE_WORDS in plain(c.get(f"/projects/{SLUG}/readings/{j}/state").text)


def test_spending_on_the_paper_is_summed_from_its_model_calls(own):
    engine, url = own
    load(engine, stored())
    c = signed_in(engine, url)
    j = job_id(reread(c))
    J.claim_next(engine, "worker-1")
    with engine.begin() as conn:
        for _ in range(2):
            conn.execute(text("INSERT INTO model_call (reading_job_id, role, model, price_table_version, max_cost) "
                              "VALUES (:j, 'reader', 'claude-sonnet-5-5', 'anthropic-2026-09-25', 0.42)"), dict(j=j))
    s = plain(c.get(f"/projects/{SLUG}/readings/{j}/state").text)
    assert "$0.84 of a $3.00 limit" in s and "2 model requests so far" in s


# --- Stop -------------------------------------------------------------------------------------------------------------

def test_stop_ends_a_queued_reading_at_once(own):
    engine, url = own
    load(engine, stored())
    c = signed_in(engine, url)
    j = job_id(reread(c))
    resp = c.post(f"/projects/{SLUG}/readings/{j}/stop", data={"csrf_token": token(c)}, follow_redirects=False)
    assert resp.status_code == 303
    assert one(engine, "SELECT status || ':' || end_reason FROM reading_job WHERE id = :j", j=j) == "stopped:visitor"
    assert "Stopped by a visitor" in plain(c.get(f"/projects/{SLUG}/readings/{j}/state").text)


def test_stop_asks_a_running_reading_to_stop_once(own):
    engine, url = own
    load(engine, stored())
    c = signed_in(engine, url)
    j = job_id(reread(c))
    J.claim_next(engine, "worker-1")
    c.post(f"/projects/{SLUG}/readings/{j}/stop", data={"csrf_token": token(c)})
    assert one(engine, "SELECT status FROM reading_job WHERE id = :j", j=j) == "running"
    assert one(engine, "SELECT stop_requested_by FROM reading_job WHERE id = :j", j=j)
    page = plain(c.get(f"/projects/{SLUG}/readings/{j}/state").text)
    assert "A stop was asked" in page and "Stop this reading" not in page
    c.post(f"/projects/{SLUG}/readings/{j}/stop", data={"csrf_token": token(c)})       # again: nothing changes
    assert one(engine, "SELECT count(*) FROM reading_event WHERE job_id = :j AND kind = 'stop_requested'", j=j) == 1


@pytest.mark.parametrize("path", [f"/projects/{SLUG}/papers/1/reread", f"/projects/{SLUG}/readings/1/stop"])
def test_re_read_and_stop_need_the_form_token(own, path):
    engine, url = own
    load(engine, stored())
    c = signed_in(engine, url)
    assert c.post(path, data={"csrf_token": "wrong"}, follow_redirects=False).status_code == 403
    assert one(engine, "SELECT count(*) FROM reading_job") == 0


def test_a_paper_that_does_not_exist_cannot_be_re_read(own):
    engine, url = own
    load(engine, stored())
    assert reread(signed_in(engine, url), position=99).status_code == 404


def test_only_the_spall_example_can_be_re_read():
    base = {"kind": "example", "run_id": None, "profile": FZ.PROFILE}
    assert lv.can_reread(base)
    assert not lv.can_reread({**base, "run_id": 11})                  # the grain-size example (a site run)
    assert not lv.can_reread({**base, "kind": "uploaded_paper"})
    assert not lv.can_reread({**base, "profile": "grain_size_strengthening"})


# --- signed out: nothing of this shows, every new address needs sign-in ------------------------------------------------

def test_signed_out_no_live_reading_shows_and_every_new_address_needs_sign_in(own):
    engine, url = own
    load(engine, stored())
    j = job_id(reread(signed_in(engine, url)))
    out = make_client(engine, url)
    for step in ("reading", "papers"):
        page = out.get(f"/projects/{SLUG}/{step}?job={j}")
        assert page.status_code == 200
        assert "Re-reading" not in page.text and "Live readings" not in page.text and "run-state" not in page.text
    for method, path in (("GET", f"/projects/{SLUG}/readings/{j}/state"), ("POST", f"/projects/{SLUG}/papers/1/reread"),
                         ("POST", f"/projects/{SLUG}/readings/{j}/stop")):
        resp = out.request(method, path, follow_redirects=False)
        assert resp.status_code == 303 and resp.headers["location"] == "/login", (method, path)
    assert one(engine, "SELECT count(*) FROM reading_job") == 1


# --- a stored re-read changes nothing the example shows -----------------------------------------------------------------

def test_a_stored_re_read_never_changes_what_the_example_shows(own):
    engine, url = own
    load(engine, stored())
    c = signed_in(engine, url)
    p = pv.project(engine, SLUG)
    from hypocurate.projects import results as pr
    pr.rerun(engine, pv.project(engine, SLUG), by="screen test")
    rerun_before = one(engine, "SELECT numbers::text FROM project_result WHERE kind = 're_run' ORDER BY id DESC LIMIT 1")
    before = {"papers": rc.spall_papers(engine, p["id"]), "status": B.status(engine),
              "files": B.check_stored_files(engine), "paper_rows": pv.project(engine, SLUG)["papers"],
              "table": rc.spall_paper(engine, p["id"], 1, True), "records_page": plain(c.get(f"/projects/{SLUG}/records").text)}
    j = job_id(reread(c))
    J.claim_next(engine, "worker-1")
    with engine.connect() as conn:
        job = conn.execute(text("SELECT * FROM reading_job WHERE id = :j"), dict(j=j)).one()
    result = {"paper": {"non_ambient_tests": "no"}, "records": [
        {"index": 0, "label": "NEW1", "possible_duplicate": False, "seen_only_in_figures": [], "used": {"spall_strength": 0},
         "values": [{"field": "spall_strength", "text": "9.9 GPa", "unit": "GPa", "value": 9.9, "tag": "stated",
                     "labels": [], "status": "usable"}]}]}
    CH.store(engine, job, result, "read", FZ.V2_FROZEN, "b" * 64)
    assert one(engine, "SELECT kind FROM reading WHERE job_id = :j", j=j) == "re_read"
    after = {"papers": rc.spall_papers(engine, p["id"]), "status": B.status(engine),
             "files": B.check_stored_files(engine), "paper_rows": pv.project(engine, SLUG)["papers"],
             "table": rc.spall_paper(engine, p["id"], 1, True), "records_page": plain(c.get(f"/projects/{SLUG}/records").text)}
    assert after == before
    assert "NEW1" not in after["records_page"] and "9.9" not in after["records_page"]
    pr.rerun(engine, pv.project(engine, SLUG), by="screen test")        # the test again, after the re-read
    assert one(engine, "SELECT numbers::text FROM project_result WHERE kind = 're_run' ORDER BY id DESC LIMIT 1") \
        == rerun_before
