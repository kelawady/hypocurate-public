"""Stage B merge 1: migration 0011 (owner, 2026-11-29; docs/sprint2/stage_b_merge1_plan.md, appendix A).

Projects are loaded as versions: a corrected load is version 2 replacing version 1, with a reason, and nothing is
updated or deleted. A paper is a PDF in one folder under data/papers/ or a stored document, never both. One imported
reading per paper; a value's stored form names its own field and tag; one used value per record and field; one
stored result per project, and a re-run says whether it matches. Every new table is append-only, and the downgrade
refuses while any of them holds a row."""
from __future__ import annotations

import json

import pytest
from alembic.script import ScriptDirectory
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, IntegrityError

from hypocurate.db import migrate
from hypocurate.db.engine import make_engine
from model_builder import World

M11 = ScriptDirectory(str(migrate.MIGRATIONS)).get_revision("0011").module
H = "a" * 64


@pytest.fixture
def w(db):
    return World(db)


def project(w, slug="spall-30", version=1, replaces=None, reason=None, plan_key="spall_strength_v2_1", run_id=None,
            plan_sha=H):
    return w.val("INSERT INTO project (slug, version, replaces_version, replace_reason, bundle_sha256, kind, title, "
                 "claim, profile, profile_sha256, run_id, plan_key, plan_sha256, plan_after_data, created_by) VALUES "
                 "(:s, :v, :r, :why, :h, 'example', 'Spall strength and strain rate in metals', "
                 "'Spall strength rises with strain rate.', 'spall_strength_v2_1', :h, :run, :pk, :ph, true, 'loader') "
                 "RETURNING id", s=slug, v=version, r=replaces, why=reason, h=H, run=run_id, pk=plan_key,
                 ph=plan_sha)


def paper(w, pid, position=1, label="Paper 1", data_file="data/papers/spall/Paper1.pdf", document_id=None):
    return w.val("INSERT INTO project_paper (project_id, position, label, data_file, document_id, pdf_sha256) "
                 "VALUES (:p, :pos, :l, :f, :d, :h) RETURNING id", p=pid, pos=position, l=label, f=data_file,
                 d=document_id, h=H)


def reading(w, pp, cost=0.5, source="Stage A ledger", info='{"non_ambient_tests": []}'):
    return w.val("INSERT INTO reading (project_paper_id, kind, reader, reader_sha256, profile, profile_sha256, "
                 "read_at, cost_usd, cost_source, source_sha256, paper_info, imported_by) VALUES (:pp, 'imported', "
                 "'reader version 2', :h, 'spall_strength_v2_1', :h, now(), :c, :cs, :h, CAST(:info AS jsonb), "
                 "'loader') RETURNING id", pp=pp, h=H, c=cost, cs=source, info=info)


def record(w, rid, position=0):
    return w.val("INSERT INTO reader_record (reading_id, position, label, possible_duplicate, seen_only_in_figures) "
                 "VALUES (:r, :p, 'Shot 1', false, '[]') RETURNING id", r=rid, p=position)


def value(w, rec, position=0, field="spall_strength", tag="stated", used=True, raw=None):
    raw = raw if raw is not None else {"field": field, "tag": tag, "text": "1.5"}
    return w.val("INSERT INTO reader_value (record_id, position, field, text, tag, status, used, raw) VALUES "
                 "(:r, :p, :f, '1.5', :t, 'usable', :u, CAST(:raw AS jsonb)) RETURNING id",
                 r=rec, p=position, f=field, t=tag, u=used, raw=json.dumps(raw))


def result(w, pid, kind="stored", matches=None):
    return w.val("INSERT INTO project_result (project_id, kind, computed_by, code_version, dataset_sha256, numbers, "
                 "matches_stored) VALUES (:p, :k, 'loader', 'abc1234', :h, '{\"k\": -0.037}', :m) RETURNING id",
                 p=pid, k=kind, h=H, m=matches)


def refused(fn, *args, **kw):
    with pytest.raises((IntegrityError, DBAPIError)):
        fn(*args, **kw)


# --- versions: a corrected load replaces the one before, without any update or delete ---------------------------------

def test_a_corrected_load_is_the_next_version_with_a_reason(w):
    project(w)
    project(w, version=2, replaces=1, reason="Paper 24's bulk speed corrected in the bundle")
    assert w.val("SELECT max(version) FROM project WHERE slug = 'spall-30'") == 2


@pytest.mark.parametrize("version, replaces, reason", [
    (2, 1, None),                    # a correction needs a reason
    (3, 1, "skips a version"),       # only the version just before can be replaced
    (1, None, "no reason on a first version"),
    (2, None, "a later version must name the one it replaces"),
])
def test_a_version_out_of_order_or_without_a_reason_is_refused(w, version, replaces, reason):
    project(w)
    project(w, version=2, replaces=1, reason="the first correction") if version == 3 else None
    refused(project, w, version=version, replaces=replaces, reason=reason)


