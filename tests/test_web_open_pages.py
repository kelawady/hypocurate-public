"""Read-only access without signing in (Stage B merge 1, step 9; owner's decision 1, 2026-11-29: option A; a safeguard
change, stop 3).

Open without signing in: GET of Home, the projects list, Help, the register, each example project's eight steps and its
records CSV. Everything else needs sign-in as before: every other address, and every method other than GET or HEAD on
the open ones. This file walks every route the app has, so a route added later is closed unless it is put on the list
on purpose; and it checks that an open page read without signing in writes nothing, spends nothing and offers no
action."""
from __future__ import annotations

import re

import pytest
from sqlalchemy import text

from hypocurate.web import app as A
from test_web_projects import load, own, stored  # noqa: F401
from test_web_runs import make_client, plain, signed_in

SLUG = "spall-test"
PUBLISHED = A.OPEN_PROJECT_SLUGS          # read at import, before the fixture below stands the test slugs in
STEPS = ("claim", "plan", "papers", "reading", "records", "dataset", "result", "export")
OPEN = ["/", "/projects", "/help", "/assumptions", f"/projects/{SLUG}", f"/projects/{SLUG}/export/records.csv"] + \
       [f"/projects/{SLUG}/{s}" for s in STEPS]


@pytest.fixture(autouse=True)
def published(monkeypatch):
    """The test examples' slugs stand in for the two published ones (OPEN_PROJECT_SLUGS). The upload's and the mixed
    project's slugs are on the list too, so that the kind rule is tested on its own; the list's own tests take a slug
    off it."""
    monkeypatch.setattr(A, "OPEN_PROJECT_SLUGS", frozenset({SLUG, "grain-test", "upload-test", "mixed-test"}))


def sample(path: str) -> str:
    """A concrete address for a route: each parameter replaced by a plausible value."""
    path = path.replace("{slug}", SLUG).replace("{step}", "result")
    return re.sub(r"\{[a-z_]+(:[a-z]+)?\}", "1", path)


@pytest.fixture
def app_routes(own):
    engine, url = own
    c = make_client(engine, url)
    out = []
    for r in c.app.routes:
        methods = getattr(r, "methods", None)
        if not methods or r.path.startswith("/static"):
            continue
        for m in sorted(methods - {"HEAD"}):
            out.append((m, r.path))
    return c, out


def test_exactly_the_listed_addresses_are_open_without_signing_in(own, app_routes):
    engine, _ = own
    load(engine, stored())
    c, routes = app_routes
    open_found = []
    for method, path in routes:
        address = sample(path)
        resp = c.request(method, address)
        to_login = resp.status_code == 303 and resp.headers.get("location") == "/login"
        if not to_login:
            open_found.append((method, path))
    expected = {("GET", "/"), ("GET", "/projects"), ("GET", "/help"), ("GET", "/assumptions"), ("GET", "/login"),
                ("POST", "/login"), ("GET", "/health"), ("GET", "/projects/{slug}"), ("GET", "/projects/{slug}/{step}"),
                ("GET", "/projects/{slug}/export/records.csv")}
    assert set(open_found) == expected


@pytest.mark.parametrize("path", OPEN)
def test_each_open_page_reads_without_signing_in_and_writes_nothing(own, path):
    engine, url = own
    load(engine, stored())
    def counts():
        # every table's row count: an open page writes to none of them
        with engine.connect() as conn:
            tables = conn.execute(text("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")).scalars().all()
            return {t: conn.execute(text(f'SELECT count(*) FROM "{t}"')).scalar() for t in tables}
    before = counts()
    resp = make_client(engine, url).get(path, follow_redirects=True)
    assert resp.status_code == 200 and str(resp.url).rstrip("/") != "http://testserver/login"
    assert counts() == before


def test_an_open_page_offers_no_action_and_no_spending_when_read_without_signing_in(own):
    engine, url = own
    load(engine, stored())
    c = make_client(engine, url)
    page = c.get(f"/projects/{SLUG}/result").text
    assert 'action="/projects/spall-test/rerun"' not in page and "<form" not in page.split("</nav>", 1)[1]
    assert "Model spending this month" not in page
    text_ = plain(page)
    assert "Reading without signing in" in text_ and "Sign in to re-run the test." in text_
    signed = signed_in(engine, url).get(f"/projects/{SLUG}/result").text
    assert 'action="/projects/spall-test/rerun"' in signed and "Model spending this month" in signed


@pytest.mark.parametrize("method, path", [("POST", f"/projects/{SLUG}/rerun"), ("POST", f"/projects/{SLUG}/result"),
                                          ("PUT", f"/projects/{SLUG}/result"), ("DELETE", f"/projects/{SLUG}"),
                                          ("POST", "/"), ("GET", "/projects/x/y/z"), ("GET", "/runs/1"),
                                          ("GET", "/queries/new"), ("GET", f"/projects/{SLUG}/export/workbook")])
