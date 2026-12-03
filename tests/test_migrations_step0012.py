"""Stage B merge 2: migration 0012 (owner, 2026-11-30; docs/sprint2/stage_b_merge2_plan.md, appendix A).

A live reading is a reading job (its request fixed when queued; it moves queued, running, then ended, and an ended job
never changes) with its events; a finished live reading is a `reading` tied to its job, for the job's paper and kind.
A reading's model calls need no run or invocation, only a running job with no stop asked, and a reader role. An upload
is a project of kind uploaded_paper holding one PDF of at most 50 MB. Deleting an upload is the one exception to
append-only: only an uploaded paper's rows, only after its removal record, never an update. The caps' values are
recorded as each service saw them. Item 4: a failed call may carry its HTTP status, error type and at most 200
characters of the provider's message. The downgrade refuses while anything 0012 added holds data."""
from __future__ import annotations

import hashlib

import pytest
from alembic.script import ScriptDirectory
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, IntegrityError

from hypocurate.db import migrate
from hypocurate.db.engine import make_engine
from model_builder import World
from test_migrations import snapshot
from test_migrations_step0011 import H, paper, project, reading, record, value

M10 = ScriptDirectory(str(migrate.MIGRATIONS)).get_revision("0010").module
M12 = ScriptDirectory(str(migrate.MIGRATIONS)).get_revision("0012").module
PDF = b"%PDF-1.7\n% an uploaded paper\n"
FP = "d" * 64          # a reader fingerprint
VISIT = "e" * 64


@pytest.fixture
def w(db):
    return World(db)


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def refused(w, sql, match, **params):
    with pytest.raises((IntegrityError, DBAPIError), match=match):
        w.run_sql(sql, **params)


def upload_project(w, slug="upload-1", **over):
    cols = dict(slug=slug, version=1, bundle=None, kind="uploaded_paper", claim=None, run=None, pk=None, ph=None,
                pad=False)
    cols.update(over)
    return w.val("INSERT INTO project (slug, version, bundle_sha256, kind, title, claim, profile, profile_sha256, "
                 "run_id, plan_key, plan_sha256, plan_after_data, created_by) VALUES (:slug, :version, :bundle, :kind, "
                 "'Paper: smith2020.pdf', :claim, 'spall_strength_v2_1', :h, :run, :pk, :ph, :pad, 'visitor') "
                 "RETURNING id", h=H, **cols)


def upload_pdf(w, pid, pdf=PDF, name="smith2020.pdf", digest=None):
    return w.val("INSERT INTO uploaded_pdf (project_id, file_name, pdf, pdf_sha256, uploaded_by) VALUES "
                 "(:p, :n, :pdf, :h, 'visitor') RETURNING id", p=pid, n=name, pdf=pdf, h=digest or sha(pdf))


def upload_paper(w, pid, up, pdf=PDF):
    return w.val("INSERT INTO project_paper (project_id, position, label, uploaded_pdf_id, pdf_sha256) VALUES "
                 "(:p, 1, 'smith2020.pdf', :u, :h) RETURNING id", p=pid, u=up, h=sha(pdf))


def an_upload(w, slug="upload-1"):
    pid = upload_project(w, slug)
    up = upload_pdf(w, pid)
    return pid, up, upload_paper(w, pid, up)


def job(w, pid, position=1, pdf_sha=None, kind="first_read", limit=3):
    return w.val("INSERT INTO reading_job (project_id, paper_position, pdf_sha256, kind, profile, reader_fingerprint, "
                 "per_paper_limit_usd, visit_sha256, requested_by) VALUES (:p, :pos, :h, :k, 'spall_strength_v2_1', "
                 ":fp, :lim, :v, 'visitor') RETURNING id", p=pid, pos=position, h=pdf_sha or sha(PDF), k=kind, fp=FP,
                 lim=limit, v=VISIT)


def claim(w, j, worker="worker-1"):
    w.run_sql("UPDATE reading_job SET status = 'running', worker = :w WHERE id = :j", w=worker, j=j)


def end(w, j, status="stopped", reason="visitor", error=None):
    w.run_sql("UPDATE reading_job SET status = :s, end_reason = :r, error = :e WHERE id = :j", s=status, r=reason,
              e=error, j=j)


