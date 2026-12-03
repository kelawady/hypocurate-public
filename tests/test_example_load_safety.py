"""The live load's safety (the second-model review of the merge 1 packet, points 2 and 5; owner, 2026-11-29).

- All or nothing: a failure injected late (after the first example is fully inserted, during the second example or
  its stored file) leaves every table of the database as it was, seen from a separate connection, and the same bundle
  then loads. A connection lost during the load is reported as "either all or none; run status".
- Two loads started together: one publishes, the other is refused; never a partial or a duplicate version.
- The run rule: when several completed runs have the freeze, the earliest (lowest number) is used, always.
- The command shows where it will write, what the bundle holds and what it matches, and writes only on "yes".
- `examples status` is read only.
- No line the commands print, and no log line, holds the database address or its password."""
from __future__ import annotations

import json
import logging
import threading
import time

import pytest
from sqlalchemy import text

from hypocurate.db.engine import make_engine
from hypocurate.projects import bundle as B
from hypocurate.projects import cli as PC
from test_example_bundle import bundle, example
from hypocurate.db import migrate as _migrate

HEAD = _migrate.head_revision()   # a bundle records the schema of the database it is loaded into (merge 2: 0012)


def every_table(url) -> dict:
    """The row count of every table in the database, read from a separate engine (a separate connection)."""
    engine = make_engine(url)
    try:
        with engine.connect() as c:
            names = c.execute(text("SELECT table_name FROM information_schema.tables WHERE table_schema = 'public' "
                                   "AND table_type = 'BASE TABLE' ORDER BY 1")).scalars().all()
            return {n: c.execute(text(f'SELECT count(*) FROM "{n}"')).scalar() for n in names}
    finally:
        engine.dispose()


SEVEN = ("project", "project_paper", "reading", "reader_record", "reader_value", "project_result", "project_file")


def two():
    return bundle(example(slug="spall-first"), example(slug="spall-second"))


def fail_during(monkeypatch, where):
    """Makes the load fail with a real database error once the first example is fully inserted: in the second
    example's paper, its result, or right after its stored file is inserted."""
    original = {"paper": B._load_paper, "result": B._load_result, "file": B._store_records_csv}[where]

    def failing(conn, pid, slug, *a, **k):
        if slug == "spall-second":
            if where == "file":
                original(conn, pid, slug, *a, **k)
                assert conn.execute(text("SELECT count(*) FROM project_file")).scalar() == 2   # both files inserted
            conn.execute(text("SELECT 1 / 0"))                   # a real error from the database: DataError
        return original(conn, pid, slug, *a, **k)

    monkeypatch.setattr(B, {"paper": "_load_paper", "result": "_load_result", "file": "_store_records_csv"}[where],
                        failing)


@pytest.mark.parametrize("where", ["paper", "result", "file"])
def test_a_late_failure_leaves_every_table_as_it_was_and_the_same_bundle_then_loads(db, migrated_database,
                                                                                    monkeypatch, where):
    before = every_table(migrated_database)
    content, sha = two()
    reached = []
    real_first = B._load_example

    def watch(conn, e, *a, **k):
        out = real_first(conn, e, *a, **k)
        if e["slug"] == "spall-first":       # the first example fully inserted, its stored file too
            reached.append(conn.execute(text("SELECT count(*) FROM project_file")).scalar())
        return out

    monkeypatch.setattr(B, "_load_example", watch)
    fail_during(monkeypatch, where)
    from sqlalchemy.exc import DataError
    with pytest.raises(DataError):
        B.load(db, content, sha, by="late failure")
    assert reached == [1]
    assert every_table(migrated_database) == before
    monkeypatch.undo()
    report = B.load(db, content, sha, by="the retry")
    assert [(e["slug"], e["version"]) for e in report["examples"]] == [("spall-first", 1), ("spall-second", 1)]
    after = every_table(migrated_database)
    assert {t: after[t] - before[t] for t in SEVEN} == {"project": 2, "project_paper": 2, "reading": 2,
                                                        "reader_record": 2, "reader_value": 4, "project_result": 2,
                                                        "project_file": 2}
    assert {t: after[t] - before[t] for t in after if t not in SEVEN and after[t] != before[t]} == {}