def test_writes_other_methods_and_other_addresses_still_need_sign_in(own, method, path):
    engine, url = own
    load(engine, stored())
    with engine.connect() as conn:
        before = conn.execute(text("SELECT count(*) FROM project_result")).scalar()
    resp = make_client(engine, url).request(method, path)
    assert resp.status_code == 303 and resp.headers["location"] == "/login"
    with engine.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM project_result")).scalar() == before


def test_the_open_project_pattern_matches_only_the_steps_and_the_csv():
    m = A.OPEN_PROJECT_PATH.match
    assert m("/projects/spall-strength-30-papers") and m("/projects/a-1/records") and m("/projects/a/export/records.csv")
    for bad in ("/projects/a/rerun", "/projects/a/export/workbook", "/projects/a/records/x", "/projects/A/result",
                "/projects/a/result/", "/projects/a/export/records.csv/x", "/projects/../runs", "/projects/a%2Fb/result"):
        assert not m(bad), bad


# --- the open rule depends on the project's kind (owner, 2026-11-29, required with the approval of stop 3) ----------

UPLOAD = "upload-test"
NOT_THERE = "no-such-project"


def addresses(slug: str) -> list[str]:
    return [f"/projects/{slug}", f"/projects/{slug}/export/records.csv"] + [f"/projects/{slug}/{s}" for s in STEPS]


def make_kind(engine, slug: str, kind: str, version: int | None = None) -> None:
    """Merge 2 adds kinds other than 'example' (the uploaded paper). Done here first, in this test's own database:
    the kind rule is removed and the append-only trigger lifted for this one change of an already loaded project.
    Merge 2 (0012): the rules that depend on the kind (an example's bundle and claim, an upload's shape, the test
    source by kind) are removed with it, so the row keeps its example shape under another kind, as before."""
    with engine.begin() as conn:
        conn.execute(text("ALTER TABLE project DROP CONSTRAINT IF EXISTS ck_project_kind"))
        for rule in ("ck_project_one_test_source", "ck_project_example_shape", "ck_project_upload_shape"):
            conn.execute(text(f"ALTER TABLE project DROP CONSTRAINT IF EXISTS {rule}"))
        conn.execute(text("ALTER TABLE project DISABLE TRIGGER hc_project_append_only"))
        conn.execute(text("UPDATE project SET kind = :k WHERE slug = :s AND (CAST(:v AS int) IS NULL OR version = :v)"),
                     dict(k=kind, s=slug, v=version))
        conn.execute(text("ALTER TABLE project ENABLE TRIGGER hc_project_append_only"))


@pytest.fixture
def with_upload(own):
    engine, url = own
    load(engine, stored(), {**stored(), "slug": UPLOAD})
    make_kind(engine, UPLOAD, "uploaded")
    return engine, url


@pytest.mark.parametrize("path", addresses(UPLOAD))
def test_a_project_that_is_not_an_example_needs_sign_in_at_every_address(with_upload, path):
    engine, url = with_upload
    resp = make_client(engine, url).get(path)
    assert resp.status_code == 303 and resp.headers["location"] == "/login"
    assert make_client(engine, url).head(path).status_code == 303
    # signed in, the same address is read as before: the visitor is turned away by the project's kind alone
    assert signed_in(engine, url).get(path, follow_redirects=True).status_code == 200


def test_an_example_stays_open_beside_a_project_that_is_not_one(with_upload):
    engine, url = with_upload
    c = make_client(engine, url)
    for path in addresses(SLUG):
        assert c.get(path, follow_redirects=True).status_code == 200, path


@pytest.mark.parametrize("step", ["", "/records", "/export/records.csv"])
def test_a_slug_that_does_not_exist_answers_exactly_like_one_that_needs_sign_in(with_upload, step):
    engine, url = with_upload
    c = make_client(engine, url)
    hidden, missing = c.get(f"/projects/{UPLOAD}{step}"), c.get(f"/projects/{NOT_THERE}{step}")
    assert (hidden.status_code, hidden.headers.get("location"), hidden.content) == \
           (missing.status_code, missing.headers.get("location"), missing.content)
    assert {k for k in hidden.headers if k != "date"} == {k for k in missing.headers if k != "date"}
    assert hidden.status_code == 303 and hidden.headers["location"] == "/login"


@pytest.mark.parametrize("where", ["/", "/projects"])
def test_home_and_the_projects_list_show_only_examples_without_signing_in(with_upload, where):
    engine, url = with_upload
    page = make_client(engine, url).get(where).text
    assert f"/projects/{SLUG}" in page and UPLOAD not in page
    assert UPLOAD in signed_in(engine, url).get("/projects").text      # signed in, every project is listed


