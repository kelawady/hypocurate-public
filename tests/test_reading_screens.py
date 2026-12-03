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


# --- step 5: the comparison, a re-read's records, the crop, and the owner's four points from Preview 1 ----------------

def _finished_reread(engine, c, values, field="spall_strength"):
    """A re-read of Paper 1 stored with records {label: value of the field (spall strength unless named)}; returns its
    job id."""
    j = job_id(reread(c))
    J.claim_next(engine, "worker-1")
    with engine.connect() as conn:
        job = conn.execute(text("SELECT * FROM reading_job WHERE id = :j"), dict(j=j)).one()
    records = [{"index": i, "label": label, "possible_duplicate": False, "seen_only_in_figures": [],
                "used": {field: 0},
                "values": [{"field": field, "text": f"{v}", "unit": "GPa", "value": v, "tag": "stated",
                            "labels": [], "status": "usable"}]} for i, (label, v) in enumerate(values.items())]
    CH.store(engine, job, {"paper": {}, "records": records}, "read", FZ.V2_FROZEN, "b" * 64)
    return j


def test_the_comparison_counts_agreement_within_2_percent_record_by_record(own):
    from hypocurate.projects import compare as cmp
    engine, url = own
    load(engine, stored())
    c = signed_in(engine, url)
    agree = cmp.compare(engine, _finished_reread(engine, c, {"aga1": 0.98, "NEW2": 2.0}))
    assert (agree["both"], agree["agree"], len(agree["differ"]), agree["only_new"], agree["only_stored"]) == \
           (1, 1, 0, 1, 0)                         # 0.98 against 0.97: within 2%; "aga1" matches "AGA1"
    differ = cmp.compare(engine, _finished_reread(engine, c, {"AGA1": 1.5}))
    assert (differ["agree"], [(d["record"], d["stored"]["text"], d["new"]["text"]) for d in differ["differ"]]) == \
           (0, [("AGA1", "0.97", "1.5")])
    assert cmp.agree({"value": 1.0}, {"value": 1.02}) and not cmp.agree({"value": 1.0}, {"value": 1.021})


def test_a_finished_re_read_says_what_it_produced_and_shows_the_comparison(own):
    engine, url = own
    load(engine, stored())
    c = signed_in(engine, url)
    j = _finished_reread(engine, c, {"AGA1": 1.5, "NEW2": 2.0})
    page = c.get(f"/projects/{SLUG}/reading?job={j}").text
    s = plain(page)
    assert re.search(r"Re-reading Paper 1: finished in \d+ s", s)
    assert re.search(r"Read: 2 records, 2 values, in \d+ s", s)
    assert ("Compare with the stored reading : 1 of the 1 stored records were matched with a record in the new "
            "reading; 0 could not be matched. Of the values both matched records have, 0 of 1 agree within 2%.") in s
    # (a link; step 10a, owner 2026-12-02: records first, then values; before, "0 of the 1 values both readings have
    # agree within 2%")
    assert f'href="/projects/{SLUG}/records?job={j}"' in page and 'id="compare"' in page
    assert "AGA1 spall strength 0.97 GPa 1.5 GPa" in s
    # the values no pair carries are not compared, which does not mean they are in one reading only (the second
    # model's review, paste 2): NEW2 has no stored record to pair with
    assert "Values not compared 1 in the new reading; 0 in the stored reading" in s
    assert "Only in one reading" not in s and "values only in the new one" not in s
    assert "Finished." not in s            # the owner's point 2: the card says what happened, not "Finished."


# --- step 10a (owner, 2026-12-02): records paired exactly, then without a leading word and punctuation; never "0 of 0" --

PAPER_13_STORED = [str(i) for i in range(1, 30)]                   # the stored reading's labels for Paper 13
PAPER_13_REREAD = [f"Expt. {i}" for i in range(1, 30)]             # the step 9 re-read's labels (job 7, 2026-12-02)