def test_a_connection_lost_during_the_load_writes_nothing_and_the_command_says_run_status(db, migrated_database,
                                                                                         monkeypatch, tmp_path,
                                                                                         capsys):
    from hypocurate import cli
    before = every_table(migrated_database)
    content, sha = two()
    path = tmp_path / "b.zip"
    path.write_bytes(content)
    real = B._store_records_csv

    def lose(conn, pid, slug, *a, **k):
        if slug == "spall-second":
            conn.execute(text("SELECT pg_terminate_backend(pg_backend_pid())"))
        return real(conn, pid, slug, *a, **k)

    monkeypatch.setattr(B, "_store_records_csv", lose)
    monkeypatch.setenv("DATABASE_URL", migrated_database)
    monkeypatch.setattr("builtins.input", lambda prompt="": "yes")
    assert cli.main(["examples", "load-bundle", str(path), "--sha256", sha, "--by", "lost"]) == 2
    out = capsys.readouterr().out
    assert "the connection to the database failed during the load" in out
    assert "either all of the bundle was written or none of it" in out and "hypocurate examples status" in out
    assert "nothing written" not in out.split("Type yes")[-1]
    assert every_table(migrated_database) == before


def test_two_loads_started_together_publish_once_and_never_a_partial_or_duplicate_version(db, migrated_database,
                                                                                         monkeypatch):
    content, sha = two()
    release, results = threading.Event(), {}
    real = B._store_records_csv

    def hold(conn, pid, slug, *a, **k):
        out = real(conn, pid, slug, *a, **k)
        if threading.current_thread().name == "first" and slug == "spall-first":
            assert release.wait(30)                    # the first load holds its lock, mid-load
        return out

    monkeypatch.setattr(B, "_store_records_csv", hold)

    def go(name):
        try:
            results[name] = B.load(db, content, sha, by=name)
        except B.BundleRefused as e:
            results[name] = e

    first = threading.Thread(target=go, args=("first",), name="first")
    first.start()
    time.sleep(0.5)
    second = threading.Thread(target=go, args=("second",), name="second")
    second.start()
    watcher = make_engine(migrated_database)
    try:
        for _ in range(100):                              # the second is waiting on the loader's lock
            with watcher.connect() as c:
                waiting = c.execute(text("SELECT count(*) FROM pg_locks WHERE locktype = 'advisory' "
                                         "AND NOT granted")).scalar()
                visible = c.execute(text("SELECT count(*) FROM project")).scalar()
            if waiting:
                break
            time.sleep(0.05)
        assert waiting == 1 and visible == 0             # and nothing of the first is visible before its commit
    finally:
        watcher.dispose()
        release.set()
        first.join(60)
        second.join(60)
    assert isinstance(results["first"], dict)
    assert isinstance(results["second"], B.BundleRefused) and "does not follow" in str(results["second"])
    with db.connect() as c:
        rows = c.execute(text("SELECT slug, version, created_by FROM project ORDER BY slug")).all()
        files = c.execute(text("SELECT count(*) FROM project_file")).scalar()
    assert [tuple(r) for r in rows] == [("spall-first", 1, "first"), ("spall-second", 1, "first")] and files == 2


def test_the_database_enforces_one_row_per_slug_and_version_even_without_the_lock(db):
    from sqlalchemy.exc import IntegrityError
    B.load(db, *bundle(example(slug="spall-once")), by="once")
    with pytest.raises(IntegrityError, match="uq_project_slug_version"):
        with db.begin() as c:
            c.execute(text("INSERT INTO project (slug, version, bundle_sha256, kind, title, claim, profile, "
                           "profile_sha256, plan_key, plan_sha256, plan_after_data, created_by) SELECT slug, version, "
                           "bundle_sha256, kind, title, claim, profile, profile_sha256, plan_key, plan_sha256, "
                           "plan_after_data, 'twice' FROM project"))


# --- the run rule (point 5: live runs 11 and 12 have the same freeze) ----------------------------------------------

