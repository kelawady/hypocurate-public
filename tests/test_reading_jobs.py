"""Stage B merge 2, step 3: reading jobs in the worker (merge 2 plan, section 6; owner, 2026-12-01).

A reading is claimed from `reading_job`, read in a process of its own that takes only a job id, with a heartbeat; it
ends finished with its reading stored, stopped at a stop request, or failed (an error, a wrong fingerprint, the time
limit, or a worker that restarted, in which case it is not resumed and its open calls become interrupted). The worker
takes a run being taken up again first, then whichever was queued first. Readings run outside the file guard; analysis
runs are still started under it exactly as before (owner's condition)."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import threading
from pathlib import Path
from types import SimpleNamespace as NS

import pytest
from sqlalchemy import text

import test_reading_runner as TR
from hypocurate.access import guarded
from hypocurate.reading import child as CH
from hypocurate.reading import freeze as FZ
from hypocurate.reading import jobs as J
from hypocurate.reading import practice
from model_builder import World

REPO = Path(__file__).resolve().parents[1]
PAPER3 = REPO / "data/papers/spall/Paper3.pdf"
PDF_UP = b"%PDF-1.7\n% an uploaded paper for the reading job tests\n"
VISIT = "e" * 64
H = "a" * 64


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


@pytest.fixture
def w(db):
    return World(db)


def example(w):
    pid = w.val("INSERT INTO project (slug, version, bundle_sha256, kind, title, claim, profile, profile_sha256, "
                "plan_key, plan_sha256, plan_after_data, created_by) VALUES ('spall-jobs', 1, :h, 'example', 'Spall', "
                "'Spall strength rises with strain rate.', 'spall_strength_v2_1', :h, 'spall_strength_v2_1', :h, true, "
                "'loader') RETURNING id", h=H)
    w.val("INSERT INTO project_paper (project_id, position, label, data_file, pdf_sha256) VALUES (:p, 3, 'Paper 3', "
          "'data/papers/spall/Paper3.pdf', :h) RETURNING id", p=pid, h=sha(PAPER3.read_bytes()))
    return pid


def upload(w):
    pid = w.val("INSERT INTO project (slug, version, kind, title, profile, profile_sha256, plan_after_data, "
                "created_by) VALUES ('upload-jobs', 1, 'uploaded_paper', 'Paper: x.pdf', 'spall_strength_v2_1', :h, "
                "false, 'visitor') RETURNING id", h=H)
    up = w.val("INSERT INTO uploaded_pdf (project_id, file_name, pdf, pdf_sha256, uploaded_by) VALUES (:p, 'x.pdf', "
               ":b, :h, 'visitor') RETURNING id", p=pid, b=PDF_UP, h=sha(PDF_UP))
    w.val("INSERT INTO project_paper (project_id, position, label, uploaded_pdf_id, pdf_sha256) VALUES (:p, 1, "
          "'x.pdf', :u, :h) RETURNING id", p=pid, u=up, h=sha(PDF_UP))
    return pid


def queue_job(w, pid, position=3, kind="re_read", pdf_sha=None):
    return w.val("INSERT INTO reading_job (project_id, paper_position, pdf_sha256, kind, profile, reader_fingerprint, "
                 "per_paper_limit_usd, visit_sha256, requested_by) VALUES (:p, :pos, :h, :k, :prof, :fp, 3, :v, "
                 "'visitor') RETURNING id", p=pid, pos=position, k=kind, prof=FZ.PROFILE, fp=FZ.V2_FROZEN, v=VISIT,
                 h=pdf_sha or sha(PAPER3.read_bytes()))


def job_row(w, j):
    with w.e.connect() as conn:
        return conn.execute(text("SELECT * FROM reading_job WHERE id = :j"), dict(j=j)).one()


def events(w, j):
    return [(r.kind, r.stage, r.detail) for r in w.rows("SELECT kind, stage, detail FROM reading_event WHERE job_id = :j "
                                                          "ORDER BY id", j=j)]


def stand_factory(job, engine=None):
    return TR.Stand(), False


# --- claiming, order, heartbeat, stale jobs ---------------------------------------------------------------------------

def test_the_oldest_queued_job_is_claimed_once(w):
    pid = example(w)
    first, second = queue_job(w, pid), queue_job(w, pid)
    assert J.claim_next(w.e, "worker-1") == first
    assert J.claim_next(w.e, "worker-1") == second
    assert J.claim_next(w.e, "worker-1") is None
    r = job_row(w, first)
    assert r.status == "running" and r.worker == "worker-1" and r.heartbeat_at is not None
    assert events(w, first) == [("claimed", None, {})]


def test_a_reading_goes_first_only_when_it_was_queued_before_the_oldest_queued_run(w):
    pid = example(w)
    assert not J.reading_first(w.e)                        # nothing queued
    queue_job(w, pid)
    assert J.reading_first(w.e)                            # no run waits
    w.run()                                                # a run queued after the reading
    assert J.reading_first(w.e)


def test_a_run_queued_before_the_reading_goes_first(w):
    pid = example(w)
    w.run()
    queue_job(w, pid)
    assert not J.reading_first(w.e)


def test_a_run_being_taken_up_again_goes_before_any_reading(w):
    pid = example(w)
    queue_job(w, pid)
    w.running()                                            # a running run with no open claim: recovery takes it up
    assert not J.reading_first(w.e)


def test_the_heartbeat_moves_while_the_job_runs(w):
    pid = example(w)
    j = queue_job(w, pid)
    J.claim_next(w.e, "worker-1")
    before = job_row(w, j).heartbeat_at
    beat = J.Heartbeat(w.e, j, interval=0.2)
    beat.start()
    try:
        import time
        time.sleep(1.0)
    finally:
        beat.stop()
    assert job_row(w, j).heartbeat_at > before


def test_a_stale_job_fails_as_the_worker_restarted_and_its_open_call_is_interrupted(w):
    pid = example(w)
    j = queue_job(w, pid)
    J.claim_next(w.e, "worker-1")
    call = w.val("INSERT INTO model_call (reading_job_id, role, model, price_table_version, max_cost) VALUES "
                 "(:j, 'reader', 'claude-sonnet-5-5', 'anthropic-2026-09-25', 1.39) RETURNING id", j=j)
    assert J.reclaim_stale(w.e) == []                      # its heartbeat is fresh
    w.run_sql("UPDATE reading_job SET heartbeat_at = now() - interval '10 minutes' WHERE id = :j", j=j)
    assert J.reclaim_stale(w.e) == [j]
    r = job_row(w, j)
    assert (r.status, r.end_reason) == ("failed", "worker_restarted") and "not resumed" in r.error
    assert w.val("SELECT status FROM model_call WHERE id = :c", c=call) == "interrupted"
    assert events(w, j)[-1] == ("ended", None, {"status": "failed", "reason": "worker_restarted"})
    assert J.end(w.e, j, "failed", "error") is False       # an ended job is not ended again


def test_a_job_that_takes_too_long_is_stopped_and_fails(w, monkeypatch):
    pid = example(w)
    j = queue_job(w, pid)
    J.claim_next(w.e, "worker-1")
    monkeypatch.setattr(J, "start_child", lambda job_id: subprocess.Popen([sys.executable, "-c",
                                                                           "import time; time.sleep(60)"]))
    assert J.work(w.e, j, timeout=1.5, heartbeat_interval=0.5) == "timeout"
    r = job_row(w, j)
    assert (r.status, r.end_reason) == ("failed", "timeout")


def test_a_shutdown_stops_the_reading_process_and_the_job_is_not_resumed(w, monkeypatch):
    pid = example(w)
    j = queue_job(w, pid)
    J.claim_next(w.e, "worker-1")
    monkeypatch.setattr(J, "start_child", lambda job_id: subprocess.Popen([sys.executable, "-c",
                                                                           "import time; time.sleep(60)"]))
    stop = threading.Event()
    threading.Timer(1.0, stop.set).start()
    assert J.work(w.e, j, stop=stop, heartbeat_interval=0.5) == "shutdown"
    assert (job_row(w, j).status, job_row(w, j).end_reason) == ("failed", "worker_restarted")


# --- the reading process: one job, nothing else ---------------------------------------------------------------------

@pytest.mark.parametrize("payload", ['{"target": "hypocurate.pipeline.orchestrator:work_guarded"}',
                                     '{"job_id": 1, "target": "hypocurate.pipeline.orchestrator:work_guarded"}',
                                     '{"job_id": "1"}', '{"job_id": true}', '[1]', ''])
def test_the_reading_process_takes_only_a_job_id(payload):
    out = subprocess.run([sys.executable, "-m", "hypocurate.reading.child"], input=payload, capture_output=True,
                         text=True, timeout=120)
    assert out.returncode == 2 and "takes exactly" in out.stderr


def test_the_reading_process_is_started_with_only_the_job_id_and_never_under_the_guard(monkeypatch):
    started = []
    monkeypatch.setattr(guarded, "start_guarded", lambda *a, **k: started.append(a))

    class Fake:
        stdin = NS(write=lambda s: started.append(("stdin", s)), close=lambda: None)

    monkeypatch.setattr(J.subprocess, "Popen", lambda args, **kw: started.append(("args", args)) or Fake())
    J.start_child(7)
    assert ("args", [sys.executable, "-m", "hypocurate.reading.child"]) in started
    assert ("stdin", '{"job_id": 7}') in started
    assert not [s for s in started if s and s[0] not in ("args", "stdin")]       # start_guarded never called


def test_analysis_runs_are_still_started_under_the_file_guard_exactly_as_before(db, monkeypatch):
    """Owner's condition (2026-12-01): the worker starts a claimed run's work with guarded.start_guarded and the
    orchestrator's target, as before merge 2."""
    from hypocurate import worker as WK
    from hypocurate.pipeline import queue
    w = World(db)
    rid = w.run()                                          # dispatched: queued
    claim = queue.claim_next(db, "worker-guard-test")
    assert claim is not None and claim.run_id == rid
    seen = []

    class Stop(Exception):
        pass

    def start_guarded(target, payload=None, env=None, audit=None):
        seen.append((target, sorted(payload), audit[1] if audit else None))
        raise Stop()

    monkeypatch.setattr(guarded, "start_guarded", start_guarded)
    with pytest.raises(Stop):
        WK.work(db, claim)
    assert seen == [("hypocurate.pipeline.orchestrator:work_guarded",
                     ["claim_id", "client_options", "phase", "recovered", "run_id"], rid)]
    assert WK.CHILD_TARGET == "hypocurate.pipeline.orchestrator:work_guarded"