@pytest.mark.parametrize("stored_labels, new_labels, expected", [
    (["AGA1"], ["aga1"], [(0, 0, "exact")]),                                         # case and spacing set aside
    (["1"], ["Expt. 1"], [(0, 0, "loose")]),                                         # a leading word set aside
    (["1 (379 m/s)"], ["Serial number 1 (379 m/s)"], [(0, 0, "loose")]),
    (["No. 4", "Shot 7", "Sample A"], ["#4", "Shot no. 7", "A"], [(0, 0, "loose"), (1, 1, "loose"), (2, 2, "loose")]),
    (["Al-t-19"], ["Al t 19"], [(0, 0, "loose")]),                                   # punctuation set aside
    (["1", "Expt. 1"], ["1"], [(0, 0, "exact")]),                                    # exact first; the other is left
    (["Shot 1", "Run 1"], ["1"], []),                                                # two alike on one side: neither
    (["1"], ["Shot 1", "Run 1"], []),
    (["A", "A"], ["A"], []),                                                         # the same label twice: neither
    (["Shot"], ["Test"], []),                                                        # nothing left to compare
    (["Notch 5"], ["5"], []),                                                        # not a listed word
    (["391 m/s spall shot"], ["391 m/s"], []),                                       # Paper 7: not paired by guess
])
def test_records_pair_exactly_first_then_without_a_leading_word_and_punctuation_and_never_two_to_one(
        stored_labels, new_labels, expected):
    from hypocurate.projects import compare as cmp
    pairs = cmp.pair_labels(stored_labels, new_labels)
    assert pairs == expected
    assert len({p[0] for p in pairs}) == len(pairs) == len({p[1] for p in pairs})


def test_paper_13_s_stored_reading_and_its_re_read_pair_all_29_records():
    from hypocurate.projects import compare as cmp
    pairs = cmp.pair_labels(PAPER_13_STORED, PAPER_13_REREAD)
    assert [(i, j) for i, j, _ in pairs] == [(i, i) for i in range(29)] and {how for *_, how in pairs} == {"loose"}
    twice = cmp.pair_labels(PAPER_13_STORED, PAPER_13_REREAD[:28] + ["Expt. 1"])     # "1" twice in the new reading
    assert [(i, j) for i, j, _ in twice] == [(i, i) for i in range(1, 28)]           # neither "1"; "29" has no pair


def test_a_re_read_whose_records_cannot_be_matched_never_says_0_of_0_agree(own):
    from hypocurate.projects import compare as cmp
    engine, url = own
    load(engine, stored())
    c = signed_in(engine, url)
    j = _finished_reread(engine, c, {"Q9": 0.97})
    got = cmp.compare(engine, j)
    assert (got["records_in_both"], got["both"], got["not_matched_stored"], got["not_matched_new"]) == \
        (0, 0, ["AGA1"], ["Q9"])
    s = plain(c.get(f"/projects/{SLUG}/reading?job={j}").text)
    part = s[s.index("Compare with the stored reading"):s.index("Asked for by")]      # the comparison, both places
    assert "0 of the" not in part and "0 of 0" not in part and "Agree within" not in part
    assert not re.search(r"\d+ of (the )?\d+ (values )?(both readings have )?agree", part)
    assert ("Compare with the stored reading : no records could be matched one to one by label, so their values could "
            "not be compared record by record. Both readings' records are listed below.") in s
    assert "Records matched none of the 1 stored records" in s
    assert "Not matched in the stored reading AGA1" in s and "Not matched in the new reading Q9" in s


def test_a_record_named_with_a_leading_word_is_matched_and_its_values_compared(own):
    engine, url = own
    load(engine, stored())
    c = signed_in(engine, url)
    j = _finished_reread(engine, c, {"Expt. AGA1": 1.5, "NEW2": 2.0})
    s = plain(c.get(f"/projects/{SLUG}/reading?job={j}").text)
    assert ("Compare with the stored reading : 1 of the 1 stored records were matched with a record in the new "
            "reading; 0 could not be matched. Of the values both matched records have, 0 of 1 agree within 2%.") in s
    assert "Records matched 1 of the 1 stored records (1 of them once a leading word such as" in s
    assert "AGA1 (new: Expt. AGA1) spall strength 0.97 GPa 1.5 GPa" in s
    assert "Not matched in the stored reading none" in s and "Not matched in the new reading NEW2" in s