def test_a_version_cannot_replace_one_that_was_never_loaded(w):
    refused(project, w, slug="never-loaded", version=2, replaces=1, reason="nothing to replace")


def test_a_slug_and_version_are_loaded_once(w):
    project(w)
    refused(project, w)


def test_a_project_tests_either_a_site_run_or_a_locked_offline_plan(w):
    refused(project, w, slug="neither", plan_key=None, plan_sha=None)
    refused(project, w, slug="plan-without-hash", plan_sha=None)


# --- papers ------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("path", ["data/papers/spall/Paper1.pdf", "data/papers/grain_size/Smith2020.pdf"])
def test_a_paper_may_be_a_pdf_in_any_one_folder_under_data_papers(w, path):
    paper(w, project(w), data_file=path)


@pytest.mark.parametrize("path", ["data/papers/spall/sub/Paper1.pdf", "data/papers/Paper1.pdf", "docs/Paper1.pdf",
                                  "data/papers/spall/Paper1.txt", "/data/papers/spall/Paper1.pdf"])
def test_a_paper_file_outside_one_folder_under_data_papers_is_refused(w, path):
    refused(paper, w, project(w), data_file=path)


def test_a_paper_is_a_file_or_a_document_never_neither(w):
    refused(paper, w, project(w), data_file=None, document_id=None)


# --- readings, records, values ------------------------------------------------------------------------------------

def test_one_imported_reading_per_paper_and_its_cost_names_its_source(w):
    pp = paper(w, project(w))
    reading(w, pp)
    refused(reading, w, pp)
    refused(reading, w, paper(w, w.val("SELECT id FROM project"), position=2, label="Paper 2",
                              data_file="data/papers/spall/Paper2.pdf"), source=None)


def test_a_cost_is_never_negative_and_a_cost_and_its_source_come_together(w):
    """The review of the merge 1 packet, point 4: the combinations of cost_usd and cost_source on an imported reading
    (ck_reading_cost, ck_reading_cost_pair; cost_usd and cost_source may be null, kind may not)."""
    project_id = project(w)
    pps = [paper(w, project_id, position=i, label=f"Paper {i}", data_file=f"data/papers/spall/Paper{i}.pdf")
           for i in range(1, 5)]
    reading(w, pps[0], cost=0.5, source="Stage A ledger")          # both: accepted
    reading(w, pps[1], cost=None, source=None)                      # neither: accepted
    refused(reading, w, pps[2], cost=-0.01)                         # negative
    refused(reading, w, pps[2], cost=None, source="Stage A ledger") # a source without a cost
    refused(reading, w, pps[3], cost=0.5, source=None)              # a cost without a source


@pytest.mark.parametrize("kind", ["first_read", "re_read"])
def test_only_an_imported_reading_stores_a_cost(w, kind):
    """Owner, 2026-11-29 (the condition on decision A for the cost test): reading.cost_usd is a copy of the Stage A
    ledger's cost for an imported reading. A live reading's cost is computed from its model_call rows and never stored
    a second time. Merge 2 widens the allowed kinds; done here first, the cost rule must still refuse.
    Merge 2 (0012): run on a database at 0011, where this check was written; 0012's own test of the same rule, with a
    live reading tied to its job, is in test_migrations_step0012.py."""
    migrate.downgrade(w.e, "0011")
    pp = paper(w, project(w))
    w.run_sql("ALTER TABLE reading DROP CONSTRAINT ck_reading_kind")   # what merge 2's 0012 does to add its kinds
    live = ("INSERT INTO reading (project_paper_id, kind, reader, reader_sha256, profile, profile_sha256, read_at, "
            "cost_usd, cost_source, source_sha256, paper_info, imported_by) VALUES (:pp, :k, 'reader version 2', :h, "
            "'spall_strength_v2_1', :h, now(), :c, :cs, :h, '{}', 'worker') RETURNING id")
    w.rejected(live, "ck_reading_cost_imported_only", pp=pp, k=kind, h=H, c=0.5, cs="model_call")
    w.val(live, pp=pp, k=kind, h=H, c=None, cs=None)                     # the same reading without a stored cost


def test_a_value_s_stored_form_names_its_own_field_and_tag(w):
    rec = record(w, reading(w, paper(w, project(w))))
    value(w, rec)
    refused(value, w, rec, position=1, field="strain_rate", raw={"field": "spall_strength", "tag": "stated"})
    refused(value, w, rec, position=2, tag="figure", used=False, raw={"field": "spall_strength", "tag": "stated"})


def test_one_used_value_per_record_and_field(w):
    rec = record(w, reading(w, paper(w, project(w))))
    value(w, rec, position=0)
    value(w, rec, position=1, used=False)                 # an alternate of the same field
    refused(value, w, rec, position=2)                    # a second used value of the field


@pytest.mark.parametrize("tag", ["printed", "guess", ""])
def test_a_value_tag_outside_version_2_s_tags_is_refused(w, tag):
    rec = record(w, reading(w, paper(w, project(w))))
    refused(value, w, rec, tag=tag, raw={"field": "spall_strength", "tag": tag})


