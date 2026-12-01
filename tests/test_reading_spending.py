"""Stage B merge 2, step 6: the spending path of a live reading (safeguard 1; merge 2 plan, section 5.2).

Every request is one model_call row, written before it is sent with its largest possible cost, and finished once.
A request that would pass the job's per-paper limit, the total for all live readings or the site's month is never
sent: the refusal is in the audit log and the reading ends stopped. Unfinished calls count at their largest possible
cost. The site's client sends exactly the request the frozen client would. A failed call keeps the provider's status,
error type and at most 200 characters of its message, with quoted text removed. The caps' values are recorded when
they change; an unusable setting is refused at start; a visit's re-reads are capped when they are queued."""
from __future__ import annotations

import json
from decimal import Decimal

import httpx
import pytest
from sqlalchemy import text

import test_reader_core as RC
import test_reading_runner as TR
from hypocurate.pipeline.agents import spend
from hypocurate.reader import ledger as L
from hypocurate.reader.client import ReaderClient
from hypocurate.reading import caps
from hypocurate.reading import child as CH
from hypocurate.reading import client as RCL
from hypocurate.reading import freeze as FZ
from hypocurate.reading import jobs as J
from model_builder import World
from test_reading_jobs import PAPER3, example, sha

MODEL = "claude-sonnet-5-5"
MAX_TOKENS = 1000
SCHEMA = {"type": "json_schema", "schema": {"type": "object"}}
COUNTED = 20_000 + len(json.dumps(SCHEMA).encode("utf-8"))      # the fake's count plus the schema's bytes
M = L.reservation_cost(MODEL, COUNTED, MAX_TOKENS)                 # one request's largest possible cost
PLANTED = "PLANTED-PROMPT-7f3a"


@pytest.fixture
def w(db):
    return World(db)


def running_job(w, limit, pid=None, visit="e" * 64):
    pid = pid or example(w)
    j = w.val("INSERT INTO reading_job (project_id, paper_position, pdf_sha256, kind, profile, reader_fingerprint, "
              "per_paper_limit_usd, visit_sha256, requested_by) VALUES (:p, 3, :h, 're_read', :prof, :fp, :lim, :v, "
              "'visitor') RETURNING id", p=pid, h=sha(PAPER3.read_bytes()), prof=FZ.PROFILE, fp=FZ.V2_FROZEN,
              lim=limit, v=visit)
    w.run_sql("UPDATE reading_job SET status = 'running', worker = 'worker-1' WHERE id = :j", j=j)
    return j, pid


def request(**over):
    kw = dict(model=MODEL, system="You read papers.", messages=[{"role": "user", "content": f"read this {PLANTED}"}],
              max_tokens=MAX_TOKENS, purpose="read_paper", paper="Paper3", profile=FZ.PROFILE,
              output_config={"effort": "high", "format": SCHEMA})
    kw.update(over)
    return kw


def calls(w, j):
    return w.rows("SELECT status, role, max_cost, cost, error, error_detail FROM model_call WHERE reading_job_id = :j "
                  "ORDER BY id", j=j)


def client(w, j, sdk, total=Decimal("15")):
    return RCL.RecordedClient(w.e, j, sdk_client=sdk, total_cap=total)


# --- each request recorded before it is sent, finished once ----------------------------------------------------------

def test_a_request_is_recorded_before_it_is_sent_and_finished_once_with_its_cost(w):
    j, _ = running_job(w, 3)
    seen_during = []

    class Watching(RC.FakeSDK):
        def __init__(self, *o):
            super().__init__(*o)
            real = self.messages.stream

            def stream(**kw):
                seen_during.append(w.rows("SELECT status, max_cost FROM model_call WHERE reading_job_id = :j", j=j))
                return real(**kw)
            self.messages.stream = stream

    sdk = Watching(RC.FakeMessage("{}"))
    reply = client(w, j, sdk).send(**request())
    assert seen_during == [[("started", M)]]                 # recorded, with its largest cost, before the request
    (status, role, max_cost, cost, error, detail), = calls(w, j)
    assert (status, role, max_cost, error, detail) == ("succeeded", "reader", M, None, None)
    assert cost == L.request_cost(MODEL, RC.USAGE) == reply.cost
    kinds = [k for (k,) in w.rows("SELECT kind FROM reading_event WHERE job_id = :j ORDER BY id", j=j)]
    assert kinds == ["request_reserved", "request_finished"]


