"""Reading jobs in the worker (Stage B merge 2, step 3; merge 2 plan, section 6).

A live reading is a `reading_job` row (migration 0012). The worker:
- takes the oldest waiting item, a run or a reading (`reading_first`): a run being taken up again or a confirmed
  waiting run comes first, as before; otherwise whichever was queued first;
- claims a queued job (`claim_next`, one transaction, `FOR UPDATE SKIP LOCKED`), then reads it in a process of its
  own (`hypocurate.reading.child`), which can run only that reading job;
- keeps the job's heartbeat (`HEARTBEAT_SECONDS`) on a thread of its own while the process works;
- stops the process at the time limit (`READING_TIMEOUT_SECONDS`, failed: timeout) or at a shutdown;
- ends any running job whose heartbeat is older than `STALE_SECONDS` (failed: the worker restarted). A reading is
  never resumed: the frozen functions keep their half-finished state in memory only. Its open model calls become
  interrupted and count at their largest possible cost (the existing recovery rule).

Readings run outside the file guard (owner, 2026-12-01): the frozen reader reads the paper's PDF, writes figure crops
and starts the helper Python, all of which the guard refuses. Analysis runs are started under the guard exactly as
before (`worker.work`, `guarded.start_guarded`). This module never imports the reader, numpy, scipy or the SDK; the
reading process does.
"""
from __future__ import annotations

import json
import logging
import os
import subprocess
import sys
import threading
import time

from sqlalchemy import Connection, Engine, text

from hypocurate.db.retry import run_transaction

log = logging.getLogger("hypocurate.worker")

HEARTBEAT_SECONDS = 15
STALE_SECONDS = 120            # as a run's claim: 8 missed beats and the job's worker is taken to be dead
READING_TIMEOUT_SECONDS = 2700  # 45 minutes (merge 2 plan, section 6); checked against step 9's measured times
WATCH_SECONDS = 1.0
CHILD_MODULE = "hypocurate.reading.child"
# Owner, 2026-12-01 (Preview 1, point 5): a queued reading wakes the idle worker at once. The queueing transaction
# sends NOTIFY on this channel (delivered when it commits); the idle worker LISTENs on a connection of its own. The
# 60-second sweep (queue.SWEEP_SECONDS) stays as the fallback, so a missed notification only delays a reading. Query
# runs are not woken this way (owner: readings only).
NOTIFY_CHANNEL = "hc_reading_queued"
LISTEN_POLL_SECONDS = 1.0     # how often the listener also looks at the worker's stop
ENDED = ("finished", "stopped", "failed")


def event(conn: Connection, job_id: int, kind: str, stage: int | None = None, detail: dict | None = None) -> None:
    conn.execute(text("INSERT INTO reading_event (job_id, kind, stage, detail) VALUES (:j, :k, :s, CAST(:d AS jsonb))"),
                 dict(j=job_id, k=kind, s=stage, d=json.dumps(detail or {})))


def notify(conn: Connection, job_id: int) -> None:
    """In the queueing transaction: wake an idle worker when it commits."""
    conn.execute(text("SELECT pg_notify(:c, :j)"), dict(c=NOTIFY_CHANNEL, j=str(int(job_id))))


