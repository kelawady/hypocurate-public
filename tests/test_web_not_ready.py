"""Stage B merge 2, step 12: Stage B list item 28 (owner, 2026-11-30).

Home and the projects list read the `project` table (merge 1, 0011). On a database that was never migrated, or one
below 0011, they answered 500 ("relation project does not exist"). They now answer 503 with "The database is not
ready", and say nothing more. This cannot happen on Render (the pre-deploy migrates before the new code serves); it
keeps local starts and CI's smoke step honest. No model is called."""
from __future__ import annotations

import pytest

from hypocurate.db import migrate
from hypocurate.db.engine import make_engine
from test_web_runs import make_client, plain, signed_in

WORDS = "The database is not ready: it has not been brought up to this version of the site."


@pytest.fixture
def never_migrated(empty_database):
    e = make_engine(empty_database)
    yield e, empty_database
    e.dispose()


@pytest.fixture
def at_0010(empty_database):
    e = make_engine(empty_database)
    migrate.upgrade(e, "0010")
    yield e, empty_database
    e.dispose()


@pytest.mark.parametrize("which", ["never_migrated", "at_0010"])
@pytest.mark.parametrize("path", ["/", "/projects"])
def test_home_and_the_projects_list_say_the_database_is_not_ready(request, which, path):
    engine, url = request.getfixturevalue(which)
    for c in (make_client(engine, url),) + ((signed_in(engine, url),) if which == "at_0010" else ()):
        resp = c.get(path)
        assert resp.status_code == 503, (which, path, resp.status_code)
        s = plain(resp.text)
        assert WORDS in s and "relation" not in s and "Traceback" not in s


def test_a_migrated_database_is_ready(own):
    engine, url = own
    assert make_client(engine, url).get("/").status_code == 200
    assert WORDS not in plain(signed_in(engine, url).get("/projects").text)


@pytest.fixture
def own(migrated_database):
    e = make_engine(migrated_database)
    yield e, migrated_database
    e.dispose()


def test_any_other_database_error_is_not_called_not_ready(own, monkeypatch):
    from sqlalchemy.exc import ProgrammingError
    from hypocurate.projects import view as pv

    class Orig(Exception):
        sqlstate = "42501"                          # permission denied: not a missing table
    engine, url = own

    def broken(engine):
        raise ProgrammingError("SELECT …", {}, Orig("permission denied"))
    monkeypatch.setattr(pv, "latest", broken)
    with pytest.raises(ProgrammingError):
        make_client(engine, url).get("/")
