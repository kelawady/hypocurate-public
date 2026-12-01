"""Live readings on the project screens (Stage B merge 2, step 4; merge 2 plan, section 4).

- `queue_reread`: a signed-in visitor's "Re-read" queues a reading job for one paper of the spall example;
- `stop`: "Stop this reading" ends a queued job at once, or asks a running one to stop (the worker's process checks
  before each request, and the database refuses any new call once it is asked);
- `screen`: the Reading screen of one job, built only from what the worker recorded: its status, its events, and its
  model calls (spending is summed from `model_call` each time, never stored). Nothing here is timed or guessed.

Re-reads and their screens are for signed-in visitors only (owner, 2026-11-30). This module never imports the reader.
"""
from __future__ import annotations

import hashlib
from decimal import Decimal

from sqlalchemy import Engine, text

from hypocurate.db.retry import run_transaction
from hypocurate.reading import caps
from hypocurate.reading import freeze as FZ
from hypocurate.reading import jobs

STAGES = [(1, "First reading of text and tables"),
          (2, "Second, independent reading"),
          (3, "Formulas and assumed constants"),
          (4, "Reading the figures"),
          (5, "Combining the readings and labelling every value")]
STAGE_NOTES = {1: "Reads the paper's text and tables once.",
               2: "Reads them again, independently; the two readings are then combined.",
               3: "Fills in values the paper leaves to a named formula.",
               4: "Finds the figures, then reads each one.",
               5: "Printed, calculated, from a figure, or needs a look."}
# The end, in words (fixed text chosen by code from the job's end reason).
END_WORDS = {"finished": "Finished.",
             "visitor": "Stopped by a visitor. The stages that finished are kept; nothing after the stop was sent.",
             "per_paper_limit": "Stopped by itself: the next request would have passed this paper's limit.",
             "total_cap": "Stopped: the total for all live readings is reached.",
             "month_cap": "Stopped: the site's monthly spending cap is reached.",
             "worker_restarted": "The worker restarted during the reading, so it ended here; a reading is never "
                                 "resumed. Its cost so far still counts. You can start it again.",
             "timeout": "The reading took longer than its time limit and was stopped.",
             "error": "The reading failed.",
             "fingerprint_mismatch": "The reading was refused: the reader on the site is not reader version 2 as "
                                     "frozen."}
PRACTICE_WORDS = ("Practice reading: no model was called. The values are fixed practice values, not read from the "
                  "paper.")


class CannotReread(Exception):
    """This paper of this project cannot be re-read here."""


def can_reread(p: dict) -> bool:
    """The spall example only: an example tested under a plan with reader version 2's profile."""
    return p["kind"] == "example" and p["run_id"] is None and p["profile"] == FZ.PROFILE


def visit_sha256(visit: str) -> str:
    return hashlib.sha256(visit.encode()).hexdigest()


def queue_reread(engine: Engine, p: dict, position: int, by: str, visit: str) -> int:
    if not can_reread(p):
        raise CannotReread("only the spall example's papers can be re-read")
    limit = caps.values()["per_paper_usd"][0]

    def body(conn):
        paper = conn.execute(text("SELECT pdf_sha256 FROM project_paper WHERE project_id = :p AND position = :pos"),
                             dict(p=p["id"], pos=position)).scalar()
        if paper is None:
            raise CannotReread(f"no paper {position}")
        job = conn.execute(text(
            "INSERT INTO reading_job (project_id, paper_position, pdf_sha256, kind, profile, reader_fingerprint, "
            "per_paper_limit_usd, visit_sha256, requested_by) VALUES (:p, :pos, :h, 're_read', :prof, :fp, :lim, :v, "
            ":by) RETURNING id"),
            dict(p=p["id"], pos=position, h=paper, prof=FZ.PROFILE, fp=FZ.V2_FROZEN, lim=limit,
                 v=visit_sha256(visit), by=by)).scalar_one()
        jobs.event(conn, job, "queued", None, {})
        return job
    return run_transaction(engine, body)


def stop(engine: Engine, project_id: int, job_id: int, by: str) -> str:
    """'ended' (it was queued), 'asked' (it is running), or the status of a job that had already ended."""
    def body(conn):
        row = conn.execute(text("SELECT status, stop_requested_at FROM reading_job WHERE id = :j AND project_id = :p "
                                "FOR UPDATE"), dict(j=job_id, p=project_id)).one_or_none()
        if row is None:
            return None
        if row.status in jobs.ENDED or row.stop_requested_at is not None:
            return row.status
        conn.execute(text("UPDATE reading_job SET stop_requested_at = now(), stop_requested_by = :by WHERE id = :j"),
                     dict(by=by, j=job_id))
        jobs.event(conn, job_id, "stop_requested", None, {})
        if row.status == "queued":
            conn.execute(text("UPDATE reading_job SET status = 'stopped', end_reason = 'visitor' WHERE id = :j"),
                         dict(j=job_id))
            jobs.event(conn, job_id, "ended", None, {"status": "stopped", "reason": "visitor"})
            return "ended"
        return "asked"
    return run_transaction(engine, body)


