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


class CapReached(Exception):
    """A cap stops a new reading from being queued (step 6): the visit's, the total, or the month's."""
    WORDS = {"per_visit": "This visit has used its {n} re-reads. Signing in again starts a new visit.",
             "total_cap": "The total for all live readings is reached, so no new reading can start.",
             "month_cap": "The site's monthly spending cap is reached, so no new reading can start.",
             "paused": "Readings are paused by the site's owner."}

    def __init__(self, code: str, n=None):
        self.code, self.n = code, n
        super().__init__(self.WORDS[code].format(n=n))


def can_reread(p: dict) -> bool:
    """The spall example only: an example tested under a plan with reader version 2's profile."""
    return p["kind"] == "example" and p["run_id"] is None and p["profile"] == FZ.PROFILE


def visit_sha256(visit: str) -> str:
    return hashlib.sha256(visit.encode()).hexdigest()


def audit_paused(engine: Engine, kind: str, visit: str) -> None:
    """The audit row of a reading refused because readings are paused (owner, 2026-12-03), in a transaction of its own:
    the refused transaction is rolled back with everything it would have queued."""
    import json
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO audit_log (run_id, role, stage, function, allowed, detail) VALUES "
                          "(NULL, 'web', 'reading', 'queue', false, CAST(:d AS jsonb))"),
                     dict(d=json.dumps({"result": "rejected", "code": "readings_paused", "kind": kind,
                                        "visit_sha256": visit_sha256(visit)})))


def queue_reread(engine: Engine, p: dict, position: int, by: str, visit: str) -> int:
    if not can_reread(p):
        raise CannotReread("only the spall example's papers can be re-read")

    def body(conn):
        limit = check_caps(conn, visit)
        paper = conn.execute(text("SELECT pdf_sha256 FROM project_paper WHERE project_id = :p AND position = :pos"),
                             dict(p=p["id"], pos=position)).scalar()
        if paper is None:
            raise CannotReread(f"no paper {position}")
        return insert_job(conn, p["id"], position, paper, "re_read", limit, visit, by)
    try:
        return run_transaction(engine, body)
    except CapReached as refused:
        if refused.code == "paused":
            audit_paused(engine, "re_read", visit)
        raise


def check_caps(conn, visit: str):
    """The caps a new reading must pass, re-read or upload alike (step 6; step 10), under the site's month lock in the
    caller's transaction: the visit's readings, the total for live readings, the month. Returns the per-paper limit."""
    from hypocurate.pipeline.agents import spend
    from hypocurate.reading.client import total_spent
    if caps.paused()[0]:                      # the pause switch first (owner, 2026-12-03): nothing is queued
        raise CapReached("paused")
    held = caps.values()
    limit, per_visit, total_cap = held["per_paper_usd"][0], int(held["per_visit"][0]), held["total_usd"][0]
    conn.execute(text("SELECT pg_advisory_xact_lock(:k)"), dict(k=spend.MONTH_LOCK_KEY))
    used = conn.execute(text("SELECT count(*) FROM reading_job WHERE visit_sha256 = :v "
                             "AND end_reason IS DISTINCT FROM 'worker_restarted'"),
                        dict(v=visit_sha256(visit))).scalar_one()
    if used >= per_visit:                     # a reading lost to a restart does not count (plan, section 6)
        raise CapReached("per_visit", per_visit)
    if total_spent(conn) >= total_cap:
        raise CapReached("total_cap")
    if spend.month_total(conn) >= spend.MONTH_CAP_USD:
        raise CapReached("month_cap")
    return limit


CAP_NAME_WORDS = {"per_paper_usd": "per paper", "per_visit": "readings per visit", "total_usd": "total"}
CAP_HISTORY_SHOWN = 30