LIVE = ("INSERT INTO reading (project_paper_id, kind, reader, reader_sha256, profile, profile_sha256, read_at, "
        "cost_usd, cost_source, source_sha256, paper_info, imported_by, job_id) VALUES (:pp, :k, 'reader version 2', "
        ":h, 'spall_strength_v2_1', :h, now(), :c, :cs, :h, '{}', 'worker-1', :j) RETURNING id")


def live_reading(w, pp, j, kind="first_read"):
    return w.val(LIVE, pp=pp, k=kind, h=H, c=None, cs=None, j=j)


CALL = ("INSERT INTO model_call (run_id, stage_result_id, invocation_id, reading_job_id, role, model, "
        "price_table_version, max_cost) VALUES (:r, :s, :i, :j, :o, 'claude-sonnet-5-5', 'anthropic-2026-09-25', 1.39) "
        "RETURNING id")


def call(w, j, role="reader"):
    return w.val(CALL, r=None, s=None, i=None, j=j, o=role)


def a_running_upload_job(w):
    pid, up, pp = an_upload(w)
    j = job(w, pid)
    claim(w, j)
    return pid, pp, j


# --- the uploaded paper: a project with no bundle, claim, run or plan ----------------------------------------------

def test_an_upload_is_a_project_with_no_bundle_claim_run_or_plan(w):
    upload_project(w)
    refused(w, "UPDATE project SET title = 'x'", "append-only")


@pytest.mark.parametrize("over,match", [
    (dict(bundle=H), "ck_project_upload_shape"),
    (dict(claim="Spall strength rises with strain rate."), "ck_project_upload_shape"),
    (dict(pk="spall_strength_v2_1", ph=H), "ck_project_one_test_source"),
    (dict(pad=True), "ck_project_upload_shape"),
])
def test_an_upload_with_a_bundle_claim_plan_or_plan_after_data_is_refused(w, over, match):
    with pytest.raises(IntegrityError, match=match):
        upload_project(w, **over)


def test_an_upload_has_one_version(w):
    upload_project(w)
    with pytest.raises(IntegrityError, match="ck_project_upload_shape|ck_project_replaces"):
        w.val("INSERT INTO project (slug, version, replaces_version, replace_reason, kind, title, profile, "
              "profile_sha256, plan_after_data, created_by) VALUES ('upload-1', 2, 1, 'again', 'uploaded_paper', "
              "'Paper: x.pdf', 'spall_strength_v2_1', :h, false, 'visitor') RETURNING id", h=H)


@pytest.mark.parametrize("column", ["bundle_sha256", "claim"])
def test_an_example_still_needs_its_bundle_and_claim(w, column):
    with pytest.raises(IntegrityError, match="ck_project_example_shape"):
        w.val(f"INSERT INTO project (slug, version, bundle_sha256, kind, title, claim, profile, profile_sha256, "
              f"plan_key, plan_sha256, plan_after_data, created_by) VALUES ('spall-x', 1, :b, 'example', 'T', :c, "
              f"'spall_strength_v2_1', :h, 'spall_strength_v2_1', :h, true, 'loader') RETURNING id",
              h=H, b=None if column == "bundle_sha256" else H, c=None if column == "claim" else "A claim.")


# --- the uploaded PDF ------------------------------------------------------------------------------------------------

def test_an_uploaded_pdf_belongs_to_an_uploaded_paper(w):
    upload_pdf(w, upload_project(w))
    with pytest.raises(IntegrityError, match="belongs to an uploaded paper"):
        upload_pdf(w, project(w))


@pytest.mark.parametrize("name", ["a/b.pdf", "a\\b.pdf", " x.pdf", "x.txt", ""])
def test_an_uploaded_file_name_is_one_name_ending_in_pdf(w, name):
    with pytest.raises(IntegrityError, match="ck_uploaded_pdf_file_name"):
        upload_pdf(w, upload_project(w), name=name)


def test_an_uploaded_file_is_a_pdf_and_its_hash_is_of_its_bytes(w):
    pid = upload_project(w)
    with pytest.raises(IntegrityError, match="ck_uploaded_pdf_is_pdf"):
        upload_pdf(w, pid, pdf=b"<html>not a pdf</html>")
    with pytest.raises(IntegrityError, match="ck_uploaded_pdf_sha256"):
        upload_pdf(w, pid, digest=H)


def test_an_uploaded_pdf_is_at_most_50_mb(w):
    pid = upload_project(w)
    big = M12.DOCUMENT_MAX_BYTES
    with pytest.raises(IntegrityError, match="ck_uploaded_pdf_max_size"):
        upload_pdf(w, pid, pdf=b"%PDF-" + b"0" * (big - 4))
    upload_pdf(w, pid, pdf=b"%PDF-" + b"0" * (big - 5))