def test_the_worker_parent_still_loads_no_model_reader_or_statistics_library():
    code = ("import sys, hypocurate.worker, hypocurate.reading.jobs; "
            "print([m for m in ('dspy', 'litellm', 'scipy', 'statsmodels', 'anthropic', 'hypocurate.reader', "
            "'hypocurate.reading.runner') if m in sys.modules])")
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=120)
    assert out.stdout.strip() == "[]", out.stderr


# --- a reading to its end ---------------------------------------------------------------------------------------------

def test_a_re_read_is_stored_with_its_records_and_the_job_finishes(w, fixed):
    pid = example(w)
    j = queue_job(w, pid)
    J.claim_next(w.e, "worker-1")
    assert CH.do_job(w.e, j, client_factory=stand_factory) == "finished"
    r = job_row(w, j)
    assert (r.status, r.end_reason) == ("finished", "finished")
    reading = w.rows("SELECT kind, reader_sha256, profile, imported_by, job_id, cost_usd FROM reading WHERE job_id = :j",
                     j=j)
    assert reading == [("re_read", FZ.V2_FROZEN, FZ.PROFILE, "worker-1", j, None)]
    assert w.val("SELECT count(*) FROM reader_record rr JOIN reading g ON g.id = rr.reading_id WHERE g.job_id = :j",
                 j=j) == 1
    assert w.val("SELECT count(*) FROM reader_value v JOIN reader_record rr ON rr.id = v.record_id "
                 "JOIN reading g ON g.id = rr.reading_id WHERE g.job_id = :j AND v.used", j=j) >= 1
    kinds = [(k, s) for k, s, _ in events(w, j)]
    assert kinds[0] == ("claimed", None)
    assert [s for k, s in kinds if k == "stage_started"] == [1, 2, 3, 4, 5]
    assert kinds[-1] == ("ended", None)
    assert events(w, j)[-1][2]["records"] == 1
    assert not any(d.get("practice") for _, _, d in events(w, j))