def test_a_project_with_any_version_that_is_not_an_example_is_closed(own):
    """A slug opens only when every one of its versions is an example: a later version of another kind closes the
    earlier ones too, and an earlier one of another kind closes the latest."""
    engine, url = own
    load(engine, stored(), {**stored(), "slug": "mixed-test"})
    load(engine, {**stored(), "slug": "mixed-test", "version": 2, "replace_reason": "corrected load"})
    make_kind(engine, "mixed-test", "uploaded", version=1)
    c = make_client(engine, url)
    for path in addresses("mixed-test") + ["/projects/mixed-test/result?version=2"]:
        assert c.get(path).headers.get("location") == "/login", path
    assert "mixed-test" not in c.get("/projects").text and "mixed-test" not in c.get("/").text
    assert "mixed-test" in signed_in(engine, url).get("/projects").text
    # `examples status` and `check-files` list examples only (owner, stop 7, 2026-12-03), and a slug with any version
    # of another kind is hidden whole, its example version too, as on the website signed out (the second model's
    # round 1 on the rollback, finding 8, applied to merge 2 by the owner); the example beside it is listed
    from hypocurate.projects import bundle as B
    for listing in (B.status(engine), B.check_stored_files(engine)):
        slugs = {r["slug"] for r in listing}
        assert SLUG in slugs and "mixed-test" not in slugs, slugs


# --- the grain-size example's records CSV, at the project's own address (owner, 2026-11-29, question 3) -------------

GRAIN = "grain-test"


@pytest.fixture(scope="module")
def grain(admin, database_url, template_database):
    """A completed site run and an example project tested by it (the grain-size example's shape)."""
    import pipeline_world as pw
    import stub_provider as sp
    from conftest import _create, _drop, url_for
    from hypocurate.db.engine import make_engine
    from test_example_bundle import example
    from test_web_runs import completed
    name = _create(admin, "hypocurate_t", template=template_database)
    url = url_for(database_url, name)
    engine = make_engine(url)
    stub = sp.StubProvider()
    try:
        pw.registered(engine, ("mpea", "tamu_fcc"))
        rid = completed(engine, stub)
        with engine.connect() as conn:
            fp = conn.execute(text("SELECT fingerprint FROM run_snapshot WHERE run_id = :r"), dict(r=rid)).scalar_one()
        load(engine, {**example(slug=GRAIN, test={"run_freeze_fingerprint": fp}), "plan_after_data": False})
        yield engine, url, rid
    finally:
        stub.close()
        engine.dispose()
        _drop(admin, name)


def test_the_grain_size_examples_records_csv_is_open_at_the_projects_address_and_is_the_runs_csv(grain):
    from hypocurate.pipeline import workbook
    engine, url, rid = grain
    resp = make_client(engine, url).get(f"/projects/{GRAIN}/export/records.csv")
    assert resp.status_code == 200 and resp.headers["content-type"].startswith("text/csv")
    assert resp.content == workbook.records_csv(engine, rid).encode("utf-8")
    assert resp.content == signed_in(engine, url).get(f"/runs/{rid}/records.csv").content
    assert f'filename="hypocurate-{GRAIN}-v1-records.csv"' in resp.headers["content-disposition"]


def test_the_comparison_names_what_is_switched_off_and_kept_with_counts_beside_both_and_the_basis_of_the_verdict(grain):
    """The review of the merge 1 packet, point 6 (owner, 2026-11-29)."""
    from hypocurate.projects import results as R
    from hypocurate.projects import view as pv
    engine, url, rid = grain
    page = plain(make_client(engine, url).get(f"/projects/{GRAIN}/result").text)
    c = R.grain_comparison(engine, rid)["no_plan"]
    x = pv.project(engine, GRAIN)["stored"]["numbers"]["pooled"]
    assert (f"Without the plan's rules, the same data give a slope of {c['k']:.1f} ± {c['se']:.1f} MPa·µm^0.5 from "
            f"{c['records_used']} records in {c['groups']} papers or datasets (the plan's test: {x['n_records']} records "
            f"in {x['n_groups']} papers or datasets). This is a comparison, not a second test: it has no verdict. The "
            f"locked plan's test is the only basis for the verdict.") in page
    assert ("Switched off: every rule of the plan for which records the test uses (its scope, exclusion and duplicate "
            "rules). Kept as in the test: the model, one baseline per alloy, at least two grain sizes per alloy, and the "
            "grouping (each paper; the Texas A&M dataset as one group).") in page


def test_no_run_address_is_opened_and_the_workbook_still_needs_sign_in(grain):
    engine, url, rid = grain
    c = make_client(engine, url)
    for path in (f"/runs/{rid}/records.csv", f"/runs/{rid}/workbook", f"/runs/{rid}", f"/projects/{GRAIN}/export/workbook"):
        resp = c.get(path)
        assert resp.status_code == 303 and resp.headers["location"] == "/login", path


