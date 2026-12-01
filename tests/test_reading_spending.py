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
    """The recorded client as the reading process makes it: both roles bound to the job (safeguard 2)."""
    from hypocurate.access.dispatch import READING_ROLES, bind_reading
    return RCL.RecordedClient(w.e, j, sdk_client=sdk, total_cap=total,
                              accesses={r: bind_reading(w.e, j, r) for r in READING_ROLES})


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
    sdk = RC.FakeSDK(RC.FakeMessage("{}"))
    c = client(w, j, sdk)                              # bound while the job runs, as the reading process binds it
    w.run_sql("UPDATE reading_job SET stop_requested_at = now(), stop_requested_by = 'visitor' WHERE id = :j", j=j)
    with pytest.raises(RCL.StopAsked):
        c.send(**request())
    assert sdk.sent == [] and calls(w, j) == []


# --- failed calls (Stage B item 4) ------------------------------------------------------------------------------------

def _status_error(status, kind, message):
    import anthropic
    resp = httpx.Response(status, request=httpx.Request("POST", "https://api.invalid/v1/messages"))
    return anthropic.APIStatusError(message, response=resp, body={"type": "error", "error": {"type": kind,
                                                                                             "message": message}})


def test_an_error_status_keeps_its_status_type_and_message_with_quoted_text_removed(w):
    j, _ = running_job(w, 3)
    error = _status_error(529, "overloaded_error", f"Overloaded while reading '{PLANTED} and more of the prompt'")
    sdk = RC.FakeSDK(("open", error))
    with pytest.raises(RCL.ProviderError):          # the site's own error, never the SDK's (review point 8)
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
    with pytest.raises(RCL.ProviderError, match="ConnectionError"):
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


# --- the second model's review of safeguard 1, round 1 (owner, 2026-12-01) -------------------------------------------

class CountRefusing(RC.FakeSDK):
    """The token count answers with the given outcomes in turn (an exception, or a number); then 20,000."""

    def __init__(self, counts, *outcomes):
        super().__init__(*outcomes)
        counts = list(counts)
        real = self.messages.count_tokens

        def count_tokens(**kw):
            if counts:
                c = counts.pop(0)
                if isinstance(c, Exception):
                    raise c
            return real(**kw)
        self.messages.count_tokens = count_tokens


def _job_text(w, j):
    return w.val("SELECT error FROM reading_job WHERE id = :j", j=j) or ""


def _events_text(w, j):
    return json.dumps(w.rows("SELECT kind, detail FROM reading_event WHERE job_id = :j", j=j), default=str)


def test_a_quoted_marker_in_a_provider_s_message_reaches_no_stored_text_nor_any_event_through_do_job(w, fixed):
    """A (point 8): the job's error is built from the call's three scrubbed fields, never from the SDK's text."""
    j, _ = running_job(w, 3)
    sdk = RC.FakeSDK(("open", _status_error(400, "invalid_request_error",
                                            f"bad request near '{PLANTED}' and \"{PLANTED}\"")))
    factory = lambda job, engine: (RCL.RecordedClient(engine, job.id, sdk_client=sdk), False)  # noqa: E731
    assert CH.do_job(w.e, j, client_factory=factory) == "failed"
    stored = json.dumps(w.rows("SELECT error, error_detail FROM model_call"), default=str) + _job_text(w, j) \
        + _events_text(w, j)
    assert PLANTED not in stored
    assert _job_text(w, j) == "The provider answered HTTP 400 (invalid_request_error): bad request near '…' and '…'"


def test_an_sdk_error_without_a_status_keeps_only_its_kind(w, fixed):
    j, _ = running_job(w, 3)
    sdk = RC.FakeSDK(("open", ConnectionError(f"lost while sending {PLANTED}")))
    factory = lambda job, engine: (RCL.RecordedClient(engine, job.id, sdk_client=sdk), False)  # noqa: E731
    assert CH.do_job(w.e, j, client_factory=factory) == "failed"
    assert PLANTED not in _job_text(w, j) + _events_text(w, j)
    assert _job_text(w, j) == "The request to the provider failed (ConnectionError); its outcome is unknown."


