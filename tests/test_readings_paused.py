"""The pause switch for live readings (owner, 2026-12-03, after the second model's review of the merge 2 packet, its
point 3c and the emergency path).

One setting on the web service, HYPOCURATE_READINGS_PAUSED. When it is "1", no reading can be queued, re-read or
upload: the refusal is made where the caps are checked, with an audit row, and nothing is queued or stored. Every
Re-read button and the upload button are off and say "Readings are paused by the site's owner"; the caps card says so
at its top. Stop still works, and readings already queued or running are still listed. Anything other than unset, "0"
or "1" stops the web service starting, as a bad cap does. The web service records the value when it starts and the
value differs from the last one recorded, in the audit log, never when a page is built or read."""
from __future__ import annotations

import html
import re

import pytest
from sqlalchemy import text

from hypocurate.reading import caps
from hypocurate.reading import jobs as J
from test_caps_card import card, open_rows, reread, stop
from test_uploads import PDF, made, one, upload
from test_web_projects import load, own, stored  # noqa: F401 (fixture)
from test_web_runs import make_client, plain, signed_in, token

SLUG = "spall-test"
WORDS = "Readings are paused by the site's owner"


@pytest.fixture(autouse=True)
def published(monkeypatch):
    from hypocurate.web import app as A
    monkeypatch.setattr(A, "OPEN_PROJECT_SLUGS", frozenset({SLUG}))


def refusals(engine) -> list[dict]:
    with engine.connect() as c:
        return [r[0] for r in c.execute(text(
            "SELECT detail FROM audit_log WHERE stage = 'reading' AND function = 'queue' ORDER BY id"))]


@pytest.mark.parametrize("raw, paused", [(None, False), ("", False), ("0", False), ("1", True), (" 1 ", True)])
def test_the_setting_reads_unset_0_or_1(raw, paused):
    env = {} if raw is None else {caps.PAUSED_SETTING: raw}
    assert caps.paused(env) == (paused, raw is None or raw.strip() == "")


@pytest.mark.parametrize("raw", ["yes", "true", "2", "-1", "0.5", "1x", "paused"])
def test_any_other_value_stops_the_web_service_starting(raw, monkeypatch):
    from hypocurate.web import app as A
    with pytest.raises(caps.CapSettingError, match="HYPOCURATE_READINGS_PAUSED"):
        caps.paused({caps.PAUSED_SETTING: raw})
    monkeypatch.setenv(caps.PAUSED_SETTING, raw)
    with pytest.raises(caps.CapSettingError, match="HYPOCURATE_READINGS_PAUSED"):
        A.create_app()


def test_paused_every_button_is_off_and_the_card_says_so(own, monkeypatch):
    engine, url = own
    load(engine, stored())
    monkeypatch.setenv(caps.PAUSED_SETTING, "1")
    c = signed_in(engine, url)
    page = c.get(f"/projects/{SLUG}/papers").text
    top = re.search(r'<section class="card caps-card".*?</h2>\s*(<p[^>]*>.*?</p>)', page, re.S)
    assert top and WORDS in plain(top.group(1)), "the card says so at its top"
    assert "reread-form" not in page and f'action="/projects/{SLUG}/upload"' not in page
    buttons = re.findall(r"<button[^>]*>Re-read</button>", page)
    assert buttons and all("disabled" in b and WORDS in html.unescape(b) for b in buttons)
    upload_card = re.search(r'<section class="card upload-card".*?</section>', page, re.S).group(0)
    assert re.search(r"<button[^>]*disabled[^>]*>Read this paper</button>", upload_card) and WORDS in plain(upload_card)


