"""The web service (PRD Section 6): login, health page, the read-only assumptions register (step 4b, /assumptions),
and from step 10a the run pages: the runs list, the run viewer, the confirmation of the question as tested, and cancel.

Every page needs the shared login except exactly /login and /health, and the
files under /static/. The session is a signed cookie (Starlette
SessionMiddleware, itsdangerous) holding {"signed_in": true, "name": ..., "csrf": ...}
(step 10a: the name given at sign-in and the token every write carries; `web/security.py`); in
production it is sent over HTTPS only. There is no server-side session record:
rotating SESSION_SECRET ends every session (README, "Sessions").

The web service never calls a model, never claims a run and never runs a pipeline stage (step 10 brief). It reads
through `pipeline.run_view` and writes only through the pipeline's own functions: `confirmation.confirm` and
`queries.cancel` in 10a. A confirmed run is taken up by the worker; closing the browser or restarting this service
never affects a run (criterion 14.4).

Step 10b, fix round 1: every write passes the signed-in name (recorded in `action_record`), and every form that writes
to a query sends the version it showed and its fingerprint, which the pipeline checks under the version lock.
"""
from __future__ import annotations

import asyncio
import logging
from decimal import Decimal, InvalidOperation
import re
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from markupsafe import Markup
from sqlalchemy import Engine
from starlette.concurrency import run_in_threadpool
from starlette.middleware.sessions import SessionMiddleware

from hypocurate import assumptions
from hypocurate.config import Settings, load_settings
from hypocurate.db.engine import database_reachable, make_engine
from hypocurate.db.migrate import schema_status
from hypocurate.web import dial, glossary, security, textfmt
from hypocurate.web.login_throttle import Attempt, LoginThrottle

HERE = Path(__file__).resolve().parent
SESSION_COOKIE = "hypocurate_session"
SESSION_MAX_AGE = 12 * 60 * 60
PUBLIC_PATHS = frozenset({"/login", "/health"})  # exact matches only
# Stage B merge 1, step 9 (owner's decision 1, 2026-11-29: option A; a safeguard change, stop 3): the example projects
# are read-only without signing in. Only GET and HEAD of these addresses are open; every other address, and every
# other method on these, needs sign-in, as before. Nothing open writes to the database or spends: each open route only
# reads. tests/test_web_open_pages.py walks every route of the app and checks that no other address is open.
OPEN_READ_METHODS = frozenset({"GET", "HEAD"})
OPEN_READ_PATHS = frozenset({"/", "/projects", "/help", "/assumptions"})
OPEN_PROJECT_PATH = re.compile(r"^/projects/(?P<slug>[a-z0-9-]+)(?:/(?:claim|plan|papers|reading|records|dataset|"
                               r"result|export)|/export/records\.csv)?$")
# Owner, 2026-11-29 (the change required with the approval of stop 3): the open rule depends on the project, not only
# on the address. Without signing in, a project's pages and CSV open only when every version of the slug is of one of
# these kinds; any other kind, and a slug that does not exist, send the visitor to sign in, the same answer for both,
# so it does not reveal which projects exist. Home and the projects list show only these kinds without signing in.
# Merge 2's uploaded papers are another kind, and so are signed-in only.
OPEN_PROJECT_KINDS = frozenset({"example"})
# Owner, 2026-11-29 (the second-model review of stop 3, findings 2 and 6): and only these published slugs, checked
# first, before any database connection, so an unlisted slug costs no lookup. A slug opens only when it is on this list
# AND every version is of an open kind. If the database check fails or takes longer than its limit, the page stays
# closed with a generic answer (OPEN_CHECK_FAILED) and no handler runs.
OPEN_PROJECT_SLUGS = frozenset({"grain-size-fcc-run-11", "spall-strength-30-papers"})
OPEN_CHECK_SECONDS = 3.0
OPEN_CHECK_FAILED = "This page could not be opened just now. Try again later."
STATIC_PREFIX = "/static/"
# What the run page says after an action: fixed words, chosen by a fixed key (never text from the address).
DONE = {"confirmed": "Confirmed under your name. The run waits for a worker to take it up; this page updates by itself.",
        "cancelled": "Cancelled under your name."}
# Stage B list item 28: what Home and the projects list say on a database without the project table (status 503).
NOT_READY = "The database is not ready: it has not been brought up to this version of the site."
UNDEFINED_TABLE = "42P01"        # PostgreSQL's code for a relation that does not exist
ALREADY_SIGNED_IN = "You are signed in as {name}. To act under another name, sign out first, then sign in again."

templates = Jinja2Templates(directory=HERE / "templates")


def _info(key: str) -> Markup:
    """An information button (PRD 9.7) with the glossary's text; opens on hover, focus and click, closes on Escape
    or when focus leaves (static/info.js)."""
    e = glossary.entry(key)
    tip = f"tip-{key}"
    return Markup(
        f'<span class="info"><button type="button" class="info-button" aria-label="Explain: {Markup.escape(e["term"])}"'
        f' aria-describedby="{tip}" aria-expanded="false">i</button>'
        f'<span class="info-text" role="tooltip" id="{tip}" hidden>{Markup.escape(e["text"])}</span></span>')


def _term(key: str) -> Markup:
    """A glossary term's name with its information button (PRD 9.7)."""
    return Markup(f'<span class="term">{Markup.escape(glossary.entry(key)["term"])}{_info(key)}</span>')


# The terms of the results statement and the calibration, each with its button (PRD 9.7: every row of the record
# of statistical significance has one).
STATEMENT_TERMS = ("sig_estimate", "sig_test", "sig_validity", "sig_data", "sig_suff", "sig_source", "sig_other", "cal")
templates.env.globals.update(info=_info, dial=dial.svg, term=_term, statement_terms=STATEMENT_TERMS)


def _minutes(seconds):
    from hypocurate.projects.live import minutes_seconds
    return minutes_seconds(seconds)


def _frozen() -> str:
    from hypocurate.reading.freeze import V2_FROZEN
    return V2_FROZEN


templates.env.globals.update(minutes=_minutes, frozen=_frozen())   # Stage B merge 2: the Reading screen
templates.env.filters.update(units=textfmt.units, model_text=textfmt.model_text)