def test_the_grain_size_export_step_links_the_csv_to_everyone_and_the_workbook_to_signed_in_visitors(grain):
    engine, url, rid = grain
    page = make_client(engine, url).get(f"/projects/{GRAIN}/export").text
    assert f'href="/projects/{GRAIN}/export/records.csv"' in page and f'href="/runs/{rid}/workbook"' not in page
    assert f"/runs/{rid}/records.csv" not in page
    assert "Sign in to download the workbook." in plain(page)
    signed = signed_in(engine, url).get(f"/projects/{GRAIN}/export").text
    assert f'href="/projects/{GRAIN}/export/records.csv"' in signed and f'href="/runs/{rid}/workbook"' in signed
    assert "Sign in to download the workbook" not in plain(signed)


def test_the_grain_size_csv_is_closed_when_the_project_is_not_an_example(grain):
    engine, url, _ = grain
    make_kind(engine, GRAIN, "uploaded")
    try:
        resp = make_client(engine, url).get(f"/projects/{GRAIN}/export/records.csv")
        assert resp.status_code == 303 and resp.headers["location"] == "/login"
    finally:
        make_kind(engine, GRAIN, "example")           # the module's other tests read it as an example


# --- the published slugs, the check before any connection, and failing closed (second-model review of stop 3,
# --- findings 2 and 6; owner, 2026-11-29) -------------------------------------------------------------------------

def test_the_published_list_holds_the_two_examples():
    assert PUBLISHED == {"grain-size-fcc-run-11", "spall-strength-30-papers"}


def test_an_example_not_on_the_published_list_is_closed_without_a_database_lookup(own, monkeypatch):
    from hypocurate.projects import view as pv
    engine, url = own
    load(engine, stored())
    monkeypatch.setattr(A, "OPEN_PROJECT_SLUGS", frozenset({"spall-strength-30-papers"}))
    def no_lookup(*a, **k):
        raise AssertionError("an unlisted slug must cost no lookup")
    monkeypatch.setattr(pv, "open_to_all", no_lookup)
    c = make_client(engine, url)
    for path in addresses(SLUG):
        resp = c.get(path)
        assert resp.status_code == 303 and resp.headers["location"] == "/login", path
    for where in ("/", "/projects"):
        assert f"/projects/{SLUG}" not in c.get(where).text
    assert f"/projects/{SLUG}" in signed_in(engine, url).get("/projects").text


@pytest.mark.parametrize("path", [f"/projects/{SLUG}", f"/projects/{SLUG}/records", f"/projects/{SLUG}/export/records.csv"])
def test_a_failed_check_keeps_the_page_closed_with_a_generic_answer_and_runs_no_handler(own, monkeypatch, path):
    from sqlalchemy.exc import OperationalError
    from hypocurate.projects import view as pv
    engine, url = own
    load(engine, stored())
    def fails(*a, **k):
        raise OperationalError("SELECT", {}, Exception("the database is not answering"))
    def no_handler(*a, **k):
        raise AssertionError("no handler may run after a failed check")
    monkeypatch.setattr(pv, "open_to_all", fails)
    monkeypatch.setattr(pv, "project", no_handler)
    resp = make_client(engine, url).get(path)
    assert resp.status_code == 503 and resp.text == A.OPEN_CHECK_FAILED
    assert "Spall" not in resp.text and SLUG not in resp.text


def test_a_slow_check_keeps_the_page_closed(own, monkeypatch):
    import time
    from hypocurate.projects import view as pv
    engine, url = own
    load(engine, stored())
    monkeypatch.setattr(A, "OPEN_CHECK_SECONDS", 0.2)
    real = pv.open_to_all
    monkeypatch.setattr(pv, "open_to_all", lambda *a, **k: (time.sleep(1.0), real(*a, **k))[1])
    resp = make_client(engine, url).get(f"/projects/{SLUG}/records")
    assert resp.status_code == 503 and resp.text == A.OPEN_CHECK_FAILED


def test_the_check_query_has_a_time_limit(own, monkeypatch):
    """A lock that holds the project table makes the check wait; its statement time limit ends the wait with an
    error, which the middleware answers as closed."""
    from sqlalchemy.exc import DBAPIError
    from hypocurate.projects import view as pv
    engine, _ = own
    load(engine, stored())
    monkeypatch.setattr(pv, "OPEN_CHECK_TIMEOUT_MS", 200)
    with engine.connect() as holder:
        tx = holder.begin()
        holder.execute(text("LOCK TABLE project IN ACCESS EXCLUSIVE MODE"))
        with pytest.raises(DBAPIError, match="statement timeout"):
            pv.open_to_all(engine, SLUG, A.OPEN_PROJECT_KINDS)
        tx.rollback()