def test_the_site_sends_exactly_the_request_the_frozen_client_would(w, tmp_path):
    j, _ = running_job(w, 3)
    frozen_sdk, site_sdk = RC.FakeSDK(RC.FakeMessage("{}")), RC.FakeSDK(RC.FakeMessage("{}"))
    ReaderClient(L.Ledger(tmp_path / "ledger.jsonl"), sdk_client=frozen_sdk).send(**request())
    client(w, j, site_sdk).send(**request())
    assert site_sdk.sent == frozen_sdk.sent and site_sdk.counted == frozen_sdk.counted


@pytest.mark.parametrize("purpose,role", [("read_paper", "reader"), ("tool_turn", "reader"),
                                          ("figure_reader", "figure_reader")])
def test_each_purpose_is_recorded_under_its_role(w, purpose, role):
    j, _ = running_job(w, 3)
    client(w, j, RC.FakeSDK(RC.FakeMessage("{}"))).send(**request(purpose=purpose))
    assert calls(w, j)[0][1] == role


# --- the per-paper limit, the total, the month ------------------------------------------------------------------------

def test_the_per_paper_limit_lets_a_request_that_fits_exactly_and_refuses_one_cent_more(w):
    j, pid = running_job(w, M)                     # room for exactly one request
    sdk = RC.FakeSDK(RC.FakeMessage("{}", usage={"input_tokens": 1, "output_tokens": 1}), RC.FakeMessage("{}"))
    c = client(w, j, sdk)
    c.send(**request())
    assert len(sdk.sent) == 1
    j2, _ = running_job(w, M - Decimal("0.01"), pid=pid)
    sdk2 = RC.FakeSDK(RC.FakeMessage("{}"))
    with pytest.raises(RCL.CapRefused) as refused:
        client(w, j2, sdk2).send(**request())
    assert refused.value.code == "per_paper_limit" and sdk2.sent == [] and calls(w, j2) == []
    detail = w.val("SELECT detail FROM audit_log WHERE function = 'model_call' AND NOT allowed ORDER BY id DESC LIMIT 1")
    assert detail["code"] == "per_paper_limit" and detail["reading_job"] == j2
    assert w.val("SELECT kind FROM reading_event WHERE job_id = :j ORDER BY id DESC LIMIT 1", j=j2) == "request_refused"


def test_an_unfinished_call_counts_at_its_largest_possible_cost(w):
    j, _ = running_job(w, 2 * M - Decimal("0.01"))
    w.val("INSERT INTO model_call (reading_job_id, role, model, price_table_version, max_cost) VALUES "
          "(:j, 'reader', :m, 'anthropic-2026-09-25', :c) RETURNING id", j=j, m=MODEL, c=M)       # still started
    sdk = RC.FakeSDK(RC.FakeMessage("{}"))
    with pytest.raises(RCL.CapRefused, match="this paper's limit"):
        client(w, j, sdk).send(**request())
    assert sdk.sent == []


def test_the_total_for_all_live_readings_refuses_across_jobs(w):
    j1, pid = running_job(w, 10)
    client(w, j1, RC.FakeSDK(RC.FakeMessage("{}"))).send(**request())
    spent = w.val("SELECT sum(cost) FROM model_call")
    j2, _ = running_job(w, 10, pid=pid)
    sdk = RC.FakeSDK(RC.FakeMessage("{}"))
    with pytest.raises(RCL.CapRefused) as refused:
        client(w, j2, sdk, total=spent + M - Decimal("0.000001")).send(**request())
    assert refused.value.code == "total_cap" and sdk.sent == []
    client(w, j2, RC.FakeSDK(RC.FakeMessage("{}")), total=spent + M).send(**request())     # exactly fits


def test_the_month_counts_readings_and_refuses_at_the_site_s_monthly_cap(w, monkeypatch):
    j, _ = running_job(w, 10)
    monkeypatch.setattr(spend, "MONTH_CAP_USD", M - Decimal("0.01"))
    sdk = RC.FakeSDK(RC.FakeMessage("{}"))
    with pytest.raises(RCL.CapRefused) as refused:
        client(w, j, sdk).send(**request())
    assert refused.value.code == "month_cap" and sdk.sent == []


def test_a_stop_asked_before_the_reservation_sends_nothing(w):
    j, _ = running_job(w, 3)
    w.run_sql("UPDATE reading_job SET stop_requested_at = now(), stop_requested_by = 'visitor' WHERE id = :j", j=j)
    sdk = RC.FakeSDK(RC.FakeMessage("{}"))
    with pytest.raises(RCL.StopAsked):
        client(w, j, sdk).send(**request())
    assert sdk.sent == [] and calls(w, j) == []