@pytest.fixture(scope="module")
def two_runs(admin, database_url, template_database):
    """Two completed site runs of the same query with the same dataset freeze, like live runs 11 and 12."""
    import pipeline_world as pw
    import stub_provider as sp
    from conftest import _create, _drop, url_for
    from test_web_runs import completed
    name = _create(admin, "hypocurate_t", template=template_database)
    url = url_for(database_url, name)
    engine = make_engine(url)
    stub = sp.StubProvider()
    try:
        pw.registered(engine, ("mpea", "tamu_fcc"))
        import test_orchestrator as to
        from hypocurate.pipeline import queries
        first = completed(engine, stub)
        with engine.connect() as c:                       # the second is a re-run of the same query (as run 12 was)
            number = c.execute(text("SELECT h.number FROM run r JOIN hypothesis_version hv ON hv.id = r.hypothesis_version_id "
                                    "JOIN hypothesis h ON h.id = hv.hypothesis_id WHERE r.id = :r"), dict(r=first)).scalar_one()
        again = queries.dispatch_again(engine, number, by="Ada Reviewer")
        assert to.run(engine, again, stub).status == "completed"
        ids = [first, again]
        with engine.connect() as c:
            fps = [c.execute(text("SELECT fingerprint FROM run_snapshot WHERE run_id = :r"), dict(r=r)).scalar_one()
                   for r in ids]
        yield engine, url, ids, fps
    finally:
        stub.close()
        engine.dispose()
        _drop(admin, name)


def test_with_two_completed_runs_of_the_freeze_the_earliest_is_used_and_named(two_runs):
    engine, url, ids, fps = two_runs
    assert fps[0] == fps[1] and ids[0] < ids[1]
    with engine.connect() as c:
        assert B.match_run(c, fps[0]) == (ids[0], ids)
    grain = {**example(slug="grain-two-runs", test={"run_freeze_fingerprint": fps[0]}), "plan_after_data": False}
    report = B.load(engine, *bundle(grain), by="run rule")
    assert report["examples"][0]["run_id"] == ids[0]
    with engine.connect() as c:
        assert c.execute(text("SELECT run_id FROM project WHERE slug = 'grain-two-runs'")).scalar() == ids[0]
        csv = c.execute(text("SELECT convert_from(content, 'UTF8') FROM project_file f JOIN project p ON "
                             "p.id = f.project_id WHERE p.slug = 'grain-two-runs'")).scalar()
    from hypocurate.pipeline import workbook
    assert csv == workbook.records_csv(engine, ids[0])         # the stored CSV is the earliest run's
    shown = PC.describe(engine, "0" * 64, [grain], _preview(engine, grain))
    assert f"run: run {ids[0]} (completed)" in shown
    assert f"also completed with that freeze: run {ids[1]} (not used; the rule: {B.RUN_RULE})" in shown


def _preview(engine, e):
    with engine.connect() as c:
        return B.preview(c, {"schema_revision": HEAD}, [e])


# --- what the command shows before it writes, and the confirmation -------------------------------------------------

def test_the_load_shows_where_and_what_before_writing_and_writes_only_on_yes(db, migrated_database, monkeypatch,
                                                                            tmp_path, capsys):
    from hypocurate import cli
    from sqlalchemy.engine import make_url
    content, sha = two()
    path = tmp_path / "b.zip"
    path.write_bytes(content)
    monkeypatch.setenv("DATABASE_URL", migrated_database)
    asked = []
    for answer in ("", "no", "y", "YES please", "Yes"):
        monkeypatch.setattr("builtins.input", lambda prompt="", a=answer: asked.append(prompt) or a)
        assert cli.main(["examples", "load-bundle", str(path), "--sha256", sha, "--by", "confirm test"]) == 1
        assert capsys.readouterr().out.rstrip().endswith(PC.NOT_CONFIRMED)
        assert every_table(migrated_database)["project"] == 0
    assert asked == [PC.CONFIRM_PROMPT] * 5
    monkeypatch.setattr("builtins.input", lambda prompt="": "yes")
    assert cli.main(["examples", "load-bundle", str(path), "--sha256", sha, "--by", "confirm test"]) == 0
    out = capsys.readouterr().out
    u = make_url(migrated_database)
    shown = out.split("\n{")[0]                      # what was printed before the load's report
    assert f"host {u.host}, port {u.port or 5432}, database {u.database}" in shown
    assert f"schema revision {HEAD} (the bundle's: {HEAD})" in shown
    assert f"The bundle {sha}:" in shown
    for line in B.contents_lines(B.read(content, sha)[1]):
        assert line in shown
    assert "spall-first: loaded now: none; this load writes version 1" in shown
    assert "public at once when loaded: no (not on the published list)" in shown
    assert u.password and u.password not in out
    assert every_table(migrated_database)["project"] == 2


def test_a_published_slug_is_shown_as_public_at_once(db):
    from hypocurate.web.app import OPEN_PROJECT_SLUGS
    slug = sorted(OPEN_PROJECT_SLUGS)[0]
    e = example(slug=slug)
    shown = PC.describe(db, "0" * 64, [e], _preview(db, e))
    assert "public at once when loaded: yes (its address is on the published list)" in shown