def test_an_error_that_is_not_the_provider_s_is_stored_with_quoted_text_and_numbers_replaced(w, fixed, monkeypatch):
    from hypocurate.reader.v2 import read as RD2
    j, _ = running_job(w, 3)

    def broken(*a, **k):
        raise ValueError(f"could not read '{PLANTED}' at 1.52 GPa")
    monkeypatch.setattr(RD2, "read", broken)
    assert CH.do_job(w.e, j, client_factory=lambda job, engine: (TR.Stand(), False)) == "failed"
    assert _job_text(w, j) == "ValueError: could not read '…' at # GPa"


def test_a_refused_token_count_ends_the_text_stage_failed_with_no_spending_row(w, fixed):
    """B: a status error from the count is the provider's refusal too; no call row, nothing counted."""
    j, _ = running_job(w, 3)
    sdk = CountRefusing([_status_error(401, "authentication_error", "bad key")] * 5)
    factory = lambda job, engine: (RCL.RecordedClient(engine, job.id, sdk_client=sdk), False)  # noqa: E731
    assert CH.do_job(w.e, j, client_factory=factory) == "failed"
    assert _job_text(w, j) == "The provider answered HTTP 401 (authentication_error): bad key"
    assert calls(w, j) == [] and sdk.sent == []


def test_refused_token_counts_in_the_figure_stage_end_the_reading_after_the_second(w, fixed, monkeypatch):
    from hypocurate.reader.figures import locate as LOC
    from hypocurate.reader.v2 import figure_pass as FP2
    j, _ = running_job(w, 3)
    refusals = [_status_error(401, "authentication_error", "bad key")] * 5
    sdk = CountRefusing([20_000, 20_000, 20_000] + refusals, RC.FakeMessage(json.dumps(TR.ANSWER)),
                        RC.FakeMessage(json.dumps(TR.ANSWER)), RC.FakeMessage(json.dumps({"additions": [], "notes": ""})))
    monkeypatch.setattr(LOC, "locate_figures", lambda *a: ([dict(f) for f in TR.FIGURES], 0.0))
    figure_counts = []

    def read_figures(pdf, paper_id, profile, client_, located_list, scratch, saved_traces=None, save_to=None):
        try:                                       # as the frozen pass does: the error is recorded and swallowed
            figure_counts.append(1)
            client_.send(**request(purpose="figure_reader", model="claude-opus-5-5"))
        except Exception as e:
            return [], [{"figure": located_list[0]["name"], "error": f"{type(e).__name__}: {e}"}], 0.0
        return [], [], 0.0

    monkeypatch.setattr(FP2, "read_figures", read_figures)
    factory = lambda job, engine: (RCL.RecordedClient(engine, job.id, sdk_client=sdk), False)  # noqa: E731
    assert CH.do_job(w.e, j, client_factory=factory) == "failed"
    assert "refused 2 requests in a row (HTTP 401, authentication_error)" in _job_text(w, j)
    assert len(figure_counts) == 2 and len(calls(w, j)) == 3          # the text and formula calls only


def test_a_connection_failure_neither_adds_to_nor_resets_the_count_in_a_row(w):
    """Owner's default (2026-12-01): a failure with no status from the provider leaves the count as it was."""
    j, _ = running_job(w, 3)
    s529 = _status_error(529, "overloaded_error", "x")
    sdk = CountRefusing([s529, ConnectionError("no route"), s529])
    c = client(w, j, sdk)
    for _ in range(2):
        with pytest.raises(Exception) as e:
            c.send(**request())
        assert not isinstance(e.value, RCL.ProviderFailing)
    with pytest.raises(RCL.ProviderFailing):
        c.send(**request())


def test_a_stale_job_whose_heartbeat_is_refreshed_before_it_is_ended_keeps_running(w, monkeypatch):
    """C: staleness is checked again under the job's row lock."""
    j, _ = running_job(w, 3)
    w.run_sql("UPDATE reading_job SET heartbeat_at = now() - interval '10 minutes' WHERE id = :j", j=j)
    real = J._stale_ids

    def selected_then_refreshed(engine, seconds):
        ids = real(engine, seconds)
        w.run_sql("UPDATE reading_job SET heartbeat_at = now() WHERE id = :j", j=j)    # the worker beats again
        return ids

    monkeypatch.setattr(J, "_stale_ids", selected_then_refreshed)
    assert J.reclaim_stale(w.e) == []
    assert w.val("SELECT status FROM reading_job WHERE id = :j", j=j) == "running"


