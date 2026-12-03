"""Stage B merge 2: live readings, uploads, the caps' record, and model_call's link to a reading (owner, 2026-11-30).

Merge 2 only. A live reading is a reading_job (updated as it moves, never deleted) with its events (append-only); a
finished live reading is a `reading` row of kind re_read or first_read tied to its job. An upload is a project of kind
uploaded_paper holding one uploaded_pdf. A reading's model calls carry reading_job_id and need no run or invocation,
only a running job with no stop asked. Deleting an upload is the one exception to append-only, allowed only for the
rows of an uploaded paper with an upload_removal row; the project row stays as the stub. Item 4: model_call gains
error_detail.

Works with merge 1's code: it never reads or writes what this migration adds. Replaces hc_model_call_insert (0010's
text kept below for the downgrade; a test checks the copy) and hc_model_call_update (0005's text kept the same way). The downgrade refuses while anything 0012 added holds data.

Revision ID: 0012
Revises: 0011
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '0012'
down_revision = '0011'
branch_labels = None
depends_on = None

# Copied here so the migration does not change when the code does (tests check they equal the code's lists).
ROLES_0010 = ("planner", "curator", "critic", "analyst", "commentator", "extractor", "reconciler")
READER_ROLES = ("reader", "figure_reader")
ROLES = ROLES_0010 + READER_ROLES
PROJECT_KINDS_0011 = ("example",)
PROJECT_KINDS = ("example", "uploaded_paper")
READING_KINDS_0011 = ("imported",)
LIVE_READING_KINDS = ("re_read", "first_read")
READING_KINDS = READING_KINDS_0011 + LIVE_READING_KINDS
JOB_STATUSES = ("queued", "running", "finished", "stopped", "failed")
END_REASONS = {"finished": ("finished",),
               "stopped": ("visitor", "per_paper_limit", "total_cap", "month_cap"),
               "failed": ("worker_restarted", "timeout", "error", "fingerprint_mismatch")}
EVENT_KINDS = ("queued", "claimed", "stage_started", "stage_finished", "request_reserved", "request_finished",
               "request_refused", "figures_located", "figure_finished", "stop_requested", "ended")
CAP_NAMES = ("per_paper_usd", "per_visit", "total_usd")
SERVICES = ("web", "worker")
DOCUMENT_MAX_BYTES = 50 * 1024 * 1024        # the document table's limit (0010), kept for uploads
NAME_MAX = 200
TEXT_MAX = 2000
ERROR_DETAIL_MAX = 200                       # item 4: at most 200 characters of the provider's message
SHA256 = "~ '^[0-9a-f]{64}$'"
NAME_RX = "~ '^[a-z][a-z0-9_]{1,62}$'"
NEW_TABLES = ["reading_job", "reading_event", "uploaded_pdf", "upload_removal", "cap_value_seen"]
NEW_APPEND_ONLY = ["reading_event", "upload_removal", "cap_value_seen"]
UPLOAD_ROW_TABLES = ["project_paper", "reading", "reader_record", "reader_value", "uploaded_pdf"]
UPLOAD_ROW_TABLES_0011 = ["project_paper", "reading", "reader_record", "reader_value"]


def ck(name: str) -> str:
    return op.f(name)


def _in(column: str, values) -> str:
    return f"{column} IN (" + ", ".join(f"'{v}'" for v in values) + ")"


def _named(column: str, nullable: bool = False, most: int = NAME_MAX) -> str:
    rule = f"({column} = btrim({column}) AND length({column}) BETWEEN 1 AND {most})"
    return f"{column} IS NULL OR {rule}" if nullable else rule


# --- hc_model_call_insert: 0010's text (restored by the downgrade), and 0012's -------------------------------------

MODEL_CALL_INSERT_0010 = """
    CREATE OR REPLACE FUNCTION hc_model_call_insert() RETURNS trigger LANGUAGE plpgsql AS $$
    DECLARE s text := coalesce(hc_lock_run(NEW.run_id), '');
            inv agent_invocation;
    BEGIN
        IF NEW.invocation_id IS NOT NULL THEN
            SELECT * INTO inv FROM agent_invocation WHERE id = NEW.invocation_id;
        END IF;
        IF inv.scope = 'registration' OR inv.scope = 'document' THEN
            -- 0010: a document invocation's call, like a registration invocation's, belongs to no run.
            IF NEW.run_id IS NOT NULL OR NEW.stage_result_id IS NOT NULL OR NEW.role IS DISTINCT FROM inv.role THEN
                PERFORM hc_reject('a call of a registration invocation belongs to no run and has the invocation''s role');
            END IF;
        ELSE
            IF NOT (s = 'running' OR s = 'completed' AND NEW.role = 'commentator'
                    AND (SELECT stage FROM stage_result WHERE id = NEW.stage_result_id) = 'commentator') THEN
                PERFORM hc_reject('a model call is made while the run is running; after completion only the commentator''s');
            END IF;
            IF inv.id IS NOT NULL AND (NEW.run_id IS DISTINCT FROM inv.run_id
                    OR NEW.stage_result_id IS DISTINCT FROM inv.stage_result_id OR NEW.role IS DISTINCT FROM inv.role) THEN
                PERFORM hc_reject('a model call has its invocation''s run, stage and role');
            END IF;
        END IF;
        IF NEW.status <> 'started' THEN
            PERFORM hc_reject('a model call is recorded before the request, as started');
        END IF;
        IF NEW.started_at IS DISTINCT FROM now() THEN
            PERFORM hc_reject('started_at is set by the database');
        END IF;
        RETURN NEW;
    END $$
    """

MODEL_CALL_INSERT_0012 = """
    CREATE OR REPLACE FUNCTION hc_model_call_insert() RETURNS trigger LANGUAGE plpgsql AS $$
    DECLARE s text := coalesce(hc_lock_run(NEW.run_id), '');
            inv agent_invocation;
            job reading_job;
    BEGIN
        IF NEW.reading_job_id IS NOT NULL THEN
            -- 0012: a live reading's call belongs to no run and no invocation; its job is running, with no stop asked.
            -- The row lock orders this call after any stop request or end of the same job.
            SELECT * INTO job FROM reading_job WHERE id = NEW.reading_job_id FOR UPDATE;
            IF NEW.run_id IS NOT NULL OR NEW.stage_result_id IS NOT NULL OR NEW.invocation_id IS NOT NULL
                    OR NEW.role NOT IN ('reader', 'figure_reader') THEN
                PERFORM hc_reject('a reading''s call belongs to no run or invocation and has a reader role');
            END IF;
            IF job.status IS DISTINCT FROM 'running' OR job.stop_requested_at IS NOT NULL THEN
                PERFORM hc_reject('a reading''s call is made only while its job is running and no stop was asked');
            END IF;
        ELSE
            IF NEW.invocation_id IS NOT NULL THEN
                SELECT * INTO inv FROM agent_invocation WHERE id = NEW.invocation_id;
            END IF;
            IF inv.scope = 'registration' OR inv.scope = 'document' THEN
                -- 0010: a document invocation's call, like a registration invocation's, belongs to no run.
                IF NEW.run_id IS NOT NULL OR NEW.stage_result_id IS NOT NULL OR NEW.role IS DISTINCT FROM inv.role THEN
                    PERFORM hc_reject('a call of a registration invocation belongs to no run and has the invocation''s role');
                END IF;
            ELSE
                IF NOT (s = 'running' OR s = 'completed' AND NEW.role = 'commentator'
                        AND (SELECT stage FROM stage_result WHERE id = NEW.stage_result_id) = 'commentator') THEN
                    PERFORM hc_reject('a model call is made while the run is running; after completion only the commentator''s');
                END IF;
                IF inv.id IS NOT NULL AND (NEW.run_id IS DISTINCT FROM inv.run_id
                        OR NEW.stage_result_id IS DISTINCT FROM inv.stage_result_id OR NEW.role IS DISTINCT FROM inv.role) THEN
                    PERFORM hc_reject('a model call has its invocation''s run, stage and role');
                END IF;
            END IF;
        END IF;
        IF NEW.status <> 'started' THEN
            PERFORM hc_reject('a model call is recorded before the request, as started');
        END IF;
        IF NEW.started_at IS DISTINCT FROM now() THEN
            PERFORM hc_reject('started_at is set by the database');
        END IF;
        RETURN NEW;
    END $$
    """

# --- hc_model_call_update: 0005's text (restored by the downgrade), and 0012's, which adds reading_job_id to what a
# finish may not change (owner, 2026-12-01, the second model's review of safeguard 1, point 10) ---------------------

MODEL_CALL_UPDATE_0005 = """
    CREATE OR REPLACE FUNCTION hc_model_call_update() RETURNS trigger LANGUAGE plpgsql AS $$
    DECLARE s text := coalesce(hc_lock_run(OLD.run_id), '');
    BEGIN
        IF OLD.run_id IS NOT NULL THEN
            IF NOT (s = 'running' OR s = 'completed' AND OLD.role = 'commentator') THEN
                PERFORM hc_reject('a model call is finished only while its run is running');
            END IF;
        END IF;
        IF OLD.status <> 'started' OR NEW.status = 'started' THEN
            PERFORM hc_reject('a model call is finished exactly once');
        END IF;
        IF NEW.run_id <> OLD.run_id OR NEW.stage_result_id <> OLD.stage_result_id OR NEW.role <> OLD.role
           OR NEW.model <> OLD.model OR NEW.price_table_version <> OLD.price_table_version
           OR NEW.max_cost <> OLD.max_cost OR NEW.started_at <> OLD.started_at THEN
            PERFORM hc_reject('what was recorded before the request cannot change');
        END IF;
        IF NEW.run_id IS DISTINCT FROM OLD.run_id OR NEW.stage_result_id IS DISTINCT FROM OLD.stage_result_id
           OR NEW.invocation_id IS DISTINCT FROM OLD.invocation_id THEN
            PERFORM hc_reject('what was recorded before the request cannot change');
        END IF;
        IF NEW.finished_at IS DISTINCT FROM now() THEN
            PERFORM hc_reject('finished_at is set by the database');
        END IF;
        RETURN NEW;
    END $$
    """

MODEL_CALL_UPDATE_0012 = """
    CREATE OR REPLACE FUNCTION hc_model_call_update() RETURNS trigger LANGUAGE plpgsql AS $$
    DECLARE s text := coalesce(hc_lock_run(OLD.run_id), '');
    BEGIN
        IF OLD.run_id IS NOT NULL THEN
            IF NOT (s = 'running' OR s = 'completed' AND OLD.role = 'commentator') THEN
                PERFORM hc_reject('a model call is finished only while its run is running');
            END IF;
        END IF;
        IF OLD.status <> 'started' OR NEW.status = 'started' THEN
            PERFORM hc_reject('a model call is finished exactly once');
        END IF;
        IF NEW.run_id <> OLD.run_id OR NEW.stage_result_id <> OLD.stage_result_id OR NEW.role <> OLD.role
           OR NEW.model <> OLD.model OR NEW.price_table_version <> OLD.price_table_version
           OR NEW.max_cost <> OLD.max_cost OR NEW.started_at <> OLD.started_at THEN
            PERFORM hc_reject('what was recorded before the request cannot change');
        END IF;
        IF NEW.run_id IS DISTINCT FROM OLD.run_id OR NEW.stage_result_id IS DISTINCT FROM OLD.stage_result_id
           OR NEW.invocation_id IS DISTINCT FROM OLD.invocation_id
           OR NEW.reading_job_id IS DISTINCT FROM OLD.reading_job_id THEN
            PERFORM hc_reject('what was recorded before the request cannot change');
        END IF;
        IF NEW.finished_at IS DISTINCT FROM now() THEN
            PERFORM hc_reject('finished_at is set by the database');
        END IF;
        RETURN NEW;
    END $$
    """

# --- 0012's own functions -----------------------------------------------------------------------------------------

FUNCTIONS = [
    # A job's fixed facts never change; its status moves only forward; an ended job never changes again.
    """
    CREATE FUNCTION hc_reading_job_update() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
        IF (NEW.id, NEW.project_id, NEW.paper_position, NEW.pdf_sha256, NEW.kind, NEW.profile,
            NEW.reader_fingerprint, NEW.per_paper_limit_usd, NEW.visit_sha256, NEW.requested_by, NEW.requested_at)
           IS DISTINCT FROM
           (OLD.id, OLD.project_id, OLD.paper_position, OLD.pdf_sha256, OLD.kind, OLD.profile,
            OLD.reader_fingerprint, OLD.per_paper_limit_usd, OLD.visit_sha256, OLD.requested_by, OLD.requested_at) THEN
            PERFORM hc_reject('a reading job''s request is fixed when it is queued');
        END IF;
        IF OLD.status IN ('finished', 'stopped', 'failed') THEN
            PERFORM hc_reject('an ended reading job never changes');
        END IF;
        IF NOT ((OLD.status = NEW.status)
                OR (OLD.status = 'queued' AND NEW.status IN ('running', 'stopped'))
                OR (OLD.status = 'running' AND NEW.status IN ('finished', 'stopped', 'failed'))) THEN
            PERFORM hc_reject('a reading job moves queued, running, then ended');
        END IF;
        IF OLD.claimed_at IS NOT NULL AND (NEW.claimed_at, NEW.worker) IS DISTINCT FROM (OLD.claimed_at, OLD.worker) THEN
            PERFORM hc_reject('a reading job is claimed once');
        END IF;
        IF OLD.stop_requested_at IS NOT NULL AND (NEW.stop_requested_at, NEW.stop_requested_by)
                IS DISTINCT FROM (OLD.stop_requested_at, OLD.stop_requested_by) THEN
            PERFORM hc_reject('a stop is asked once');
        END IF;
        IF OLD.stop_requested_at IS NULL AND NEW.stop_requested_at IS NOT NULL THEN
            NEW.stop_requested_at := now();
        END IF;
        IF OLD.status = 'queued' AND NEW.status = 'running' THEN
            NEW.claimed_at := now();
            NEW.heartbeat_at := now();
        END IF;
        IF NEW.status IN ('finished', 'stopped', 'failed') THEN
            NEW.ended_at := now();
        END IF;
        IF NEW.status = 'finished' AND NOT EXISTS (SELECT 1 FROM reading WHERE job_id = NEW.id) THEN
            PERFORM hc_reject('a reading job finishes with its reading stored');
        END IF;
        RETURN NEW;
    END $$
    """,
    # A queued job names a paper of its project; its time is the database's.
    """
    CREATE FUNCTION hc_reading_job_insert() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
        IF NOT EXISTS (SELECT 1 FROM project_paper WHERE project_id = NEW.project_id AND position = NEW.paper_position
                       AND pdf_sha256 = NEW.pdf_sha256) THEN
            PERFORM hc_reject('a reading job names a paper of its project, with its PDF hash');
        END IF;
        IF NEW.status <> 'queued' OR NEW.stop_requested_at IS NOT NULL OR NEW.ended_at IS NOT NULL THEN
            PERFORM hc_reject('a reading job is queued first, with no stop asked');
        END IF;
        IF EXISTS (SELECT 1 FROM upload_removal WHERE project_id = NEW.project_id) THEN
            PERFORM hc_reject('a removed upload is not read');
        END IF;
        NEW.requested_at := now();
        RETURN NEW;
    END $$
    """,
    # A live reading is stored by its own running job, for the job's paper and kind.
    """
    CREATE FUNCTION hc_reading_insert() RETURNS trigger LANGUAGE plpgsql AS $$
    DECLARE job reading_job;
    BEGIN
        IF NEW.kind = 'imported' THEN
            RETURN NEW;
        END IF;
        SELECT * INTO job FROM reading_job WHERE id = NEW.job_id;
        IF job.status IS DISTINCT FROM 'running' OR job.kind IS DISTINCT FROM NEW.kind
           OR NOT EXISTS (SELECT 1 FROM project_paper WHERE id = NEW.project_paper_id
                          AND project_id = job.project_id AND position = job.paper_position) THEN
            PERFORM hc_reject('a live reading is stored by its running job, for the job''s paper and kind');
        END IF;
        RETURN NEW;
    END $$
    """,
    # Events: the database's time, and only for a job that exists.
    """
    CREATE FUNCTION hc_reading_event_insert() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
        NEW.at := now();
        RETURN NEW;
    END $$
    """,
    # An upload's PDF belongs to an uploaded paper.
    """
    CREATE FUNCTION hc_uploaded_pdf_insert() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
        IF NOT EXISTS (SELECT 1 FROM project WHERE id = NEW.project_id AND kind = 'uploaded_paper') THEN
            PERFORM hc_reject('an uploaded PDF belongs to an uploaded paper');
        END IF;
        NEW.uploaded_at := now();
        RETURN NEW;
    END $$
    """,
    # Only an uploaded paper is removed, and not while it is being read.
    """
    CREATE FUNCTION hc_upload_removal_insert() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
        IF NOT EXISTS (SELECT 1 FROM project WHERE id = NEW.project_id AND kind = 'uploaded_paper') THEN
            PERFORM hc_reject('only an uploaded paper is removed');
        END IF;
        IF EXISTS (SELECT 1 FROM reading_job WHERE project_id = NEW.project_id AND status IN ('queued', 'running')) THEN
            PERFORM hc_reject('an upload is not removed while it is being read');
        END IF;
        NEW.removed_at := now();
        RETURN NEW;
    END $$
    """,
    # The one exception to append-only: the rows of a removed upload may be deleted (never updated).
    """
    CREATE FUNCTION hc_upload_delete_guard() RETURNS trigger LANGUAGE plpgsql AS $$
    DECLARE p bigint;
    BEGIN
        IF TG_TABLE_NAME = 'project_paper' OR TG_TABLE_NAME = 'uploaded_pdf' THEN
            p := OLD.project_id;
        ELSIF TG_TABLE_NAME = 'reading' THEN
            SELECT project_id INTO p FROM project_paper WHERE id = OLD.project_paper_id;
        ELSIF TG_TABLE_NAME = 'reader_record' THEN
            SELECT pp.project_id INTO p FROM reading r JOIN project_paper pp ON pp.id = r.project_paper_id
             WHERE r.id = OLD.reading_id;
        ELSIF TG_TABLE_NAME = 'reader_value' THEN
            SELECT pp.project_id INTO p FROM reader_record rr JOIN reading r ON r.id = rr.reading_id
              JOIN project_paper pp ON pp.id = r.project_paper_id WHERE rr.id = OLD.record_id;
        END IF;
        IF p IS NULL OR NOT EXISTS (SELECT 1 FROM upload_removal WHERE project_id = p) THEN
            PERFORM hc_reject(TG_TABLE_NAME || ' is append-only: delete is allowed only for a removed upload');
        END IF;
        RETURN OLD;
    END $$
    """,
    # Each cap value as a service saw it: the database's time.
    """
    CREATE FUNCTION hc_cap_value_seen_insert() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
        NEW.seen_at := now();
        RETURN NEW;
    END $$
    """,
]
FUNCTION_NAMES = ["hc_reading_job_update", "hc_reading_job_insert", "hc_reading_insert", "hc_reading_event_insert",
                  "hc_uploaded_pdf_insert", "hc_upload_removal_insert", "hc_upload_delete_guard",
                  "hc_cap_value_seen_insert"]


def _end_rule() -> str:
    parts = [f"(status = '{s}' AND end_reason IS NOT NULL AND end_reason IN (" + ", ".join(f"'{r}'" for r in rs) + "))"
             for s, rs in END_REASONS.items()]
    return ("(status IN ('queued', 'running') AND end_reason IS NULL AND ended_at IS NULL) OR ("
            "ended_at IS NOT NULL AND (" + " OR ".join(parts) + "))")


def upgrade() -> None:
    # --- project: the uploaded paper --------------------------------------------------------------------------
    op.drop_constraint(ck('ck_project_kind'), 'project', type_='check')
    op.create_check_constraint(ck('ck_project_kind'), 'project', _in('kind', PROJECT_KINDS))
    op.alter_column('project', 'bundle_sha256', nullable=True)
    op.alter_column('project', 'claim', nullable=True)
    op.drop_constraint(ck('ck_project_bundle_sha256'), 'project', type_='check')
    op.create_check_constraint(ck('ck_project_bundle_sha256'), 'project',
                               f"bundle_sha256 IS NULL OR bundle_sha256 {SHA256}")
    op.drop_constraint(ck('ck_project_claim'), 'project', type_='check')
    op.create_check_constraint(ck('ck_project_claim'), 'project', _named('claim', nullable=True, most=500))
    op.drop_constraint(ck('ck_project_one_test_source'), 'project', type_='check')
    op.create_check_constraint(ck('ck_project_one_test_source'), 'project',
        "(kind = 'example' AND (run_id IS NULL) <> (plan_key IS NULL)) "
        "OR (kind = 'uploaded_paper' AND run_id IS NULL AND plan_key IS NULL)")
    op.create_check_constraint(ck('ck_project_example_shape'), 'project',
        "kind <> 'example' OR (bundle_sha256 IS NOT NULL AND claim IS NOT NULL)")
    op.create_check_constraint(ck('ck_project_upload_shape'), 'project',
        "kind <> 'uploaded_paper' OR (bundle_sha256 IS NULL AND claim IS NULL AND version = 1 "
        "AND plan_after_data = false)")

    # --- uploaded_pdf -------------------------------------------------------------------------------------------
    op.create_table('uploaded_pdf',
        sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column('project_id', sa.BigInteger(), nullable=False),
        sa.Column('file_name', sa.Text(), nullable=False),
        sa.Column('pdf', sa.LargeBinary(), nullable=False),
        sa.Column('pdf_sha256', sa.Text(), nullable=False),
        sa.Column('pages', sa.Integer(), nullable=True),
        sa.Column('uploaded_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('uploaded_by', sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(['project_id'], ['project.id'], name=ck('fk_uploaded_pdf_project_id')),
        sa.PrimaryKeyConstraint('id', name=ck('pk_uploaded_pdf')),
        sa.UniqueConstraint('project_id', name=ck('uq_uploaded_pdf_project_id')),
        sa.UniqueConstraint('id', 'project_id', name=ck('uq_uploaded_pdf_id_project_id')),
        sa.CheckConstraint("file_name = btrim(file_name) AND length(file_name) BETWEEN 1 AND 200 "
                           "AND file_name !~ '[/\\\\]' AND lower(file_name) LIKE '%.pdf'",
                           name=ck('ck_uploaded_pdf_file_name')),
        sa.CheckConstraint(f"octet_length(pdf) BETWEEN 5 AND {DOCUMENT_MAX_BYTES}", name=ck('ck_uploaded_pdf_max_size')),
        sa.CheckConstraint("substring(pdf from 1 for 5) = '\\x255044462d'::bytea", name=ck('ck_uploaded_pdf_is_pdf')),
        sa.CheckConstraint("pdf_sha256 = encode(sha256(pdf), 'hex')", name=ck('ck_uploaded_pdf_sha256')),
        sa.CheckConstraint("pages IS NULL OR pages >= 1", name=ck('ck_uploaded_pdf_pages')),
        sa.CheckConstraint(_named('uploaded_by'), name=ck('ck_uploaded_pdf_uploaded_by')),
    )

    # --- project_paper: a third source ----------------------------------------------------------------------------
    op.add_column('project_paper', sa.Column('uploaded_pdf_id', sa.BigInteger(), nullable=True))
    op.create_foreign_key(ck('fk_project_paper_uploaded_pdf_id_project_id'), 'project_paper', 'uploaded_pdf',
                          ['uploaded_pdf_id', 'project_id'], ['id', 'project_id'])
    op.drop_constraint(ck('ck_project_paper_one_source'), 'project_paper', type_='check')
    op.create_check_constraint(ck('ck_project_paper_one_source'), 'project_paper',
        "num_nonnulls(data_file, document_id, uploaded_pdf_id) = 1")

    # --- reading_job ----------------------------------------------------------------------------------------------
    op.create_table('reading_job',
        sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column('project_id', sa.BigInteger(), nullable=False),
        sa.Column('paper_position', sa.Integer(), nullable=False),
        sa.Column('pdf_sha256', sa.Text(), nullable=False),
        sa.Column('kind', sa.Text(), nullable=False),
        sa.Column('profile', sa.Text(), nullable=False),
        sa.Column('reader_fingerprint', sa.Text(), nullable=False),
        sa.Column('per_paper_limit_usd', sa.Numeric(), nullable=False),
        sa.Column('visit_sha256', sa.Text(), nullable=False),
        sa.Column('requested_by', sa.Text(), nullable=False),
        sa.Column('requested_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('status', sa.Text(), server_default=sa.text("'queued'"), nullable=False),
        sa.Column('worker', sa.Text(), nullable=True),
        sa.Column('claimed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('heartbeat_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('stop_requested_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('stop_requested_by', sa.Text(), nullable=True),
        sa.Column('ended_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('end_reason', sa.Text(), nullable=True),
        sa.Column('error', sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(['project_id'], ['project.id'], name=ck('fk_reading_job_project_id')),
        sa.PrimaryKeyConstraint('id', name=ck('pk_reading_job')),
        sa.CheckConstraint("paper_position >= 1", name=ck('ck_reading_job_paper_position')),
        sa.CheckConstraint(f"pdf_sha256 {SHA256}", name=ck('ck_reading_job_pdf_sha256')),
        sa.CheckConstraint(_in('kind', LIVE_READING_KINDS), name=ck('ck_reading_job_kind')),
        sa.CheckConstraint(f"profile {NAME_RX}", name=ck('ck_reading_job_profile')),
        sa.CheckConstraint(f"reader_fingerprint {SHA256}", name=ck('ck_reading_job_reader_fingerprint')),
        sa.CheckConstraint("per_paper_limit_usd > 0 AND per_paper_limit_usd < 'Infinity'",
                           name=ck('ck_reading_job_limit')),
        sa.CheckConstraint(f"visit_sha256 {SHA256}", name=ck('ck_reading_job_visit')),
        sa.CheckConstraint(_named('requested_by'), name=ck('ck_reading_job_requested_by')),
        sa.CheckConstraint(_in('status', JOB_STATUSES), name=ck('ck_reading_job_status')),
        # queued: not claimed; running, finished, failed: claimed; stopped: either (stopped before or after a claim)
        sa.CheckConstraint("(status = 'queued' AND claimed_at IS NULL AND worker IS NULL AND heartbeat_at IS NULL) "
                           "OR (status IN ('running', 'finished', 'failed') AND claimed_at IS NOT NULL "
                           "AND worker IS NOT NULL) "
                           "OR (status = 'stopped' AND (claimed_at IS NULL) = (worker IS NULL))",
                           name=ck('ck_reading_job_claim')),
        sa.CheckConstraint(_named('worker', nullable=True), name=ck('ck_reading_job_worker')),
        sa.CheckConstraint("(stop_requested_at IS NULL) = (stop_requested_by IS NULL)", name=ck('ck_reading_job_stop')),
        sa.CheckConstraint(_named('stop_requested_by', nullable=True), name=ck('ck_reading_job_stop_by')),
        sa.CheckConstraint(_end_rule(), name=ck('ck_reading_job_end')),
        sa.CheckConstraint(f"error IS NULL OR (status = 'failed' AND length(error) <= {TEXT_MAX})",
                           name=ck('ck_reading_job_error')),
    )
    op.create_index('ix_reading_job_project_id', 'reading_job', ['project_id'])
    op.create_index('ix_reading_job_open', 'reading_job', ['status'],
                    postgresql_where=sa.text("status IN ('queued', 'running')"))

    # --- reading: live kinds, tied to their job -------------------------------------------------------------------
    op.drop_constraint(ck('ck_reading_kind'), 'reading', type_='check')
    op.create_check_constraint(ck('ck_reading_kind'), 'reading', _in('kind', READING_KINDS))
    op.add_column('reading', sa.Column('job_id', sa.BigInteger(), nullable=True))
    op.create_foreign_key(ck('fk_reading_job_id'), 'reading', 'reading_job', ['job_id'], ['id'])
    op.create_unique_constraint(ck('uq_reading_job_id'), 'reading', ['job_id'])
    op.create_check_constraint(ck('ck_reading_job_tie'), 'reading', "(kind = 'imported') = (job_id IS NULL)")

    # --- reading_event --------------------------------------------------------------------------------------------
    op.create_table('reading_event',
        sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column('job_id', sa.BigInteger(), nullable=False),
        sa.Column('at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('kind', sa.Text(), nullable=False),
        sa.Column('stage', sa.Integer(), nullable=True),
        sa.Column('detail', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'"), nullable=False),
        sa.ForeignKeyConstraint(['job_id'], ['reading_job.id'], name=ck('fk_reading_event_job_id')),
        sa.PrimaryKeyConstraint('id', name=ck('pk_reading_event')),
        sa.CheckConstraint(_in('kind', EVENT_KINDS), name=ck('ck_reading_event_kind')),
        sa.CheckConstraint("stage IS NULL OR stage BETWEEN 1 AND 5", name=ck('ck_reading_event_stage')),
        # counts, stage numbers, figure identifiers and amounts only (the code's test checks the keys)
        sa.CheckConstraint("jsonb_typeof(detail) = 'object' AND length(detail::text) <= 2000",
                           name=ck('ck_reading_event_detail')),
    )
    op.create_index('ix_reading_event_job_id', 'reading_event', ['job_id', 'id'])

    # --- upload_removal -------------------------------------------------------------------------------------------
    op.create_table('upload_removal',
        sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column('project_id', sa.BigInteger(), nullable=False),
        sa.Column('removed_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('removed_by', sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(['project_id'], ['project.id'], name=ck('fk_upload_removal_project_id')),
        sa.PrimaryKeyConstraint('id', name=ck('pk_upload_removal')),
        sa.UniqueConstraint('project_id', name=ck('uq_upload_removal_project_id')),
        sa.CheckConstraint(_named('removed_by'), name=ck('ck_upload_removal_removed_by')),
    )

    # --- cap_value_seen -------------------------------------------------------------------------------------------
    op.create_table('cap_value_seen',
        sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column('name', sa.Text(), nullable=False),
        sa.Column('value', sa.Numeric(), nullable=False),
        sa.Column('service', sa.Text(), nullable=False),
        sa.Column('from_default', sa.Boolean(), nullable=False),
        sa.Column('seen_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id', name=ck('pk_cap_value_seen')),
        sa.CheckConstraint(_in('name', CAP_NAMES), name=ck('ck_cap_value_seen_name')),
        sa.CheckConstraint(_in('service', SERVICES), name=ck('ck_cap_value_seen_service')),
        sa.CheckConstraint("value > 0 AND value < 'Infinity'", name=ck('ck_cap_value_seen_value')),
        sa.CheckConstraint("name <> 'per_visit' OR value = trunc(value)", name=ck('ck_cap_value_seen_whole')),
    )
    op.create_index('ix_cap_value_seen_name', 'cap_value_seen', ['name', 'service', 'id'])

    # --- model_call: the link to a reading, the reader roles, item 4 ----------------------------------------------
    op.add_column('model_call', sa.Column('reading_job_id', sa.BigInteger(), nullable=True))
    op.add_column('model_call', sa.Column('error_detail', postgresql.JSONB(astext_type=sa.Text()), nullable=True))
    op.create_foreign_key(ck('fk_model_call_reading_job_id'), 'model_call', 'reading_job',
                          ['reading_job_id'], ['id'])
    op.create_index('ix_model_call_reading_job_id', 'model_call', ['reading_job_id'])
    op.drop_constraint(ck('ck_model_call_role'), 'model_call', type_='check')
    op.create_check_constraint(ck('ck_model_call_role'), 'model_call', _in('role', ROLES))
    op.drop_constraint(ck('ck_model_call_with_invocation'), 'model_call', type_='check')
    op.create_check_constraint(ck('ck_model_call_with_invocation'), 'model_call',
                               "(invocation_id IS NOT NULL) <> (reading_job_id IS NOT NULL)")
    op.create_check_constraint(ck('ck_model_call_reader_roles'), 'model_call',
                               "(reading_job_id IS NOT NULL) = (role IN ('reader', 'figure_reader'))")
    # item 4: the HTTP status, the provider's error type, at most 200 characters of its message; only on a failure
    op.create_check_constraint(ck('ck_model_call_error_detail'), 'model_call',
        "error_detail IS NULL OR (status = 'failed' AND jsonb_typeof(error_detail) = 'object' "
        "AND error_detail ?& array['http_status', 'error_type', 'message'] "
        "AND jsonb_typeof(error_detail->'http_status') = 'number' "
        "AND jsonb_typeof(error_detail->'error_type') = 'string' "
        "AND jsonb_typeof(error_detail->'message') = 'string' "
        f"AND length(error_detail->>'message') <= {ERROR_DETAIL_MAX} "
        "AND error_detail - 'http_status' - 'error_type' - 'message' = '{}'::jsonb)")
    op.execute(MODEL_CALL_INSERT_0012)
    op.execute(MODEL_CALL_UPDATE_0012)

    # --- functions and triggers -----------------------------------------------------------------------------------
    for f in FUNCTIONS:
        op.execute(f)
    op.execute("CREATE TRIGGER hc_reading_job_insert BEFORE INSERT ON reading_job "
               "FOR EACH ROW EXECUTE FUNCTION hc_reading_job_insert()")
    op.execute("CREATE TRIGGER hc_reading_job_update BEFORE UPDATE ON reading_job "
               "FOR EACH ROW EXECUTE FUNCTION hc_reading_job_update()")
    op.execute("CREATE TRIGGER hc_reading_job_no_delete BEFORE DELETE ON reading_job "
               "FOR EACH ROW EXECUTE FUNCTION hc_no_delete()")
    op.execute("CREATE TRIGGER hc_reading_job_no_truncate BEFORE TRUNCATE ON reading_job "
               "FOR EACH STATEMENT EXECUTE FUNCTION hc_no_delete()")
    op.execute("CREATE TRIGGER hc_reading_insert BEFORE INSERT ON reading "
               "FOR EACH ROW EXECUTE FUNCTION hc_reading_insert()")
    op.execute("CREATE TRIGGER hc_reading_event_insert BEFORE INSERT ON reading_event "
               "FOR EACH ROW EXECUTE FUNCTION hc_reading_event_insert()")
    op.execute("CREATE TRIGGER hc_uploaded_pdf_insert BEFORE INSERT ON uploaded_pdf "
               "FOR EACH ROW EXECUTE FUNCTION hc_uploaded_pdf_insert()")
    op.execute("CREATE TRIGGER hc_upload_removal_insert BEFORE INSERT ON upload_removal "
               "FOR EACH ROW EXECUTE FUNCTION hc_upload_removal_insert()")
    op.execute("CREATE TRIGGER hc_cap_value_seen_insert BEFORE INSERT ON cap_value_seen "
               "FOR EACH ROW EXECUTE FUNCTION hc_cap_value_seen_insert()")
    for t in NEW_APPEND_ONLY:
        op.execute(f"CREATE TRIGGER hc_{t}_append_only BEFORE UPDATE OR DELETE ON {t} "
                   f"FOR EACH ROW EXECUTE FUNCTION hc_append_only()")
        op.execute(f"CREATE TRIGGER hc_{t}_no_truncate BEFORE TRUNCATE ON {t} "
                   f"FOR EACH STATEMENT EXECUTE FUNCTION hc_append_only()")
    # The upload rows: updates and truncates refused as before; a delete only for a removed upload.
    for t in UPLOAD_ROW_TABLES_0011:
        op.execute(f"DROP TRIGGER hc_{t}_append_only ON {t}")
    for t in UPLOAD_ROW_TABLES:
        op.execute(f"CREATE TRIGGER hc_{t}_no_update BEFORE UPDATE ON {t} "
                   f"FOR EACH ROW EXECUTE FUNCTION hc_append_only()")
        op.execute(f"CREATE TRIGGER hc_{t}_delete_guard BEFORE DELETE ON {t} "
                   f"FOR EACH ROW EXECUTE FUNCTION hc_upload_delete_guard()")
    op.execute("CREATE TRIGGER hc_uploaded_pdf_no_truncate BEFORE TRUNCATE ON uploaded_pdf "
               "FOR EACH STATEMENT EXECUTE FUNCTION hc_append_only()")


def downgrade() -> None:
    changed = ["project", "project_paper", "reading", "reader_record", "reader_value", "model_call"] + NEW_TABLES
    op.execute("LOCK TABLE " + ", ".join(changed) + " IN ACCESS EXCLUSIVE MODE")
    checks = [f"EXISTS (SELECT 1 FROM {t})" for t in NEW_TABLES] + [
        "EXISTS (SELECT 1 FROM project WHERE kind <> 'example')",
        "EXISTS (SELECT 1 FROM project_paper WHERE uploaded_pdf_id IS NOT NULL)",
        "EXISTS (SELECT 1 FROM reading WHERE kind <> 'imported' OR job_id IS NOT NULL)",
        "EXISTS (SELECT 1 FROM model_call WHERE reading_job_id IS NOT NULL OR error_detail IS NOT NULL "
        "OR role IN ('reader', 'figure_reader'))"]
    op.execute("DO $$\nBEGIN\n    IF " + "\n       OR ".join(checks)
               + "\n    THEN\n        RAISE EXCEPTION 'migration 0012 holds data: downgrade refused';"
               + "\n    END IF;\nEND\n$$;")
    # triggers on the upload rows back to 0011's
    op.execute("DROP TRIGGER hc_uploaded_pdf_no_truncate ON uploaded_pdf")
    for t in UPLOAD_ROW_TABLES:
        op.execute(f"DROP TRIGGER hc_{t}_delete_guard ON {t}")
        op.execute(f"DROP TRIGGER hc_{t}_no_update ON {t}")
    for t in UPLOAD_ROW_TABLES_0011:
        op.execute(f"CREATE TRIGGER hc_{t}_append_only BEFORE UPDATE OR DELETE ON {t} "
                   f"FOR EACH ROW EXECUTE FUNCTION hc_append_only()")
    op.execute("DROP TRIGGER hc_reading_insert ON reading")
    # model_call back to 0011's (0010's text for the function)
    op.execute(MODEL_CALL_INSERT_0010)
    op.execute(MODEL_CALL_UPDATE_0005)
    op.drop_constraint(ck('ck_model_call_error_detail'), 'model_call', type_='check')
    op.drop_constraint(ck('ck_model_call_reader_roles'), 'model_call', type_='check')
    op.drop_constraint(ck('ck_model_call_with_invocation'), 'model_call', type_='check')
    op.create_check_constraint(ck('ck_model_call_with_invocation'), 'model_call', "invocation_id IS NOT NULL")
    op.drop_constraint(ck('ck_model_call_role'), 'model_call', type_='check')
    op.create_check_constraint(ck('ck_model_call_role'), 'model_call', _in('role', ROLES_0010))
    op.drop_index('ix_model_call_reading_job_id', table_name='model_call')
    op.drop_constraint(ck('fk_model_call_reading_job_id'), 'model_call', type_='foreignkey')
    op.drop_column('model_call', 'error_detail')
    op.drop_column('model_call', 'reading_job_id')
    # reading back to 0011's
    op.drop_constraint(ck('ck_reading_job_tie'), 'reading', type_='check')
    op.drop_constraint(ck('uq_reading_job_id'), 'reading', type_='unique')
    op.drop_constraint(ck('fk_reading_job_id'), 'reading', type_='foreignkey')
    op.drop_column('reading', 'job_id')
    op.drop_constraint(ck('ck_reading_kind'), 'reading', type_='check')
    op.create_check_constraint(ck('ck_reading_kind'), 'reading', _in('kind', READING_KINDS_0011))
    # project_paper back to 0011's
    op.drop_constraint(ck('ck_project_paper_one_source'), 'project_paper', type_='check')
    op.create_check_constraint(ck('ck_project_paper_one_source'), 'project_paper',
                               "(data_file IS NULL) <> (document_id IS NULL)")
    op.drop_constraint(ck('fk_project_paper_uploaded_pdf_id_project_id'), 'project_paper', type_='foreignkey')
    op.drop_column('project_paper', 'uploaded_pdf_id')
    # the new tables, then the new functions
    for t in reversed(NEW_TABLES):
        op.drop_table(t)
    for name in FUNCTION_NAMES:
        op.execute(f"DROP FUNCTION {name}()")
    # project back to 0011's
    op.drop_constraint(ck('ck_project_upload_shape'), 'project', type_='check')
    op.drop_constraint(ck('ck_project_example_shape'), 'project', type_='check')
    op.drop_constraint(ck('ck_project_one_test_source'), 'project', type_='check')
    op.create_check_constraint(ck('ck_project_one_test_source'), 'project', "(run_id IS NULL) <> (plan_key IS NULL)")
    op.drop_constraint(ck('ck_project_claim'), 'project', type_='check')
    op.create_check_constraint(ck('ck_project_claim'), 'project', _named('claim', most=500))
    op.drop_constraint(ck('ck_project_bundle_sha256'), 'project', type_='check')
    op.create_check_constraint(ck('ck_project_bundle_sha256'), 'project', f"bundle_sha256 {SHA256}")
    op.alter_column('project', 'claim', nullable=False)
    op.alter_column('project', 'bundle_sha256', nullable=False)
    op.drop_constraint(ck('ck_project_kind'), 'project', type_='check')
    op.create_check_constraint(ck('ck_project_kind'), 'project', _in('kind', PROJECT_KINDS_0011))