def test_the_database_changing_between_the_confirmation_and_the_load_refuses_it(db):
    content, sha = bundle(example(slug="spall-moved"))
    manifest, examples = B.read(content, sha)
    with db.connect() as c:
        seen = B.preview(c, manifest, examples)
    B.load(db, *bundle(example(slug="spall-moved")), by="someone else first")
    with pytest.raises(B.BundleRefused, match="changed between the check you confirmed and the load"):
        B.load(db, content, sha, by="me", confirmed=seen)


def test_the_build_and_the_load_print_the_same_contents_lines():
    lines = B.contents_lines([example(slug="spall-lines")])
    assert lines == ["  spall-lines version 1: 1 papers; 1 readings, 1 records, 2 values"]
    grain = example(slug="grain-lines", test={"run_freeze_fingerprint": "a" * 64})
    assert B.contents_lines([grain]) == ["  grain-lines version 1: 1 papers; its records and result are the run's"]
    assert "print(\"\\n\".join(B.contents_lines(examples)))" in (B.REPO / "scripts/build_example_bundle.py").read_text()


# --- status, read only -------------------------------------------------------------------------------------------

def test_status_lists_every_version_with_its_counts_and_files_and_is_read_only(db, monkeypatch, capsys):
    from hypocurate import cli
    B.load(db, *bundle(example(slug="spall-status")), by="status test")
    rows = B.status(db)
    assert [(r["slug"], r["version"], r["papers"], r["readings"], r["records"], r["values"], r["stored_results"],
             r["re_runs"]) for r in rows] == [("spall-status", 1, 1, 1, 1, 2, 1, 0)]
    assert [f["name"] for f in rows[0]["files"]] == ["records.csv"] and len(rows[0]["files"][0]["sha256"]) == 64
    statements = []
    from sqlalchemy import event
    event.listen(db, "before_cursor_execute", lambda *a: statements.append(a[2]))
    B.status(db)
    assert statements[0] == "SET TRANSACTION READ ONLY"
    assert all(s.lstrip().upper().startswith(("SET TRANSACTION READ ONLY", "SELECT")) for s in statements)
    monkeypatch.setenv("DATABASE_URL", db.url.render_as_string(hide_password=False))
    assert cli.main(["examples", "status"]) == 0
    assert json.loads(capsys.readouterr().out)[0]["slug"] == "spall-status"


# --- no address or password in any output (point 5) ----------------------------------------------------------------

PLANTED = "planted-pw-7319"


def _planted(url):
    from sqlalchemy.engine import make_url
    return make_url(url).set(password=PLANTED).render_as_string(hide_password=False)


@pytest.mark.parametrize("case", ["unreachable", "refused", "unexpected", "lost", "status", "check-files"])
def test_no_output_or_log_line_holds_the_address_or_the_password(case, migrated_database, monkeypatch, tmp_path,
                                                                capsys, caplog):
    """With a made-up password in the address, every outcome of the commands: an unreachable database, a refusal, an
    unexpected error whose own text holds the address, a connection lost mid-load, and the two read commands. The
    password is planted in the address the command is given; the database itself is reached through a role-free
    copy of the same address where the case needs it."""
    from hypocurate import cli
    caplog.set_level(logging.DEBUG)
    content, sha = two()
    path = tmp_path / "b.zip"
    path.write_bytes(content)
    monkeypatch.setattr("builtins.input", lambda prompt="": "yes")
    argv = ["examples", "load-bundle", str(path), "--sha256", sha, "--by", "redaction"]
    if case == "unreachable":
        url = "postgresql://someone:" + PLANTED + "@127.0.0.1:1/none"
    else:
        url = _planted(migrated_database)
        # the planted password is not the database's: the engine connects with the real one, the command prints with
        # the planted one in its URL (so any leak of the URL or the password would show)
        real = make_engine(migrated_database)
        monkeypatch.setattr(cli, "make_engine", lambda u: _with_url(real, u))
    if case == "refused":
        argv[4] = "0" * 64
    if case == "unexpected":
        def boom(*a, **k):
            raise RuntimeError(f"cannot use {url} (password {PLANTED})")
        monkeypatch.setattr(B, "load", boom)
    if case == "lost":
        real_store = B._store_records_csv

        def lose(conn, pid, slug, *a, **k):
            if slug == "spall-second":
                conn.execute(text("SELECT pg_terminate_backend(pg_backend_pid())"))
            return real_store(conn, pid, slug, *a, **k)
        monkeypatch.setattr(B, "_store_records_csv", lose)
    if case in ("status", "check-files"):
        argv = ["examples", case]
    monkeypatch.setenv("DATABASE_URL", url)
    cli.main(argv)
    out = capsys.readouterr()
    printed = out.out + out.err + "\n".join(r.getMessage() for r in caplog.records)
    assert PLANTED not in printed and url not in printed and "Traceback" not in printed
    if case == "unexpected":
        assert "failed, nothing written: RuntimeError: cannot use *** (password ***)" in printed