def test_a_late_finish_on_a_call_already_closed_is_refused_and_it_stays_at_its_largest_cost(w):
    """D: the update trigger (migration 0005, hc_model_call_update) refuses a second terminal change."""
    from sqlalchemy.exc import IntegrityError
    j, _ = running_job(w, 3)
    call = w.val("INSERT INTO model_call (reading_job_id, role, model, price_table_version, max_cost) VALUES "
                 "(:j, 'reader', :m, 'anthropic-2026-09-25', :c) RETURNING id", j=j, m=MODEL, c=M)
    w.run_sql("UPDATE reading_job SET heartbeat_at = now() - interval '10 minutes' WHERE id = :j", j=j)
    J.reclaim_stale(w.e)                                                   # closed as interrupted
    late = RCL.RecordedClient(w.e, j, sdk_client=RC.FakeSDK())
    with pytest.raises(IntegrityError, match="finished exactly once"):
        late._finish(call, "succeeded", i=10, o=10, c=0, cost=Decimal("0.0001"))
    assert w.rows("SELECT status, coalesce(cost, max_cost) FROM model_call WHERE id = :c", c=call) == \
           [("interrupted", M)]


def test_a_call_cannot_be_moved_to_another_reading_job_when_it_is_finished(w):
    from sqlalchemy.exc import IntegrityError
    j1, pid = running_job(w, 3)
    j2, _ = running_job(w, 3, pid=pid)
    call = w.val("INSERT INTO model_call (reading_job_id, role, model, price_table_version, max_cost) VALUES "
                 "(:j, 'reader', :m, 'anthropic-2026-09-25', :c) RETURNING id", j=j1, m=MODEL, c=M)
    with pytest.raises(IntegrityError, match="cannot change"):
        w.run_sql("UPDATE model_call SET status = 'interrupted', finished_at = now(), reading_job_id = :j2 "
                  "WHERE id = :c", j2=j2, c=call)


def test_a_cap_refusal_swallowed_by_the_locator_still_stops_the_reading(w, fixed, monkeypatch):
    """F: a kept refusal is raised after read_paper returns, before anything is stored (here the locator swallows it
    and finds no figures, so the per-figure check never runs)."""
    from hypocurate.reader.figures import locate as LOC
    j, _ = running_job(w, 3)
    sdk = RC.FakeSDK(RC.FakeMessage(json.dumps(TR.ANSWER)), RC.FakeMessage(json.dumps(TR.ANSWER)),
                     RC.FakeMessage(json.dumps({"additions": [], "notes": ""})))

    class RefusesFigures(RCL.RecordedClient):
        def send(self, **kw):
            if kw["purpose"] == "figure_reader":
                raise RCL.CapRefused("per_paper_limit")
            return super().send(**kw)

    def swallowing_locator(pdf, paper, profile, client_, scratch):
        try:
            client_.send(**request(purpose="figure_reader", model="claude-opus-5-5"))
        except Exception:
            pass
        return [], 0.0

    monkeypatch.setattr(LOC, "locate_figures", swallowing_locator)
    factory = lambda job, engine: (RefusesFigures(engine, job.id, sdk_client=sdk), False)  # noqa: E731
    assert CH.do_job(w.e, j, client_factory=factory) == "stopped"
    assert w.val("SELECT end_reason FROM reading_job WHERE id = :j", j=j) == "per_paper_limit"
    assert w.val("SELECT count(*) FROM reading WHERE job_id = :j", j=j) == 0


@pytest.mark.parametrize("extra", [{"tools": [{"name": "calculate", "description": "d", "input_schema": {"type": "object"}}]},
                                   {"thinking": {"type": "adaptive"}}, {"output_config": None},
                                   {"tools": [{"name": "c", "description": "d", "input_schema": {"type": "object"}}],
                                    "thinking": {"type": "adaptive"}}])
def test_the_parity_covers_tools_thinking_and_no_output_schema(w, tmp_path, extra):
    """L: the count call and the stream call, with each optional argument present or absent."""
    j, _ = running_job(w, 3)
    frozen_sdk, site_sdk = RC.FakeSDK(RC.FakeMessage("{}")), RC.FakeSDK(RC.FakeMessage("{}"))
    ReaderClient(L.Ledger(tmp_path / "ledger.jsonl"), sdk_client=frozen_sdk).send(**request(**extra))
    client(w, j, site_sdk).send(**request(**extra))
    assert site_sdk.sent == frozen_sdk.sent and site_sdk.counted == frozen_sdk.counted