def test_an_uploaded_version_after_an_example_closes_every_version(own):
    """The reverse history of the mixed test: version 1 an example, version 2 uploaded."""
    engine, url = own
    load(engine, stored(), {**stored(), "slug": "mixed-test"})
    load(engine, {**stored(), "slug": "mixed-test", "version": 2, "replace_reason": "corrected load"})
    make_kind(engine, "mixed-test", "uploaded", version=2)
    c = make_client(engine, url)
    for path in addresses("mixed-test") + [f"/projects/mixed-test/{s}?version={v}" for s in ("result", "records")
                                           for v in (1, 2)]:
        resp = c.get(path)
        assert resp.status_code == 303 and resp.headers["location"] == "/login", path
    assert "mixed-test" not in c.get("/projects").text and "mixed-test" not in c.get("/").text


@pytest.mark.parametrize("kind", ["draft", None])
def test_an_unknown_or_missing_kind_is_closed(own, kind):
    engine, url = own
    load(engine, stored(), {**stored(), "slug": UPLOAD})
    with engine.begin() as conn:
        conn.execute(text("ALTER TABLE project ALTER COLUMN kind DROP NOT NULL"))
    make_kind(engine, UPLOAD, kind)
    c = make_client(engine, url)
    for path in addresses(UPLOAD):
        assert c.get(path).headers.get("location") == "/login", path
    assert UPLOAD not in c.get("/projects").text


# --- finding 1, the light version: the handler checks the versions it fetches ----------------------------------

PRIVATE_TITLE = "Private upload title 7Q3ZK"


@pytest.mark.parametrize("path", [f"/projects/{SLUG}", f"/projects/{SLUG}/claim", f"/projects/{SLUG}/records",
                                  f"/projects/{SLUG}/result", f"/projects/{SLUG}/export/records.csv"])
def test_a_private_version_committed_after_the_check_is_not_served(own, monkeypatch, path):
    """The middleware's check passes; before the handler runs, a private version 2 of the same slug is committed.
    The handler's own query sees it and answers as closed, with none of the private version's content."""
    from hypocurate.projects import view as pv
    engine, url = own
    load(engine, stored())
    real = pv.open_to_all

    def check_then_commit(*a, **k):
        ok = real(*a, **k)
        load(engine, {**stored(), "version": 2, "replace_reason": "a private correction", "title": PRIVATE_TITLE})
        make_kind(engine, SLUG, "uploaded", version=2)
        return ok
    monkeypatch.setattr(pv, "open_to_all", check_then_commit)
    resp = make_client(engine, url).get(path)
    assert resp.status_code == 303 and resp.headers["location"] == "/login"
    assert PRIVATE_TITLE not in resp.text


# --- finding 5: each records CSV is built once at load and served as stored ---------------------------------------

def _no_rebuild(monkeypatch):
    from hypocurate.pipeline import workbook
    from hypocurate.projects import steps
    def never(*a, **k):
        raise AssertionError("a records CSV may not be rebuilt on a request")
    for mod, name in ((steps, "records_csv"), (steps, "spall_records_csv"), (steps, "spall_records_csv_in"),
                      (workbook, "records_csv")):
        monkeypatch.setattr(mod, name, never)


def stored_csv(engine, slug, version=1):
    with engine.connect() as conn:
        return conn.execute(text("SELECT f.content FROM project_file f JOIN project p ON p.id = f.project_id "
                                 "WHERE p.slug = :s AND p.version = :v AND f.name = 'records.csv'"),
                            dict(s=slug, v=version)).scalar()


def test_the_spall_csv_is_the_stored_file_and_is_not_rebuilt_on_a_request(own, monkeypatch):
    from hypocurate.projects import steps
    engine, url = own
    load(engine, stored())
    stored_bytes = stored_csv(engine, SLUG)
    assert stored_bytes == steps.spall_records_csv(engine, pv_id(engine, SLUG)).encode("utf-8")   # a fresh build
    _no_rebuild(monkeypatch)
    for c in (make_client(engine, url), signed_in(engine, url)):
        resp = c.get(f"/projects/{SLUG}/export/records.csv")
        assert resp.status_code == 200 and resp.content == stored_bytes


def test_the_grain_size_csv_is_the_stored_file_equal_to_a_fresh_build_and_is_not_rebuilt(grain, monkeypatch):
    from hypocurate.pipeline import workbook
    engine, url, rid = grain
    stored_bytes = stored_csv(engine, GRAIN)
    assert stored_bytes == workbook.records_csv(engine, rid).encode("utf-8")
    _no_rebuild(monkeypatch)
    resp = make_client(engine, url).get(f"/projects/{GRAIN}/export/records.csv")
    assert resp.status_code == 200 and resp.content == stored_bytes