# --- results -------------------------------------------------------------------------------------------------------

def test_one_stored_result_and_a_re_run_says_whether_it_matches(w):
    pid = project(w)
    result(w, pid)
    refused(result, w, pid)                                # a second stored result
    result(w, pid, kind="re_run", matches=True)
    refused(result, w, pid, kind="re_run", matches=None)   # a re-run must say whether it matched
    refused(result, w, pid, kind="stored", matches=True)


# --- append-only, and the downgrade ------------------------------------------------------------------------------

def stored_file(w, pid, content=b"paper,shot\nPaper 1,AGA1\n", name="records.csv", sha=None):
    import hashlib
    return w.val("INSERT INTO project_file (project_id, name, content, sha256, built_by, code_version) VALUES "
                 "(:p, :n, :c, :h, 'loader', 'abc1234') RETURNING id", p=pid, n=name, c=content,
                 h=sha or hashlib.sha256(content).hexdigest())


def fill(w):
    pid = project(w)
    rec = record(w, reading(w, paper(w, pid)))
    value(w, rec)
    result(w, pid)
    stored_file(w, pid)


def test_a_stored_file_is_one_per_name_named_from_the_list_and_its_hash_is_of_its_bytes(w):
    """Owner, 2026-11-29 (the second-model review of stop 3, finding 5): a version's records CSV is built once at load
    and stored; the database checks its name, its size and that its SHA-256 is of its own bytes."""
    pid = project(w)
    stored_file(w, pid)
    refused(stored_file, w, pid)                                   # one file of each name per version
    refused(stored_file, w, pid, name="workbook.xlsx")             # only the listed names
    refused(stored_file, w, project(w, slug="other-one"), sha="b" * 64)   # a hash that is not of the bytes
    refused(stored_file, w, project(w, slug="third-one"), content=b"")    # never empty


def test_a_stored_file_is_at_most_the_size_limit(w):
    """ck_project_file_content: at most PROJECT_FILE_MAX_BYTES (20 MB); the limit itself is accepted."""
    big = M11.PROJECT_FILE_MAX_BYTES
    stored_file(w, project(w, slug="at-the-limit"), content=b"x" * big)
    refused(stored_file, w, project(w, slug="over-the-limit"), content=b"x" * (big + 1))


@pytest.mark.parametrize("table", M11.APPEND_ONLY)
@pytest.mark.parametrize("statement", ["UPDATE {t} SET id = id", "DELETE FROM {t}", "TRUNCATE {t} CASCADE"])
def test_every_new_table_is_append_only(w, table, statement):
    """Refused by the append-only trigger itself, not by a foreign key that happens to stop a delete."""
    fill(w)
    with pytest.raises(DBAPIError, match="is append-only"):
        w.run_sql(statement.format(t=table))


def test_the_downgrade_refuses_while_any_new_table_holds_a_row(migrated_database):
    engine = make_engine(migrated_database)
    try:
        fill(World(engine))
        with pytest.raises(Exception, match="0011 holds data"):
            migrate.downgrade(engine, "0010")
        # nothing changed: still at the head (0011 in merge 1; 0012 from merge 2, whose downgrade, in the same one
        # transaction, is rolled back with 0011's refusal)
        assert migrate.current_revision(engine) == migrate.head_revision()
    finally:
        engine.dispose()


def test_a_reading_holds_its_paper_level_facts_as_an_object(w):
    """Correction A (owner, 2026-11-29): the offline test reads them; without them a re-run is not the stored test."""
    pp = paper(w, project(w))
    refused(reading, w, pp, info='["not an object"]')
    reading(w, pp, info='{"non_ambient_tests": ["Shot 4 at 873 K"], "quote": "heated to 873 K"}')


@pytest.mark.parametrize("column, value", [("year", 1850), ("year", 2200), ("doi", "doi:10.1000/x"),
                                           ("doi", "10.1/short"), ("title", "  "), ("first_author", "")])
def test_a_paper_s_title_author_year_journal_and_doi_are_checked(w, column, value):
    pp = paper(w, project(w))
    refused(w.run_sql, f"INSERT INTO project_paper (project_id, position, label, data_file, pdf_sha256, {column}) "
                       f"SELECT project_id, 2, 'Paper 2', 'data/papers/spall/Paper2.pdf', pdf_sha256, :v "
                       f"FROM project_paper WHERE id = :pp", v=value, pp=pp)


def test_a_paper_may_carry_its_title_author_year_journal_and_doi(w):
    pid = project(w)
    w.run_sql("INSERT INTO project_paper (project_id, position, label, data_file, pdf_sha256, title, first_author, year, "
              "journal, doi) VALUES (:p, 1, 'Paper 1', 'data/papers/spall/Paper1.pdf', :h, 'Plastic flow in shock-loaded "
              "silver', 'Zaretsky', 2011, 'Journal of Applied Physics', '10.1063/1.3642989')", p=pid, h=H)