def test_one_pdf_per_upload(w):
    pid = upload_project(w)
    upload_pdf(w, pid)
    with pytest.raises(IntegrityError, match="uq_uploaded_pdf_project_id"):
        upload_pdf(w, pid)


# --- a paper's three sources ----------------------------------------------------------------------------------------

def test_a_paper_has_exactly_one_source(w):
    pid, up, pp = an_upload(w)
    with pytest.raises(IntegrityError, match="ck_project_paper_one_source"):
        w.val("INSERT INTO project_paper (project_id, position, label, data_file, uploaded_pdf_id, pdf_sha256) VALUES "
              "(:p, 2, 'two', 'data/papers/spall/Paper1.pdf', :u, :h) RETURNING id", p=pid, u=up, h=sha(PDF))


def test_a_paper_s_upload_belongs_to_the_same_project(w):
    _, up, _ = an_upload(w)
    other = upload_project(w, "upload-2")
    with pytest.raises(IntegrityError, match="fk_project_paper_uploaded_pdf_id_project_id"):
        upload_paper(w, other, up)


# --- the reading job ----------------------------------------------------------------------------------------------

def test_a_job_names_a_paper_of_its_project_with_its_pdf_hash(w):
    pid, _, _ = an_upload(w)
    job(w, pid)
    with pytest.raises(IntegrityError, match="names a paper of its project"):
        job(w, pid, position=2)
    with pytest.raises(IntegrityError, match="names a paper of its project"):
        job(w, pid, pdf_sha=H)


@pytest.mark.parametrize("column,value", [("status", "running"), ("stop_requested_at", "now()")])
def test_a_job_is_queued_first_with_no_stop_asked(w, column, value):
    pid, _, _ = an_upload(w)
    extra = ", stop_requested_by" if column == "stop_requested_at" else ", worker"
    extra_v = ", 'visitor'" if column == "stop_requested_at" else ", 'worker-1'"
    with pytest.raises(IntegrityError, match="queued first"):
        w.val(f"INSERT INTO reading_job (project_id, paper_position, pdf_sha256, kind, profile, reader_fingerprint, "
              f"per_paper_limit_usd, visit_sha256, requested_by, {column}{extra}) VALUES (:p, 1, :h, 'first_read', "
              f"'spall_strength_v2_1', :fp, 3, :v, 'visitor', "
              f"{value if column != 'status' else repr(value)}{extra_v}) RETURNING id",
              p=pid, h=sha(PDF), fp=FP, v=VISIT)


@pytest.mark.parametrize("column,value", [("project_id", None), ("paper_position", 2), ("kind", "'re_read'"),
                                          ("per_paper_limit_usd", 9), ("requested_by", "'someone'"),
                                          ("visit_sha256", "'" + "f" * 64 + "'"), ("reader_fingerprint", "'" + H + "'")])
def test_a_job_s_request_is_fixed_when_it_is_queued(w, column, value):
    pid, _, _ = an_upload(w)
    j = job(w, pid)
    if column == "project_id":
        value = upload_project(w, "upload-2")
    refused(w, f"UPDATE reading_job SET {column} = {value} WHERE id = :j", "fixed when it is queued", j=j)


def test_a_job_moves_queued_running_then_ended_and_an_ended_job_never_changes(w):
    pid, pp, j = a_running_upload_job(w)
    assert w.val("SELECT claimed_at IS NOT NULL AND heartbeat_at IS NOT NULL FROM reading_job WHERE id = :j", j=j)
    refused(w, "UPDATE reading_job SET status = 'queued', worker = NULL, claimed_at = NULL, heartbeat_at = NULL "
               "WHERE id = :j", "queued, running, then ended", j=j)
    w.run_sql("UPDATE reading_job SET heartbeat_at = now() WHERE id = :j", j=j)      # a heartbeat while running
    end(w, j, "failed", "worker_restarted", error="the worker restarted")
    assert w.val("SELECT ended_at IS NOT NULL FROM reading_job WHERE id = :j", j=j)
    refused(w, "UPDATE reading_job SET heartbeat_at = now() WHERE id = :j", "never changes", j=j)
    refused(w, "DELETE FROM reading_job WHERE id = :j", "delete", j=j)