def cap_state(engine: Engine, visit: str | None) -> dict:
    """The caps card (step 11): the web service's cap values, what this visit and every reading have used, the month,
    what finished readings cost here, the services' record of the values, and the first cap reached, if any (in
    check_caps' order, with the words an upload's refusal uses)."""
    from hypocurate.pipeline.agents import spend
    from hypocurate.reading.client import total_spent
    held = caps.values()
    per_paper, per_visit, total_cap = held["per_paper_usd"][0], int(held["per_visit"][0]), held["total_usd"][0]
    with engine.connect() as c:
        used = c.execute(text("SELECT count(*) FROM reading_job WHERE visit_sha256 = :v "
                              "AND end_reason IS DISTINCT FROM 'worker_restarted'"),
                         dict(v=visit_sha256(visit))).scalar_one() if visit else 0
        total = Decimal(total_spent(c))
        month = Decimal(spend.month_total(c))
        costs = [Decimal(x) for x in c.execute(text(
            "SELECT coalesce(sum(coalesce(m.cost, m.max_cost)), 0) FROM reading_job j LEFT JOIN model_call m "
            "ON m.reading_job_id = j.id WHERE j.status = 'finished' GROUP BY j.id ORDER BY 1")).scalars()]
        history = c.execute(text("SELECT name, value, service, from_default, seen_at FROM cap_value_seen "
                                 "ORDER BY id DESC LIMIT :n"), dict(n=CAP_HISTORY_SHOWN)).mappings().all()
    blocked = None
    is_paused = caps.paused()[0]
    if is_paused:
        blocked = CapReached("paused")
    elif used >= per_visit:
        blocked = CapReached("per_visit", per_visit)
    elif total >= total_cap:
        blocked = CapReached("total_cap")
    elif month >= spend.MONTH_CAP_USD:
        blocked = CapReached("month_cap")
    from hypocurate.projects.uploads import cap_words
    return {"per_paper": per_paper, "per_visit": per_visit, "total": total_cap, "visit_left": max(per_visit - used, 0),
            "total_left": max(total_cap - total, Decimal(0)), "month_cap": spend.MONTH_CAP_USD,
            "month_left": max(spend.MONTH_CAP_USD - month, Decimal(0)),
            "costs": {"n": len(costs), "low": costs[0], "high": costs[-1], "middle": costs[(len(costs) - 1) // 2]}
            if costs else None,
            "history": [{**dict(h), "words": CAP_NAME_WORDS[h["name"]],
                         "shown": (f"{int(h['value'])}" if h["name"] == "per_visit" else f"${h['value']:.2f}")}
                        for h in history],
            "blocked": cap_words(blocked) if blocked else None, "open": in_progress(engine), "paused": is_paused}


def in_progress(engine: Engine) -> list[dict]:
    """Every reading queued or running, across projects, oldest first (owner, 2026-12-03): the caps card lists them,
    so that before a deploy, a change of settings or a rollback each can be stopped from its Reading screen (the
    reading check, merge 2 packet section 7.3a). Signed in only, as the card is."""
    with engine.connect() as c:
        rows = c.execute(text(
            "SELECT j.id, j.kind, j.status, j.paper_position, j.requested_by, j.requested_at, "
            "j.stop_requested_at IS NOT NULL AS stop_asked, p.slug, p.title FROM reading_job j "
            "JOIN project p ON p.id = j.project_id WHERE j.status IN ('queued', 'running') "
            "ORDER BY j.requested_at, j.id")).mappings().all()
    return [{**dict(r), "what": (f"re-read of paper {r['paper_position']}" if r["kind"] == "re_read" else "upload"),
             "state": r["status"] + (", stop asked" if r["stop_asked"] else "")} for r in rows]


def insert_job(conn, project_id: int, position: int, pdf_sha256: str, kind: str, limit, visit: str, by: str) -> int:
    """A queued reading job with the frozen reader's profile and fingerprint, its 'queued' event, and the worker woken
    when the caller's transaction commits."""
    job = conn.execute(text(
        "INSERT INTO reading_job (project_id, paper_position, pdf_sha256, kind, profile, reader_fingerprint, "
        "per_paper_limit_usd, visit_sha256, requested_by) VALUES (:p, :pos, :h, :k, :prof, :fp, :lim, :v, "
        ":by) RETURNING id"),
        dict(p=project_id, pos=position, h=pdf_sha256, k=kind, prof=FZ.PROFILE, fp=FZ.V2_FROZEN, lim=limit,
             v=visit_sha256(visit), by=by)).scalar_one()
    jobs.event(conn, job, "queued", None, {})
    jobs.notify(conn, job)                  # wakes an idle worker when this transaction commits
    return job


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


def _stage_rows(events: list, practice: bool = False) -> tuple[list[dict], int | None]:
    state = {n: {"n": n, "name": name, "note": STAGE_NOTES[n], "state": "waiting", "detail": None, "done": None,
                 "of": None, "reasons": []} for n, name in STAGES}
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
                found, read = d.get("figures", 0), d.get("read", 0)
                if found and not read:
                    s["detail"] = (f"{found} figures found; none read (practice answers)" if practice else
                                   f"{found} figures found; 0 read: each was tried and could not be read")
                else:
                    s["detail"] = f"{found} figures found; {read} read"
            elif e.stage == 5:
                s["detail"] = f"{d.get('records', 0)} records"
        elif e.kind == "figures_located":
            s["of"] = d.get("figures")
            s["detail"] = f"{d.get('figures', 0)} figures found"
        elif e.kind == "figure_finished":
            s["done"], s["of"] = d.get("done"), d.get("of")
            s["detail"] = f"Figure {d.get('done')} of {d.get('of')}"
            if d.get("reason"):
                s["reasons"].append({"figure": d.get("figure"), "reason": d["reason"]})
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
        produced = c.execute(text(
            "SELECT count(DISTINCT rr.id), count(v.id) FROM reader_record rr LEFT JOIN reader_value v "
            "ON v.record_id = rr.id WHERE rr.reading_id = :r"), dict(r=reading)).one() if reading else (0, 0)
        now = c.execute(text("SELECT now()")).scalar()
    practice = any((e.detail or {}).get("practice") for e in events)
    stages, current = _stage_rows(events, practice)
    if job.status in jobs.ENDED:
        if current is not None and stages[current - 1]["state"] == "working":
            stages[current - 1]["state"] = "ended"
        for s_ in stages:                                   # owner, 2026-12-01: never started, once it has ended
            if s_["state"] == "waiting":
                s_["state"] = "not_run"
    started = job.claimed_at
    until = job.ended_at or now
    seconds = int((until - started).total_seconds()) if started else None
    if job.status == "queued":
        state = "waiting to start" + (f", {ahead} reading{'s' if ahead != 1 else ''} ahead" if ahead else "")
    elif job.status == "running":
        state = (f"step {current} of 5" if current else "starting") + f", {minutes_seconds(seconds)} so far"
    elif job.status == "finished":
        state = f"finished in {minutes_seconds(seconds)}"
    else:
        state = "stopped" if job.status == "stopped" else "ended"
    from hypocurate.projects import compare as cmp
    verb = "Reading" if job.kind == "first_read" else "Re-reading"
    return {"headline": f"{verb} {job.paper}: {state}", "kind": job.kind, "records": produced[0],
            "values_count": produced[1],
            "comparison": cmp.compare(engine, job_id) if job.status == "finished" else None,
            "id": job.id, "paper": job.paper, "position": job.paper_position, "status": job.status,
            "open": job.status not in jobs.ENDED, "end_reason": job.end_reason,
            "end_words": END_WORDS.get(job.end_reason) if job.end_reason else None,
            "error": (job.error or "")[:300] if job.end_reason == "error" else None,
            "stop_asked": job.stop_requested_at is not None, "stages": stages, "current": current,
            "practice": practice, "practice_words": PRACTICE_WORDS if practice else None,
            "seconds": seconds, "ahead": ahead,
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