def _stage_rows(events: list) -> tuple[list[dict], int | None]:
    state = {n: {"n": n, "name": name, "note": STAGE_NOTES[n], "state": "waiting", "detail": None, "done": None,
                 "of": None} for n, name in STAGES}
    current = None
    for e in events:
        d = e.detail or {}
        if e.stage is None:
            continue
        s = state[e.stage]
        if e.kind == "stage_started":
            s["state"], current = "working", e.stage
        elif e.kind == "stage_finished":
            s["state"] = "done"
            if e.stage in (1, 2) and "values" in d:
                s["detail"] = f"{d['values']} values found" if d.get("outcome") == "read" else "Not usable"
            elif e.stage == 4:
                s["detail"] = f"{d.get('figures', 0)} figures; {d.get('read', 0)} read"
            elif e.stage == 5:
                s["detail"] = f"{d.get('records', 0)} records"
        elif e.kind == "figures_located":
            s["of"] = d.get("figures")
            s["detail"] = f"{d.get('figures', 0)} figures found"
        elif e.kind == "figure_finished":
            s["done"], s["of"] = d.get("done"), d.get("of")
            s["detail"] = f"Figure {d.get('done')} of {d.get('of')}"
    return list(state.values()), current


def screen(engine: Engine, project_id: int, job_id: int) -> dict | None:
    with engine.connect() as c:
        job = c.execute(text(
            "SELECT j.*, pp.label AS paper FROM reading_job j JOIN project_paper pp ON pp.project_id = j.project_id "
            "AND pp.position = j.paper_position WHERE j.id = :j AND j.project_id = :p"),
            dict(j=job_id, p=project_id)).one_or_none()
        if job is None:
            return None
        events = c.execute(text("SELECT kind, stage, detail, at FROM reading_event WHERE job_id = :j ORDER BY id"),
                           dict(j=job_id)).all()
        spent, calls = c.execute(text("SELECT coalesce(sum(coalesce(cost, max_cost)), 0), count(*) FROM model_call "
                                      "WHERE reading_job_id = :j"), dict(j=job_id)).one()
        ahead = c.execute(text("SELECT count(*) FROM reading_job WHERE status = 'queued' AND (requested_at, id) < "
                               "(:t, :j)"), dict(t=job.requested_at, j=job_id)).scalar() if job.status == "queued" else 0
        reading = c.execute(text("SELECT id FROM reading WHERE job_id = :j"), dict(j=job_id)).scalar()
        now = c.execute(text("SELECT now()")).scalar()
    stages, current = _stage_rows(events)
    if job.status in jobs.ENDED and current is not None and stages[current - 1]["state"] == "working":
        stages[current - 1]["state"] = "ended"
    practice = any((e.detail or {}).get("practice") for e in events)
    started = job.claimed_at
    until = job.ended_at or now
    return {"id": job.id, "paper": job.paper, "position": job.paper_position, "status": job.status,
            "open": job.status not in jobs.ENDED, "end_reason": job.end_reason,
            "end_words": END_WORDS.get(job.end_reason) if job.end_reason else None,
            "error": (job.error or "")[:300] if job.end_reason == "error" else None,
            "stop_asked": job.stop_requested_at is not None, "stages": stages, "current": current,
            "practice": practice, "practice_words": PRACTICE_WORDS if practice else None,
            "seconds": int((until - started).total_seconds()) if started else None, "ahead": ahead,
            "spent": Decimal(spent), "calls": calls, "limit": job.per_paper_limit_usd, "reading_id": reading,
            "requested_by": job.requested_by, "requested_at": job.requested_at}


def recent(engine: Engine, project_id: int, limit: int = 20) -> list[dict]:
    """The project's latest live readings, newest first, for signed-in visitors."""
    with engine.connect() as c:
        rows = c.execute(text(
            "SELECT j.id, j.status, j.end_reason, j.requested_by, j.requested_at, j.paper_position AS position, pp.label AS paper, "
            "(SELECT coalesce(sum(coalesce(cost, max_cost)), 0) FROM model_call m WHERE m.reading_job_id = j.id) "
            "AS spent FROM reading_job j JOIN project_paper pp ON pp.project_id = j.project_id "
            "AND pp.position = j.paper_position WHERE j.project_id = :p ORDER BY j.id DESC LIMIT :n"),
            dict(p=project_id, n=limit)).mappings().all()
    return [dict(r) for r in rows]


def minutes_seconds(seconds: int | None) -> str:
    if seconds is None:
        return "not started"
    m, s = divmod(max(0, seconds), 60)
    return f"{m} min {s:02d} s" if m else f"{s} s"