def test_an_upload_is_read_from_its_stored_pdf(w, fixed, monkeypatch):
    pid = upload(w)
    j = queue_job(w, pid, position=1, kind="first_read", pdf_sha=sha(PDF_UP))
    J.claim_next(w.e, "worker-1")
    seen = []
    real = CH._paper

    def paper(access, work):                          # safeguard 2: the paper comes through the reader's access
        pdf, paper_id = real(access, work)
        seen.append((pdf.read_bytes(), paper_id))
        return pdf, paper_id

    monkeypatch.setattr(CH, "_paper", paper)
    assert CH.do_job(w.e, j, client_factory=stand_factory) == "finished"
    assert seen == [(PDF_UP, f"Upload{pid}")]
    assert w.val("SELECT kind FROM reading WHERE job_id = :j", j=j) == "first_read"


def test_a_pdf_that_is_not_the_job_s_fails_the_reading(w, fixed, tmp_path, monkeypatch):
    """The file on disk has changed since the job was queued: the reading is refused before any request."""
    pid = example(w)
    j = queue_job(w, pid)
    (tmp_path / "data/papers/spall").mkdir(parents=True)
    (tmp_path / "data/papers/spall/Paper3.pdf").write_bytes(b"%PDF-1.7\n% another file\n")
    monkeypatch.setattr(CH, "REPO", tmp_path)
    J.claim_next(w.e, "worker-1")
    assert CH.do_job(w.e, j, client_factory=stand_factory) == "failed"
    r = job_row(w, j)
    assert r.end_reason == "error" and "not the one the reading job names" in r.error