def test_matched_records_with_no_field_in_common_say_so_rather_than_0_of_0(own):
    engine, url = own
    load(engine, stored())
    c = signed_in(engine, url)
    j = _finished_reread(engine, c, {"AGA1": 500.0}, field="impact_velocity")
    s = plain(c.get(f"/projects/{SLUG}/reading?job={j}").text)
    part = s[s.index("Compare with the stored reading"):s.index("Asked for by")]
    assert "1 of the 1 stored records were matched" in part and "0 of 0" not in part and "0 of the 0" not in part
    assert "Agree within" not in part
    assert "The matched records have no field in common, so no values could be compared." in s



def test_a_reading_the_provider_ended_says_why_on_its_screen(own):
    """Stage B list item 4 (step 12): a reading that fails on the provider shows the reason the job kept (the HTTP
    status, the error type and the kept message, as the recorded client builds it), on the Reading screen."""
    engine, url = own
    load(engine, stored())
    c = signed_in(engine, url)
    j = job_id(reread(c))
    J.claim_next(engine, "worker-1")
    reason = "The provider answered HTTP 529 (overloaded_error): Overloaded"
    J.end(engine, j, "failed", "error", reason)
    s = plain(c.get(f"/projects/{SLUG}/reading?job={j}").text)
    assert "How it ended The reading failed." in s and reason in s
    assert reason in plain(c.get(f"/projects/{SLUG}/readings/{j}/state").text)

def test_while_a_reading_is_shown_the_headline_is_that_reading(own):
    engine, url = own
    load(engine, stored())
    c = signed_in(engine, url)
    j = job_id(reread(c))
    page = c.get(f"/projects/{SLUG}/reading?job={j}").text
    h1 = re.findall(r"<h1[^>]*>(.*?)</h1>", page, re.S)
    assert len(h1) == 1 and plain(h1[0]) == "Re-reading Paper 1: waiting to start"


def test_stages_that_never_ran_say_not_run_once_the_reading_has_ended(own):
    engine, url = own
    load(engine, stored())
    c = signed_in(engine, url)
    j = job_id(reread(c))
    J.claim_next(engine, "worker-1")
    add_event(engine, j, "stage_started", 1)
    add_event(engine, j, "stage_finished", 1, outcome="read", values=12)
    add_event(engine, j, "stage_started", 2)
    J.end(engine, j, "stopped", "visitor")
    s = plain(c.get(f"/projects/{SLUG}/readings/{j}/state").text)
    assert s.count("Not run") == 3 and "Ended here" in s and "Waiting" not in s


@pytest.mark.parametrize("practice,words", [(True, "2 figures found; none read (practice answers)"),
                                            (False, "2 figures found; 0 read: each was tried and could not be read")])
def test_figures_found_and_none_read_says_why(own, practice, words):
    engine, url = own
    load(engine, stored())
    c = signed_in(engine, url)
    j = job_id(reread(c))
    J.claim_next(engine, "worker-1")
    add_event(engine, j, "stage_started", 1, **({"practice": True} if practice else {}))
    add_event(engine, j, "stage_started", 4)
    add_event(engine, j, "figure_finished", 4, figure="Paper1_fig2", done=1, of=2, read=0,
              reason="TypeError: an axis has no ticks")
    add_event(engine, j, "stage_finished", 4, figures=2, read=0, failed=2)
    s = plain(c.get(f"/projects/{SLUG}/readings/{j}/state").text)
    assert words in s
    assert ("Why each figure was not read" in s) is (not practice)