def test_after_a_corrected_version_the_csv_is_that_versions_stored_file_and_the_older_pages_stay_readable(own,
                                                                                                         monkeypatch):
    """The review of the merge 1 packet, points 4 and 5: the address serves the latest version's own stored bytes (not
    a rebuild, not another version's); it takes no version parameter, so an older version's CSV is not served; the
    older version's steps stay readable with ?version=."""
    engine, url = own
    load(engine, stored())
    v2 = stored()
    v2.update(version=2, replace_reason="a corrected label")
    v2["papers"][0]["reading"]["records"][0]["label"] = "AGA1-corrected"
    load(engine, v2)
    first, second = stored_csv(engine, SLUG, 1), stored_csv(engine, SLUG, 2)
    assert first != second and b"AGA1-corrected" in second
    _no_rebuild(monkeypatch)
    c = make_client(engine, url)
    for path in (f"/projects/{SLUG}/export/records.csv", f"/projects/{SLUG}/export/records.csv?version=1"):
        resp = c.get(path)
        assert resp.status_code == 200 and resp.content == second, path
        assert 'filename="hypocurate-spall-test-v2-records.csv"' in resp.headers["content-disposition"]
    old_page = c.get(f"/projects/{SLUG}/records?version=1")
    assert old_page.status_code == 200 and "AGA1" in old_page.text and "AGA1-corrected" not in old_page.text


def test_a_missing_stored_file_answers_as_closed_and_is_never_rebuilt(own, monkeypatch):
    engine, url = own
    load(engine, stored())
    with engine.begin() as conn:              # this test's own database: the append-only trigger lifted to remove it
        conn.execute(text("ALTER TABLE project_file DISABLE TRIGGER hc_project_file_append_only"))
        conn.execute(text("DELETE FROM project_file"))
    _no_rebuild(monkeypatch)
    resp = make_client(engine, url).get(f"/projects/{SLUG}/export/records.csv")
    assert resp.status_code == 303 and resp.headers["location"] == "/login"
    assert signed_in(engine, url).get(f"/projects/{SLUG}/export/records.csv").status_code == 404


def test_the_csv_is_not_under_static():
    from pathlib import Path
    static = Path(A.__file__).with_name("static")
    assert not [p for p in static.rglob("*") if p.suffix.lower() in (".csv", ".xlsx")]


def pv_id(engine, slug, version=1):
    with engine.connect() as conn:
        return conn.execute(text("SELECT id FROM project WHERE slug = :s AND version = :v"),
                            dict(s=slug, v=version)).scalar_one()


# --- finding 4: open pages change nothing, at every address, parameter and method ---------------------------------

# Every query parameter the open handlers read (hypocurate/web/app.py): the register's `review`, Help's `q`, and a
# project step's `version`, `paper`, `value` and `duplicates`. Each is exercised below with a good and a bad value.
OPEN_PARAMETERS = {"/assumptions": ["review"], "/help": ["q"], "/projects/{slug}/{step}": ["version", "paper", "value",
                                                                                         "duplicates", "job"]}
# Stage B merge 2 (step 4): `job` names a live reading on the Papers and Reading steps; without signing in it is ignored
# (live readings are for signed-in visitors only, owner 2026-11-30), as the cases below and the test after them show.


def read_only_engine(url):
    """An engine whose every transaction is read-only: the database refuses any write an open page might make."""
    from sqlalchemy import event
    from hypocurate.db.engine import make_engine
    e = make_engine(url)

    @event.listens_for(e, "connect")
    def _read_only(dbapi_connection, _record):
        with dbapi_connection.cursor() as cur:
            cur.execute("SET default_transaction_read_only = on")
        dbapi_connection.commit()
    return e


@pytest.fixture
def nothing_may_be_called(monkeypatch):
    """The model, billing and job clients replaced by ones that fail the test if an open page calls them."""
    import litellm
    from hypocurate.pipeline import orchestrator, queries
    from hypocurate.pipeline.agents import spend
    from hypocurate.projects import results
    called = []
    def fail(name):
        def _f(*a, **k):
            called.append(name)
            raise AssertionError(f"an open page called {name}")
        return _f
    for mod, name in ((litellm, "completion"), (litellm, "acompletion"), (queries, "dispatch"),
                      (orchestrator, "run"), (results, "rerun"), (spend, "reserve")):
        if hasattr(mod, name):
            monkeypatch.setattr(mod, name, fail(f"{mod.__name__}.{name}"))
    return called


def value_id(engine, slug=SLUG):
    with engine.connect() as conn:
        return conn.execute(text("SELECT v.id FROM reader_value v JOIN reader_record rr ON rr.id = v.record_id "
                                 "JOIN reading r ON r.id = rr.reading_id JOIN project_paper pp ON pp.id = "
                                 "r.project_paper_id JOIN project p ON p.id = pp.project_id WHERE p.slug = :s "
                                 "AND v.used LIMIT 1"), dict(s=slug)).scalar_one()


