"""The example loader (Stage B merge 1, step 3; owner, 2026-11-29): all or nothing, hash-checked, versioned.

A bundle loads only with its own SHA-256 and only if its files match their listed hashes; every example in it loads
in one transaction or none does; a corrected example loads as the next version with a reason, and the version before
stays as it was; what an example names (profile, plan, paper file, document, run) is checked against this database and
this code before anything is written."""
from __future__ import annotations

import copy
import io
import json
import zipfile

import pytest
from sqlalchemy import text

from hypocurate import profiles as P
from hypocurate.offline import plan as PL
from hypocurate.projects import bundle as B
from hypocurate.db import migrate as _migrate

HEAD = _migrate.head_revision()   # a bundle records the schema of the database it is loaded into (merge 2: 0012)

PROFILE = "spall_strength_v2_1"
PAPER = "data/papers/spall/Paper1.pdf"
PAPER_SHA = json.loads(B.PAPER_MANIFEST.read_text())["papers"][PAPER]["sha256"]
H = "b" * 64


def example(slug="spall-test", version=1, reason=None, **change):
    prof = P.load(PROFILE)
    e = {"slug": slug, "version": version, "replace_reason": reason, "title": "Spall strength and strain rate in metals",
         "claim": "Spall strength rises with strain rate.", "profile": PROFILE, "profile_sha256": P.fingerprint(prof),
         "test": {"plan_key": PROFILE, "plan_sha256": PL.fingerprint(PL.load(PROFILE, prof))},
         "plan_after_data": True,
         "papers": [{"position": 1, "label": "Paper 1", "data_file": PAPER, "pdf_sha256": PAPER_SHA, "pages": 7,
                     "material": "silver",
                     "reading": {"reader": "reader version 2", "reader_sha256": H, "profile": PROFILE,
                                 "profile_sha256": P.fingerprint(prof), "read_at": "2026-11-28T15:00:00+00:00",
                                 "cost_usd": 1.31, "cost_source": "Stage A ledger", "source_sha256": H,
                                 "paper_info": {"non_ambient_tests": []},
                                 "records": [{"position": 0, "label": "AGA1", "possible_duplicate": False,
                                              "seen_only_in_figures": [],
                                              "values": [{"position": 0, "used": True,
                                                          "raw": {"field": "spall_strength", "text": "0.97",
                                                                  "unit": "GPa", "value": 0.97, "tag": "figure",
                                                                  "labels": ["derived"], "status": "usable",
                                                                  "page": None, "location": "derived",
                                                                  "quote": None, "figure": None}},
                                                         {"position": 1, "used": False,
                                                          "raw": {"field": "spall_strength", "text": "1.1",
                                                                  "unit": "GPa", "value": 1.1, "tag": "stated",
                                                                  "labels": [], "status": "alternate",
                                                                  "quote": "1.1 GPa", "page": 4,
                                                                  "location": "Table 1", "figure": None}}]}]}}],
         "result": {"dataset_sha256": H, "numbers": {"primary": {"k": -0.037}}}}
    e.update(change)
    return e


def bundle(*examples, schema=HEAD):
    content = B.make(list(examples), schema)
    return content, B.sha256(content)


def count(db, table):
    with db.connect() as c:
        return c.execute(text(f"SELECT count(*) FROM {table}")).scalar()


def test_an_example_loads_with_its_papers_reading_records_values_and_result(db):
    content, sha = bundle(example())
    report = B.load(db, content, sha, by="loader test")
    e = report["examples"][0]
    assert (e["papers"], e["readings"], e["records"], e["values"]) == (1, 1, 1, 2)
    with db.connect() as c:
        v = c.execute(text("SELECT field, value, tag, labels, used, raw FROM reader_value ORDER BY position")).all()
        p = c.execute(text("SELECT version, replaces_version, plan_after_data, bundle_sha256 FROM project")).one()
    assert v[0].field == "spall_strength" and v[0].value == 0.97 and v[0].labels == ["derived"] and v[0].used
    assert v[1].raw["quote"] == "1.1 GPa" and not v[1].used
    assert tuple(p) == (1, None, True, sha)


def test_a_bundle_with_another_sha256_is_refused_and_nothing_is_written(db):
    content, _ = bundle(example())
    with pytest.raises(B.BundleRefused, match="SHA-256"):
        B.load(db, content, "0" * 64, by="loader test")
    assert count(db, "project") == 0


def test_a_file_that_does_not_match_its_listed_hash_is_refused(db):
    content, _ = bundle(example())
    src = zipfile.ZipFile(io.BytesIO(content))
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name in src.namelist():
            data = src.read(name)
            z.writestr(name, data.replace(b"0.97", b"0.98") if name != "manifest.json" else data)
    tampered = buf.getvalue()
    with pytest.raises(B.BundleRefused, match="does not match"):
        B.load(db, tampered, B.sha256(tampered), by="loader test")
    assert count(db, "project") == 0


def test_all_or_nothing_a_bad_second_example_leaves_nothing_of_the_first(db):
    bad = example(slug="spall-bad")
    bad["papers"][0]["pdf_sha256"] = H                      # not the listed paper
    content, sha = bundle(example(), bad)
    with pytest.raises(B.BundleRefused, match="not the listed paper"):
        B.load(db, content, sha, by="loader test")
    for table in ("project", "project_paper", "reading", "reader_record", "reader_value", "project_result"):
        assert count(db, table) == 0, table