def test_a_job_is_claimed_once(w):
    _, _, j = a_running_upload_job(w)
    refused(w, "UPDATE reading_job SET worker = 'worker-2' WHERE id = :j", "claimed once", j=j)


def test_a_queued_job_may_be_stopped_before_it_is_claimed(w):
    pid, _, _ = an_upload(w)
    j = job(w, pid)
    w.run_sql("UPDATE reading_job SET stop_requested_at = now(), stop_requested_by = 'visitor' WHERE id = :j", j=j)
    end(w, j, "stopped", "visitor")
    assert w.val("SELECT claimed_at IS NULL AND worker IS NULL FROM reading_job WHERE id = :j", j=j)


def test_a_stop_is_asked_once_and_its_time_is_the_database_s(w):
    _, _, j = a_running_upload_job(w)
    w.run_sql("UPDATE reading_job SET stop_requested_at = '2000-01-01', stop_requested_by = 'visitor' WHERE id = :j",
              j=j)
    assert w.val("SELECT stop_requested_at > now() - interval '1 minute' FROM reading_job WHERE id = :j", j=j)
    refused(w, "UPDATE reading_job SET stop_requested_by = 'someone else' WHERE id = :j", "asked once", j=j)


@pytest.mark.parametrize("status,reason", [("finished", "visitor"), ("stopped", "finished"),
                                           ("failed", "per_paper_limit"), ("stopped", None)])
def test_an_end_reason_belongs_to_its_status(w, status, reason):
    _, pp, j = a_running_upload_job(w)
    if status == "finished":
        live_reading(w, pp, j)          # so that only the end reason is wrong
    refused(w, "UPDATE reading_job SET status = :s, end_reason = :r WHERE id = :j", "ck_reading_job_end",
            s=status, r=reason, j=j)


def test_an_error_is_only_on_a_failed_job(w):
    _, _, j = a_running_upload_job(w)
    refused(w, "UPDATE reading_job SET status = 'stopped', end_reason = 'visitor', error = 'x' WHERE id = :j",
            "ck_reading_job_error", j=j)


def test_a_job_finishes_with_its_reading_stored(w):
    _, pp, j = a_running_upload_job(w)
    refused(w, "UPDATE reading_job SET status = 'finished', end_reason = 'finished' WHERE id = :j",
            "finishes with its reading stored", j=j)
    live_reading(w, pp, j)
    end(w, j, "finished", "finished")


def test_a_removed_upload_is_not_read(w):
    pid, _, _ = an_upload(w)
    w.val("INSERT INTO upload_removal (project_id, removed_by) VALUES (:p, 'visitor') RETURNING id", p=pid)
    with pytest.raises(IntegrityError, match="removed upload is not read"):
        job(w, pid)


# --- the live reading ---------------------------------------------------------------------------------------------

def test_a_live_reading_is_stored_by_its_running_job_for_its_paper_and_kind(w):
    pid, pp, j = a_running_upload_job(w)
    with pytest.raises(IntegrityError, match="stored by its running job"):
        live_reading(w, pp, j, kind="re_read")                       # another kind
    other_pid, _, other_pp = an_upload(w, "upload-2")
    with pytest.raises(IntegrityError, match="stored by its running job"):
        live_reading(w, other_pp, j)                                 # another paper
    queued = job(w, other_pid)
    with pytest.raises(IntegrityError, match="stored by its running job"):
        live_reading(w, other_pp, queued)                            # a job not running
    live_reading(w, pp, j)
    with pytest.raises(IntegrityError, match="uq_reading_job_id"):
        live_reading(w, pp, j)                                       # one reading per job


def test_a_live_reading_has_a_job_and_an_imported_one_has_none(w):
    pid, pp, j = a_running_upload_job(w)
    with pytest.raises(IntegrityError, match="stored by its running job"):     # the trigger refuses first
        w.val(LIVE, pp=pp, k="first_read", h=H, c=None, cs=None, j=None)
    ex = paper(w, project(w))
    with pytest.raises(IntegrityError, match="ck_reading_job_tie"):
        w.val(LIVE, pp=ex, k="imported", h=H, c=0.5, cs="Stage A ledger", j=j)


def test_a_live_reading_never_stores_a_cost(w):
    """Owner, 2026-11-29: a live reading's cost is computed from its model_call rows, never stored a second time."""
    _, pp, j = a_running_upload_job(w)
    with pytest.raises(IntegrityError, match="ck_reading_cost_imported_only"):
        w.val(LIVE, pp=pp, k="first_read", h=H, c=0.5, cs="model_call", j=j)