def test_a_stop_asked_before_a_request_ends_the_reading_stopped_with_no_reading(w, fixed):
    pid = example(w)
    j = queue_job(w, pid)
    J.claim_next(w.e, "worker-1")
    w.run_sql("UPDATE reading_job SET stop_requested_at = now(), stop_requested_by = 'visitor' WHERE id = :j", j=j)
    client = TR.Stand()
    assert CH.do_job(w.e, j, client_factory=lambda job, engine=None: (client, False)) == "stopped"
    assert client.asked == []
    assert (job_row(w, j).status, job_row(w, j).end_reason) == ("stopped", "visitor")
    assert w.val("SELECT count(*) FROM reading WHERE job_id = :j", j=j) == 0


def test_a_stop_asked_during_the_reading_sends_no_further_request(w, fixed):
    pid = example(w)
    j = queue_job(w, pid)
    J.claim_next(w.e, "worker-1")

    class StopsAfterFirst(TR.Stand):
        def send(self, **kw):
            out = super().send(**kw)
            w.run_sql("UPDATE reading_job SET stop_requested_at = now(), stop_requested_by = 'visitor' "
                      "WHERE id = :j AND stop_requested_at IS NULL", j=j)
            return out

    client = StopsAfterFirst()
    assert CH.do_job(w.e, j, client_factory=lambda job, engine=None: (client, False)) == "stopped"
    assert client.asked == ["read_paper"]
    assert [s for k, s, _ in events(w, j) if k == "stage_finished"] == [1]


def test_a_reader_that_is_not_as_frozen_is_refused_before_any_request(w, fixed, monkeypatch):
    pid = example(w)
    j = queue_job(w, pid)
    J.claim_next(w.e, "worker-1")

    def changed():
        raise FZ.NotFrozen("reader version 2's fingerprint is x, not the frozen d0bbac37")

    monkeypatch.setattr(FZ, "check", changed)
    client = TR.Stand()
    assert CH.do_job(w.e, j, client_factory=lambda job, engine=None: (client, False)) == "failed"
    assert client.asked == [] and job_row(w, j).end_reason == "fingerprint_mismatch"