# --- failed calls (Stage B item 4) ------------------------------------------------------------------------------------

def _status_error(status, kind, message):
    import anthropic
    resp = httpx.Response(status, request=httpx.Request("POST", "https://api.invalid/v1/messages"))
    return anthropic.APIStatusError(message, response=resp, body={"type": "error", "error": {"type": kind,
                                                                                             "message": message}})


def test_an_error_status_keeps_its_status_type_and_message_without_anything_the_request_carried(w):
    j, _ = running_job(w, 3)
    error = _status_error(529, "overloaded_error", f"Overloaded while reading '{PLANTED} and more of the prompt'")
    sdk = RC.FakeSDK(("open", error))
    with pytest.raises(type(error)):
        client(w, j, sdk).send(**request())
    (status, role, max_cost, cost, code, detail), = calls(w, j)
    assert (status, cost, code) == ("failed", 0, "refused_not_billed")         # owner, 2026-12-01: not billed
    assert detail == {"http_status": 529, "error_type": "overloaded_error", "message": "Overloaded while reading '…'"}
    assert PLANTED not in json.dumps(w.rows("SELECT * FROM model_call"), default=str)


def test_a_message_is_kept_to_200_characters(w):
    j, _ = running_job(w, 3)
    sdk = RC.FakeSDK(("open", _status_error(400, "invalid_request_error", "x" * 500)))
    with pytest.raises(Exception):
        client(w, j, sdk).send(**request())
    assert len(calls(w, j)[0][5]["message"]) == 200 and calls(w, j)[0][4] == "refused_not_billed"


def test_an_error_after_the_answer_began_is_counted_in_full_with_no_detail(w):
    j, _ = running_job(w, 3)
    sdk = RC.FakeSDK(("read", ConnectionError("dropped")))
    with pytest.raises(ConnectionError):
        client(w, j, sdk).send(**request())
    assert calls(w, j)[0][3:] == (None, "cost_unknown", None)


# --- a reading that reaches its limit stops by itself -----------------------------------------------------------------

def test_a_reading_that_reaches_its_per_paper_limit_stops_by_itself_and_sends_nothing_more(w, fixed):
    """A text reading reserves about $1.33 (128,000 output tokens at the Sonnet price) and costs $0.09 here; with a
    $1.40 limit the second text reading is refused before it is sent."""
    j, _ = running_job(w, Decimal("1.40"))
    sdk = RC.FakeSDK(*[RC.FakeMessage(json.dumps(TR.ANSWER))] * 5)
    factory = lambda job, engine: (RCL.RecordedClient(engine, job.id, sdk_client=sdk), False)  # noqa: E731
    ended = CH.do_job(w.e, j, client_factory=factory)
    assert ended == "stopped", w.val("SELECT error FROM reading_job WHERE id = :j", j=j)
    assert w.val("SELECT end_reason FROM reading_job WHERE id = :j", j=j) == "per_paper_limit"
    spent = w.val("SELECT sum(coalesce(cost, max_cost)) FROM model_call WHERE reading_job_id = :j", j=j)
    assert spent <= Decimal("1.40") and len(sdk.sent) == len(calls(w, j)) == 1     # nothing sent past the refusal
    assert w.val("SELECT count(*) FROM reading WHERE job_id = :j", j=j) == 0


# --- the caps' values -------------------------------------------------------------------------------------------------

def test_the_caps_default_and_an_unusable_setting_is_refused():
    assert caps.values({}) == {"per_paper_usd": (Decimal("3"), True), "per_visit": (Decimal("3"), True),
                               "total_usd": (Decimal("15"), True)}
    assert caps.values({"HYPOCURATE_CAP_TOTAL_USD": "25"})["total_usd"] == (Decimal("25"), False)
    for var, bad in (("HYPOCURATE_CAP_PER_PAPER_USD", "three"), ("HYPOCURATE_CAP_PER_PAPER_USD", "0"),
                     ("HYPOCURATE_CAP_TOTAL_USD", "-1"), ("HYPOCURATE_CAP_PER_VISIT", "2.5"),
                     ("HYPOCURATE_CAP_TOTAL_USD", "Infinity"), ("HYPOCURATE_CAP_TOTAL_USD", "NaN")):
        with pytest.raises(caps.CapSettingError):
            caps.values({var: bad})