def test_the_read_only_engine_refuses_a_write(own):
    engine, url = own
    ro = read_only_engine(url)
    try:
        from sqlalchemy.exc import DBAPIError
        with pytest.raises(DBAPIError, match="read-only transaction"):
            with ro.begin() as conn:
                conn.execute(text("CREATE TABLE should_not_exist (x int)"))
    finally:
        ro.dispose()


def test_every_open_address_and_parameter_reads_with_the_database_refusing_writes(own, nothing_may_be_called):
    engine, url = own
    load(engine, stored())
    vid = value_id(engine)
    ro = read_only_engine(url)
    try:
        c = make_client(ro, url)
        cases = list(OPEN) + [
            "/assumptions?review=not_reviewed", "/assumptions?review=nonsense", "/help?q=yield", "/help?q=%3Cscript%3E",
            f"/projects/{SLUG}/result?version=1", f"/projects/{SLUG}/result?version=99",
            f"/projects/{SLUG}/result?version=abc", f"/projects/{SLUG}/records?paper=1",
            f"/projects/{SLUG}/records?paper=999", f"/projects/{SLUG}/records?paper=1&value={vid}",
            f"/projects/{SLUG}/records?paper=1&value=999999", f"/projects/{SLUG}/records?paper=1&duplicates=1",
            f"/projects/{SLUG}/records?duplicates=abc", f"/projects/{SLUG}/reading?job=1",
            f"/projects/{SLUG}/papers?job=1", f"/projects/{SLUG}/reading?job=abc"]
        for path in cases:
            resp = c.get(path)
            assert resp.status_code in (200, 303, 404, 422), (path, resp.status_code)
            if resp.status_code == 303:
                assert resp.headers["location"].startswith(f"/projects/{SLUG}/"), path
            head = c.head(path)               # FastAPI's GET routes answer HEAD 405: no body, no handler run
            assert head.status_code in (200, 303, 404, 405, 422) and head.content == b"", (path, head.status_code)
        assert nothing_may_be_called == []
    finally:
        ro.dispose()


@pytest.mark.parametrize("method", ["OPTIONS", "PATCH", "POST", "PUT", "DELETE", "TRACE"])
def test_every_other_method_on_an_open_example_needs_sign_in(own, method):
    engine, url = own
    load(engine, stored())
    c = make_client(engine, url)
    for path in OPEN + [p + "/" for p in OPEN if p != "/"]:
        resp = c.request(method, path, follow_redirects=False)
        assert resp.status_code == 303 and resp.headers["location"] == "/login", (method, path)


def test_head_reads_an_open_example_and_trailing_slashes_need_sign_in(own):
    engine, url = own
    load(engine, stored())
    c = make_client(engine, url)
    for path in OPEN:                         # let through to the route, which declares GET only: 405, no body
        resp = c.head(path, follow_redirects=False)
        assert resp.status_code == 405 and resp.content == b"", path      # observed (the review of the packet, D)
    for path in [p + "/" for p in OPEN if p != "/"]:
        for method in ("GET", "HEAD"):
            resp = c.request(method, path, follow_redirects=False)
            assert resp.status_code == 303 and resp.headers["location"] == "/login", (method, path)


def test_the_listed_parameters_are_every_parameter_the_open_handlers_take():
    """A parameter added to an open handler fails here until it is listed above and exercised."""
    import inspect
    src = inspect.getsource(A)
    for route, handler in (("/assumptions", "assumptions_page"), ("/help", "help_page"),
                           ("/projects/{slug}/{step}", "project_step"), ("/", "home"), ("/projects", "projects_page"),
                           ("/projects/{slug}", "project_start"), ("/projects/{slug}/export/records.csv",
                                                                   "project_records_csv")):
        m = re.search(rf"def {handler}\((.*?)\):", src, re.S)
        args = [a.split(":")[0].strip() for a in m.group(1).split(",") if a.strip()]
        args = [a for a in args if a not in ("request", "slug", "step")]
        assert sorted(args) == sorted(OPEN_PARAMETERS.get(route, [])), (route, args)
    assert "query_params" not in src.split("def project_step", 1)[1].split("@app.", 1)[0]


# --- finding 8: distinctive private values never reach an open page ------------------------------------------------

PLANTED_NAME = "Planted Signer QX7"
PLANTED_SPEND = "4,321.87"
PLANTED_TITLE = "Private upload title ZK41"
PLANTED_SHOT = "PRIVSHOT-91"
PLANTED_VALUE = "8.81237"
PLANTED_QUOTE = "planted private quote 55RW"
PLANTED_MATERIAL = "privatium"
PLANTED = (PLANTED_NAME, PLANTED_SPEND, PLANTED_TITLE, PLANTED_SHOT, PLANTED_VALUE, PLANTED_QUOTE, PLANTED_MATERIAL)


