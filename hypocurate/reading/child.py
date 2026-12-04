"""The reading process: reads one reading job, and nothing else (owner, 2026-12-01).

`python -m hypocurate.reading.child` takes one JSON object on its standard input, `{"job_id": n}`, and refuses
anything else: it has no target to name, so it cannot run the analysis pipeline or any other code. It dies with the
worker that started it. It runs outside the file guard (the frozen reader reads the paper, writes crops and starts the
helper Python); analysis runs keep running under the guard (`worker.work`).

For the job it:
1. refuses unless reader version 2's fingerprint, computed now from the deployed files, is the frozen one;
2. finds the paper: an example's PDF under data/papers/, or an upload's stored PDF; its hash must be the job's;
3. reads it with `runner.read_paper`, writing each stage's events as they happen;
4. stores the reading (kind re_read or first_read, tied to its job) with its records and values, the way the example
   loader stores an imported reading, and ends the job finished, in one transaction;
5. ends the job stopped when a stop was asked or a cap refused a request, and failed on any other error.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

from sqlalchemy import Engine, text

from hypocurate.db.retry import run_transaction
from hypocurate.reading import jobs

REPO = Path(__file__).resolve().parents[2]
PAPERS_DIR = Path("data") / "papers"                  # an example's file must resolve inside REPO / PAPERS_DIR
VALUE_COLUMNS = ("field", "text", "unit", "value", "low", "high", "tag", "labels", "status", "page", "location", "quote",
                 "figure", "formula")
READER_NAME = "reader version 2"
SITE_FIGURE_BOXES = "site_figure_boxes"   # a live reading's figure positions, added by the site (not by the reader)


def scrubbed(error: Exception) -> str:
    """Any other error, as stored on the job: its kind and its text with anything quoted and every number replaced,
    so no value read from the paper or a model's answer is kept (review point 8, the same rule as a figure's reason)."""
    import re
    words = re.sub(r"'[^']*'|\"[^\"]*\"", "'…'", str(error))
    words = re.sub(r"[-+]?\d[\d.,eE+-]*", "#", words)
    return f"{type(error).__name__}: {words}"[:2000]


class ReadingStopped(Exception):
    """A stop was asked for this reading; no further request is sent."""


class NoClient(Exception):
    """No model client is available to this process."""


class Stopping:
    """Wraps the model client: before each request, the job's stop is checked in the database (the database also
    refuses a reading's model call once a stop is asked, migration 0012)."""

    def __init__(self, client, engine: Engine, job_id: int):
        self.client, self.engine, self.job_id = client, engine, job_id
        self.refusal: Exception | None = None     # kept: the runner raises it again where the figure pass swallows it

    def send(self, **kw):
        if self.refusal is not None:
            raise self.refusal
        with self.engine.connect() as conn:
            asked = conn.execute(text("SELECT stop_requested_at IS NOT NULL FROM reading_job WHERE id = :j"),
                                 dict(j=self.job_id)).scalar_one()
        if asked:
            self.refusal = ReadingStopped("a stop was asked")
            raise self.refusal
        try:
            return self.client.send(**kw)
        except Exception as e:  # a refusal by the inner client (step 6: a cap) is kept the same way
            if getattr(e, "ends_reading", False):
                self.refusal = e
            raise


def client_for(job, engine: Engine) -> tuple[object, bool]:
    """(client, practice). The practice client only outside production when asked for (HYPOCURATE_READER_PRACTICE=1);
    otherwise the recorded client (step 6): every request in model_call, under the per-paper limit, the total and the
    month."""
    from hypocurate.reading import practice
    if practice.allowed():
        return practice.PracticeClient(), True
    from hypocurate.reading.client import RecordedClient
    try:
        return RecordedClient(engine, job.id), False
    except ImportError as error:                 # the SDK is not installed
        raise NoClient("no model client is available to the reading process") from error


def _paper(reader_access, work: Path) -> tuple[Path, str]:
    """The paper, only as the reader's access object names it (safeguard 2): an upload's bytes, or an example's file
    under data/papers/, read here by trusted code and checked against the job's hash; written to the reading's own
    folder. The model never receives a path."""
    got = reader_access.get("reading_paper")
    if got["data_file"]:
        path = (REPO / got["data_file"]).resolve()     # safeguard 2 review, point 4: refused before it is opened
        if not path.is_relative_to((REPO / PAPERS_DIR).resolve()):
            raise ValueError("the paper's file is not inside data/papers/")
        data = path.read_bytes()
    else:
        data = got["pdf"]
    if hashlib.sha256(data).hexdigest() != got["pdf_sha256"]:
        raise ValueError("the paper's PDF is not the one the reading job names")
    pdf = work / "paper.pdf"
    pdf.write_bytes(data)
    return pdf, got["paper_id"]