def _with_url(real_engine, shown_url):
    """The real engine, but reporting the planted URL as its own (what the command prints from)."""
    from sqlalchemy.engine import make_url

    class Shown:
        def __getattr__(self, name):
            return getattr(real_engine, name)
        url = make_url(shown_url)
    return Shown()


def test_the_address_comes_from_the_environment_only_and_a_dotenv_file_is_not_read(migrated_database, monkeypatch,
                                                                                    tmp_path):
    """Which setting wins: DATABASE_URL in the command's environment; without it, the hidden prompt. A `.env` file is
    never read by the code (only a shell's `set -a; . ./.env` puts it in the environment)."""
    import getpass
    from hypocurate import cli
    (tmp_path / ".env").write_text("DATABASE_URL=postgresql://dotenv:" + PLANTED + "@127.0.0.1:1/dotenv\n")
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    asked = []
    monkeypatch.setattr(getpass, "getpass", lambda prompt="": asked.append(prompt) or migrated_database)
    assert cli.main(["examples", "status"]) == 0
    assert asked == [cli.DATABASE_PROMPT]
    monkeypatch.setenv("DATABASE_URL", migrated_database)
    asked.clear()
    assert cli.main(["examples", "status"]) == 0 and asked == []


def test_a_run_number_that_is_not_finite_is_refused_not_passed(two_runs, monkeypatch):
    """The expected-numbers check refuses a NaN or infinite stored number (a NaN compared as 'not beyond tolerance')."""
    engine, url, ids, fps = two_runs
    real = B.run_numbers

    def odd(conn, run_id):
        numbers, dataset = real(conn, run_id)
        numbers["pooled"]["estimate"] = float("nan")
        return numbers, dataset

    monkeypatch.setattr(B, "run_numbers", odd)
    grain = {**example(slug="grain-nan", test={"run_freeze_fingerprint": fps[0]}), "plan_after_data": False,
             "result": {"expected": {"estimate": 1.0}}}
    with pytest.raises(B.BundleRefused, match="the run's estimate is nan"):
        B.load(engine, *bundle(grain), by="nan")


# --- the exact database and run, given by the owner (the review of packet version 2, points 2 and 3) ---------------

def _expect(url, **wrong):
    from sqlalchemy.engine import make_url
    u = make_url(url)
    given = {"host": u.host, "port": u.port or 5432, "database": u.database, **wrong}
    return ["--expect-host", str(given["host"]), "--expect-port", str(given["port"]), "--expect-database",
            str(given["database"])]


@pytest.mark.parametrize("command", ["load-bundle", "status", "check-files"])
@pytest.mark.parametrize("wrong", [{"host": "db-other.example.com"}, {"port": 6543},
                                   {"database": "hypocurate_copy"}])
def test_a_database_that_is_not_the_expected_one_is_refused_before_anything_is_read_or_written(
        db, migrated_database, monkeypatch, tmp_path, capsys, command, wrong):
    from hypocurate import cli
    content, sha = two()
    path = tmp_path / "b.zip"
    path.write_bytes(content)
    monkeypatch.setenv("DATABASE_URL", migrated_database)
    asked = []
    monkeypatch.setattr("builtins.input", lambda prompt="": asked.append(prompt) or "yes")
    statements = []
    from sqlalchemy import event
    from hypocurate.db import engine as E
    real_make = cli.make_engine

    def watched(url):
        e = real_make(url)
        event.listen(e, "before_cursor_execute", lambda *a: statements.append(a[2]))
        return e
    monkeypatch.setattr(cli, "make_engine", watched)
    argv = (["examples", "load-bundle", str(path), "--sha256", sha, "--by", "x"] if command == "load-bundle"
            else ["examples", command]) + _expect(migrated_database, **wrong)
    assert cli.main(argv) == 1
    out = capsys.readouterr().out.strip()
    key = next(iter(wrong))
    assert out.startswith("refused, nothing read or written: the database is not the expected one: ")
    assert f"{key} is " in out and f"expected {wrong[key]}" in out and len(out.splitlines()) == 1
    assert statements == [] and asked == []
    assert every_table(migrated_database)["project"] == 0