def private_upload():
    import copy
    e = copy.deepcopy({**stored(), "slug": UPLOAD, "title": PLANTED_TITLE})
    paper = e["papers"][0]
    paper["material"] = PLANTED_MATERIAL
    rec = paper["reading"]["records"][0]
    rec["label"] = PLANTED_SHOT
    rec["values"][0]["raw"].update(text=PLANTED_VALUE, value=float(PLANTED_VALUE), quote=PLANTED_QUOTE)
    return e


def leaks(resp) -> list[str]:
    seen = resp.content.decode("utf-8", "replace") + "\n" + "\n".join(f"{k}: {v}" for k, v in resp.headers.items())
    return [x for x in PLANTED if x in seen]


def test_no_private_value_reaches_an_open_page_link_header_or_export(own, monkeypatch):
    from decimal import Decimal
    from hypocurate.pipeline.agents import spend
    from hypocurate.projects import results as pr
    from hypocurate.projects import view as pv
    engine, url = own
    load(engine, stored(), private_upload())
    make_kind(engine, UPLOAD, "uploaded")
    pr.rerun(engine, pv.project(engine, SLUG), by=PLANTED_NAME)          # a sign-in name stored with a re-run
    monkeypatch.setattr(spend, "month_total", lambda conn: Decimal(PLANTED_SPEND.replace(",", "")))
    private_value = value_id(engine, UPLOAD)
    signed = signed_in(engine, url, name=PLANTED_NAME)
    # the planted values are reachable signed in, so their absence below is not an accident of the fixture
    assert PLANTED_NAME in signed.get(f"/projects/{SLUG}/result").text
    assert PLANTED_SPEND in signed.get(f"/projects/{SLUG}/result").text
    assert PLANTED_TITLE in signed.get("/projects").text and PLANTED_SHOT in signed.get(f"/projects/{UPLOAD}/records").text
    c = make_client(engine, url)
    addresses_ = OPEN + addresses(UPLOAD) + [
        f"/projects/{SLUG}/result?version=99", f"/projects/{SLUG}/records?version=2", f"/projects/{SLUG}/records?paper=2",
        f"/projects/{SLUG}/records?paper=1&value={private_value}", f"/projects/{SLUG}/records?paper=1&duplicates=1",
        "/help?q=" + PLANTED_TITLE.split()[0], "/assumptions?review=not_reviewed", "/login", "/health",
        "/static/style.css", f"/projects/{NOT_THERE}", "/runs/1", "/queries"]
    for path in addresses_:
        resp = c.get(path, follow_redirects=False)
        assert leaks(resp) == [], (path, leaks(resp))
        if resp.status_code in (301, 302, 303, 307):
            assert leaks(c.get(path, follow_redirects=True)) == [], path
    # the re-run is listed to everyone, without the name of the person who ran it
    text_ = plain(c.get(f"/projects/{SLUG}/result").text)
    assert "Latest re-run, " in text_ and PLANTED_NAME not in text_


def test_no_review_note_or_other_query_reaches_the_grain_size_examples_open_pages(grain):
    """A query outside the example's run, returned for edits with a planted reviewer's name and note: none of it is
    on the example's open pages or in its CSV."""
    import test_orchestrator as to
    from hypocurate.pipeline import queries
    engine, url, rid = grain
    note, reviewer = "planted review note 3TQ8", "Planted Reviewer M2V"
    q = queries.create(engine, to.FCC_CLAIM + " (planted other query)", ("mpea",))
    queries.submit(engine, q.version_id)
    queries.return_for_edits(engine, q.version_id, by=reviewer, comment=note)
    c = make_client(engine, url)
    for path in addresses(GRAIN) + ["/", "/projects"]:
        resp = c.get(path, follow_redirects=True)
        body = resp.content.decode("utf-8", "replace") + str(resp.headers)
        assert note not in body and reviewer not in body and "planted other query" not in body, path


def test_the_grain_size_re_run_shows_its_result_box_under_the_button(grain):
    """Owner, 2026-11-29 (stop 4, fix 1): the same box on the grain-size Result: a re-run of a finished run matches,
    with every stored analysis compared, and its numbers side by side with the stored ones."""
    import re as re_
    from test_web_runs import token
    engine, url, _ = grain
    c = signed_in(engine, url)
    r = c.post(f"/projects/{GRAIN}/rerun", data={"csrf_token": token(c)})
    assert r.status_code == 303 and r.headers["location"] == f"/projects/{GRAIN}/result#rerun-result"
    page = c.get(f"/projects/{GRAIN}/result").text
    box = page[page.index('id="rerun-result"') - 60:]
    box = box[:box.index("</div>")]
    assert 'class="rerun-result match"' in box
    assert re_.search(r"Re-run finished: the same numbers as stored \(every one of the run.s \d+ stored analyses\)",
                      plain(box).replace("&#39;", "'"))
    cells = re_.findall(r"<td>([^<]*)</td>", box)
    assert cells[0] == "Slope" and cells[1] == cells[2] and cells[4] == cells[5] and cells[7] == cells[8]