def store(engine: Engine, job, result: dict | None, outcome: str, fingerprint: str, profile_sha256: str,
          figure_boxes: list | None = None) -> int:
    """The reading, its records and values, and the job finished: one transaction. `paper_info` holds the reader's
    paper-level facts and, under SITE_FIGURE_BOXES, where the reading's own locator found each figure (for the crop)."""
    def body(conn):
        pp = conn.execute(text("SELECT id FROM project_paper WHERE project_id = :p AND position = :pos"),
                          dict(p=job.project_id, pos=job.paper_position)).scalar_one()
        info = dict((result or {}).get("paper") or {}) if result else {"outcome": outcome}
        if figure_boxes:
            info[SITE_FIGURE_BOXES] = figure_boxes
        rid = conn.execute(text(
            "INSERT INTO reading (project_paper_id, kind, reader, reader_sha256, profile, profile_sha256, read_at, "
            "source_sha256, paper_info, imported_by, job_id) VALUES (:pp, :k, :r, :rh, :p, :ph, now(), :src, "
            "CAST(:info AS jsonb), :by, :j) RETURNING id"),
            dict(pp=pp, k=job.kind, r=READER_NAME, rh=fingerprint, p=job.profile, ph=profile_sha256,
                 src=job.pdf_sha256, info=json.dumps(info, default=str), by=job.worker, j=job.id)).scalar_one()
        records = (result or {}).get("records") or []
        for rec in records:
            rec_id = conn.execute(text(
                "INSERT INTO reader_record (reading_id, position, label, possible_duplicate, seen_only_in_figures) "
                "VALUES (:r, :pos, :l, :dup, CAST(:seen AS jsonb)) RETURNING id"),
                dict(r=rid, pos=rec["index"], l=rec["label"][:500], dup=bool(rec.get("possible_duplicate")),
                     seen=json.dumps(rec.get("seen_only_in_figures") or []))).scalar_one()
            used = rec.get("used") or {}
            for j, raw in enumerate(rec["values"]):
                cols = {c: raw.get(c) for c in VALUE_COLUMNS}
                cols["labels"] = list(raw.get("labels") or [])
                if cols["value"] is not None and not math.isfinite(cols["value"]):
                    cols["value"] = None
                conn.execute(text(
                    "INSERT INTO reader_value (record_id, position, field, text, unit, value, low, high, tag, labels, "
                    "status, page, location, quote, figure, formula, used, raw) VALUES (:rec, :pos, :field, :text, "
                    ":unit, :value, :low, :high, :tag, :labels, :status, :page, :location, :quote, :figure, :formula, "
                    ":used, CAST(:raw AS jsonb))"),
                    dict(rec=rec_id, pos=j, used=used.get(raw["field"]) == j, raw=json.dumps(raw, default=str),
                         **cols))
        conn.execute(text("UPDATE reading_job SET status = 'finished', end_reason = 'finished' WHERE id = :j"),
                     dict(j=job.id))
        jobs.event(conn, job.id, "ended", None, {"status": "finished", "reason": "finished", "records": len(records),
                                                 "outcome": outcome})
        return rid
    return run_transaction(engine, body)


# Safeguard 2, round 2, additional finding 2: the paper's id goes into file names in the work folder (the frozen reader's
# own names). An example's id is its label without whitespace, which nothing in the loader or the database limits to
# one file-name component; an upload's is "Upload" and the project's number. Both are checked here.
PAPER_ID_RX = re.compile(r"[A-Za-z0-9_-]+")


def safe_paper_id(paper_id: object) -> bool:
    return isinstance(paper_id, str) and PAPER_ID_RX.fullmatch(paper_id) is not None


def _stopped_or_raise(engine: Engine, job_id: int) -> None:
    """Called while an AccessDenied is being handled: a stop asked meanwhile ends the reading stopped by the visitor;
    otherwise the refusal stands (re-raised)."""
    with engine.connect() as conn:
        if conn.execute(text("SELECT stop_requested_at IS NOT NULL FROM reading_job WHERE id = :j"),
                        dict(j=job_id)).scalar():
            raise ReadingStopped("a stop was asked") from None
    raise