def test_the_expected_database_given_exactly_lets_each_command_go_on(db, migrated_database, monkeypatch, tmp_path,
                                                                      capsys):
    from hypocurate import cli
    content, sha = two()
    path = tmp_path / "b.zip"
    path.write_bytes(content)
    monkeypatch.setenv("DATABASE_URL", migrated_database)
    monkeypatch.setattr("builtins.input", lambda prompt="": "yes")
    exp = _expect(migrated_database)
    exp[1] = exp[1].upper()                               # a host name is compared without regard to case
    assert cli.main(["examples", "load-bundle", str(path), "--sha256", sha, "--by", "x"] + exp) == 0
    assert cli.main(["examples", "status"] + exp) == 0
    assert cli.main(["examples", "check-files"] + exp) == 0


def test_an_unexpected_run_is_refused_before_the_confirmation_and_the_expected_one_loads(two_runs, monkeypatch,
                                                                                         tmp_path, capsys):
    """With the expected run number given, a freeze matched by another run (as run 12 could match if run 11 did not)
    is refused; without it, the earliest matching run would be used."""
    from hypocurate import cli
    engine, url, ids, fps = two_runs
    grain = {**example(slug="grain-expected-run", test={"run_freeze_fingerprint": fps[0]}), "plan_after_data": False}
    content, sha = bundle(grain)
    path = tmp_path / "b.zip"
    path.write_bytes(content)
    monkeypatch.setenv("DATABASE_URL", url)
    asked = []
    monkeypatch.setattr("builtins.input", lambda prompt="": asked.append(prompt) or "yes")
    argv = ["examples", "load-bundle", str(path), "--sha256", sha, "--by", "x"]
    assert cli.main(argv + ["--expect-run", str(ids[1])]) == 1
    out = capsys.readouterr().out.strip()
    assert out == (f"refused, nothing written: grain-expected-run would be loaded against run {ids[0]}, "
                   f"expected run {ids[1]}") and asked == []
    with engine.connect() as c:
        assert c.execute(text("SELECT count(*) FROM project WHERE slug = 'grain-expected-run'")).scalar() == 0
    assert cli.main(argv + ["--expect-run", str(ids[0])]) == 0
    with engine.connect() as c:
        assert c.execute(text("SELECT run_id FROM project WHERE slug = 'grain-expected-run'")).scalar() == ids[0]


def test_two_builds_of_the_same_examples_have_the_same_manifest_hash_and_the_confirmation_shows_it(db, monkeypatch):
    import zipfile as Z
    e = example(slug="spall-manifest")
    first = B.make([e], HEAD)
    monkeypatch.setattr(Z.time, "time", lambda: 1924992000.0)    # a build at another time (2031)
    second = B.make([e], HEAD)
    monkeypatch.undo()
    assert B.sha256(first) != B.sha256(second)
    assert B.manifest_sha256(first) == B.manifest_sha256(second)
    other = B.make([example(slug="spall-manifest-other")], HEAD)
    assert B.manifest_sha256(other) != B.manifest_sha256(first)
    manifest, examples = B.read(first, B.sha256(first))
    shown = PC.describe(db, B.sha256(first), examples, _preview(db, e), B.manifest_sha256(first))
    assert f"  its contents (manifest) {B.manifest_sha256(first)}" in shown