# --- a reading's model calls -------------------------------------------------------------------------------------

def test_a_reading_s_call_needs_a_running_job_and_a_reader_role(w):
    _, _, j = a_running_upload_job(w)
    c = call(w, j)
    w.finish_call(c)
    call(w, j, role="figure_reader")
    with pytest.raises(IntegrityError, match="has a reader role"):              # the trigger refuses first
        call(w, j, role="planner")


def test_a_reader_role_without_a_reading_job_is_refused(w):
    rid = w.running(agents=True)
    st = w.stage(rid, "planner", "planner")
    inv = w.invocation(rid, st)
    # the trigger refuses first (the invocation's role differs); the check stands behind it
    with pytest.raises(IntegrityError, match="ck_model_call_reader_roles|invocation's run, stage and role"):
        w.val(CALL, r=rid, s=st, i=inv, j=None, o="reader")


def test_a_reading_s_call_belongs_to_no_run_or_invocation(w):
    _, _, j = a_running_upload_job(w)
    rid = w.running(agents=True)
    st = w.stage(rid, "planner", "planner")
    inv = w.invocation(rid, st)
    with pytest.raises(IntegrityError, match="ck_model_call_with_invocation|belongs to no run or invocation"):
        w.val(CALL, r=rid, s=st, i=inv, j=j, o="reader")
    with pytest.raises(IntegrityError, match="belongs to no run or invocation"):
        w.val(CALL, r=rid, s=st, i=None, j=j, o="reader")


def test_a_call_without_an_invocation_or_a_job_is_still_refused(w):
    # refused as in 0010: by the trigger's run branch, before the check (which 0012 rewrote) is reached
    with pytest.raises(IntegrityError, match="while the run is running"):
        w.val(CALL, r=None, s=None, i=None, j=None, o="planner")


def test_no_call_while_the_job_is_queued_after_a_stop_is_asked_or_after_it_ended(w):
    pid, _, _ = an_upload(w)
    j = job(w, pid)
    with pytest.raises(IntegrityError, match="only while its job is running"):
        call(w, j)
    claim(w, j)
    call(w, j)
    w.run_sql("UPDATE reading_job SET stop_requested_at = now(), stop_requested_by = 'visitor' WHERE id = :j", j=j)
    with pytest.raises(IntegrityError, match="only while its job is running and no stop was asked"):
        call(w, j)
    end(w, j, "stopped", "visitor")
    with pytest.raises(IntegrityError, match="only while its job is running"):
        call(w, j)


def test_the_run_and_document_branches_are_unchanged(w):
    """0012 adds one branch; a run's call and its rules are as in 0010."""
    rid = w.running(agents=True)
    st = w.stage(rid, "planner", "planner")
    inv = w.invocation(rid, st)
    c = w.val(CALL, r=rid, s=st, i=inv, j=None, o="planner")
    w.finish_call(c)
    assert w.val("SELECT status FROM model_call WHERE id = :c", c=c) == "succeeded"


# --- item 4: the error detail of a failed call -----------------------------------------------------------------------

DETAIL = '{"http_status": 529, "error_type": "overloaded_error", "message": "Overloaded"}'


def test_a_failed_call_may_carry_its_status_type_and_message(w):
    _, _, j = a_running_upload_job(w)
    c = call(w, j)
    w.run_sql("UPDATE model_call SET status = 'failed', finished_at = now(), error = 'provider_error', "
              "error_detail = CAST(:d AS jsonb) WHERE id = :c", d=DETAIL, c=c)


@pytest.mark.parametrize("detail,status", [
    (DETAIL, "succeeded"),
    ('{"http_status": 529, "error_type": "overloaded_error", "message": "x", "prompt": "y"}', "failed"),
    ('{"http_status": 529, "error_type": "overloaded_error"}', "failed"),
    ('{"http_status": 529, "error_type": "e", "message": "' + "m" * 201 + '"}', "failed"),
    ('{"http_status": 529, "error_type": "e", "message": null}', "failed"),
])
def test_an_error_detail_is_three_keys_on_a_failed_call_only(w, detail, status):
    _, _, j = a_running_upload_job(w)
    c = call(w, j)
    usage = ", input_tokens = 1, output_tokens = 1, cached_tokens = 0, cost = 0.01" if status == "succeeded" else ""
    refused(w, f"UPDATE model_call SET status = :st, finished_at = now(), error_detail = CAST(:d AS jsonb){usage} "
               f"WHERE id = :c", "ck_model_call_error_detail", st=status, d=detail, c=c)