def do_job(engine: Engine, job_id: int, client_factory=client_for) -> str:
    """Reads one running job to its end; returns its end status."""
    from hypocurate import profiles as P
    from hypocurate.reading import freeze as FZ
    from hypocurate.reading import runner as SR

    with engine.connect() as conn:
        job = conn.execute(text("SELECT * FROM reading_job WHERE id = :j"), dict(j=job_id)).one()
    if job.status != "running":
        return job.status
    try:
        fingerprint = FZ.check()
    except FZ.NotFrozen as e:
        jobs.end(engine, job_id, "failed", "fingerprint_mismatch", str(e))
        return "failed"
    if job.profile != FZ.PROFILE or job.reader_fingerprint != fingerprint:   # safeguard 2 review, other finding 1
        jobs.end(engine, job_id, "failed", "error",
                 f"The reading was refused before any request: the job names profile {job.profile} and reader "
                 f"fingerprint {job.reader_fingerprint}, but the site's reader reads with profile {FZ.PROFILE} and "
                 f"fingerprint {fingerprint}.")
        return "failed"
    from hypocurate.reading import helper as HP
    try:                    # the frozen reader's helper, before the paper is opened and before any request (owner,
        HP.ensure()         # 2026-12-03: on Render the worker's /tmp starts empty, so the image's link is not there)
    except HP.HelperUnavailable as e:
        jobs.end(engine, job_id, "failed", "error", str(e))
        return "failed"
    work = Path(tempfile.mkdtemp(prefix=f"hc-reading-{job_id}-"))
    try:
        from hypocurate.access.dispatch import READING_ROLES, bind_reading
        from hypocurate.access.errors import AccessDenied
        # A stop asked before the reading began is a stop, not a failure: while binding the roles, and (safeguard 2,
        # round 2, additional finding 1) while the paper is taken through the reader's access object.
        try:
            accesses = {role: bind_reading(engine, job_id, role) for role in READING_ROLES}
        except AccessDenied:
            _stopped_or_raise(engine, job_id)
        client, practice = client_factory(job, engine)
        if getattr(client, "accesses", "") is None:     # the recorded client sends only through these (safeguard 2)
            client.accesses = accesses
        try:
            pdf, paper_id = _paper(accesses["reader"], work)
        except AccessDenied:
            _stopped_or_raise(engine, job_id)
        if not safe_paper_id(paper_id):               # round 2, additional finding 2: before any path is built from it
            jobs.end(engine, job_id, "failed", "error",
                     "The reading was refused before any request: the paper's name is not a single safe file name "
                     "(letters, digits, dash and underscore only).")
            return "failed"

        def on_event(kind, stage, detail):
            if practice and kind == "stage_started" and stage == 1:
                detail = {**detail, "practice": True}     # the screen says "practice reading" from this, by code
            with engine.begin() as conn:
                jobs.event(conn, job_id, kind, stage, detail)

        stopping = Stopping(client, engine, job_id)
        out = SR.read_paper(pdf, paper_id, stopping, work / "reading", on_event=on_event)
        if stopping.refusal is not None:   # review point 5: a refusal frozen code swallowed outside the figure loop
            raise stopping.refusal
        store(engine, job, out["records"], out["outcome"], fingerprint, P.fingerprint(P.load(FZ.PROFILE)),
              figure_boxes=out.get("figure_boxes"))
        return "finished"
    except ReadingStopped:
        jobs.end(engine, job_id, "stopped", "visitor")
        return "stopped"
    except Exception as e:  # noqa: BLE001
        from hypocurate.reading.client import CapRefused, ProviderError, ProviderFailing, StopAsked
        if isinstance(e, SR.PdfUnreadable):                   # before stage 1: no request was sent; plain words
            jobs.end(engine, job_id, "failed", "error", str(e))
            return "failed"
        if isinstance(e, (ProviderFailing, ProviderError)):   # the site's words, from the kept fields only
            jobs.end(engine, job_id, "failed", "error", str(e))
            return "failed"
        if isinstance(e, CapRefused):
            jobs.end(engine, job_id, "stopped", e.code)        # per_paper_limit, total_cap or month_cap
            return "stopped"
        if isinstance(e, StopAsked):
            jobs.end(engine, job_id, "stopped", "visitor")
            return "stopped"
        jobs.end(engine, job_id, "failed", "error", scrubbed(e))
        return "failed"
    finally:
        shutil.rmtree(work, ignore_errors=True)


def main() -> int:
    payload = json.loads(sys.stdin.read() or "null")
    if not isinstance(payload, dict) or set(payload) != {"job_id"} or not isinstance(payload["job_id"], int) \
            or isinstance(payload["job_id"], bool):
        print(json.dumps({"refused": "the reading process takes exactly {\"job_id\": <integer>}"}), file=sys.stderr)
        return 2
    parent = os.environ.get("HC_READING_PARENT")
    if parent:
        from hypocurate.access import guarded
        guarded._die_with_parent(int(parent))   # dies with the worker that started it (the run child's mechanism)
    from hypocurate.config import load_settings
    from hypocurate.db.engine import make_engine
    engine = make_engine(load_settings(web=False).database_url)
    try:
        do_job(engine, payload["job_id"])
    finally:
        engine.dispose()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