def test_with_no_sdk_the_reading_fails_and_says_why(w, fixed, monkeypatch):
    """Step 6: outside practice the recorded client is used; without the provider's SDK there is no client."""
    import sys
    pid = example(w)
    j = queue_job(w, pid)
    J.claim_next(w.e, "worker-1")
    monkeypatch.delenv("HYPOCURATE_READER_PRACTICE", raising=False)
    monkeypatch.setitem(sys.modules, "anthropic", None)          # the SDK cannot be imported
    assert CH.do_job(w.e, j) == "failed"
    assert "no model client" in job_row(w, j).error


def test_outside_practice_the_recorded_client_is_used(w, monkeypatch):
    from hypocurate.reading.client import RecordedClient
    pid = example(w)
    j = queue_job(w, pid)
    monkeypatch.delenv("HYPOCURATE_READER_PRACTICE", raising=False)
    monkeypatch.setattr("hypocurate.reading.client.RecordedClient.__init__",
                        lambda self, engine, job_id, **kw: setattr(self, "job_id", job_id))
    client, practice_mode = CH.client_for(job_row(w, j), w.e)
    assert isinstance(client, RecordedClient) and client.job_id == j and practice_mode is False


# --- the practice client ------------------------------------------------------------------------------------------------

def test_the_practice_client_is_never_allowed_in_production(monkeypatch):
    monkeypatch.setenv("HYPOCURATE_READER_PRACTICE", "1")
    monkeypatch.setenv("HYPOCURATE_ENV", "production")
    assert not practice.allowed()
    with pytest.raises(RuntimeError):
        practice.PracticeClient()
    monkeypatch.setenv("HYPOCURATE_ENV", "development")
    assert practice.allowed()
    monkeypatch.delenv("HYPOCURATE_READER_PRACTICE")
    assert not practice.allowed()


def test_a_practice_reading_is_marked_on_its_first_stage(w, fixed, monkeypatch):
    monkeypatch.setenv("HYPOCURATE_READER_PRACTICE", "1")
    monkeypatch.setenv("HYPOCURATE_ENV", "development")
    monkeypatch.setattr(practice, "PRACTICE_SECONDS", 0)
    pid = example(w)
    j = queue_job(w, pid)
    J.claim_next(w.e, "worker-1")
    assert CH.do_job(w.e, j) == "finished"
    marked = [(k, s) for k, s, d in events(w, j) if d.get("practice")]
    assert marked == [("stage_started", 1)]


fixed = TR.fixed


# --- waking the worker (owner, 2026-12-01: readings only; the sweep stays the fallback) -----------------------------

def _worker_in_thread(engine, monkeypatch, sweep):
    """The worker loop for two cycles (idle, then the reading), with the reading's work recorded, not run."""
    from hypocurate import worker as WK
    from hypocurate.pipeline import queue
    monkeypatch.setattr(queue, "SWEEP_SECONDS", sweep)
    started = []
    monkeypatch.setattr(J, "work", lambda engine, job, stop=None: started.append((job, __import__("time").monotonic()))
                        or "ended")
    t = threading.Thread(target=WK.run, kwargs=dict(engine=engine, max_cycles=2), daemon=True)
    t.start()
    return t, started


def test_a_queued_reading_starts_on_the_notification(w, monkeypatch):
    import time
    from hypocurate.projects import live as lv
    pid = example(w)
    t, started = _worker_in_thread(w.e, monkeypatch, sweep=60)       # the sweep alone would take a minute
    time.sleep(2.0)                                                  # the worker is idle, waiting
    queued_at = time.monotonic()
    p = {"id": pid, "kind": "example", "run_id": None, "profile": FZ.PROFILE}
    j = lv.queue_reread(w.e, p, 3, by="visitor", visit="v" * 32)
    t.join(timeout=20)
    assert started and started[0][0] == j
    assert started[0][1] - queued_at < 5, "woken by the notification, not the sweep"