class Listener:
    """The idle worker's wait: until a reading is queued (a notification), the sweep's time passes, or the worker is
    asked to stop. On its own autocommit connection; if that connection fails, the wait falls back to the sweep alone
    and the listener connects again at the next wait."""

    def __init__(self, engine: Engine):
        self.engine = engine
        self._conn = None

    def _connect(self):
        import psycopg
        url = self.engine.url.set(drivername="postgresql").render_as_string(hide_password=False)
        conn = psycopg.connect(url, autocommit=True, application_name="hc-reading-listener")
        conn.execute(f"LISTEN {NOTIFY_CHANNEL}")
        return conn

    def wait(self, seconds: float, stop: threading.Event) -> bool:
        """True when woken by a notification; False when the time passed or a stop was asked."""
        deadline = time.monotonic() + seconds
        try:
            if self._conn is None or self._conn.closed:
                self._conn = self._connect()
            while not stop.is_set():
                left = deadline - time.monotonic()
                if left <= 0:
                    return False
                for _ in self._conn.notifies(timeout=min(LISTEN_POLL_SECONDS, left), stop_after=1):
                    return True
            return False
        except Exception:  # noqa: BLE001 (the database is away: the sweep alone, as before)
            log.error(json.dumps({"reading_listener_failed": True}))
            self.close()
            stop.wait(max(0.0, deadline - time.monotonic()))
            return False

    def close(self) -> None:
        if self._conn is not None:
            try:
                self._conn.close()
            except Exception:  # noqa: BLE001
                pass
            self._conn = None


def reading_first(engine: Engine) -> bool:
    """True when a queued reading should go before any run: no run is to be taken up again or confirmed and waiting,
    and the oldest queued reading was queued before the oldest queued run."""
    with engine.connect() as conn:
        return bool(conn.execute(text("""
            SELECT EXISTS (SELECT 1 FROM reading_job WHERE status = 'queued')
               AND NOT EXISTS (
                   SELECT 1 FROM run r LEFT JOIN run_claim c ON c.run_id = r.id AND c.released_at IS NULL
                   WHERE (c.id IS NULL OR c.heartbeat_at < clock_timestamp() - make_interval(secs => :stale))
                     AND (r.status = 'running' OR (r.status = 'waiting'
                          AND EXISTS (SELECT 1 FROM rules_confirmation rc WHERE rc.run_id = r.id))))
               AND (SELECT min(requested_at) FROM reading_job WHERE status = 'queued')
                   < coalesce((SELECT min(queued_at) FROM run WHERE status = 'queued'), 'infinity')"""),
            dict(stale=STALE_SECONDS)).scalar())


def claim_next(engine: Engine, worker: str) -> int | None:
    """The oldest queued job, now running under `worker`; None if there is none."""
    def body(conn: Connection):
        job = conn.execute(text("SELECT id FROM reading_job WHERE status = 'queued' ORDER BY requested_at, id "
                                "LIMIT 1 FOR UPDATE SKIP LOCKED")).scalar()
        if job is None:
            return None
        conn.execute(text("UPDATE reading_job SET status = 'running', worker = :w WHERE id = :j"), dict(w=worker, j=job))
        event(conn, job, "claimed", None, {})
        return job
    return run_transaction(engine, body)


def _interrupt_open_calls(conn: Connection, job_id: int, why: str) -> int:
    return conn.execute(text("UPDATE model_call SET status = 'interrupted', error = :e, finished_at = now() "
                             "WHERE reading_job_id = :j AND status = 'started'"), dict(e=why, j=job_id)).rowcount


def end(engine: Engine, job_id: int, status: str, reason: str, error: str | None = None,
        only_if_stale: float | None = None) -> bool:
    """Ends a job that has not ended (its open calls interrupted first); False if it had already ended, or, with
    `only_if_stale`, if its heartbeat is no longer that old once its row is locked (review, additional finding 1)."""
    def body(conn: Connection):
        now = conn.execute(text("SELECT status FROM reading_job WHERE id = :j FOR UPDATE"), dict(j=job_id)).scalar_one()
        if now in ENDED:
            return False
        if only_if_stale is not None and not conn.execute(text(
                "SELECT heartbeat_at < clock_timestamp() - make_interval(secs => :s) FROM reading_job WHERE id = :j"),
                dict(s=only_if_stale, j=job_id)).scalar_one():
            return False
        if now == "running":
            _interrupt_open_calls(conn, job_id, "worker_stopped" if status == "failed" else "reading_stopped")
        conn.execute(text("UPDATE reading_job SET status = :s, end_reason = :r, error = :e WHERE id = :j"),
                     dict(s=status, r=reason, e=(error or None) and error[:2000] if status == "failed" else None,
                          j=job_id))
        event(conn, job_id, "ended", None, {"status": status, "reason": reason})
        return True
    return run_transaction(engine, body)