def test_each_service_records_a_cap_value_once_and_again_when_it_changes(w):
    assert sorted(caps.record_seen(w.e, "worker", {})) == ["per_paper_usd", "per_visit", "total_usd"]
    assert caps.record_seen(w.e, "worker", {}) == []
    assert caps.record_seen(w.e, "worker", {"HYPOCURATE_CAP_PER_PAPER_USD": "2.5"}) == ["per_paper_usd"]
    assert sorted(caps.record_seen(w.e, "web", {})) == ["per_paper_usd", "per_visit", "total_usd"]
    rows = [(h["name"], h["service"], h["value"], h["from_default"]) for h in caps.history(w.e)]
    assert ("per_paper_usd", "worker", Decimal("2.5"), False) in rows and len(rows) == 7


def test_an_unusable_cap_setting_stops_the_web_service_starting(monkeypatch, db):
    from hypocurate.web import app as A
    monkeypatch.setenv("HYPOCURATE_CAP_PER_VISIT", "many")
    with pytest.raises(caps.CapSettingError):
        A.create_app(engine=db)


def test_a_visit_s_re_reads_are_capped_when_they_are_queued_and_a_restart_does_not_count(w, monkeypatch):
    from hypocurate.projects import live as lv
    monkeypatch.setenv("HYPOCURATE_CAP_PER_VISIT", "2")
    pid = example(w)
    p = {"id": pid, "kind": "example", "run_id": None, "profile": FZ.PROFILE}
    first = lv.queue_reread(w.e, p, 3, by="visitor", visit="v" * 32)
    lv.queue_reread(w.e, p, 3, by="visitor", visit="v" * 32)
    with pytest.raises(lv.CapReached, match="used its 2 re-reads"):
        lv.queue_reread(w.e, p, 3, by="visitor", visit="v" * 32)
    lv.queue_reread(w.e, p, 3, by="visitor", visit="u" * 32)            # another visit
    J.claim_next(w.e, "worker-1")
    J.end(w.e, first, "failed", "worker_restarted", "restarted")          # lost to a restart: not counted
    lv.queue_reread(w.e, p, 3, by="visitor", visit="v" * 32)


def test_no_reading_is_queued_once_the_total_is_reached(w, monkeypatch):
    from hypocurate.projects import live as lv
    j, pid = running_job(w, 10)
    client(w, j, RC.FakeSDK(RC.FakeMessage("{}"))).send(**request())
    monkeypatch.setenv("HYPOCURATE_CAP_TOTAL_USD", str(w.val("SELECT sum(cost) FROM model_call")))
    p = {"id": pid, "kind": "example", "run_id": None, "profile": FZ.PROFILE}
    with pytest.raises(lv.CapReached, match="total for all live readings"):
        lv.queue_reread(w.e, p, 3, by="visitor", visit="w" * 32)


fixed = TR.fixed


def test_the_web_service_records_its_cap_values_at_its_start_not_when_a_page_is_built(db, monkeypatch):
    """The open pages write nothing (merge 1's rule): the record is made once by the service's start (web/main.py)."""
    from hypocurate.web import app as A
    with db.connect() as conn:
        before = conn.execute(text("SELECT count(*) FROM cap_value_seen")).scalar()
    app = A.create_app(engine=db)
    with db.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM cap_value_seen")).scalar() == before
    assert A.record_caps(app) is True
    with db.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM cap_value_seen WHERE service = 'web'")).scalar() == 3
    import inspect
    from hypocurate.web import main
    assert "record_caps(app)" in inspect.getsource(main)



# --- the failed-request rule (owner, 2026-12-01) -------------------------------------------------------------------

def _figures(w, j):
    with w.e.connect() as conn:
        return {"per_paper": conn.execute(text("SELECT coalesce(sum(coalesce(cost, max_cost)), 0) FROM model_call "
                                               "WHERE reading_job_id = :j"), dict(j=j)).scalar(),
                "total": RCL.total_spent(conn), "month": spend.month_total(conn)}


@pytest.mark.parametrize("status,kind", [(401, "authentication_error"), (429, "rate_limit_error"),
                                         (529, "overloaded_error"), (400, "invalid_request_error")])
