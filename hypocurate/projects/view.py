"""What the project screens show (Stage B merge 1, step 4; owner, 2026-11-29).

Every number and every label here comes from stored rows: the project's own tables (migration 0011) and, for an
example that wraps a site run, that run's stored pages (`run_view`). A screen opens with one headline sentence built
from those numbers; nothing is written by hand per project."""
from __future__ import annotations

from typing import Mapping

from sqlalchemy import Engine, text

STEPS = (("claim", "Claim"), ("plan", "Plan"), ("papers", "Papers"), ("reading", "Reading"), ("records", "Records"),
         ("dataset", "Dataset"), ("result", "Result"), ("export", "Export"))
STEP_KEYS = tuple(k for k, _ in STEPS)
# An uploaded paper (merge 2, step 10) has no claim, plan, dataset or result: four steps.
UPLOAD_STEPS = (("papers", "Papers"), ("reading", "Reading"), ("records", "Records"), ("export", "Export"))
# Home lists the examples in this order (owner, 2026-11-29): grain size first, spall second.
EXAMPLE_ORDER = ("grain-size-fcc-run-11", "spall-strength-30-papers")


class NoSuchProject(LookupError):
    pass


class NotOpen(LookupError):
    """The project, or the version about to be shown, may not be read without signing in."""


def _verdict_label(verdict: str | None) -> str | None:
    """'Supported' or 'Not supported', from the stored verdict wording ('supported under the stated model, …' or
    'not supported under …'); None when there is no verdict."""
    if not verdict:
        return None
    v = verdict.strip().lower()
    if v.startswith("not supported"):
        return "Not supported"
    if v.startswith("supported"):
        return "Supported"
    return None


def latest(engine: Engine) -> list[dict]:
    """The latest version of every project, examples in Home's order."""
    with engine.connect() as c:
        rows = (c.execute(text(
            "SELECT DISTINCT ON (slug) id, slug, version, title, claim, profile, run_id, plan_key, plan_after_data, "
            "array_agg(kind) OVER (PARTITION BY slug) AS kinds FROM project ORDER BY slug, version DESC"))
            .mappings().all())
    order = {s: i for i, s in enumerate(EXAMPLE_ORDER)}
    return sorted((dict(r) for r in rows), key=lambda r: (order.get(r["slug"], len(order)), r["slug"]))


OPEN_CHECK_TIMEOUT_MS = 2000   # the open rule's database check: longer than this and the page stays closed


def open_to_all(engine: Engine, slug: str, kinds: frozenset[str]) -> bool:
    """True only when the slug exists and every one of its versions is of one of `kinds` (the web app's open rule,
    OPEN_PROJECT_KINDS). A slug that does not exist, or a kind that is unknown or missing, is not open. The query may
    take at most OPEN_CHECK_TIMEOUT_MS; an error or a timeout raises, and the caller keeps the page closed."""
    with engine.begin() as c:
        c.execute(text(f"SET LOCAL statement_timeout = {int(OPEN_CHECK_TIMEOUT_MS)}"))
        found = c.execute(text("SELECT array_agg(kind) FROM project WHERE slug = :s"), dict(s=slug)).scalar()
    return bool(found) and all(k in kinds for k in found)


def project(engine: Engine, slug: str, version: int | None = None, open_kinds: frozenset[str] | None = None) -> dict:
    """A project's version (the latest unless `version` is given). With `open_kinds` (a visitor who has not signed
    in), the versions fetched by this one query must all be of those kinds, the one about to be shown included, or
    NotOpen is raised: a version committed after the middleware's check is seen here (owner, 2026-11-29)."""
    with engine.connect() as c:
        rows = c.execute(text("SELECT * FROM project WHERE slug = :s ORDER BY version"), dict(s=slug)).mappings().all()
        if open_kinds is not None and (not rows or not all(r["kind"] in open_kinds for r in rows)):
            raise NotOpen(slug)
        if not rows:
            raise NoSuchProject(f"no project {slug}")
        chosen = rows[-1] if version is None else next((r for r in rows if r["version"] == version), None)
        if chosen is None:
            raise NoSuchProject(f"no version {version} of {slug}")
        p = dict(chosen)
        newer = next((r for r in rows if r["version"] == p["version"] + 1), None)
        p["replaced_by"] = None if newer is None else {"version": newer["version"], "at": newer["created_at"],
                                                         "reason": newer["replace_reason"]}
        p["versions"] = [r["version"] for r in rows]
        res = c.execute(text("SELECT numbers, dataset_sha256 FROM project_result WHERE project_id = :p AND "
                             "kind = 'stored'"), dict(p=p["id"])).one_or_none()
        p["stored"] = None if res is None else {"numbers": res.numbers, "dataset_sha256": res.dataset_sha256}
        p["papers"] = [dict(r) for r in c.execute(text(
            "SELECT pp.position, pp.label, pp.data_file, pp.document_id, pp.pages, pp.material, pp.title, "
            "pp.first_author, pp.year, pp.journal, pp.doi, "
            "r.read_at, r.cost_usd, r.reader, "
            "(SELECT count(*) FROM reader_value v JOIN reader_record rr ON rr.id = v.record_id "
            " WHERE rr.reading_id = r.id) AS values_found, "
            "(SELECT count(*) FROM reader_record rr WHERE rr.reading_id = r.id) AS records "
            "FROM project_paper pp LEFT JOIN reading r ON r.project_paper_id = pp.id "
            "AND r.kind IN ('imported', 'first_read') "
            "WHERE pp.project_id = :p ORDER BY pp.position"), dict(p=p["id"])).mappings().all()]
    p["run"] = None
    if p["run_id"] is not None:
        from hypocurate.pipeline import run_view
        p["run"] = run_view.run_page(engine, p["run_id"])
    p["result"] = result_summary(p)
    p["upload"] = None
    if p["kind"] == "uploaded_paper":
        from hypocurate.projects import uploads
        p["upload"] = uploads.facts(engine, p["id"])
    p["counts"] = None
    if p["run"] is None and any(x["read_at"] for x in p["papers"]):
        from hypocurate.projects.records import spall_counts
        p["counts"] = spall_counts(engine, p["id"], p["upload"]["reading_id"] if p["upload"] else None)
    return p