def test_paused_a_re_read_and_an_upload_are_refused_with_an_audit_row_and_nothing_is_queued(own, monkeypatch):
    engine, url = own
    load(engine, stored())
    monkeypatch.setenv(caps.PAUSED_SETTING, "1")
    c = signed_in(engine, url)
    resp = c.post(f"/projects/{SLUG}/papers/1/reread", data={"csrf_token": token(c)}, follow_redirects=False)
    assert resp.status_code == 409 and WORDS in resp.text
    resp = upload(c)
    assert resp.status_code == 303 and "/reading?job=" not in resp.headers["location"]
    assert f"Not uploaded: {WORDS}" in plain(c.get(f"/projects/{SLUG}/papers").text)
    assert one(engine, "SELECT count(*) FROM reading_job") == 0
    assert one(engine, "SELECT count(*) FROM project WHERE kind = 'uploaded_paper'") == 0
    assert one(engine, "SELECT count(*) FROM uploaded_pdf") == 0
    rows = refusals(engine)
    assert [(r["result"], r["code"], r["kind"]) for r in rows] == [("rejected", "readings_paused", "re_read"),
                                                                     ("rejected", "readings_paused", "first_read")]


def test_paused_a_reading_already_running_or_queued_is_listed_and_stop_still_works(own, monkeypatch):
    engine, url = own
    load(engine, stored())
    c = signed_in(engine, url)
    running = reread(c, 1)
    J.claim_next(engine, "worker-1")
    queued = reread(c, 1)
    monkeypatch.setenv(caps.PAUSED_SETTING, "1")
    rows = open_rows(c)
    assert [r.split()[0] for r in rows] == [f"#{running}", f"#{queued}"]
    assert "running" in rows[0] and "queued" in rows[1]
    stop(c, SLUG, queued)                                   # a queued reading ends at once
    stop(c, SLUG, running)                                  # a running one is asked to stop
    assert one(engine, "SELECT status FROM reading_job WHERE id = :j", j=queued) == "stopped"
    assert one(engine, "SELECT status FROM reading_job WHERE id = :j", j=running) == "running"
    assert one(engine, "SELECT stop_requested_at IS NOT NULL FROM reading_job WHERE id = :j", j=running) is True
    assert "running, stop asked" in open_rows(c)[0]


def test_unpaused_the_buttons_are_on_again_and_a_reading_is_queued(own, monkeypatch):
    engine, url = own
    load(engine, stored())
    monkeypatch.setenv(caps.PAUSED_SETTING, "0")
    c = signed_in(engine, url)
    page = c.get(f"/projects/{SLUG}/papers").text
    assert WORDS not in page and "reread-form" in page
    reread(c, 1)
    assert one(engine, "SELECT count(*) FROM reading_job") == 1 and refusals(engine) == []


def test_the_web_service_records_the_value_at_start_when_it_changes_and_a_page_writes_nothing(own, monkeypatch):
    from hypocurate.web import app as A
    engine, url = own
    load(engine, stored())

    def recorded():
        with engine.connect() as c:
            return [(r[0]["paused"], r[0]["from_default"]) for r in c.execute(text(
                "SELECT detail FROM audit_log WHERE stage = 'settings' AND function = 'readings_paused' ORDER BY id"))]

    app = A.create_app(engine=engine)
    monkeypatch.setenv(caps.PAUSED_SETTING, "1")
    assert A.record_caps(app) and recorded() == [(True, False)]
    assert A.record_caps(app) and recorded() == [(True, False)]          # unchanged: nothing new
    monkeypatch.setenv(caps.PAUSED_SETTING, "0")
    assert A.record_caps(app) and recorded() == [(True, False), (False, False)]
    monkeypatch.delenv(caps.PAUSED_SETTING)
    assert A.record_caps(app) and recorded() == [(True, False), (False, False), (False, True)]
    # reading pages, signed in or not, never records it
    before = one(engine, "SELECT count(*) FROM audit_log")
    monkeypatch.setenv(caps.PAUSED_SETTING, "1")
    for c in (make_client(engine, url), signed_in(engine, url)):
        for path in ("/", "/projects", f"/projects/{SLUG}/papers", f"/projects/{SLUG}/reading"):
            c.get(path)
    assert one(engine, "SELECT count(*) FROM audit_log") == before