def _stale_ids(engine: Engine, stale_seconds: float) -> list[int]:
    with engine.connect() as conn:
        return conn.execute(text("SELECT id FROM reading_job WHERE status = 'running' AND heartbeat_at < "
                                 "clock_timestamp() - make_interval(secs => :s) ORDER BY id"),
                            dict(s=stale_seconds)).scalars().all()


def reclaim_stale(engine: Engine, stale_seconds: float = STALE_SECONDS) -> list[int]:
    """Ends every running job whose heartbeat is older than `stale_seconds`: failed, the worker restarted. Staleness
    is checked again under each job's row lock, so a heartbeat written meanwhile keeps the job running."""
    ended = [j for j in _stale_ids(engine, stale_seconds)
             if end(engine, j, "failed", "worker_restarted", "the worker restarted during the reading; it is not resumed",
                    only_if_stale=stale_seconds)]
    for j in ended:
        log.warning(json.dumps({"reading_ended_stale": j}))
    return ended


class Heartbeat(threading.Thread):
    def __init__(self, engine: Engine, job_id: int, interval: float = HEARTBEAT_SECONDS):
        super().__init__(daemon=True)
        self.engine, self.job_id, self.interval = engine, job_id, interval
        self._stop = threading.Event()

    def run(self) -> None:
        while not self._stop.wait(self.interval):
            try:
                with self.engine.begin() as conn:
                    conn.execute(text("UPDATE reading_job SET heartbeat_at = now() WHERE id = :j AND status = 'running'"),
                                 dict(j=self.job_id))
            except Exception:  # noqa: BLE001 (a missed beat; the job goes stale only after STALE_SECONDS)
                log.error(json.dumps({"reading_heartbeat_failed": self.job_id}))

    def stop(self) -> None:
        self._stop.set()
        self.join(timeout=5)


def start_child(job_id: int) -> subprocess.Popen:
    """The reading process for one job: `python -m hypocurate.reading.child`, given only the job's id."""
    proc = subprocess.Popen([sys.executable, "-m", CHILD_MODULE], stdin=subprocess.PIPE, text=True,
                            env={**os.environ, "HC_READING_PARENT": str(os.getpid())})
    proc.stdin.write(json.dumps({"job_id": int(job_id)}))
    proc.stdin.close()
    return proc


def work(engine: Engine, job_id: int, stop: threading.Event | None = None,
         timeout: float = READING_TIMEOUT_SECONDS, heartbeat_interval: float = HEARTBEAT_SECONDS) -> str:
    """Reads one claimed job in its own process; returns how it ended ('ended', 'timeout' or 'shutdown')."""
    stop = stop or threading.Event()
    beat = Heartbeat(engine, job_id, heartbeat_interval)
    beat.start()
    started = time.monotonic()
    child = start_child(job_id)
    how = "ended"
    try:
        while child.poll() is None:
            if stop.wait(WATCH_SECONDS):
                how = "shutdown"
                break
            if time.monotonic() - started > timeout:
                how = "timeout"
                break
    finally:
        if child.poll() is None:
            child.kill()
            child.wait(timeout=30)
        beat.stop()
    if how == "timeout":
        end(engine, job_id, "failed", "timeout", f"the reading took longer than {int(timeout // 60)} minutes")
    elif how == "shutdown":
        end(engine, job_id, "failed", "worker_restarted", "the worker stopped during the reading; it is not resumed")
    else:  # the process ended: it ends its own job; if it could not (it crashed), say so
        end(engine, job_id, "failed", "error", f"the reading process ended without finishing (exit {child.returncode})")
    return how