# --- events ----------------------------------------------------------------------------------------------------------

def test_an_event_s_time_is_the_database_s_and_events_are_append_only(w):
    _, _, j = a_running_upload_job(w)
    e = w.val("INSERT INTO reading_event (job_id, kind, stage, detail, at) VALUES (:j, 'stage_started', 1, "
              "'{\"stage\": 1}', '2000-01-01') RETURNING id", j=j)
    assert w.val("SELECT at > now() - interval '1 minute' FROM reading_event WHERE id = :e", e=e)
    refused(w, "UPDATE reading_event SET stage = 2", "append-only")
    refused(w, "DELETE FROM reading_event", "append-only")


@pytest.mark.parametrize("kind,stage", [("guess", 1), ("stage_started", 6), ("stage_started", 0)])
def test_an_event_s_kind_and_stage_are_from_the_lists(w, kind, stage):
    _, _, j = a_running_upload_job(w)
    refused(w, "INSERT INTO reading_event (job_id, kind, stage) VALUES (:j, :k, :s)", "ck_reading_event",
            j=j, k=kind, s=stage)


def test_an_event_s_detail_is_a_small_object(w):
    _, _, j = a_running_upload_job(w)
    refused(w, "INSERT INTO reading_event (job_id, kind, detail) VALUES (:j, 'ended', CAST(:d AS jsonb))",
            "ck_reading_event_detail", j=j, d='{"n": "' + "x" * 2000 + '"}')
    refused(w, "INSERT INTO reading_event (job_id, kind, detail) VALUES (:j, 'ended', '[1]')",
            "ck_reading_event_detail", j=j)


# --- deleting an upload: the one exception to append-only ------------------------------------------------------------

def filled_upload(w, slug="upload-1"):
    """An upload read once: its PDF, paper, reading, record and value; a call and an event of its job."""
    pid, up, pp = an_upload(w, slug)
    j = job(w, pid)
    claim(w, j)
    w.finish_call(call(w, j))
    w.val("INSERT INTO reading_event (job_id, kind, stage) VALUES (:j, 'stage_started', 1) RETURNING id", j=j)
    rid = live_reading(w, pp, j)
    value(w, record(w, rid))
    end(w, j, "finished", "finished")
    return pid, up, pp, rid, j


DELETE_ORDER = [("reader_value", "record_id IN (SELECT id FROM reader_record WHERE reading_id = :r)"),
                ("reader_record", "reading_id = :r"),
                ("reading", "id = :r"),
                ("project_paper", "id = :pp"),
                ("uploaded_pdf", "id = :up")]


def remove(w, pid, rid, pp, up):
    with w.e.begin() as conn:
        conn.execute(text("INSERT INTO upload_removal (project_id, removed_by) VALUES (:p, 'visitor')"), dict(p=pid))
        for table, where in DELETE_ORDER:
            conn.execute(text(f"DELETE FROM {table} WHERE {where}"), dict(r=rid, pp=pp, up=up))


def test_a_removed_upload_s_rows_are_deleted_and_its_stub_spending_and_events_remain(w):
    pid, up, pp, rid, j = filled_upload(w)
    remove(w, pid, rid, pp, up)
    for table in ("uploaded_pdf", "project_paper", "reading", "reader_record", "reader_value"):
        assert w.val(f"SELECT count(*) FROM {table}") == 0, table
    assert w.val("SELECT count(*) FROM project WHERE id = :p", p=pid) == 1
    assert w.val("SELECT removed_at IS NOT NULL FROM upload_removal WHERE project_id = :p", p=pid)
    assert w.val("SELECT count(*) FROM model_call WHERE reading_job_id = :j", j=j) == 1
    assert w.val("SELECT count(*) FROM reading_event WHERE job_id = :j", j=j) == 1
    assert w.val("SELECT count(*) FROM reading_job WHERE id = :j", j=j) == 1


