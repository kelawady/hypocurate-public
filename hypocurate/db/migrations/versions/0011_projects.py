"""Stage B merge 1: projects, imported readings and their values, project results (owner, 2026-11-29).

Merge 1 only (decision 7): example projects, each loaded as a version (a corrected load is a new version that replaces
the one before; nothing is updated or deleted); readings imported from reader version 2's offline reads; the stored
result and its re-runs. Live readings, uploads, the caps' history and model_call's link to a reading are migration
0012 (merge 2). All seven tables are append-only (hc_append_only, migration 0001). The downgrade refuses while any of
them holds a row.

Revision ID: 0011
Revises: 0010
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '0011'
down_revision = '0010'
branch_labels = None
depends_on = None

NAME_MAX = 200
TEXT_MAX = 2000
SHA256 = "~ '^[0-9a-f]{64}$'"
NAME_RX = "~ '^[a-z][a-z0-9_]{1,62}$'"
PROJECT_KINDS = ("example",)                      # merge 2 adds the uploaded paper (0012)
READING_KINDS = ("imported",)                     # merge 2 adds first reads and re-reads (0012)
RESULT_KINDS = ("stored", "re_run")
PROJECT_FILE_NAMES = ("records.csv",)            # built once when a version is loaded (owner, 2026-11-29)
PROJECT_FILE_MAX_BYTES = 20 * 1024 * 1024
VALUE_TAGS = ("stated", "calculated", "figure", "figure_by_eye", "reference", "assumed")
VALUE_STATUSES = ("usable", "alternate", "not_readable", "unknown_field", "tag_not_allowed", "not_carried")
APPEND_ONLY = ["project", "project_paper", "reading", "reader_record", "reader_value", "project_result", "project_file"]


def ck(name: str) -> str:
    return op.f(name)


def _in(column: str, values) -> str:
    return f"{column} IN (" + ", ".join(f"'{v}'" for v in values) + ")"


def _named(column: str, nullable: bool = False, most: int = NAME_MAX) -> str:
    rule = f"({column} = btrim({column}) AND length({column}) BETWEEN 1 AND {most})"
    return f"{column} IS NULL OR {rule}" if nullable else rule


def upgrade() -> None:
    op.create_table('project',
        sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column('slug', sa.Text(), nullable=False),
        sa.Column('version', sa.Integer(), nullable=False),
        sa.Column('replaces_version', sa.Integer(), nullable=True),
        sa.Column('replace_reason', sa.Text(), nullable=True),
        sa.Column('bundle_sha256', sa.Text(), nullable=False),
        sa.Column('kind', sa.Text(), nullable=False),
        sa.Column('title', sa.Text(), nullable=False),
        sa.Column('claim', sa.Text(), nullable=False),
        sa.Column('profile', sa.Text(), nullable=False),
        sa.Column('profile_sha256', sa.Text(), nullable=False),
        sa.Column('run_id', sa.BigInteger(), nullable=True),
        sa.Column('plan_key', sa.Text(), nullable=True),
        sa.Column('plan_sha256', sa.Text(), nullable=True),
        sa.Column('plan_after_data', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('created_by', sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(['run_id'], ['run.id'], name=ck('fk_project_run_id')),
        sa.ForeignKeyConstraint(['slug', 'replaces_version'], ['project.slug', 'project.version'],
                                name=ck('fk_project_slug_replaces_version')),
        sa.PrimaryKeyConstraint('id', name=ck('pk_project')),
        sa.UniqueConstraint('slug', 'version', name=ck('uq_project_slug_version')),
        sa.CheckConstraint("slug ~ '^[a-z0-9][a-z0-9-]{2,59}$'", name=ck('ck_project_slug')),
        sa.CheckConstraint("version >= 1", name=ck('ck_project_version')),
        sa.CheckConstraint("(version = 1 AND replaces_version IS NULL AND replace_reason IS NULL) "
                           "OR (version > 1 AND replaces_version IS NOT NULL AND replaces_version = version - 1 "
                           "AND replace_reason IS NOT NULL)",
                           name=ck('ck_project_replaces')),
        sa.CheckConstraint(_named('replace_reason', nullable=True, most=500), name=ck('ck_project_replace_reason')),
        sa.CheckConstraint(f"bundle_sha256 {SHA256}", name=ck('ck_project_bundle_sha256')),
        sa.CheckConstraint(_in('kind', PROJECT_KINDS), name=ck('ck_project_kind')),
        sa.CheckConstraint(_named('title'), name=ck('ck_project_title')),
        sa.CheckConstraint(_named('claim', most=500), name=ck('ck_project_claim')),
        sa.CheckConstraint(f"profile {NAME_RX}", name=ck('ck_project_profile')),
        sa.CheckConstraint(f"profile_sha256 {SHA256}", name=ck('ck_project_profile_sha256')),
        sa.CheckConstraint(f"plan_key IS NULL OR plan_key {NAME_RX}", name=ck('ck_project_plan_key')),
        sa.CheckConstraint(f"plan_sha256 IS NULL OR plan_sha256 {SHA256}", name=ck('ck_project_plan_sha256')),
        sa.CheckConstraint("(run_id IS NULL) <> (plan_key IS NULL)", name=ck('ck_project_one_test_source')),
        sa.CheckConstraint("(plan_key IS NULL) = (plan_sha256 IS NULL)", name=ck('ck_project_plan_pair')),
        sa.CheckConstraint(_named('created_by'), name=ck('ck_project_created_by')),
    )
    op.create_table('project_paper',
        sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column('project_id', sa.BigInteger(), nullable=False),
        sa.Column('position', sa.Integer(), nullable=False),
        sa.Column('label', sa.Text(), nullable=False),
        sa.Column('data_file', sa.Text(), nullable=True),
        sa.Column('document_id', sa.BigInteger(), nullable=True),
        sa.Column('pdf_sha256', sa.Text(), nullable=False),
        sa.Column('pages', sa.Integer(), nullable=True),
        sa.Column('material', sa.Text(), nullable=True),
        sa.Column('title', sa.Text(), nullable=True),
        sa.Column('first_author', sa.Text(), nullable=True),
        sa.Column('year', sa.Integer(), nullable=True),
        sa.Column('journal', sa.Text(), nullable=True),
        sa.Column('doi', sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(['project_id'], ['project.id'], name=ck('fk_project_paper_project_id')),
        sa.ForeignKeyConstraint(['document_id'], ['document.id'], name=ck('fk_project_paper_document_id')),
        sa.PrimaryKeyConstraint('id', name=ck('pk_project_paper')),
        sa.UniqueConstraint('project_id', 'position', name=ck('uq_project_paper_project_id_position')),
        sa.UniqueConstraint('project_id', 'label', name=ck('uq_project_paper_project_id_label')),
        sa.CheckConstraint("position >= 1", name=ck('ck_project_paper_position')),
        sa.CheckConstraint(_named('label'), name=ck('ck_project_paper_label')),
        sa.CheckConstraint("data_file IS NULL OR data_file ~ '^data/papers/[a-z0-9_-]+/[^/]+[.]pdf$'",
                           name=ck('ck_project_paper_data_file')),
        sa.CheckConstraint("(data_file IS NULL) <> (document_id IS NULL)", name=ck('ck_project_paper_one_source')),
        sa.CheckConstraint(f"pdf_sha256 {SHA256}", name=ck('ck_project_paper_pdf_sha256')),
        sa.CheckConstraint("pages IS NULL OR pages >= 1", name=ck('ck_project_paper_pages')),
        sa.CheckConstraint(_named('material', nullable=True), name=ck('ck_project_paper_material')),
        sa.CheckConstraint(_named('title', nullable=True, most=500), name=ck('ck_project_paper_title')),
        sa.CheckConstraint(_named('first_author', nullable=True), name=ck('ck_project_paper_first_author')),
        sa.CheckConstraint("year IS NULL OR year BETWEEN 1900 AND 2100", name=ck('ck_project_paper_year')),
        sa.CheckConstraint(_named('journal', nullable=True), name=ck('ck_project_paper_journal')),
        sa.CheckConstraint("doi IS NULL OR doi ~ '^10[.][0-9]{4,9}/\\S+$'", name=ck('ck_project_paper_doi')),
    )
    op.create_table('reading',
        sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column('project_paper_id', sa.BigInteger(), nullable=False),
        sa.Column('kind', sa.Text(), nullable=False),
        sa.Column('reader', sa.Text(), nullable=False),
        sa.Column('reader_sha256', sa.Text(), nullable=False),
        sa.Column('profile', sa.Text(), nullable=False),
        sa.Column('profile_sha256', sa.Text(), nullable=False),
        sa.Column('read_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('cost_usd', sa.Numeric(10, 6), nullable=True),
        sa.Column('cost_source', sa.Text(), nullable=True),
        sa.Column('source_sha256', sa.Text(), nullable=False),
        sa.Column('paper_info', postgresql.JSONB(astext_type=sa.Text()), nullable=False),   # the reading's paper-level facts
        sa.Column('imported_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('imported_by', sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(['project_paper_id'], ['project_paper.id'], name=ck('fk_reading_project_paper_id')),
        sa.PrimaryKeyConstraint('id', name=ck('pk_reading')),
        sa.CheckConstraint(_in('kind', READING_KINDS), name=ck('ck_reading_kind')),
        sa.CheckConstraint(_named('reader'), name=ck('ck_reading_reader')),
        sa.CheckConstraint(f"reader_sha256 {SHA256}", name=ck('ck_reading_reader_sha256')),
        sa.CheckConstraint(f"profile {NAME_RX}", name=ck('ck_reading_profile')),
        sa.CheckConstraint(f"profile_sha256 {SHA256}", name=ck('ck_reading_profile_sha256')),
        sa.CheckConstraint("cost_usd IS NULL OR cost_usd >= 0", name=ck('ck_reading_cost')),
        sa.CheckConstraint("(cost_usd IS NULL) = (cost_source IS NULL)", name=ck('ck_reading_cost_pair')),
        # Owner, 2026-11-29: a stored cost is a copy of the Stage A ledger's, for an imported reading only. A live
        # reading's cost is computed from its model_call rows and never stored a second time.
        sa.CheckConstraint("cost_usd IS NULL OR kind = 'imported'", name=ck('ck_reading_cost_imported_only')),
        sa.CheckConstraint(_named('cost_source', nullable=True), name=ck('ck_reading_cost_source')),
        sa.CheckConstraint(f"source_sha256 {SHA256}", name=ck('ck_reading_source_sha256')),
        sa.CheckConstraint("jsonb_typeof(paper_info) = 'object'", name=ck('ck_reading_paper_info')),
        sa.CheckConstraint(_named('imported_by'), name=ck('ck_reading_imported_by')),
    )
    op.create_index('ix_reading_project_paper_id', 'reading', ['project_paper_id'])
    op.create_index('uq_reading_one_import', 'reading', ['project_paper_id'], unique=True,
                    postgresql_where=sa.text("kind = 'imported'"))
    op.create_table('reader_record',
        sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column('reading_id', sa.BigInteger(), nullable=False),
        sa.Column('position', sa.Integer(), nullable=False),
        sa.Column('label', sa.Text(), nullable=False),
        sa.Column('possible_duplicate', sa.Boolean(), nullable=False),
        sa.Column('seen_only_in_figures', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.ForeignKeyConstraint(['reading_id'], ['reading.id'], name=ck('fk_reader_record_reading_id')),
        sa.PrimaryKeyConstraint('id', name=ck('pk_reader_record')),
        sa.UniqueConstraint('reading_id', 'position', name=ck('uq_reader_record_reading_id_position')),
        sa.CheckConstraint("position >= 0", name=ck('ck_reader_record_position')),
        sa.CheckConstraint(_named('label', most=500), name=ck('ck_reader_record_label')),
        sa.CheckConstraint("jsonb_typeof(seen_only_in_figures) = 'array'", name=ck('ck_reader_record_seen_only')),
    )
    op.create_table('reader_value',
        sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column('record_id', sa.BigInteger(), nullable=False),
        sa.Column('position', sa.Integer(), nullable=False),
        sa.Column('field', sa.Text(), nullable=False),
        sa.Column('text', sa.Text(), nullable=False),
        sa.Column('unit', sa.Text(), nullable=True),
        sa.Column('value', sa.Double(), nullable=True),
        sa.Column('low', sa.Double(), nullable=True),
        sa.Column('high', sa.Double(), nullable=True),
        sa.Column('tag', sa.Text(), nullable=False),
        sa.Column('labels', postgresql.ARRAY(sa.Text()), server_default=sa.text("'{}'"), nullable=False),
        sa.Column('status', sa.Text(), nullable=False),
        sa.Column('page', sa.Integer(), nullable=True),
        sa.Column('location', sa.Text(), nullable=True),
        sa.Column('quote', sa.Text(), nullable=True),
        sa.Column('figure', sa.Text(), nullable=True),
        sa.Column('formula', sa.Text(), nullable=True),
        sa.Column('used', sa.Boolean(), nullable=False),
        sa.Column('raw', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.ForeignKeyConstraint(['record_id'], ['reader_record.id'], name=ck('fk_reader_value_record_id')),
        sa.PrimaryKeyConstraint('id', name=ck('pk_reader_value')),
        sa.UniqueConstraint('record_id', 'position', name=ck('uq_reader_value_record_id_position')),
        sa.CheckConstraint("position >= 0", name=ck('ck_reader_value_position')),
        sa.CheckConstraint("field ~ '^[a-z][a-z0-9_]{0,62}$'", name=ck('ck_reader_value_field')),
        sa.CheckConstraint(f"length(text) <= {TEXT_MAX}", name=ck('ck_reader_value_text')),
        sa.CheckConstraint(_in('tag', VALUE_TAGS), name=ck('ck_reader_value_tag')),
        sa.CheckConstraint(_in('status', VALUE_STATUSES), name=ck('ck_reader_value_status')),
        sa.CheckConstraint("page IS NULL OR page >= 1", name=ck('ck_reader_value_page')),
        sa.CheckConstraint(f"location IS NULL OR length(location) <= {TEXT_MAX}", name=ck('ck_reader_value_location')),
        sa.CheckConstraint(f"quote IS NULL OR length(quote) <= {TEXT_MAX}", name=ck('ck_reader_value_quote')),
        sa.CheckConstraint("jsonb_typeof(raw) = 'object' AND raw->>'field' = field AND raw->>'tag' = tag",
                           name=ck('ck_reader_value_raw')),
    )
    op.create_index('uq_reader_value_one_used', 'reader_value', ['record_id', 'field'], unique=True,
                    postgresql_where=sa.text('used'))
    op.create_table('project_result',
        sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column('project_id', sa.BigInteger(), nullable=False),
        sa.Column('kind', sa.Text(), nullable=False),
        sa.Column('computed_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('computed_by', sa.Text(), nullable=False),
        sa.Column('code_version', sa.Text(), nullable=False),
        sa.Column('dataset_sha256', sa.Text(), nullable=False),
        sa.Column('numbers', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('matches_stored', sa.Boolean(), nullable=True),
        sa.ForeignKeyConstraint(['project_id'], ['project.id'], name=ck('fk_project_result_project_id')),
        sa.PrimaryKeyConstraint('id', name=ck('pk_project_result')),
        sa.CheckConstraint(_in('kind', RESULT_KINDS), name=ck('ck_project_result_kind')),
        sa.CheckConstraint(_named('computed_by'), name=ck('ck_project_result_computed_by')),
        sa.CheckConstraint(_named('code_version'), name=ck('ck_project_result_code_version')),
        sa.CheckConstraint(f"dataset_sha256 {SHA256}", name=ck('ck_project_result_dataset_sha256')),
        sa.CheckConstraint("jsonb_typeof(numbers) = 'object'", name=ck('ck_project_result_numbers')),
        sa.CheckConstraint("(kind = 'stored') = (matches_stored IS NULL)", name=ck('ck_project_result_matches')),
    )
    op.create_index('ix_project_result_project_id', 'project_result', ['project_id'])
    op.create_index('uq_project_result_one_stored', 'project_result', ['project_id'], unique=True,
                    postgresql_where=sa.text("kind = 'stored'"))
    op.create_table('project_file',
        sa.Column('id', sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column('project_id', sa.BigInteger(), nullable=False),
        sa.Column('name', sa.Text(), nullable=False),
        sa.Column('content', sa.LargeBinary(), nullable=False),
        sa.Column('sha256', sa.Text(), nullable=False),
        sa.Column('built_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('built_by', sa.Text(), nullable=False),
        sa.Column('code_version', sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(['project_id'], ['project.id'], name=ck('fk_project_file_project_id')),
        sa.PrimaryKeyConstraint('id', name=ck('pk_project_file')),
        sa.UniqueConstraint('project_id', 'name', name=ck('uq_project_file_project_id_name')),
        sa.CheckConstraint(_in('name', PROJECT_FILE_NAMES), name=ck('ck_project_file_name')),
        sa.CheckConstraint(f"octet_length(content) BETWEEN 1 AND {PROJECT_FILE_MAX_BYTES}",
                           name=ck('ck_project_file_content')),
        sa.CheckConstraint("sha256 = encode(sha256(content), 'hex')", name=ck('ck_project_file_sha256')),
        sa.CheckConstraint(_named('built_by'), name=ck('ck_project_file_built_by')),
        sa.CheckConstraint(_named('code_version'), name=ck('ck_project_file_code_version')),
    )
    op.create_index('ix_project_file_project_id', 'project_file', ['project_id'])
    for t in APPEND_ONLY:
        op.execute(f"CREATE TRIGGER hc_{t}_append_only BEFORE UPDATE OR DELETE ON {t} "
                   f"FOR EACH ROW EXECUTE FUNCTION hc_append_only()")
        op.execute(f"CREATE TRIGGER hc_{t}_no_truncate BEFORE TRUNCATE ON {t} "
                   f"FOR EACH STATEMENT EXECUTE FUNCTION hc_append_only()")


def downgrade() -> None:
    # Refuses once any of the seven tables holds a row: stored examples are never dropped by a downgrade.
    op.execute("DO $$\nBEGIN\n    IF " + "\n       OR ".join(f"EXISTS (SELECT 1 FROM {t})" for t in APPEND_ONLY)
               + "\n    THEN\n        RAISE EXCEPTION 'migration 0011 holds data: downgrade refused';"
               + "\n    END IF;\nEND\n$$;")
    for t in reversed(APPEND_ONLY):
        op.drop_table(t)