def test_the_real_web_entry_point_refuses_to_start_on_a_bad_cap_setting():
    """M: `hypocurate.web.main`, as uvicorn loads it, with an unusable setting: it stops with the reason."""
    import os
    import subprocess
    import sys
    env = {**os.environ, "HYPOCURATE_CAP_TOTAL_USD": "fifteen"}
    out = subprocess.run([sys.executable, "-c", "import hypocurate.web.main"], capture_output=True, text=True,
                         env=env, timeout=120)
    assert out.returncode != 0 and "CapSettingError" in out.stderr and "HYPOCURATE_CAP_TOTAL_USD" in out.stderr


def test_the_web_record_of_cap_values_does_not_swallow_a_bad_setting(db, monkeypatch):
    from hypocurate.web import app as A
    app = A.create_app(engine=db)
    monkeypatch.setenv("HYPOCURATE_CAP_PER_VISIT", "2.5")
    with pytest.raises(caps.CapSettingError):
        A.record_caps(app)


def _cached(ttl=None):
    mark = {"type": "ephemeral", **({"ttl": ttl} if ttl else {})}
    return [{"role": "user", "content": [{"type": "document", "source": {"type": "text", "media_type": "text/plain",
                                                                         "data": "paper"}, "cache_control": mark},
                                         {"type": "text", "text": "read"}]}]


@pytest.mark.parametrize("ttl,factor", [(None, Decimal("1.25")), ("5m", Decimal("1.25")), ("1h", Decimal("2"))])
def test_a_request_that_asks_for_caching_reserves_its_input_at_the_cache_write_rate(w, ttl, factor):
    """E (owner, 2026-12-01): the frozen formula pass asks for the 5-minute cache ({"type": "ephemeral"}, no ttl), a
    write costing 1.25 times base; a 1-hour request would cost 2 times base. Its input is reserved at that rate."""
    from hypocurate.pipeline.agents import prices
    j, _ = running_job(w, 10)
    client(w, j, RC.FakeSDK(RC.FakeMessage("{}"))).send(**request(messages=_cached(ttl)))
    counted = 20_000 + len(json.dumps(SCHEMA).encode("utf-8"))
    base = prices.price(MODEL).input
    expected = M + (counted + prices.FRAMING_ALLOWANCE_TOKENS) * base * (factor - 1) / prices.PER_MILLION
    assert calls(w, j)[0][2] == expected


def test_a_request_with_no_cache_mark_reserves_as_before(w):
    j, _ = running_job(w, 10)
    client(w, j, RC.FakeSDK(RC.FakeMessage("{}"))).send(**request())
    assert calls(w, j)[0][2] == M


def test_the_reservation_covers_a_full_output_with_every_input_token_written_to_the_cache(w):
    """The worst a request asking for caching can be billed: every input token written to the cache, the whole output
    limit used. It never passes its reservation."""
    j, _ = running_job(w, 10)
    counted = 20_000 + len(json.dumps(SCHEMA).encode("utf-8"))
    worst = {"input_tokens": 0, "cache_creation_input_tokens": counted, "cache_read_input_tokens": 0,
             "output_tokens": MAX_TOKENS}
    client(w, j, RC.FakeSDK(RC.FakeMessage("{}", usage=worst))).send(**request(messages=_cached()))
    (_, _, max_cost, cost, _, _), = calls(w, j)
    assert cost <= max_cost


# --- the second model's review of safeguard 1, round 2 (owner, 2026-12-01) -------------------------------------------

class NotTheSDKsStatusError(Exception):
    """An exception of another class that happens to carry a status code and an error body."""
    status_code = 500
    body = {"type": "error", "error": {"type": "api_error", "message": "odd"}}


def _status_200_error():
    return _status_error(200, "api_error", "an error raised on a successful response")


@pytest.mark.parametrize("make", [_status_200_error, NotTheSDKsStatusError], ids=["status 200", "another class"])
def test_only_the_sdk_s_own_status_error_of_400_or_above_before_the_stream_opened_counts_at_zero(w, make):
    """Round 2, point 4: zero only for the SDK's HTTP status error, status 400 or above, before the stream opened.
    Anything else keeps its reservation: counted at its largest possible cost, with no error detail."""
    j, _ = running_job(w, 3)
    before = _figures(w, j)
    with pytest.raises(RCL.ProviderError):
        client(w, j, RC.FakeSDK(("open", make()))).send(**request())
    assert _figures(w, j)["per_paper"] - before["per_paper"] == M
    assert calls(w, j)[0][3:] == (None, "cost_unknown", None)