def test_a_request_refused_before_any_answer_leaves_the_per_paper_total_and_month_figures_unchanged(w, status, kind):
    """Owner, 2026-12-01: the provider does not bill a request it refused; it counts at zero, and its row says so."""
    j, _ = running_job(w, 3)
    before = _figures(w, j)
    sdk = RC.FakeSDK(("open", _status_error(status, kind, "refused")))
    with pytest.raises(Exception):
        client(w, j, sdk).send(**request())
    assert _figures(w, j) == before
    (row_status, _, max_cost, cost, code, detail), = calls(w, j)
    assert (row_status, cost, code, detail["http_status"]) == ("failed", 0, "refused_not_billed", status)
    assert w.rows("SELECT input_tokens, output_tokens, cached_tokens FROM model_call WHERE reading_job_id = :j",
                  j=j) == [(0, 0, 0)]


@pytest.mark.parametrize("outcome", [("read", ConnectionError("dropped")), ("open", ConnectionError("no connection")),
                                     ("read", "status_after_answer_began")])
def test_a_request_that_may_have_been_billed_still_counts_at_its_largest_possible_cost(w, outcome):
    j, _ = running_job(w, 3)
    if outcome[1] == "status_after_answer_began":
        outcome = ("read", _status_error(529, "overloaded_error", "overloaded mid-stream"))
    before = _figures(w, j)
    with pytest.raises(Exception):
        client(w, j, RC.FakeSDK(outcome)).send(**request())
    after = _figures(w, j)
    assert after["per_paper"] - before["per_paper"] == M and after["total"] - before["total"] == M
    assert calls(w, j)[0][3:5] == (None, "cost_unknown")


def test_two_error_statuses_in_a_row_end_the_reading_and_a_success_resets_the_count(w):
    j, _ = running_job(w, 3)
    sdk = RC.FakeSDK(("open", _status_error(529, "overloaded_error", "x")), RC.FakeMessage("{}"),
                     ("open", _status_error(529, "overloaded_error", "x")),
                     ("open", _status_error(401, "authentication_error", "x")))
    c = client(w, j, sdk)
    with pytest.raises(Exception) as first:
        c.send(**request())
    assert not isinstance(first.value, RCL.ProviderFailing)
    c.send(**request())                                            # a success: the count starts again
    with pytest.raises(Exception) as third:
        c.send(**request())
    assert not isinstance(third.value, RCL.ProviderFailing)
    with pytest.raises(RCL.ProviderFailing, match=r"refused 2 requests in a row \(HTTP 401, authentication_error\)"):
        c.send(**request())


def test_a_reading_whose_provider_keeps_refusing_ends_failed_with_the_reason_and_sends_nothing_more(w, fixed,
                                                                                                    monkeypatch):
    """In the figure stage, where the frozen figure pass swallows each figure's error, the second refusal in a row
    still ends the reading: the client keeps it, and the runner raises it after the figure."""
    from hypocurate.reader.figures import locate as LOC
    from hypocurate.reader.v2 import figure_pass as FP2
    j, _ = running_job(w, 3)
    answers = [RC.FakeMessage(json.dumps(TR.ANSWER)), RC.FakeMessage(json.dumps(TR.ANSWER)),
               RC.FakeMessage(json.dumps({"additions": [], "notes": ""}))]
    refusals = [("open", _status_error(529, "overloaded_error", "x")) for _ in range(5)]
    sdk = RC.FakeSDK(*answers, *refusals)
    monkeypatch.setattr(LOC, "locate_figures", lambda *a: ([dict(f) for f in TR.FIGURES], 0.0))

    def read_figures(pdf, paper_id, profile, client_, located_list, scratch, saved_traces=None, save_to=None):
        try:                                       # as the frozen pass does: the error is recorded and swallowed
            client_.send(**request(purpose="figure_reader", model="claude-opus-5-5"))
        except Exception as e:
            return [], [{"figure": located_list[0]["name"], "error": f"{type(e).__name__}: {e}"}], 0.0
        return [], [], 0.0

    monkeypatch.setattr(FP2, "read_figures", read_figures)
    factory = lambda job, engine: (RCL.RecordedClient(engine, job.id, sdk_client=sdk), False)  # noqa: E731
    assert CH.do_job(w.e, j, client_factory=factory) == "failed"
    error = w.val("SELECT error FROM reading_job WHERE id = :j", j=j)
    assert "refused 2 requests in a row (HTTP 529, overloaded_error)" in error
    assert len(sdk.sent) == 5                       # 2 text readings, 1 formula turn, 2 refused figures; no more
    assert w.val("SELECT count(*) FROM model_call WHERE reading_job_id = :j AND error = 'refused_not_billed'",
                 j=j) == 2
