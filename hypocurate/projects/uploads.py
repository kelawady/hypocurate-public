"""The light upload (Stage B merge 2, step 10; owner's decisions of 2026-11-29, merge 2 plan sections 0 and 1).

A signed-in visitor uploads one PDF from the spall example's Papers screen. It becomes a small project of its own
(kind uploaded_paper, titled "Paper: <file name>") holding the PDF as one paper, and a reading job of kind first_read
is queued for it under the same three caps as a re-read (`live.check_caps`). Nothing is ticked before uploading; the
limit is the document table's existing 50 MB (`models.UPLOAD_MAX_BYTES`). Every signed-in visitor sees every upload;
no visitor who has not signed in sees any (the open rule's kinds, `web.app.OPEN_PROJECT_KINDS`).

An upload is kept until a signed-in visitor deletes it (`remove`): in one transaction the removal row is written, then
the upload's PDF, paper, reading, records and values are deleted (the one exception to append-only, migration 0012);
the project row stays as the stub, and its reading job, events and model calls stay. The database refuses a removal
while the upload is being read.

The web service never opens the PDF: it checks only the size, the first five bytes and the file name. Pages are not
counted here (the web service loads no PDF library); the reader reads the file in its own process."""
from __future__ import annotations

import hashlib
import math
import re
import secrets

from sqlalchemy import Engine, text

from hypocurate.db import models as M
from hypocurate.db.retry import run_transaction

SLUG_PREFIX = "upload-"
FILE_NAME_MAX = 200                    # the database's limit on an uploaded file's name (ck_uploaded_pdf_file_name)
TITLE_PREFIX = "Paper: "
# The live database's disk on Render, 1 GB (owner, 2026-11-29: the space line is information only).
DATABASE_DISK_BYTES = 1024 ** 3
# The fixed line on an uploaded paper's Records screen, chosen by code because the project is an upload (owner,
# 2026-11-29, decision 2b): what this reader does not check, in place of the examples' reviewed known-issues notes.
FIXED_LINE = ("This reader does not check whether a strain rate is tensile, compressive or a model rate, and does not "
              "check that a figure point belongs to the right panel or inset.")
PDF_MAGIC = b"%PDF-"


class UploadRefused(ValueError):
    """The file cannot be uploaded; the message is fixed wording for the visitor."""


class NotRemoved(Exception):
    """The upload cannot be deleted now (it is being read)."""


def is_upload(p: dict) -> bool:
    return p.get("kind") == "uploaded_paper"


def clean_file_name(name: str | None) -> str:
    """The file's own name: only its last part (no folders), whitespace runs as one space, trimmed, cut to fit the
    database's limit keeping '.pdf'. Refused unless it ends in .pdf with something before it."""
    base = re.split(r"[/\\]", name or "")[-1]
    base = " ".join("".join(ch if ch.isprintable() else " " for ch in base).split())
    if not base.lower().endswith(".pdf") or len(base) <= len(".pdf") or not base[:-4].strip(" ."):
        raise UploadRefused("Only a file whose name ends in .pdf can be uploaded.")
    if len(base) > FILE_NAME_MAX:
        base = base[:FILE_NAME_MAX - 4].rstrip() + base[-4:]
    return base


def check_file(data: bytes) -> None:
    if not data:
        raise UploadRefused("The file is empty.")
    if len(data) > M.UPLOAD_MAX_BYTES:
        raise UploadRefused(f"The file is larger than the limit of {size_words(M.UPLOAD_MAX_BYTES)}.")
    if not data.startswith(PDF_MAGIC):
        raise UploadRefused("The file is not a PDF.")


def queue(engine: Engine, data: bytes, file_name: str, by: str, visit: str) -> tuple[str, int]:
    """The upload's project, PDF and paper, and its first reading queued, in one transaction; (slug, job id). The
    caps are checked as for a re-read, under the same lock, and the transaction is refused by them as a whole."""
    from hypocurate import profiles as P
    from hypocurate.projects import live
    from hypocurate.reading import freeze as FZ
    name = clean_file_name(file_name)
    check_file(data)
    sha = hashlib.sha256(data).hexdigest()
    profile_sha = P.fingerprint(P.load(FZ.PROFILE))
    title = TITLE_PREFIX + (name if len(TITLE_PREFIX) + len(name) <= M.NAME_MAX
                            else name[:M.NAME_MAX - len(TITLE_PREFIX) - 5].rstrip() + "….pdf")

    def body(conn):
        limit = live.check_caps(conn, visit)
        slug = SLUG_PREFIX + secrets.token_hex(6)
        pid = conn.execute(text(
            "INSERT INTO project (slug, version, kind, title, profile, profile_sha256, plan_after_data, created_by) "
            "VALUES (:s, 1, 'uploaded_paper', :t, :prof, :ph, false, :by) RETURNING id"),
            dict(s=slug, t=title, prof=FZ.PROFILE, ph=profile_sha, by=by)).scalar_one()
        fid = conn.execute(text(
            "INSERT INTO uploaded_pdf (project_id, file_name, pdf, pdf_sha256, uploaded_by) VALUES (:p, :n, :d, :h, "
            ":by) RETURNING id"), dict(p=pid, n=name, d=data, h=sha, by=by)).scalar_one()
        conn.execute(text("INSERT INTO project_paper (project_id, position, label, uploaded_pdf_id, pdf_sha256) "
                          "VALUES (:p, 1, :l, :f, :h)"), dict(p=pid, l=name, f=fid, h=sha))
        job = live.insert_job(conn, pid, 1, sha, "first_read", limit, visit, by)
        return slug, job
    try:
        return run_transaction(engine, body)
    except live.CapReached as refused:
        if refused.code == "paused":
            live.audit_paused(engine, "first_read", visit)
        raise