def test_a_corrected_example_loads_as_version_2_and_version_1_stays(db):
    B.load(db, *bundle(example()), by="loader test")
    fixed = example(version=2, reason="value 0.97 corrected to 0.98 in the reading")
    fixed["papers"][0]["reading"]["records"][0]["values"][0]["raw"]["value"] = 0.98
    B.load(db, *bundle(fixed), by="loader test")
    with db.connect() as c:
        rows = c.execute(text("SELECT p.version, p.replaces_version, p.replace_reason, v.value FROM project p "
                              "JOIN project_paper pp ON pp.project_id = p.id JOIN reading r ON r.project_paper_id = pp.id "
                              "JOIN reader_record rr ON rr.reading_id = r.id JOIN reader_value v ON v.record_id = rr.id "
                              "WHERE v.used ORDER BY p.version")).all()
    assert [(r.version, r.replaces_version, r.value) for r in rows] == [(1, None, 0.97), (2, 1, 0.98)]
    assert rows[1].replace_reason.startswith("value 0.97 corrected")


@pytest.mark.parametrize("version, reason, match", [(2, "skips nothing", "does not follow"),
                                                    (1, None, "does not follow")])
def test_a_version_that_does_not_follow_the_latest_is_refused(db, version, reason, match):
    B.load(db, *bundle(example()), by="loader test")
    with pytest.raises(B.BundleRefused, match=match):
        B.load(db, *bundle(example(version=version if version == 1 else 3, reason=reason)), by="loader test")


def test_a_correction_without_a_reason_is_refused(db):
    B.load(db, *bundle(example()), by="loader test")
    with pytest.raises(B.BundleRefused, match="needs its reason"):
        B.load(db, *bundle(example(version=2, reason="  ")), by="loader test")


def test_a_profile_or_plan_this_code_does_not_hold_is_refused(db):
    with pytest.raises(B.BundleRefused, match="profile"):
        B.load(db, *bundle(example(profile_sha256=H)), by="loader test")
    e = example()
    e["test"]["plan_sha256"] = H
    with pytest.raises(B.BundleRefused, match="locked plan"):
        B.load(db, *bundle(e), by="loader test")


def test_a_run_or_document_that_is_not_in_this_database_is_refused(db):
    with pytest.raises(B.BundleRefused, match="no completed run"):
        B.load(db, *bundle(example(test={"run_freeze_fingerprint": H})), by="loader test")
    e = example()
    e["papers"][0] = {**e["papers"][0], "data_file": None, "pdf_sha256": H, "reading": None}
    with pytest.raises(B.BundleRefused, match="no stored document"):
        B.load(db, *bundle(e), by="loader test")


def test_a_bundle_for_another_schema_is_refused(db):
    with pytest.raises(B.BundleRefused, match="schema"):
        B.load(db, *bundle(example(), schema="0010"), by="loader test")


def test_the_stored_records_csv_equals_a_fresh_build_and_a_change_is_found(db):
    """The rehearsal's check (owner, 2026-11-29; the second-model review of stop 3, finding 5)."""
    B.load(db, *bundle(example()), by="loader test")
    report = B.check_stored_files(db)
    assert [(r["slug"], r["stored"], r["equal"], r["equal_after_first_line"]) for r in report] == \
           [("spall-test", True, True, True)]
    with db.begin() as conn:                  # this test's own database: a later change to the records under it
        conn.execute(text("ALTER TABLE reader_record DISABLE TRIGGER hc_reader_record_no_update"))   # 0012: the update trigger
        conn.execute(text("UPDATE reader_record SET label = 'changed'"))
    assert [r["equal"] for r in B.check_stored_files(db)] == [False]


def test_the_examples_commands_ask_for_the_database_address_at_a_hidden_prompt(migrated_database, monkeypatch, capsys):
    """Owner, 2026-11-29 (the live load): with DATABASE_URL not set, `hypocurate examples ...` asks for the address with
    getpass (nothing echoed) and keeps it out of the environment; with DATABASE_URL set, it does not ask."""
    import getpass
    import os
    from hypocurate import cli
    asked = []
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setattr(getpass, "getpass", lambda prompt="": asked.append(prompt) or migrated_database)
    assert cli.main(["examples", "check-files"]) == 1          # an empty database: no stored files, so not all equal
    assert asked == [cli.DATABASE_PROMPT] and "DATABASE_URL" not in os.environ
    out = capsys.readouterr()
    assert migrated_database not in out.out + out.err
    monkeypatch.setenv("DATABASE_URL", migrated_database)
    asked.clear()
    cli.main(["examples", "check-files"])
    assert asked == []


def test_an_unreachable_database_is_one_plain_message_without_the_password(monkeypatch, capsys):
    """What the owner sees if Render does not allow the address the load runs from: one line, nothing written, and
    the address's password never printed."""
    from hypocurate import cli
    monkeypatch.setenv("DATABASE_URL", "postgresql://someone:planted-pw-7319@127.0.0.1:1/none")
    assert cli.main(["examples", "check-files"]) == 2
    out = capsys.readouterr()
    text_ = out.out + out.err
    assert text_.startswith("could not reach the database, nothing written: ") and "planted-pw-7319" not in text_
    assert "Traceback" not in text_
