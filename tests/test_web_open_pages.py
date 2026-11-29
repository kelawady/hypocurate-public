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