def remove(engine: Engine, project_id: int, by: str) -> bool:
    """Deletes an upload's PDF and records, leaving its project row as the stub; False if it was already removed.
    Raises NotRemoved while it is being read (the database refuses it too)."""
    def body(conn):
        conn.execute(text("SELECT id FROM project WHERE id = :p AND kind = 'uploaded_paper' FOR UPDATE"),
                     dict(p=project_id))
        if conn.execute(text("SELECT 1 FROM upload_removal WHERE project_id = :p"), dict(p=project_id)).first():
            return False
        if conn.execute(text("SELECT 1 FROM reading_job WHERE project_id = :p AND status IN ('queued', 'running')"),
                        dict(p=project_id)).first():
            raise NotRemoved("It cannot be deleted while it is being read.")
        conn.execute(text("INSERT INTO upload_removal (project_id, removed_by) VALUES (:p, :by)"),
                     dict(p=project_id, by=by))
        readings = "SELECT r.id FROM reading r JOIN project_paper pp ON pp.id = r.project_paper_id WHERE pp.project_id = :p"
        records = f"SELECT id FROM reader_record WHERE reading_id IN ({readings})"
        conn.execute(text(f"DELETE FROM reader_value WHERE record_id IN ({records})"), dict(p=project_id))
        conn.execute(text(f"DELETE FROM reader_record WHERE id IN ({records})"), dict(p=project_id))
        conn.execute(text(f"DELETE FROM reading WHERE id IN ({readings})"), dict(p=project_id))
        conn.execute(text("DELETE FROM project_paper WHERE project_id = :p"), dict(p=project_id))
        conn.execute(text("DELETE FROM uploaded_pdf WHERE project_id = :p"), dict(p=project_id))
        return True
    return run_transaction(engine, body)


def facts(engine: Engine, project_id: int) -> dict:
    """An upload's own facts for its screens: the file, its first reading, and its removal (the stub) if any."""
    with engine.connect() as c:
        f = c.execute(text("SELECT file_name, octet_length(pdf) AS size, uploaded_at, uploaded_by FROM uploaded_pdf "
                           "WHERE project_id = :p"), dict(p=project_id)).mappings().one_or_none()
        job = c.execute(text("SELECT id, status FROM reading_job WHERE project_id = :p AND kind = 'first_read' "
                             "ORDER BY id DESC LIMIT 1"), dict(p=project_id)).mappings().one_or_none()
        reading = c.execute(text("SELECT r.id FROM reading r JOIN reading_job j ON j.id = r.job_id "
                                 "WHERE j.project_id = :p AND r.kind = 'first_read' ORDER BY r.id DESC LIMIT 1"),
                            dict(p=project_id)).scalar()
        records = c.execute(text("SELECT count(*) FROM reader_record WHERE reading_id = :r AND NOT possible_duplicate"),
                            dict(r=reading)).scalar() if reading else 0
        # the possible duplicates, hidden on Records and listed in the CSV: the delete removes them too (stop 7 proposal)
        duplicates = c.execute(text("SELECT count(*) FROM reader_record WHERE reading_id = :r AND possible_duplicate"),
                               dict(r=reading)).scalar() if reading else 0
        removed = c.execute(text("SELECT removed_at, removed_by FROM upload_removal WHERE project_id = :p"),
                            dict(p=project_id)).mappings().one_or_none()
    if f:
        f = {**dict(f), "size_words": size_words(f["size"])}
    return {"file": f, "job_id": job["id"] if job else None,
            "job_status": job["status"] if job else None, "reading_id": reading, "records": records,
            "duplicates": duplicates,
            "removed": dict(removed) if removed else None,
            "being_read": bool(job and job["status"] in ("queued", "running"))}


def listed(engine: Engine) -> list[dict]:
    """Every upload not deleted, newest first, with its file, who uploaded it and its reading's state."""
    with engine.connect() as c:
        rows = c.execute(text(
            "SELECT p.slug, u.file_name, u.uploaded_at, u.uploaded_by, octet_length(u.pdf) AS size, "
            "(SELECT j.status FROM reading_job j WHERE j.project_id = p.id ORDER BY j.id DESC LIMIT 1) AS status "
            "FROM project p JOIN uploaded_pdf u ON u.project_id = p.id WHERE p.kind = 'uploaded_paper' "
            "ORDER BY u.uploaded_at DESC, p.id DESC")).mappings().all()
    return [{**dict(r), "size_words": size_words(r["size"])} for r in rows]


def disk(engine: Engine) -> dict:
    """How much the uploads' PDFs take, against the database's disk (information only)."""
    with engine.connect() as c:
        n, used = c.execute(text("SELECT count(*), coalesce(sum(octet_length(pdf)), 0) FROM uploaded_pdf")).one()
    return {"uploads": n, "used": int(used), "used_words": size_words(int(used)),
            "disk_words": size_words(DATABASE_DISK_BYTES)}


def size_words(n: int) -> str:
    """A size in plain words, in binary units as the limits are set (50 MB = 50 x 1024 x 1024 bytes): whole kilobytes
    under a megabyte (rounded up), then at most one decimal, a trailing ".0" dropped."""
    if n < 1024 ** 2:
        return f"{math.ceil(n / 1024)} KB"
    x, unit = (n / 1024 ** 2, "MB") if n < 1024 ** 3 else (n / 1024 ** 3, "GB")
    return f"{x:.1f}".removesuffix(".0") + f" {unit}"


def cap_words(e) -> str:
    """A cap's refusal of an upload, in words: the visit's cap counts re-reads and uploads together."""
    if e.code == "per_visit":
        return (f"This visit has used its {e.n} reading{'s' if e.n != 1 else ''}; re-reads and uploads count "
                f"together. Signing in again starts a new visit.")
    return str(e)