@pytest.mark.parametrize("at", range(len(DELETE_ORDER)))
def test_without_a_removal_no_upload_row_is_deleted(w, at):
    """Refused by the guard itself, not by a foreign key: the rows that refer to the target are cleared first, in the
    same transaction, with the guard switched off on their tables only (this test's own database)."""
    pid, up, pp, rid, j = filled_upload(w)
    params = dict(r=rid, pp=pp, up=up)
    with pytest.raises(IntegrityError, match="delete is allowed only for a removed upload"):
        with w.e.begin() as conn:
            for table, where in DELETE_ORDER[:at]:
                conn.execute(text(f"ALTER TABLE {table} DISABLE TRIGGER hc_{table}_delete_guard"))
                conn.execute(text(f"DELETE FROM {table} WHERE {where}"), params)
            table, where = DELETE_ORDER[at]
            conn.execute(text(f"DELETE FROM {table} WHERE {where}"), params)


@pytest.mark.parametrize("table", M12.UPLOAD_ROW_TABLES)
def test_an_upload_row_is_never_updated_or_truncated_even_after_its_removal(w, table):
    pid, up, pp, rid, j = filled_upload(w)
    w.val("INSERT INTO upload_removal (project_id, removed_by) VALUES (:p, 'visitor') RETURNING id", p=pid)
    refused(w, f"UPDATE {table} SET id = id", "append-only")
    refused(w, f"TRUNCATE {table} CASCADE", "append-only")


def test_an_example_s_rows_stay_undeletable_even_with_another_project_s_removal(w):
    ex_pp = paper(w, project(w))
    ex_reading = reading(w, ex_pp)
    ex_value = value(w, record(w, ex_reading))
    pid, up, pp, rid, j = filled_upload(w)
    remove(w, pid, rid, pp, up)
    refused(w, "DELETE FROM reader_value WHERE id = :v", "only for a removed upload", v=ex_value)
    refused(w, "DELETE FROM reading WHERE id = :r", "only for a removed upload", r=ex_reading)
    refused(w, "DELETE FROM project_paper WHERE id = :p", "only for a removed upload", p=ex_pp)


def test_an_example_cannot_be_removed(w):
    pid = project(w)
    refused(w, "INSERT INTO upload_removal (project_id, removed_by) VALUES (:p, 'visitor')",
            "only an uploaded paper is removed", p=pid)


def test_an_upload_is_not_removed_while_it_is_being_read(w):
    pid, _, _ = an_upload(w)
    j = job(w, pid)
    refused(w, "INSERT INTO upload_removal (project_id, removed_by) VALUES (:p, 'visitor')",
            "not removed while it is being read", p=pid)
    claim(w, j)
    refused(w, "INSERT INTO upload_removal (project_id, removed_by) VALUES (:p, 'visitor')",
            "not removed while it is being read", p=pid)


def test_the_stub_and_the_removal_record_are_never_deleted(w):
    pid, up, pp, rid, j = filled_upload(w)
    remove(w, pid, rid, pp, up)
    refused(w, "DELETE FROM upload_removal", "append-only")
    refused(w, "DELETE FROM project WHERE id = :p", "append-only", p=pid)


# --- the caps' record ------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("name,value", [("per_paper_usd", 0), ("total_usd", -1), ("per_visit", 2.5),
                                        ("per_paper_usd", "Infinity"), ("per_paper_usd", "NaN")])
def test_a_cap_value_is_above_zero_finite_and_per_visit_whole(w, name, value):
    refused(w, "INSERT INTO cap_value_seen (name, value, service, from_default) VALUES (:n, CAST(:v AS numeric), "
               "'worker', false)", "ck_cap_value_seen", n=name, v=str(value))


def test_a_cap_value_s_time_is_the_database_s_and_the_record_is_append_only(w):
    c = w.val("INSERT INTO cap_value_seen (name, value, service, from_default, seen_at) VALUES ('total_usd', 15, "
              "'web', true, '2000-01-01') RETURNING id")
    assert w.val("SELECT seen_at > now() - interval '1 minute' FROM cap_value_seen WHERE id = :c", c=c)
    refused(w, "UPDATE cap_value_seen SET value = 20", "append-only")
    refused(w, "INSERT INTO cap_value_seen (name, value, service, from_default) VALUES ('per_day', 1, 'web', false)",
            "ck_cap_value_seen_name")
    refused(w, "INSERT INTO cap_value_seen (name, value, service, from_default) VALUES ('total_usd', 1, 'cli', false)",
            "ck_cap_value_seen_service")


# --- the copied function text, and the downgrade -------------------------------------------------------------------

def test_the_copy_of_0010_s_function_text_equals_0010_s_own():
    assert M12.MODEL_CALL_INSERT_0010 == M10.MODEL_CALL_INSERT_0010