def test_a_reading_whose_notification_was_missed_still_starts_on_the_sweep(w, monkeypatch):
    import time
    pid = example(w)
    t, started = _worker_in_thread(w.e, monkeypatch, sweep=3)
    time.sleep(1.0)
    j = queue_job(w, pid)                                            # queued with no notification
    t.join(timeout=30)
    assert started and started[0][0] == j


def test_the_listener_ends_its_wait_at_a_stop_or_when_the_time_passes(w):
    import time
    listener = J.Listener(w.e)
    try:
        stop = threading.Event()
        t0 = time.monotonic()
        assert listener.wait(1.5, stop) is False and time.monotonic() - t0 >= 1.4
        stop.set()
        t0 = time.monotonic()
        assert listener.wait(30, stop) is False and time.monotonic() - t0 < 2
    finally:
        listener.close()


def test_a_stop_asked_during_the_figures_ends_the_reading_stopped(w, fixed, monkeypatch):
    """Found in step 5: the frozen figure pass swallows errors inside a figure; the runner raises the kept refusal."""
    from hypocurate.reader.figures import locate as LOC
    from hypocurate.reader.v2 import figure_pass as FP2
    pid = example(w)
    j = queue_job(w, pid)
    J.claim_next(w.e, "worker-1")

    def read_figures(pdf, paper_id, profile, client, located_list, scratch, saved_traces=None, save_to=None):
        w.run_sql("UPDATE reading_job SET stop_requested_at = now(), stop_requested_by = 'visitor' "
                  "WHERE id = :j AND stop_requested_at IS NULL", j=j)
        try:
            client.send(purpose="figure_reader", paper=paper_id)
        except Exception as e:                       # swallowed, as the frozen pass does
            return [], [{"figure": located_list[0]["name"], "error": f"{type(e).__name__}: {e}"}], 0.0
        return [], [], 0.0

    monkeypatch.setattr(FP2, "read_figures", read_figures)
    client = TR.Stand()
    assert CH.do_job(w.e, j, client_factory=lambda job, engine=None: (client, False)) == "stopped"
    assert (job_row(w, j).status, job_row(w, j).end_reason) == ("stopped", "visitor")
    assert w.val("SELECT count(*) FROM reading WHERE job_id = :j", j=j) == 0
    assert client.asked.count("figure_reader") == 1      # the locator's request, before the stop; none after it


WAITING_CHILD = """import sys, time
import hypocurate.reading.child as C
C.do_job = lambda engine, job_id, **k: time.sleep(60)      # the reading process's own entry point, reading nothing
sys.exit(C.main())
"""
WORKER_PARENT = """import json, sys, time
from hypocurate.reading import jobs as J
J.CHILD_MODULE = "hc_waiting_child"
proc = J.start_child(1)                                    # as the worker starts it: the worker's pid in its settings
print(json.dumps({"child": proc.pid}), flush=True)
time.sleep(60)
"""


def test_the_reading_process_dies_with_the_worker_that_started_it(tmp_path):
    """M (safeguard 2 review): the reading process is started by `jobs.start_child` and runs the reading process's
    own `main`, which ties it to the worker (`HC_READING_PARENT`, the mechanism of tests/test_guarded_parent.py).
    Killing the worker kills it within two seconds."""
    import signal
    import time
    from test_guarded_parent import gone
    (tmp_path / "hc_waiting_child.py").write_text(WAITING_CHILD)
    (tmp_path / "worker_parent.py").write_text(WORKER_PARENT)
    parent = subprocess.Popen([sys.executable, str(tmp_path / "worker_parent.py")], stdout=subprocess.PIPE, text=True,
                              cwd=tmp_path)
    child = json.loads(parent.stdout.readline())["child"]
    time.sleep(1.0)
    assert not gone(child)
    parent.send_signal(signal.SIGKILL)
    parent.wait(5)
    deadline = time.time() + 2
    while not gone(child) and time.time() < deadline:
        time.sleep(0.05)
    assert gone(child), "the reading process outlived the worker"