def test_a_commit_whose_acknowledgement_is_lost_is_reported_as_uncertain_and_status_shows_this_bundle(
        db, migrated_database, monkeypatch, tmp_path, capsys):
    """Simulated at the database driver: the server commits, then the client receives a connection error instead of
    the reply, as when the acknowledgement is lost on the network. (Not a real network fault.) The command says it
    cannot know; `status` then shows both versions with this bundle's SHA-256 and their stored files' SHA-256."""
    import psycopg
    from hypocurate import cli
    content, sha = two()
    path = tmp_path / "b.zip"
    path.write_bytes(content)
    monkeypatch.setenv("DATABASE_URL", migrated_database)
    monkeypatch.setattr("builtins.input", lambda prompt="": "yes")
    real_commit = psycopg.Connection.commit
    real_load = B.load
    fired, armed = [], []

    def load_armed(*a, **k):                              # only the load's own commit, not the read-only preview's
        armed.append(1)
        return real_load(*a, **k)

    def commit_then_lose(self):
        real_commit(self)
        if armed and not fired:
            fired.append(1)
            raise psycopg.OperationalError("server closed the connection unexpectedly")
    monkeypatch.setattr(B, "load", load_armed)
    monkeypatch.setattr(psycopg.Connection, "commit", commit_then_lose)
    assert cli.main(["examples", "load-bundle", str(path), "--sha256", sha, "--by", "lost ack"]) == 2
    monkeypatch.undo()
    monkeypatch.setenv("DATABASE_URL", migrated_database)
    out = capsys.readouterr().out
    assert fired == [1] and "the connection to the database failed during the load" in out
    assert "either all of the bundle was written or none of it" in out
    assert cli.main(["examples", "status"]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert [(r["slug"], r["version"], r["bundle_sha256"]) for r in rows] == [("spall-first", 1, sha),
                                                                              ("spall-second", 1, sha)]
    with db.connect() as c:
        stored = dict(c.execute(text("SELECT p.slug, f.sha256 FROM project_file f JOIN project p ON p.id = "
                                     "f.project_id")).all())
    assert {r["slug"]: r["files"][0]["sha256"] for r in rows} == stored


# --- the grain-size example's run freeze (owner, 2026-11-30: the live load stopped at step 2) --------------------

LIVE_RUN11_FREEZE = "e872ac75edb3dc010214775bd34fb69d4ce1aa66ac4a78f009f81b9b9134ee8f"   # read from the live database


def _build_script():
    import importlib.util
    spec = importlib.util.spec_from_file_location("build_example_bundle", B.REPO / "scripts/build_example_bundle.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class _Rows:
    """Stands in for the database the build reads the pilot's 10 papers from (snapshot S2)."""
    def __init__(self, rows):
        self.rows = rows

    def connect(self):
        return self

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def execute(self, *a, **k):
        return self

    def all(self):
        return self.rows


def test_the_build_names_the_live_run_11_freeze_unless_a_rehearsal_names_its_own():
    from types import SimpleNamespace
    build = _build_script()
    assert build.RUN11_FREEZE == LIVE_RUN11_FREEZE
    assert build.arguments(["out.zip"]).grain_run_freeze == LIVE_RUN11_FREEZE
    scratch = "7831493794c5cc996eb1fedc7844422fa2a7624252b655599a86cfc793a23ece"     # run 16 of the scratch databases
    assert build.arguments(["out.zip", "--grain-run-freeze", scratch]).grain_run_freeze == scratch
    for bad in ("7831493794c5", scratch.upper(), scratch + "0", "g" * 64):
        with pytest.raises(SystemExit):
            build.arguments(["out.zip", "--grain-run-freeze", bad])
    dois = sorted(k for k in json.loads(build.PAPER_INFO.read_text())["papers"] if k.startswith("doi:"))[:10]
    rows = [SimpleNamespace(id=i, doi=d[len("doi:"):], pdf_sha256=f"{i:064x}", pages=5) for i, d in enumerate(dois)]
    assert build.grain_example(_Rows(rows))["test"] == {"run_freeze_fingerprint": LIVE_RUN11_FREEZE}
    assert build.grain_example(_Rows(rows), scratch)["test"] == {"run_freeze_fingerprint": scratch}


def test_a_grain_size_bundle_naming_a_freeze_no_run_has_is_refused_and_writes_nothing(two_runs):
    engine, url, ids, fps = two_runs
    assert LIVE_RUN11_FREEZE not in fps
    before = every_table(url)
    grain = {**example(slug="grain-no-run", test={"run_freeze_fingerprint": LIVE_RUN11_FREEZE}),
             "plan_after_data": False}
    with pytest.raises(B.BundleRefused, match=f"no completed run has the dataset freeze {LIVE_RUN11_FREEZE[:12]}"):
        B.load(engine, *bundle(grain), by="no run")
    assert every_table(url) == before
    with engine.connect() as c:
        assert B.match_run(c, LIVE_RUN11_FREEZE) == (None, [])