def record_caps(app: FastAPI) -> bool:
    """The cap values the web service holds, recorded when they changed (owner, 2026-11-29, decision 5). Called once
    when the service starts (`web/main.py`), never when a page is built or read: an open page writes nothing. A
    database that cannot take it (not migrated, or away) does not stop the site; the next start records them."""
    from hypocurate.reading import caps as reading_caps
    try:
        reading_caps.record_seen(app.state.engine, "web")
        reading_caps.record_paused(app.state.engine, "web")     # the pause switch (owner, 2026-12-03)
        return True
    except reading_caps.CapSettingError:       # review point 9: a bad setting is never swallowed
        raise
    except Exception as error:  # noqa: BLE001
        logging.getLogger("hypocurate.web").warning("cap values not recorded: %s", type(error).__name__)
        return False


def create_app(
    settings: Settings | None = None,
    engine: Engine | None = None,
    login_throttle: LoginThrottle | None = None,
    register: list[dict] | None = None,
) -> FastAPI:
    settings = settings or load_settings()
    engine = engine or make_engine(settings.database_url)
    throttle = login_throttle or LoginThrottle()
    # Read and validated once at start: an invalid register stops the service starting.
    if register is None:
        register = assumptions.load_register()
    else:
        assumptions.validate(register)
    glossary.entries()  # likewise the glossary
    # Stage B merge 2 (step 6): an unusable cap setting stops the service starting, rather than running uncapped.
    from hypocurate.reading import caps as reading_caps
    reading_caps.values()
    reading_caps.paused()                 # likewise the pause switch (owner, 2026-12-03)
    app_engine = engine

    app = FastAPI(title="HypoCurate", docs_url=None, redoc_url=None, openapi_url=None)
    app.state.engine = app_engine

    @app.middleware("http")
    async def require_login(request: Request, call_next):
        path = request.url.path
        if not request.session.get("signed_in"):
            project_path = OPEN_PROJECT_PATH.match(path) if request.method in OPEN_READ_METHODS else None
            public = path in PUBLIC_PATHS or path.startswith(STATIC_PREFIX) or (
                request.method in OPEN_READ_METHODS and path in OPEN_READ_PATHS)
            if not public and project_path is not None and project_path["slug"] in OPEN_PROJECT_SLUGS:
                from hypocurate.projects import view as pv
                try:
                    public = await asyncio.wait_for(run_in_threadpool(
                        pv.open_to_all, engine, project_path["slug"], OPEN_PROJECT_KINDS), OPEN_CHECK_SECONDS)
                except Exception:       # a failed or slow check keeps the page closed: no project content, no handler
                    return PlainTextResponse(OPEN_CHECK_FAILED, status_code=503, headers={"Cache-Control": "no-store"})
            if not public:
                return RedirectResponse("/login", status_code=303)
        return await call_next(request)

    # Added after require_login so that it runs first and the session is available.
    app.add_middleware(
        SessionMiddleware,
        secret_key=settings.session_secret,
        session_cookie=SESSION_COOKIE,
        max_age=SESSION_MAX_AGE,
        same_site="lax",
        https_only=settings.production,
    )
    app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")

    def page(request: Request, name: str, context: dict, status_code: int = 200, spending: bool = True):
        """A page with the menu: the signed-in name (or a sign-in link on an open page read without signing in), the
        session's form token, and the spending line (signed in only, on the pages that read the database; the home
        and assumptions pages do not)."""
        from hypocurate.pipeline import run_view
        return templates.TemplateResponse(request, name, {
            **context, "signed_in_as": request.session.get("name") or "", "signed_in": bool(request.session.get("signed_in")),
            "csrf_token": security.csrf_token(request), "csrf_field": security.CSRF_FIELD,
            "spending": run_view.spending(engine) if spending and request.session.get("signed_in") else None},
            status_code=status_code)

    def open_kinds(request: Request) -> frozenset[str] | None:
        """The kinds a visitor may read: every kind signed in (None), OPEN_PROJECT_KINDS otherwise."""
        return None if request.session.get("signed_in") else OPEN_PROJECT_KINDS

    def not_ready(request: Request, error: Exception) -> Response:
        """Stage B list item 28 (owner, 2026-11-30): a database that was never migrated, or is below 0011, has no
        `project` table; Home and the projects list say so with 503 instead of failing with 500. Any other error is
        raised as before."""
        if getattr(getattr(error, "orig", None), "sqlstate", None) != UNDEFINED_TABLE:
            raise error
        return templates.TemplateResponse(request, "not_ready.html", {"words": NOT_READY}, status_code=503)

    def closed() -> RedirectResponse:
        """The answer to a visitor who has not signed in, for a project that is not open: the middleware's own."""
        return RedirectResponse("/login", status_code=303)

    def project_cards(request: Request, examples_only: bool = False) -> list[dict]:
        """Home's and the projects list's cards: each project's latest version, with its sources in words. Without
        signing in, only the published slugs (OPEN_PROJECT_SLUGS) whose every version is of an open kind."""
        from hypocurate.projects import view as pv
        cards = []
        kinds = open_kinds(request)
        rows = pv.latest(engine)
        if examples_only:        # Home (merge 2, step 10): the examples' cards only; uploads are on the projects list
            rows = [r for r in rows if all(k == "example" for k in r["kinds"])]
        if kinds is not None:
            rows = [r for r in rows if r["slug"] in OPEN_PROJECT_SLUGS and all(k in kinds for k in r["kinds"])]
        for row in rows:
            try:
                p = pv.project(engine, row["slug"], open_kinds=kinds)
            except pv.NotOpen:
                continue
            n = len(p["papers"])
            sources = f"the MPEA dataset and {n} papers" if p["run"] is not None else f"{n} papers"
            cards.append({"p": p, "sources": sources})
        return cards

    @app.get("/", response_class=HTMLResponse)
    def home(request: Request):
        # Stage B merge 1 (owner, 2026-11-29): the two finished examples first.
        from hypocurate.projects import view as pv
        from sqlalchemy.exc import ProgrammingError
        from hypocurate.projects import live as lv
        try:
            examples = project_cards(request, examples_only=True)
        except ProgrammingError as error:
            return not_ready(request, error)
        # Step 11 (the estimate's Home): one card saying what a signed-in visitor can do, read a paper of their own,
        # pointing to the upload card on the example that takes uploads.
        upload_to = next((x["p"]["slug"] for x in examples if lv.can_reread(x["p"])), None)
        return page(request, "home.html", {"examples": examples, "steps": pv.STEPS, "upload_to": upload_to},
                    spending=False)

    @app.get("/projects", response_class=HTMLResponse)
    def projects_page(request: Request):
        from sqlalchemy.exc import ProgrammingError
        try:
            cards = project_cards(request)
        except ProgrammingError as error:
            return not_ready(request, error)
        return page(request, "projects.html", {"projects": [x for x in cards if x["p"]["kind"] == "example"],
                                               "others": [x for x in cards if x["p"]["kind"] != "example"]})

    @app.get("/projects/{slug}")
    def project_start(request: Request, slug: str):
        from hypocurate.projects import view as pv
        try:
            p = pv.project(engine, slug, open_kinds=open_kinds(request))
        except pv.NotOpen:
            return closed()
        except pv.NoSuchProject as error:
            raise HTTPException(status_code=404, detail=str(error)) from None
        if p["upload"]:      # an upload opens on its reading (merge 2, step 10); a deleted one on its stub
            u = p["upload"]
            where = "papers" if u["removed"] or not u["job_id"] else f"reading?job={u['job_id']}"
            return RedirectResponse(f"/projects/{slug}/{where}", status_code=303)
        # A finished example opens on its result; any other project on its first step.
        return RedirectResponse(f"/projects/{slug}/{'result' if p['stored'] else 'claim'}", status_code=303)

    # --- the light upload (Stage B merge 2, step 10; owner, 2026-11-29). Signed in only: none of these addresses is
    # open (OPEN_PROJECT_PATH), and an upload's own pages are closed by the open rule's kinds. -----------------------

    @app.post("/projects/{slug}/upload")
    async def project_upload(request: Request, slug: str, csrf_token: str = Form(""),
                             file: UploadFile | None = File(None)):
        """One PDF from the spall example's Papers screen: a project of its own, and its first reading queued under
        the same caps as a re-read. A refusal goes back to the card with fixed words; nothing is stored."""
        import secrets
        from hypocurate.db import models as M
        from hypocurate.projects import live as lv
        from hypocurate.projects import uploads
        from hypocurate.projects import view as pv
        security.check_csrf(request, csrf_token)
        name = security.signed_in_name(request)
        try:
            p = await run_in_threadpool(pv.project, engine, slug)
        except pv.NoSuchProject as error:
            raise HTTPException(status_code=404, detail=str(error)) from None
        if not lv.can_reread(p):
            raise HTTPException(status_code=404, detail="papers are uploaded from the spall example's Papers screen")
        back = RedirectResponse(f"/projects/{slug}/papers#upload", status_code=303)
        try:
            if file is None:
                raise uploads.UploadRefused("No file was chosen.")
            data = await file.read(M.UPLOAD_MAX_BYTES + 1)      # never more than the limit and one byte in memory
            visit = request.session.get("visit")
            if not isinstance(visit, str) or len(visit) != 32:
                visit = request.session["visit"] = secrets.token_hex(16)   # one visit: one sign-in
            made, job = await run_in_threadpool(uploads.queue, engine, data, file.filename, name, visit)
        except uploads.UploadRefused as refused:
            request.session["upload_refused"] = str(refused)
            return back
        except lv.CapReached as error:
            request.session["upload_refused"] = uploads.cap_words(error)
            return back
        finally:
            if file is not None:
                await file.close()
        return RedirectResponse(f"/projects/{made}/reading?job={job}", status_code=303)

    def upload_project(request: Request, slug: str):
        from hypocurate.projects import view as pv
        try:
            p = pv.project(engine, slug)
        except pv.NoSuchProject as error:
            raise HTTPException(status_code=404, detail=str(error)) from None
        if not p["upload"]:
            raise HTTPException(status_code=404, detail="only an uploaded paper can be deleted")
        return p

    @app.get("/projects/{slug}/remove", response_class=HTMLResponse)
    def project_remove_form(request: Request, slug: str):
        """Asks once before an upload is deleted."""
        from hypocurate.projects import view as pv
        p = upload_project(request, slug)
        return page(request, "upload_remove.html", {"p": p, "u": p["upload"], "steps": pv.UPLOAD_STEPS,
                                                    "latest_version": p["version"]})

    @app.post("/projects/{slug}/remove")
    def project_remove(request: Request, slug: str, csrf_token: str = Form("")):
        """Deletes the upload's PDF and records; the project stays as the stub (the one exception to append-only)."""
        from hypocurate.projects import uploads
        security.check_csrf(request, csrf_token)
        name = security.signed_in_name(request)
        p = upload_project(request, slug)
        try:
            uploads.remove(engine, p["id"], name)
        except uploads.NotRemoved as error:
            raise HTTPException(status_code=409, detail=str(error)) from None
        return RedirectResponse(f"/projects/{slug}", status_code=303)

    @app.post("/projects/{slug}/rerun")
    def project_rerun(request: Request, slug: str, csrf_token: str = Form("")):
        """Re-run the test (owner, 2026-11-29): the same records and the same locked plan, the statistics again, no
        model call; stored beside the stored result, never changing it."""
        from hypocurate.projects import results as pr
        from hypocurate.projects import view as pv
        security.check_csrf(request, csrf_token)
        name = security.signed_in_name(request)
        try:
            p = pv.project(engine, slug)
        except pv.NoSuchProject as error:
            raise HTTPException(status_code=404, detail=str(error)) from None
        pr.rerun(engine, p, by=name)
        request.session["rerun_finished"] = slug          # the next Result page says "Re-run finished" (owner)
        return RedirectResponse(f"/projects/{slug}/result#rerun-result", status_code=303)

    @app.post("/projects/{slug}/papers/{position}/reread")
    def project_reread(request: Request, slug: str, position: int, csrf_token: str = Form("")):
        """Re-read a paper (Stage B merge 2, step 4): queues a reading job for the worker; the stored records are never
        changed. Signed in only (the middleware), with the form's token."""
        import secrets
        from hypocurate.projects import live as lv
        from hypocurate.projects import view as pv
        security.check_csrf(request, csrf_token)
        name = security.signed_in_name(request)
        try:
            p = pv.project(engine, slug)
        except pv.NoSuchProject as error:
            raise HTTPException(status_code=404, detail=str(error)) from None
        visit = request.session.get("visit")
        if not isinstance(visit, str) or len(visit) != 32:
            visit = request.session["visit"] = secrets.token_hex(16)   # one visit: one sign-in (merge 2 plan, 5.2)
        try:
            job = lv.queue_reread(engine, p, position, by=name, visit=visit)
        except lv.CannotReread as error:
            raise HTTPException(status_code=404, detail=str(error)) from None
        except lv.CapReached as error:        # step 11 turns the button off and says why; this is the backstop
            raise HTTPException(status_code=409, detail=str(error)) from None
        return RedirectResponse(f"/projects/{slug}/reading?job={job}", status_code=303)

    @app.post("/projects/{slug}/readings/{job_id}/stop")
    def project_reading_stop(request: Request, slug: str, job_id: int, csrf_token: str = Form("")):
        """Stop this reading: a queued one ends at once; a running one sends no further request."""
        from hypocurate.projects import live as lv
        from hypocurate.projects import view as pv
        security.check_csrf(request, csrf_token)
        name = security.signed_in_name(request)
        try:
            p = pv.project(engine, slug)
        except pv.NoSuchProject as error:
            raise HTTPException(status_code=404, detail=str(error)) from None
        if lv.stop(engine, p["id"], job_id, by=name) is None:
            raise HTTPException(status_code=404, detail=f"no reading {job_id}")
        return RedirectResponse(f"/projects/{slug}/reading?job={job_id}", status_code=303)

    @app.get("/projects/{slug}/readings/{job_id}/state", response_class=HTMLResponse)
    def project_reading_state(request: Request, slug: str, job_id: int):
        """The live reading's state, for the page's polling script (signed in only: not an open address)."""
        from hypocurate.projects import live as lv
        from hypocurate.projects import view as pv
        try:
            p = pv.project(engine, slug)
        except pv.NoSuchProject as error:
            raise HTTPException(status_code=404, detail=str(error)) from None
        shown = lv.screen(engine, p["id"], job_id)
        if shown is None:
            raise HTTPException(status_code=404, detail=f"no reading {job_id}")
        return templates.TemplateResponse(request, "_reading_state.html", {
            "p": p, "job": shown, "csrf_token": security.csrf_token(request), "csrf_field": security.CSRF_FIELD})

    @app.get("/projects/{slug}/figures/{value_id}.png")
    def project_figure_crop(request: Request, slug: str, value_id: int):
        """The figure a value was read from, cut from the paper's PDF (Stage B merge 2, step 5). Signed-in visitors only
        (owner, 2026-12-01): not an open address. Never sent to a model."""
        from hypocurate.projects import crops
        from hypocurate.projects import view as pv
        try:
            p = pv.project(engine, slug)
        except pv.NoSuchProject as error:
            raise HTTPException(status_code=404, detail=str(error)) from None
        png = crops.crop(engine, p["id"], value_id)
        if png is None:
            raise HTTPException(status_code=404, detail="no figure crop for this value")
        return Response(png, media_type="image/png", headers={"Cache-Control": "private, max-age=300"})

    @app.get("/projects/{slug}/export/records.csv")
    def project_records_csv(request: Request, slug: str):
        """A project version's records CSV (Stage B merge 1, step 8): the bytes stored when the version was loaded,
        served after the access check and never rebuilt on a request (owner, 2026-11-29, the second-model review of
        stop 3, finding 5). For an example tested by a site run they are that run's records CSV, at the project's own
        address, so that no run address is opened; its workbook stays sign-in only. No stored file: closed."""
        from hypocurate.projects import bundle as pb
        from hypocurate.projects import view as pv
        try:
            p = pv.project(engine, slug, open_kinds=open_kinds(request))
        except pv.NotOpen:
            return closed()
        except pv.NoSuchProject as error:
            raise HTTPException(status_code=404, detail=str(error)) from None
        if p["upload"]:     # an upload's CSV, built from its own reading when asked for (signed in only: the open rule)
            from hypocurate.projects import steps as ps
            if p["upload"]["removed"] or not p["upload"]["reading_id"]:
                raise HTTPException(status_code=404, detail=f"no records for {slug}")
            body = ps.spall_records_csv(engine, p["id"], p["upload"]["reading_id"])
            return Response(body.encode(), media_type="text/csv; charset=utf-8",
                            headers={"Content-Disposition": f'attachment; filename="hypocurate-{slug}-records.csv"',
                                     "Cache-Control": "no-store"})
        data = pb.stored_file(engine, p["id"], "records.csv")
        if data is None:
            if open_kinds(request) is not None:
                return closed()
            raise HTTPException(status_code=404, detail=f"no stored records file for {slug}")
        return Response(data, media_type="text/csv; charset=utf-8",
                        headers={"Content-Disposition": f'attachment; filename="hypocurate-{slug}-v{p["version"]}-records.csv"',
                                 "Cache-Control": "no-store"})

    @app.get("/projects/{slug}/{step}", response_class=HTMLResponse)
    def project_step(request: Request, slug: str, step: str, version: int | None = Query(None),
                     paper: int | None = Query(None), value: int | None = Query(None),
                     duplicates: int = Query(0), job: str | None = Query(None)):
        from hypocurate.projects import view as pv
        if step not in pv.STEP_KEYS:
            raise HTTPException(status_code=404, detail=f"no step {step}")
        # Safeguard 2 review, point 6: `job` is read only for a signed-in visitor, so a page shown without signing in
        # is the same whatever `job` holds (a real job, an unknown one, or something that is not a number).
        job_id = None
        if job is not None and open_kinds(request) is None:
            if not re.fullmatch(r"[0-9]{1,18}", job):
                raise HTTPException(status_code=404, detail="no such reading")
            job_id = int(job)
        try:
            p = pv.project(engine, slug, version, open_kinds=open_kinds(request))
        except pv.NotOpen:
            return closed()
        except pv.NoSuchProject as error:
            raise HTTPException(status_code=404, detail=str(error)) from None
        steps = pv.steps_for(p)
        if step not in dict(steps):
            raise HTTPException(status_code=404, detail=f"no step {step} for {slug}")
        extra = {}
        upload = p["upload"]
        if upload:
            from hypocurate.projects import uploads
            extra["fixed_line"] = uploads.FIXED_LINE
            if step == "reading" and upload["job_id"] and not upload["removed"]:
                from hypocurate.projects import live as lv
                wanted = job_id or upload["job_id"]
                shown = lv.screen(engine, p["id"], wanted)
                if shown is None:
                    raise HTTPException(status_code=404, detail=f"no reading {wanted}")
                extra["live"] = {"job": shown, "recent": [], "busy": {}}
        if step == "result":
            from hypocurate.projects import results as pr
            extra["res"] = pr.result_screen(engine, p)
            extra["rerun_finished"] = request.session.pop("rerun_finished", None) == slug
        if step == "records":
            from hypocurate.projects import records as rc
            # Stage B merge 2 (step 5): a finished re-read's own records, for signed-in visitors (`job`); without
            # signing in `job` is ignored and the stored records are shown, as before.
            live_rid, live_shown = None, None
            if upload:
                live_rid = upload["reading_id"]
            elif job_id and open_kinds(request) is None and p["run"] is None:
                from hypocurate.projects import live as lv
                live_shown = lv.screen(engine, p["id"], job_id)
                if live_shown is None or live_shown["reading_id"] is None:
                    raise HTTPException(status_code=404, detail=f"no finished reading {job_id}")
                live_rid = live_shown["reading_id"]
            if p["run"] is not None:
                extra["rec"] = {"grain": rc.grain_records(engine, p["run_id"])}
            elif upload and (not live_rid or upload["removed"]):
                extra["rec"] = {"unread": True}
            else:
                papers = rc.spall_papers(engine, p["id"], live_rid)
                chosen = paper or (papers[0]["position"] if papers else None)
                if paper is not None and all(x["position"] != paper for x in papers):
                    raise HTTPException(status_code=404, detail=f"no paper {paper}")
                extra["rec"] = {"papers": papers, "chosen": chosen, "duplicates": bool(duplicates),
                                "table": rc.spall_paper(engine, p["id"], chosen, bool(duplicates), live_rid)
                                if chosen else None,
                                "value": rc.spall_value(engine, p["id"], value, live_rid) if value else None,
                                "live": live_shown, "job_q": f"&job={job_id}" if live_shown else "",
                                "fields": rc.TABLE_FIELDS, "tag_words": rc.TAG_WORDS,
                                "estimate_words": rc.ESTIMATE_WORDS, "shown_as": rc.known_issues()["shown_as"]}
        if step in ("plan", "dataset", "claim"):
            from hypocurate.projects import steps as ps
            extra["counts"] = ps.dataset_counts(p) if p["stored"] else None
            if p["run"] is None and p["plan_key"]:
                from hypocurate import profiles as P
                from hypocurate.offline import plan as PL
                plan = PL.load(p["plan_key"], P.load(p["profile"]))
                extra["plan"] = {"rows": ps.spall_plan_rows(plan), "sets": ps.spall_sets(plan),
                                 "written_after": (plan.get("drafted") or {}).get("written_after"),
                                 "after_data_words": ps.after_data_words(p["plan_key"]),
                                 "record_rules": plan.get("record_rules") or {}}
        from hypocurate.projects import live as lv_
        if step == "papers" and open_kinds(request) is None and lv_.can_reread(p):
            from hypocurate.projects import uploads
            extra["caps"] = lv_.cap_state(engine, request.session.get("visit"))
            extra["uploads"] = {"listed": uploads.listed(engine), "disk": uploads.disk(engine),
                                "refused": request.session.pop("upload_refused", None),
                                "limit_words": uploads.size_words(uploads.M.UPLOAD_MAX_BYTES)}
        if step in ("papers", "reading") and not upload:
            # Stage B merge 2 (step 4): live re-reads, for signed-in visitors only (owner, 2026-11-30); a visitor who
            # has not signed in sees the papers and readings exactly as loaded, whatever the address asks for.
            extra["live"] = None
            if open_kinds(request) is None:
                from hypocurate.projects import live as lv
                if lv.can_reread(p):
                    recent = lv.recent(engine, p["id"])
                    shown = lv.screen(engine, p["id"], job_id) if job_id else None
                    if job_id and shown is None:
                        raise HTTPException(status_code=404, detail=f"no reading {job_id}")
                    extra["live"] = {"job": shown, "recent": recent,
                                     "busy": {x["position"]: x["id"] for x in reversed(recent)
                                              if x["status"] in ("queued", "running")}}
        back, forward = pv.neighbours(step, steps)
        return page(request, "project_step.html", {
            "p": p, "step": step, "step_name": dict(steps)[step], "steps": steps, "back": back,
            "forward": forward, "latest_version": max(p["versions"]), "headline": pv.headline(p, step), **extra})

    @app.get("/login", response_class=HTMLResponse)
    def login_form(request: Request):
        return templates.TemplateResponse(request, "login.html", {
            "error": None, "current_name": (request.session.get("name") or "a session without a name") if request.session.get("signed_in") else None,
            "name_max": security.NAME_MAX})

    @app.post("/login")
    def login(request: Request, password: str = Form(""), name: str = Form("")) -> Response:
        if request.session.get("signed_in"):  # owner's addition 3: the name cannot change within a session
            current = request.session.get("name") or "a session without a name"
            return templates.TemplateResponse(
                request, "login.html", {"error": ALREADY_SIGNED_IN.format(name=current),
                                        "current_name": current, "name_max": security.NAME_MAX}, status_code=409)
        result = throttle.attempt(password, settings.password)
        if result is Attempt.OK:
            try:
                clean = security.clean_name(name)
            except security.NameRefused as refused:
                return templates.TemplateResponse(request, "login.html", {
                    "error": str(refused), "current_name": None, "name_max": security.NAME_MAX}, status_code=400)
            security.start_session(request, clean)
            return RedirectResponse("/", status_code=303)
        if result is Attempt.THROTTLED:
            return templates.TemplateResponse(
                request, "login.html",
                {"error": "Too many failed attempts. Try again in a few minutes.", "current_name": None,
                 "name_max": security.NAME_MAX},
                status_code=429,
            )
        return templates.TemplateResponse(
            request, "login.html", {"error": "Wrong password.", "current_name": None, "name_max": security.NAME_MAX},
            status_code=401)

    @app.post("/logout")
    def logout(request: Request) -> Response:
        request.session.clear()
        return RedirectResponse("/login", status_code=303)

    @app.get("/assumptions", response_class=HTMLResponse)
    def assumptions_page(request: Request, review: str | None = None):
        """Read-only: generated from hypocurate/assumptions.json; nothing is edited here."""
        not_reviewed_only = review == "not_reviewed"
        return page(request, "assumptions.html", {
            "sections": assumptions.page_sections(register, not_reviewed_only=not_reviewed_only),
            "counts": assumptions.summary_counts(register),
            "not_reviewed_only": not_reviewed_only,
            "categories": assumptions.CATEGORIES,
            "review_labels": assumptions.REVIEW_STATUSES,
        }, spending=False)

    # --- the run pages (step 10a) ---------------------------------------------------------------------------------

    @app.get("/runs", response_class=HTMLResponse)
    def runs(request: Request, before: int | None = Query(None)):
        from hypocurate.pipeline import run_view
        try:
            listed = run_view.runs_list(engine, before)
        except run_view.NoSuchPage as error:
            raise HTTPException(status_code=404, detail=str(error)) from None
        return page(request, "runs.html", {"listed": listed, "runs": listed["runs"]})

    @app.get("/runs/{run_id}", response_class=HTMLResponse)
    def run(request: Request, run_id: int):
        from hypocurate.pipeline import run_view
        shown = run_view.run_page(engine, run_id)
        if shown is None:
            raise HTTPException(status_code=404, detail=f"no run {run_id}")
        figure = None
        if shown["status"] == "completed":  # step 10b: the plot, built on request from stored rows
            from hypocurate.pipeline import plot
            d = plot.data(engine, run_id)
            figure = {**d, "svg": plot.svg(d) if d.get("plot") else None,
                      "svg_narrow": plot.svg(d, "narrow") if d.get("plot") else None,
                      "legend": plot.legend(d) if d.get("plot") else []}
        return page(request, "run.html", {"r": shown, "plot": figure,
                                          "message": DONE.get(request.query_params.get("done", ""))})

    @app.get("/runs/{run_id}/state", response_class=HTMLResponse)
    def run_state(request: Request, run_id: int):
        """The run's state alone, which static/poll.js asks for while the run is open. Read-only, like every page."""
        from hypocurate.pipeline import run_view
        shown = run_view.run_page(engine, run_id)
        if shown is None:
            raise HTTPException(status_code=404, detail=f"no run {run_id}")
        return templates.TemplateResponse(request, "_state.html", {
            "r": shown, "csrf_token": security.csrf_token(request), "csrf_field": security.CSRF_FIELD},
            headers={"Cache-Control": "no-store"})

    @app.get("/runs/{run_id}/workbook")
    def run_workbook(request: Request, run_id: int):
        """PRD 11: the run's workbook, built on request from stored rows."""
        from hypocurate.pipeline import workbook
        data = workbook.build(engine, run_id)
        if data is None:
            raise HTTPException(status_code=404, detail=f"no run {run_id}")
        return Response(data, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        headers={"Content-Disposition": f'attachment; filename="hypocurate-run-{run_id}.xlsx"',
                                 "Cache-Control": "no-store"})

    @app.get("/runs/{run_id}/records.csv")
    def run_records_csv(request: Request, run_id: int):
        from hypocurate.pipeline import workbook
        data = workbook.records_csv(engine, run_id)
        if data is None:
            raise HTTPException(status_code=404, detail=f"no run {run_id}")
        return Response(data, media_type="text/csv; charset=utf-8",
                        headers={"Content-Disposition": f'attachment; filename="hypocurate-run-{run_id}-records.csv"',
                                 "Cache-Control": "no-store"})

    @app.get("/pilot/h2", response_class=HTMLResponse)
    def h2_inventory(request: Request):
        """Sprint 2 pilot, R11: the H2 evidence inventory, built on request from stored rows (no analysis)."""
        from hypocurate.pipeline import inventory
        from hypocurate.pipeline.run_view import snapshot
        with snapshot(engine) as conn:
            inv = inventory.build(conn)
        return page(request, "h2.html", {"inv": inv, "active": "h2"}, spending=False)

    @app.get("/pilot/h2/workbook")
    def h2_workbook(request: Request):
        from hypocurate.pipeline import inventory
        from hypocurate.pipeline.run_view import snapshot
        with snapshot(engine) as conn:
            data = inventory.workbook(inventory.build(conn))
        return Response(data, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        headers={"Content-Disposition": 'attachment; filename="hypocurate-h2-inventory.xlsx"',
                                 "Cache-Control": "no-store"})

    @app.get("/runs/{run_id}/confirm", response_class=HTMLResponse)
    def confirm_form(request: Request, run_id: int):
        from hypocurate.pipeline import run_view
        shown = run_view.confirmation_page(engine, run_id, request.session.get("name"))
        if shown is None:
            raise HTTPException(status_code=404, detail=f"no run {run_id}")
        return page(request, "confirm.html", {"r": shown, "error": None})

    @app.post("/runs/{run_id}/confirm")
    def confirm(request: Request, run_id: int, csrf_token: str = Form(""), shown_fingerprint: str = Form("")):
        from hypocurate.pipeline import confirmation, queries, run_view
        security.check_csrf(request, csrf_token)
        name = security.signed_in_name(request)
        if run_view.run_page(engine, run_id) is None:
            raise HTTPException(status_code=404, detail=f"no run {run_id}")
        try:
            if not shown_fingerprint:
                raise queries.QueryRefused("content_changed", "the page sent no fingerprint of what it showed; show "
                                                              "it again before confirming")
            confirmation.confirm(engine, run_id, name, shown_fingerprint=shown_fingerprint, via=queries.WEBSITE)
        except queries.QueryRefused as refused:
            shown = run_view.confirmation_page(engine, run_id, request.session.get("name"))
            if shown is None:
                raise HTTPException(status_code=404, detail=f"no run {run_id}") from None
            return page(request, "confirm.html", {"r": shown, "error": f"Not confirmed: {refused.reason}"},
                        status_code=409)
        return RedirectResponse(f"/runs/{run_id}?done=confirmed", status_code=303)

    @app.post("/runs/{run_id}/cancel")
    def cancel(request: Request, run_id: int, csrf_token: str = Form("")):
        from hypocurate.pipeline import queries, run_view
        security.check_csrf(request, csrf_token)
        name = security.signed_in_name(request)
        if run_view.run_page(engine, run_id) is None:
            raise HTTPException(status_code=404, detail=f"no run {run_id}")
        try:
            queries.cancel(engine, run_id, by=name, via=queries.WEBSITE)
        except queries.QueryRefused as refused:
            shown = run_view.run_page(engine, run_id)
            if shown is None:
                raise HTTPException(status_code=404, detail=f"no run {run_id}") from None
            return page(request, "run.html", {"r": shown, "message": None, "error": f"Not cancelled: {refused.reason}"},
                        status_code=409)
        return RedirectResponse(f"/runs/{run_id}?done=cancelled", status_code=303)

    # --- the query pages (step 10b; PRD 9.1 to 9.3) ----------------------------------------------------------------

    def refused_words(error: Exception) -> str:
        """A refusal in code's fixed words: a query refusal's reason, or the database's own fixed message."""
        from sqlalchemy.exc import IntegrityError
        from hypocurate.pipeline import queries
        from hypocurate.pipeline.writes import database_message
        if isinstance(error, queries.QueryRefused):
            return error.reason
        if isinstance(error, IntegrityError):
            return database_message(error)
        raise error

    def shown_version(form) -> dict:
        """The version a form showed: its id and fingerprint as sent (fix round 1; checked by the pipeline)."""
        raw = (form.get("version_id") or "").strip()
        return {"version_id": int(raw) if raw.isdigit() else None,
                "version_fingerprint": (form.get("version_fingerprint") or "").strip() or None}

    def form_values(form) -> dict:
        return {"claim": form.get("claim", ""), "domain": form.get("domain", ""),
                "sufficiency": form.get("sufficiency", "fixed_minimum"), "note": form.get("note", ""),
                "sources": form.getlist("sources"), "action": form.get("action", "save")}

    @app.get("/queries", response_class=HTMLResponse)
    def queries_page(request: Request, before: int | None = Query(None)):
        from hypocurate.pipeline import query_view
        try:
            listed = query_view.queries_list(engine, before)
        except query_view.NoSuchQuery as error:
            raise HTTPException(status_code=404, detail=str(error)) from None
        return page(request, "queries.html", {"listed": listed, "active": "queries"})

    @app.get("/queries/new", response_class=HTMLResponse)
    def new_query_form(request: Request):
        from hypocurate.pipeline import query_view
        return page(request, "query_form.html", {"options": query_view.form_options(engine), "number": None,
                                                 "values": None, "error": None, "active": "new"})

    @app.post("/queries")
    async def new_query(request: Request):
        from hypocurate.pipeline import queries, query_view
        form = await request.form()
        security.check_csrf(request, form.get(security.CSRF_FIELD))
        name = security.signed_in_name(request)
        v = form_values(form)
        try:
            q = queries.create(engine, v["claim"], v["sources"], domain=v["domain"], sufficiency=v["sufficiency"],
                               note=v["note"], by=name, via=queries.WEBSITE, submit=v["action"] == "submit")
        except Exception as error:  # noqa: BLE001 (refused_words re-raises anything that is not a fixed refusal)
            return page(request, "query_form.html", {"options": query_view.form_options(engine), "number": None,
                                                     "values": v, "error": refused_words(error), "active": "new"},
                        status_code=409)
        return RedirectResponse(f"/queries/{q.number}", status_code=303)

    @app.get("/queries/{number}", response_class=HTMLResponse)
    def query_detail(request: Request, number: str):
        from hypocurate.pipeline import query_view
        try:
            shown = query_view.query_page(engine, number)
        except query_view.NoSuchQuery as error:
            raise HTTPException(status_code=404, detail=str(error)) from None
        return page(request, "query.html", {"q": shown, "error": None, "active": "queries"})

    @app.get("/queries/{number}/edit", response_class=HTMLResponse)
    def edit_query_form(request: Request, number: str):
        from hypocurate.pipeline import query_view
        try:
            shown = query_view.query_page(engine, number)
        except query_view.NoSuchQuery as error:
            raise HTTPException(status_code=404, detail=str(error)) from None
        latest = shown["latest"]
        values = {"claim": latest["claim"], "note": latest["note"] or "", "sufficiency": latest["sufficiency_key"],
                  "sources": [s["key"] for s in latest["sources"]], "domain": latest["domain_key"]}
        return page(request, "query_form.html", {"options": query_view.form_options(engine), "number": number,
                                                 "q": shown, "values": values, "error": None, "active": "queries",
                                                 "shown_version": {"version_id": latest["id"],
                                                                   "version_fingerprint": latest["fingerprint"]}})

    @app.post("/queries/{number}/edit")
    async def edit_query(request: Request, number: str):
        from hypocurate.pipeline import queries, query_view
        form = await request.form()
        security.check_csrf(request, form.get(security.CSRF_FIELD))
        name = security.signed_in_name(request)
        v, sent = form_values(form), shown_version(form)
        try:
            shown = query_view.query_page(engine, number)
        except query_view.NoSuchQuery as error:
            raise HTTPException(status_code=404, detail=str(error)) from None
        try:
            # The pipeline checks, under the version lock, that the version edited is the one this form showed.
            change = queries.new_version if shown["latest"]["status"] == "returned" else queries.update_draft
            change(engine, number, v["claim"], v["sources"], v["domain"], v["sufficiency"], v["note"], by=name,
                   via=queries.WEBSITE, submit=v["action"] == "submit", expected_version=sent["version_id"],
                   expected_fingerprint=sent["version_fingerprint"])
        except Exception as error:  # noqa: BLE001
            # The form keeps the version it showed: after a refusal as stale, only a reload acts on the newer one.
            return page(request, "query_form.html", {"options": query_view.form_options(engine), "number": number,
                                                     "q": shown, "values": v, "error": refused_words(error),
                                                     "active": "queries", "shown_version": sent}, status_code=409)
        return RedirectResponse(f"/queries/{number}", status_code=303)

    @app.post("/queries/{number}/again")
    async def dispatch_again(request: Request, number: str):
        from hypocurate.pipeline import queries, query_view
        form = await request.form()
        security.check_csrf(request, form.get(security.CSRF_FIELD))
        name = security.signed_in_name(request)
        sent = shown_version(form)
        try:
            rid = queries.dispatch_again(engine, number, by=name, via=queries.WEBSITE,
                                         expected_version=sent["version_id"],
                                         expected_fingerprint=sent["version_fingerprint"])
        except Exception as error:  # noqa: BLE001
            try:
                shown = query_view.query_page(engine, number)
            except query_view.NoSuchQuery as missing:
                raise HTTPException(status_code=404, detail=str(missing)) from None
            return page(request, "query.html", {"q": shown, "error": f"Not dispatched: {refused_words(error)}",
                                                "active": "queries"}, status_code=409)
        return RedirectResponse(f"/runs/{rid}", status_code=303)

    @app.get("/review", response_class=HTMLResponse)
    def review_index(request: Request):
        from hypocurate.pipeline import query_view, run_view
        return page(request, "review.html", {"picker": query_view.review_list(engine), "q": None,
                                             "queue": run_view.queue_rows(engine), "error": None, "active": "review"})

    @app.get("/review/{number}", response_class=HTMLResponse)
    def review_query(request: Request, number: str):
        from hypocurate.pipeline import query_view
        try:
            shown = query_view.review_page(engine, number)
        except query_view.NoSuchQuery as error:
            raise HTTPException(status_code=404, detail=str(error)) from None
        return page(request, "review.html", {"picker": query_view.review_list(engine), "q": shown,
                                             "queue": shown.get("queue"), "error": None, "active": "review"})

    def queries_fingerprint(version_id: int) -> str | None:
        from hypocurate.pipeline import queries
        return queries.version_fingerprint(engine, version_id)

    async def review_action(request: Request, number: str, act):
        from hypocurate.pipeline import query_view
        form = await request.form()
        security.check_csrf(request, form.get(security.CSRF_FIELD))
        name = security.signed_in_name(request)
        try:
            shown = query_view.review_page(engine, number)
        except query_view.NoSuchQuery as error:
            raise HTTPException(status_code=404, detail=str(error)) from None
        sent = shown_version(form)
        try:
            from hypocurate.pipeline.queries import STALE, QueryRefused
            # Fix round 1: a form for another version, or one changed since, says so first (the pipeline checks it
            # again under the version lock).
            if sent["version_id"] is None or sent["version_id"] != shown["latest"]["id"] or \
                    sent["version_fingerprint"] != queries_fingerprint(sent["version_id"]):
                raise QueryRefused("stale", STALE)
            if not shown["reviewable"]:
                raise QueryRefused("not_submitted", f"query {number} is {shown['latest']['status_words']}; only a "
                                                    "submitted query is reviewed")
            return act(form, name, sent["version_id"], sent["version_fingerprint"])
        except Exception as error:  # noqa: BLE001
            return page(request, "review.html", {"picker": query_view.review_list(engine), "q": shown,
                                                 "queue": shown.get("queue"), "active": "review",
                                                 "error": refused_words(error)}, status_code=409)

    @app.post("/review/{number}/dispatch")
    async def review_dispatch(request: Request, number: str):
        from hypocurate.pipeline import queries

        def act(form, name, version_id, fingerprint):
            ceiling = (form.get("ceiling") or "").strip()
            try:
                ceiling = Decimal(ceiling) if ceiling else None
            except InvalidOperation:
                raise queries.QueryRefused("ceiling", "the ceiling is a number of US dollars") from None
            if ceiling is not None and not ceiling > 0:
                raise queries.QueryRefused("ceiling", "the ceiling is a positive number of US dollars")
            confirmed = queries.confirm_domain(engine, version_id, by=name, domain=form.get("domain") or None,
                                               via=queries.WEBSITE, expected_fingerprint=fingerprint)
            rid = queries.dispatch(engine, version_id, ceiling=ceiling, by=name, via=queries.WEBSITE,
                                   expected_fingerprint=confirmed)
            return RedirectResponse(f"/runs/{rid}", status_code=303)

        return await review_action(request, number, act)

    @app.post("/review/{number}/return")
    async def review_return(request: Request, number: str):
        from hypocurate.pipeline import queries

        def act(form, name, version_id, fingerprint):
            queries.return_for_edits(engine, version_id, by=name, comment=form.get("comment", ""), via=queries.WEBSITE,
                                     expected_fingerprint=fingerprint)
            return RedirectResponse(f"/queries/{number}", status_code=303)

        return await review_action(request, number, act)

    # --- data sources and agents (step 10b; PRD 9.5, 9.6) ---------------------------------------------------------

    @app.get("/sources", response_class=HTMLResponse)
    def sources_page(request: Request):
        from hypocurate.pipeline import catalog_view
        return page(request, "sources.html", {"s": catalog_view.sources_page(engine), "report": None, "error": None,
                                              "message": None, "active": "sources"})

    @app.get("/sources/{key}/test", response_class=HTMLResponse)
    def source_test(request: Request, key: str):
        from hypocurate.pipeline import catalog_view
        try:
            report = catalog_view.connection_page(engine, key)
        except Exception as error:  # noqa: BLE001 (an unknown or unregistered source: the reason in words)
            return page(request, "sources.html", {"s": catalog_view.sources_page(engine), "report": None,
                                                  "message": None, "active": "sources",
                                                  "error": f"Connection test not done for {key}: the source is not "
                                                           "registered, or its sealed version could not be read."},
                        status_code=409)
        return page(request, "sources.html", {"s": catalog_view.sources_page(engine), "report": report, "error": None,
                                              "message": None, "active": "sources"})

    @app.post("/sources/{key}/register")
    async def source_register(request: Request, key: str):
        """Registers a source defined in code (sources.versions.register; a safeguard write, with the CSRF token)."""
        from hypocurate.pipeline import catalog_view, queries
        from hypocurate.sources import versions
        form = await request.form()
        security.check_csrf(request, form.get(security.CSRF_FIELD))
        name = security.signed_in_name(request)
        try:
            done = versions.register(engine, key, by=name, via=queries.WEBSITE)
        except versions.RegistrationError as error:
            return page(request, "sources.html", {"s": catalog_view.sources_page(engine), "report": None,
                                                  "message": None, "active": "sources",
                                                  "error": f"Not registered: {error}"}, status_code=409)
        message = (f"{key} registered by {name}: version {done.label}, fingerprint {done.fingerprint[:12]}."
                   if done.created else f"{key} was already registered with this version ({done.fingerprint[:12]}).")
        return page(request, "sources.html", {"s": catalog_view.sources_page(engine), "report": None, "error": None,
                                              "message": message, "active": "sources"})

    @app.get("/agents", response_class=HTMLResponse)
    def agents_index(request: Request):
        return RedirectResponse("/agents/planner", status_code=303)

    @app.get("/agents/{role}", response_class=HTMLResponse)
    def agent(request: Request, role: str):
        from hypocurate.pipeline import catalog_view
        shown = catalog_view.agent_page(engine, role)
        if shown is None:
            raise HTTPException(status_code=404, detail=f"no role {role}")
        return page(request, "agent.html", {"a": shown, "active": "agents"})

    @app.get("/help", response_class=HTMLResponse)
    def help_page(request: Request, q: str = ""):
        """PRD 9.7: every explanation, where it appears, searchable; read from the glossary file only."""
        q = q.strip()
        entries = list(glossary.entries())
        shown = [e for e in entries if not q or q.lower() in (e["term"] + " " + e["text"] + " " + e["screen"]).lower()]
        groups: dict[str, list] = {}
        for e in shown:
            groups.setdefault(e["screen"], []).append(e)
        return page(request, "help.html", {"q": q, "shown": shown, "total": len(entries),
                                           "groups": list(groups.items()), "active": "help"}, spending=False)

    @app.get("/health")
    def health(request: Request) -> Response:
        db_ok = database_reachable(engine)
        status = {"web": "ok", "database": "ok" if db_ok else "unreachable", "version": settings.version,
                  # Informational (step 3): confirms a deploy migrated; never changes the status code.
                  "schema": schema_status(engine) if db_ok else {"revision": None, "at_head": False}}
        code = 200 if db_ok else 503
        if "text/html" in request.headers.get("accept", ""):
            return templates.TemplateResponse(request, "health.html", {"status": status}, status_code=code)
        return JSONResponse(status, status_code=code)

    return app