def test_the_token_count_s_two_in_a_row_counts_only_the_sdk_s_own_status_error_of_400_or_above(w):
    """Round 2, point 4, the count path: an exception that is not the SDK's status error of 400 or above neither adds
    to the count in a row nor ends the reading."""
    j, _ = running_job(w, 3)
    s529 = _status_error(529, "overloaded_error", "x")
    sdk = CountRefusing([NotTheSDKsStatusError(), _status_200_error(), NotTheSDKsStatusError(), s529])
    c = client(w, j, sdk)
    for _ in range(4):
        with pytest.raises(RCL.ProviderError) as e:
            c.send(**request())
        assert not isinstance(e.value, RCL.ProviderFailing)
    assert c.errors_in_a_row == 1 and calls(w, j) == [] and sdk.sent == []


def test_an_unquoted_echo_in_the_provider_s_message_is_kept_within_the_limit_in_the_three_fields_only(w, fixed):
    """Round 2, item A (owner, 2026-12-01): the provider's message is kept, at most 200 characters, with quoted text
    removed, because it says why a request failed. An unquoted echo of request content could therefore remain; the
    owner accepted that. So this test asserts only what is promised: the three fields, the length limit, and the job's
    error built from those fields alone. It does not assert that the unquoted marker is absent."""
    j, _ = running_job(w, 3)
    message = f"bad request near {PLANTED} " + "y" * 400
    sdk = RC.FakeSDK(("open", _status_error(400, "invalid_request_error", message)))
    factory = lambda job, engine: (RCL.RecordedClient(engine, job.id, sdk_client=sdk), False)  # noqa: E731
    assert CH.do_job(w.e, j, client_factory=factory) == "failed"
    (_, _, _, cost, code, detail), = calls(w, j)
    assert (cost, code) == (0, "refused_not_billed")
    assert set(detail) == {"http_status", "error_type", "message"}
    assert detail["http_status"] == 400 and detail["error_type"] == "invalid_request_error"
    # Round 3: an empty message would pass a prefix check, so the kept message is pinned exactly.
    assert RCL.ERROR_MESSAGE_MAX == 200 and detail["message"] == message[:200]
    assert _job_text(w, j) == str(RCL.ProviderError(detail=detail))


def test_no_request_on_the_site_s_path_carries_a_cache_mark_other_than_the_5_minute_kind(w, tmp_path, monkeypatch):
    """Round 2, the additional finding: settlement prices every cache write at the 5-minute rate, so only 5-minute
    marks are supported. A real reading on the site's path (text, formula pass, figures) carries no other kind."""
    import test_reading_access as TA
    _, sdk, status, _ = TA._read(w, tmp_path, monkeypatch)
    assert status == "finished"
    marks = list(RCL._cache_marks([[k.get("system"), k["messages"], k.get("tools")] for k in sdk.sent + sdk.counted]))
    assert marks                                                   # the formula pass asks for caching
    assert all(m.get("ttl") in (None, "5m") for m in marks), marks


def test_a_stop_asked_between_the_token_count_and_the_reservation_reserves_and_streams_nothing(w):
    """J (safeguard 2 review, point 3; wording of round 2): the access check comes before the token count; a stop
    asked after it, while the count is made, is caught by the reservation, which reads the job under its row lock.
    The reading stops before generation is reserved or streamed; the authorized token-count request may already have
    reached the provider (the token count is not billed). No call is recorded. (A stop that loses that lock to a
    reservation lets that one request go, and it is counted.)"""
    j, _ = running_job(w, 3)
    sdk = RC.FakeSDK(RC.FakeMessage("{}"))
    real = sdk.messages.count_tokens

    def count_then_stop(**kw):
        w.run_sql("UPDATE reading_job SET stop_requested_at = now(), stop_requested_by = 'visitor' WHERE id = :j", j=j)
        return real(**kw)
    sdk.messages.count_tokens = count_then_stop
    with pytest.raises(RCL.StopAsked):
        client(w, j, sdk).send(**request())
    assert len(sdk.counted) == 1 and sdk.sent == [] and calls(w, j) == []
