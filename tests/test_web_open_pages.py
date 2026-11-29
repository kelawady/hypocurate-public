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
STEPS = ("claim", "plan", "papers", "reading", "records", "dataset", "result", "export")
OPEN = ["/", "/projects", "/help", "/assumptions", f"/projects/{SLUG}", f"/projects/{SLUG}/export/records.csv"] + \
       [f"/projects/{SLUG}/{s}" for s in STEPS]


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
    the kind rule is removed and the append-only trigger lifted for this one change of an already loaded project."""
    with engine.begin() as conn:
        conn.execute(text("ALTER TABLE project DROP CONSTRAINT IF EXISTS ck_project_kind"))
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
