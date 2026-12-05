"""The spall example's bundle for graders (public repository, owner 2026-12-04, decisions D1 and D2).

`demo/spall_example_v1.zip` holds one file, the spall example exactly as loaded on the live site (the same bytes as in
the live bundle; only its manifest is new, at this code's schema). The README gives its SHA-256. Graders load it with
`hypocurate examples load-bundle` and press "Re-run the test", which must match the stored result exactly; this test
does the same on a fresh database, with no model call."""
from __future__ import annotations

import hashlib
import json
import zipfile
from pathlib import Path

from sqlalchemy import text

from hypocurate.db.engine import make_engine
from hypocurate.projects import bundle as B
from hypocurate.projects import results as PR
from hypocurate.projects import view as PV

ROOT = Path(__file__).resolve().parent.parent
DEMO = ROOT / "demo" / "spall_example_v1.zip"
DEMO_SHA256 = "075de6261a19fbbc3342ee14ec2899a7f1a4ef1baf72583975fb59ff25f3433e"
SPALL_FILE = "spall-strength-30-papers-v1.json"
LIVE_SPALL_FILE_SHA256 = "0f3b6555eae0a22f28c7db2b9ef41c072b7419b5a056d0b953f60fde44dfa4a5"   # as in the live bundle
SLUG = "spall-strength-30-papers"


def test_the_bundle_is_the_one_the_readme_names():
    data = DEMO.read_bytes()
    assert hashlib.sha256(data).hexdigest() == DEMO_SHA256
    assert DEMO_SHA256 in (ROOT / "README.md").read_text(encoding="utf-8")


def test_it_holds_the_live_spall_file_alone_at_this_code_s_schema():
    with zipfile.ZipFile(DEMO) as z:
        assert sorted(z.namelist()) == ["manifest.json", SPALL_FILE]
        manifest = json.loads(z.read("manifest.json"))
        assert hashlib.sha256(z.read(SPALL_FILE)).hexdigest() == LIVE_SPALL_FILE_SHA256
    assert manifest["examples"] == {SPALL_FILE: LIVE_SPALL_FILE_SHA256}
    heads = sorted(p.name.split("_")[0] for p in (ROOT / "hypocurate/db/migrations/versions").glob("0*.py"))
    assert manifest["schema_revision"] == heads[-1]


def test_it_loads_into_a_fresh_database_and_a_re_run_matches_the_stored_result_exactly(migrated_database):
    engine = make_engine(migrated_database)
    try:
        data = DEMO.read_bytes()
        B.load(engine, data, DEMO_SHA256, by="demo bundle test")
        with engine.connect() as c:
            assert c.execute(text("SELECT slug, version, kind FROM project")).all() == [(SLUG, 1, "example")]
            stored = c.execute(text("SELECT numbers FROM project_result r JOIN project p ON p.id = r.project_id "
                                    "WHERE p.slug = :s AND r.kind = 'stored'"), dict(s=SLUG)).scalar_one()
        assert stored["primary"]["eligible"] == 178 and abs(stored["primary"]["k"] - (-0.03729417335682532)) < 1e-15
        again = PR.rerun(engine, PV.project(engine, SLUG), by="demo bundle test")
        assert again == {"matches": True, "differences": []}
    finally:
        engine.dispose()