def test_a_re_read_s_own_records_signed_in_and_the_stored_ones_otherwise(own):
    engine, url = own
    load(engine, stored())
    c = signed_in(engine, url)
    j = _finished_reread(engine, c, {"NEW9": 2.0})
    own_records = plain(c.get(f"/projects/{SLUG}/records?job={j}").text)
    assert "These are the records of the re-read of Paper 1" in own_records and "NEW9" in own_records
    assert "AGA1" not in own_records.split("The stored records")[1]
    stored_records = plain(c.get(f"/projects/{SLUG}/records").text)
    assert "NEW9" not in stored_records and "AGA1" in stored_records
    out = plain(make_client(engine, url).get(f"/projects/{SLUG}/records?job={j}").text)
    assert "NEW9" not in out and "re-read" not in out


def _with_figure(figure="Paper1_fig1a"):
    e = stored()
    e["papers"][0]["reading"]["records"][0]["values"][0]["raw"].update(figure=figure, page=3)
    return e


def test_a_figure_value_s_crop_is_cut_from_the_paper_for_signed_in_visitors_only(own):
    engine, url = own
    load(engine, _with_figure())
    vid = one(engine, "SELECT id FROM reader_value WHERE raw->>'figure' = 'Paper1_fig1a'")
    c = signed_in(engine, url)
    png = c.get(f"/projects/{SLUG}/figures/{vid}.png")
    assert png.status_code == 200 and png.headers["content-type"] == "image/png" and png.content[:8] == b"\x89PNG\r\n\x1a\n"
    panel = c.get(f"/projects/{SLUG}/records?paper=1&value={vid}").text
    assert f'src="/projects/{SLUG}/figures/{vid}.png"' in panel
    out = make_client(engine, url)
    assert out.get(f"/projects/{SLUG}/figures/{vid}.png", follow_redirects=False).headers["location"] == "/login"
    out_panel = out.get(f"/projects/{SLUG}/records?paper=1&value={vid}").text
    assert "figures/" not in out_panel and "to see the figure" in plain(out_panel)


def test_a_figure_named_only_in_the_text_has_no_crop(own):
    engine, url = own
    load(engine, _with_figure("Fig. 3"))
    vid = one(engine, "SELECT id FROM reader_value WHERE raw->>'figure' = 'Fig. 3'")
    c = signed_in(engine, url)
    assert c.get(f"/projects/{SLUG}/figures/{vid}.png").status_code == 404
    assert "its place on the page was not located" in plain(c.get(f"/projects/{SLUG}/records?paper=1&value={vid}").text)


def test_the_figure_positions_file_is_the_pinned_one(tmp_path, monkeypatch):
    from hypocurate.projects import crops
    crops.stored_boxes.cache_clear()
    boxes = crops.stored_boxes()
    assert len(boxes) == 247 and boxes["Paper1_fig1a"]["page"] == 3      # 250 entries; 3 names appear twice
    changed = tmp_path / "figure_boxes.json"
    changed.write_bytes(crops.FIGURE_BOXES.read_bytes().replace(b'"page": 3', b'"page": 4', 1))
    monkeypatch.setattr(crops, "FIGURE_BOXES", changed)
    crops.stored_boxes.cache_clear()
    with pytest.raises(crops.BoxesChanged):
        crops.stored_boxes()
    monkeypatch.undo()
    crops.stored_boxes.cache_clear()


@pytest.mark.parametrize("step", ["papers", "reading", "records"])
def test_a_signed_out_visitor_gets_the_same_page_whatever_job_holds(own, step):
    """I (safeguard 2 review, point 6): without signing in, `job` is never read: the same status and the same page
    with `job` omitted, naming a real private job, naming a job that does not exist, and malformed."""
    engine, url = own
    load(engine, stored())
    real = job_id(reread(signed_in(engine, url)))
    out = make_client(engine, url)
    base = out.get(f"/projects/{SLUG}/{step}")
    assert base.status_code == 200
    for q in (str(real), "999999", "abc", "-1", "1.5", "", "9" * 40):
        r = out.get(f"/projects/{SLUG}/{step}", params={"job": q})
        assert (r.status_code, r.text) == (base.status_code, base.text), q
