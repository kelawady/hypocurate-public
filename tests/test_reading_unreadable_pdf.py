"""An accepted upload whose PDF cannot be read (owner, 2026-12-03, option a, after the second model's review of the
merge 2 packet, paste 2: the upload's acceptance claim).

Before creating any database rows, the site requires a nonempty .pdf file within the size limit whose bytes start with
%PDF-. An accepted file can still be unreadable. The reading process then fails the reading before stage 1, before any
request: no token count, no model request, no model_call row, nothing spent. The Reading screen says so in plain
words, with no file path or command:
- a file that starts with %PDF- and cannot be opened: "The PDF could not be opened.";
- a valid PDF with no pages: "The PDF has no pages." (found while checking the acceptance claim: such a file opened
  without error and went on to stage 1, whose first call is the provider's token count).
The frozen reader is untouched: its fingerprint is still the frozen one."""
from __future__ import annotations

import pytest

from hypocurate.reading import child as CH
from hypocurate.reading import client as RCL
from hypocurate.reading import freeze as FZ
from hypocurate.reading import jobs as J
from test_reading_access import Responder
from test_uploads import PDF, made, one, upload
from test_web_projects import load, own, stored  # noqa: F401 (fixture)
from test_web_runs import plain, signed_in

SLUG = "spall-test"
JUNK = b"%PDF-garbage \x00\x01\x02 not a pdf at all"


@pytest.fixture(autouse=True)
def published(monkeypatch):
    from hypocurate.web import app as A
    monkeypatch.setattr(A, "OPEN_PROJECT_SLUGS", frozenset({SLUG}))


@pytest.mark.parametrize("data, words", [(JUNK, "The PDF could not be opened."), (PDF, "The PDF has no pages.")],
                         ids=["junk after %PDF-", "a valid PDF with no pages"])
def test_an_unreadable_pdf_fails_before_any_request_and_says_why_in_plain_words(own, data, words):
    engine, url = own
    load(engine, stored())
    c = signed_in(engine, url)
    slug, j = made(upload(c, data=data))                    # accepted: it starts with %PDF-
    J.claim_next(engine, "worker-1")
    sdk = Responder()
    factory = lambda job, eng: (RCL.RecordedClient(eng, job.id, sdk_client=sdk), False)  # noqa: E731
    assert CH.do_job(engine, j, client_factory=factory) == "failed"
    assert (sdk.sent, sdk.counted) == ([], [])              # no request and no token count reached the provider
    assert one(engine, "SELECT count(*) FROM model_call WHERE reading_job_id = :j", j=j) == 0
    assert one(engine, "SELECT count(*) FROM model_call") == 0
    assert one(engine, "SELECT end_reason FROM reading_job WHERE id = :j", j=j) == "error"
    assert one(engine, "SELECT error FROM reading_job WHERE id = :j", j=j) == words
    assert one(engine, "SELECT count(*) FROM reading_event WHERE job_id = :j AND kind = 'stage_started'", j=j) == 0
    page = c.get(f"/projects/{slug}/reading?job={j}").text
    s = plain(page)
    assert "The reading failed." in s and words in s
    for leak in ("/tmp", "hc-parse", "pdf_worker", "Command", "CalledProcessError", "PdfUnreadable", "Traceback"):
        assert leak not in page, leak


def test_the_frozen_reader_is_unchanged():
    assert FZ.fingerprint() == FZ.V2_FROZEN
    assert FZ.check() == FZ.V2_FROZEN