def test_the_migration_s_lists_equal_the_code_s():
    from hypocurate.db import models as m
    assert M12.ROLES_0010 == m.ROLES and M12.READER_ROLES == m.READER_ROLES and M12.ROLES == m.MODEL_CALL_ROLES
    assert M12.PROJECT_KINDS == m.PROJECT_KINDS and M12.READING_KINDS == m.READING_KINDS
    assert M12.LIVE_READING_KINDS == m.LIVE_READING_KINDS and M12.JOB_STATUSES == m.JOB_STATUSES
    assert M12.END_REASONS == m.JOB_END_REASONS and M12.EVENT_KINDS == m.READING_EVENT_KINDS
    assert M12.CAP_NAMES == m.CAP_NAMES and M12.SERVICES == m.CAP_SERVICES
    assert M12.DOCUMENT_MAX_BYTES == m.UPLOAD_MAX_BYTES == m.DOCUMENT_MAX_BYTES
    assert M12.ERROR_DETAIL_MAX == m.ERROR_DETAIL_MAX


FILLERS = {
    "reading_job": lambda w: job(w, an_upload(w)[0]),
    "uploaded_pdf": lambda w: an_upload(w),
    "cap_value_seen": lambda w: w.val("INSERT INTO cap_value_seen (name, value, service, from_default) VALUES "
                                      "('total_usd', 15, 'web', true) RETURNING id"),
    "upload project": lambda w: upload_project(w),
    "a reader call": lambda w: call(w, a_running_upload_job(w)[2]),
}


@pytest.mark.parametrize("what", sorted(FILLERS))
def test_the_downgrade_refuses_while_anything_0012_added_holds_data(migrated_database, what):
    engine = make_engine(migrated_database)
    try:
        FILLERS[what](World(engine))
        with pytest.raises(DBAPIError, match="migration 0012 holds data"):
            migrate.downgrade(engine, "0011")
        assert migrate.current_revision(engine) == "0012"
    finally:
        engine.dispose()


def test_with_nothing_of_0012_s_the_downgrade_returns_to_0011_exactly(migrated_database, empty_database):
    at_head = make_engine(migrated_database)
    at_0011 = make_engine(empty_database)
    try:
        project(World(at_head))                       # merge 1's rows stay through the round trip
        migrate.downgrade(at_head, "0011")
        migrate.upgrade(at_0011, "0011")
        assert snapshot(at_head) == snapshot(at_0011)
        migrate.upgrade(at_head)
        assert migrate.current_revision(at_head) == "0012"
    finally:
        at_head.dispose()
        at_0011.dispose()


# --- the second model's review of safeguard 1, round 1 (owner, 2026-12-01) -------------------------------------------

@pytest.mark.parametrize("detail", ['{"http_status": "529", "error_type": "overloaded_error", "message": "x"}',
                                    '{"http_status": 529, "error_type": {"a": 1}, "message": "x"}',
                                    '{"http_status": 529, "error_type": 7, "message": "x"}'])
def test_an_error_detail_s_status_is_a_number_and_its_type_is_text(w, detail):
    _, _, j = a_running_upload_job(w)
    c = call(w, j)
    refused(w, "UPDATE model_call SET status = 'failed', finished_at = now(), error_detail = CAST(:d AS jsonb) "
               "WHERE id = :c", "ck_model_call_error_detail", d=detail, c=c)


def test_a_finish_never_moves_a_call_to_another_reading_job(w):
    _, _, j1 = a_running_upload_job(w)
    pid2, _, _ = an_upload(w, "upload-2")
    j2 = job(w, pid2)
    claim(w, j2)
    c = call(w, j1)
    refused(w, "UPDATE model_call SET status = 'interrupted', finished_at = now(), reading_job_id = :j2 WHERE id = :c",
            "cannot change", j2=j2, c=c)


def test_the_copy_of_0005_s_update_function_equals_0005_s_own():
    M5 = ScriptDirectory(str(migrate.MIGRATIONS)).get_revision("0005").module
    assert M12.MODEL_CALL_UPDATE_0005 == M5.MODEL_CALL_UPDATE_0005
    assert M12.MODEL_CALL_UPDATE_0012 != M12.MODEL_CALL_UPDATE_0005
    assert "NEW.reading_job_id IS DISTINCT FROM OLD.reading_job_id" in M12.MODEL_CALL_UPDATE_0012