def steps_for(p: Mapping) -> tuple:
    return UPLOAD_STEPS if p.get("kind") == "uploaded_paper" else STEPS


def result_summary(p: Mapping) -> dict:
    """The verdict label and the three numbers of the Result screen, from the stored result."""
    if p["run"] is not None:
        n = (p["stored"] or {}).get("numbers", {}).get("pooled", {})
        return {"label": _verdict_label(p["run"].get("verdict")), "verdict": p["run"].get("verdict"),
                "outcome": p["run"].get("outcome"), "k": n.get("estimate"), "se": n.get("std_error"),
                "p": n.get("p_value"), "records": n.get("n_records"), "materials": n.get("n_alloys"),
                "groups": n.get("n_groups"), "materials_word": "alloys", "groups_word": "papers or datasets"}
    n = (p["stored"] or {}).get("numbers", {})
    pr, d = n.get("primary", {}), n.get("decision", {})
    return {"label": _verdict_label(d.get("verdict_wording")), "verdict": d.get("verdict_wording"),
            "outcome": d.get("outcome_wording"), "k": pr.get("k"), "se": pr.get("se"), "p": pr.get("p"),
            "records": pr.get("eligible"), "materials": pr.get("materials"), "groups": pr.get("papers"),
            "materials_word": "materials", "groups_word": "papers"}


def _n(x, digits=1) -> str:
    return "—" if x is None else f"{x:,.{digits}f}"


def headline(p: Mapping, step: str) -> str:
    """One sentence a newcomer can read in five seconds, built from stored numbers."""
    r, papers = p["result"], p["papers"]
    read = sum(1 for x in papers if x["read_at"] is not None)
    values = sum(x["values_found"] or 0 for x in papers)
    if p.get("upload"):
        return _upload_headline(p, step)
    if step == "claim":
        return f"The claim tested: {p['claim'].rstrip('.')}."
    if step == "plan":
        if p["plan_after_data"]:
            return "The rules for which records count were fixed before the test, but after some of the data had been seen."
        return "The rules for which records count were fixed before any data were read."
    if step == "papers":
        if p["run"] is not None:
            return f"{len(papers)} papers were read for this example, beside the MPEA dataset."
        return f"{len(papers)} papers are loaded and read."
    if step == "reading":
        if p["run"] is not None:
            return "These papers were read in October 2026 by the pilot's extractor, not by the current reader."
        last = max((x["read_at"] for x in papers if x["read_at"] is not None), default=None)
        when = f" by {last:%-d %B %Y}" if last else ""
        return f"{read} papers were read by reader version 2{when}; a re-read never changes the stored records."
    if step == "records":
        if p["run"] is not None:
            return f"The test used {r['records']} records; every record kept is listed with its source."
        n = p.get("counts") or {}
        return f"{n.get('papers', read)} paper{'' if n.get('papers', read) == 1 else 's'}, {n.get('shown', 0):,} records shown; {n.get('to_look', 0):,} values need a look."
    if step == "dataset":
        return f"{r['records']} records entered the test under the plan's rules, from {r['groups']} {r['groups_word']}."
    if step == "result":
        if r["label"] is None:
            return "No verdict was reached."
        unit = " MPa·µm^0.5" if p["run"] is not None else ""
        d = 3 if abs(r["k"] or 0) < 10 else 1
        return f"{r['label']}: slope {_n(r['k'], d)} ± {_n(r['se'], d)}{unit} from {r['records']} records."
    if step == "export":
        if p["run"] is not None:
            return "Take the records and the workbook away as files."
        return "Take the records away as a file."
    raise ValueError(step)


def _upload_headline(p: Mapping, step: str) -> str:
    u = p["upload"]
    if u["removed"]:
        return "This uploaded paper was deleted."
    name = u["file"]["file_name"]
    if step == "papers":
        state = {"queued": "waiting to be read", "running": "being read", "finished": "read by reader version 2",
                 "stopped": "stopped before its reading finished", "failed": "not read: its reading ended"}
        return f"{name}, uploaded by {u['file']['uploaded_by']}: {state.get(u['job_status'], 'not read')}."
    if step == "reading":
        return f"{name} has no reading."
    if step == "records":
        if not u["reading_id"]:
            return f"{name}: no records yet."
        n = p.get("counts") or {}
        return f"{name}: {n.get('shown', 0):,} records shown; {n.get('to_look', 0):,} values need a look."
    if step == "export":
        return "Take the records away as a file."
    raise ValueError(step)


def neighbours(step: str, steps: tuple = STEPS) -> tuple:
    """(back, next) as (key, name), or None at either end."""
    keys = [k for k, _ in steps]
    i = keys.index(step)
    return (steps[i - 1] if i > 0 else None, steps[i + 1] if i + 1 < len(steps) else None)
