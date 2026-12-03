"""Example bundles: the two finished examples, loaded as projects (Stage B merge 1, step 3; owner, 2026-11-29).

A bundle is a zip: `manifest.json` (format, schema revision, each example file with its SHA-256) and one JSON file
per example. The loader:

- refuses a bundle whose SHA-256 is not the one the person gives on the command line, or whose files do not match
  their listed hashes;
- loads every example of the bundle all or nothing, in one transaction, behind one lock (two loads never interleave;
  the second waits, then finds the first one's versions and is refused);
- loads each example as a version: version 1, or the next version replacing the latest one with a reason. Nothing is
  updated or deleted (migration 0011's tables are append-only);
- checks everything an example names against this database and this code before writing: the profile's and the
  plan's fingerprints, each paper file's SHA-256 under data/papers/, each document by its PDF's SHA-256, the run by
  its dataset freeze fingerprint;
- stores a site run's result from the run itself (and refuses if it differs from the bundle's expected numbers), or
  an offline test's result as the bundle gives it.

What an example names is checked; what a reading says is stored as given (`raw` keeps each value exactly as the
offline reader stored it)."""
from __future__ import annotations

import hashlib
import io
import json
import math
import zipfile
from pathlib import Path
from typing import Mapping

from sqlalchemy import Connection, Engine, text

from hypocurate.db.retry import run_transaction

# `examples status` and `check-files` list examples only (owner, stop 7, 2026-12-03), and hide a slug whole when any
# of its versions is of another kind, as the website does for a visitor not signed in (the second model's round 1 on
# the rollback, finding 8, applied to merge 2 by the owner, 2026-12-03).
EXAMPLE_KIND = "example"
HIDDEN_SLUGS = f"SELECT slug FROM project WHERE kind <> '{EXAMPLE_KIND}'"

FORMAT = "hypocurate-example-bundle-1"
REPO = Path(__file__).resolve().parents[2]
PAPER_MANIFEST = REPO / "data/papers/manifest.json"
LOCK_KEY = "hypocurate example loader"
# The columns of reader_value taken from a value's stored form (`raw`); everything else stays in `raw` only.
VALUE_COLUMNS = ("field", "text", "unit", "value", "low", "high", "tag", "labels", "status", "page", "location", "quote",
                 "figure", "formula")
NUMBER_TOLERANCE = 1e-9   # a run's stored numbers against the bundle's expected ones (relative)


class BundleRefused(Exception):
    """The bundle, or what it names, does not match: nothing was written."""


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def make(examples: list[Mapping], schema_revision: str) -> bytes:
    """A bundle holding the examples, each as `<slug>-v<version>.json`, with their hashes in the manifest."""
    files = {f"{e['slug']}-v{e['version']}.json": json.dumps(e, sort_keys=True, ensure_ascii=False).encode()
             for e in examples}
    manifest = {"format": FORMAT, "schema_revision": schema_revision,
                "examples": {name: sha256(b) for name, b in sorted(files.items())}}
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("manifest.json", json.dumps(manifest, indent=1, sort_keys=True))
        for name, b in sorted(files.items()):
            z.writestr(name, b)
    return buf.getvalue()


def manifest_sha256(content: bytes) -> str:
    """The SHA-256 of the bundle's manifest.json: it lists each example file's SHA-256, so two builds holding the same
    examples have the same manifest hash although their zip hashes differ (the zip records when each file was written)."""
    with zipfile.ZipFile(io.BytesIO(content)) as z:
        return sha256(z.read("manifest.json"))


def read(content: bytes, expected_sha256: str) -> tuple[dict, list[dict]]:
    if sha256(content) != expected_sha256:
        raise BundleRefused("the bundle's SHA-256 is not the one given: refused")
    with zipfile.ZipFile(io.BytesIO(content)) as z:
        manifest = json.loads(z.read("manifest.json"))
        if manifest.get("format") != FORMAT:
            raise BundleRefused(f"not a {FORMAT} bundle")
        if set(z.namelist()) != {"manifest.json"} | set(manifest["examples"]):
            raise BundleRefused("the bundle's files are not the ones its manifest lists")
        examples = []
        for name, digest in sorted(manifest["examples"].items()):
            b = z.read(name)
            if sha256(b) != digest:
                raise BundleRefused(f"{name} does not match the manifest's hash")
            examples.append(json.loads(b))
    return manifest, examples


RUN_RULE = "the earliest completed run with that dataset freeze (the lowest run number)"


def match_run(conn: Connection, freeze: str) -> tuple[int | None, list[int]]:
    """The run a site run's example is loaded against, and every completed run with that freeze. When several match
    (the live database has runs 11 and 12, both completed with run 11's freeze), the rule is RUN_RULE: deterministic,
    and the stored CSV and result name that run (owner, 2026-11-29; the review of the merge 1 packet, point 5)."""
    ids = list(conn.execute(text(
        "SELECT r.id FROM run r JOIN run_snapshot s ON s.run_id = r.id "
        "WHERE s.fingerprint = :f AND r.status = 'completed' ORDER BY r.id"), dict(f=freeze)).scalars())
    return (ids[0] if ids else None), ids


def contents(examples: list[Mapping]) -> list[dict]:
    """What each example of a bundle holds, from the bundle alone: printed before the person confirms a load, to be
    compared with what the build printed."""
    out = []
    for e in examples:
        readings = [p["reading"] for p in e["papers"] if p.get("reading")]
        records = [r for rd in readings for r in rd["records"]]
        out.append({"slug": e["slug"], "version": e["version"], "papers": len(e["papers"]), "readings": len(readings),
                    "records": len(records), "values": sum(len(r["values"]) for r in records),
                    "records_from_run": "run_freeze_fingerprint" in e["test"]})
    return out


def contents_lines(examples: list[Mapping]) -> list[str]:
    """The same lines from the build script and from the load's confirmation, so the two can be compared."""
    lines = []
    for c in contents(examples):
        held = ("its records and result are the run's" if c["records_from_run"] else
                f"{c['readings']} readings, {c['records']} records, {c['values']} values")
        lines.append(f"  {c['slug']} version {c['version']}: {c['papers']} papers; {held}")
    return lines


def preview(conn: Connection, manifest: Mapping, examples: list[Mapping]) -> dict:
    """What a load of this bundle would write here, read only: the database's schema, and for each example the version
    it would write, the version loaded now, the run it matches (with every other run of that freeze) and how many of
    the documents it names are found. Nothing is written."""
    revision = conn.execute(text("SELECT version_num FROM alembic_version")).scalar()
    out = []
    for e in examples:
        latest = conn.execute(text("SELECT max(version) FROM project WHERE slug = :s"), dict(s=e["slug"])).scalar()
        row = {"slug": e["slug"], "version": e["version"], "loaded_now": latest}
        if "run_freeze_fingerprint" in e["test"]:
            chosen, ids = match_run(conn, e["test"]["run_freeze_fingerprint"])
            pooled = run_numbers(conn, chosen)[0]["pooled"] if chosen else None
            row["run"] = {"freeze": e["test"]["run_freeze_fingerprint"], "used": chosen, "all_completed": ids,
                          "result": pooled}
        wanted = [p["pdf_sha256"] for p in e["papers"] if not p.get("data_file")]
        found = conn.execute(text("SELECT count(DISTINCT pdf_sha256) FROM document WHERE pdf_sha256 = ANY(:h)"),
                             dict(h=wanted)).scalar() if wanted else 0
        row["documents"] = {"named": len(wanted), "found": found}
        out.append(row)
    return {"schema_revision": revision, "bundle_schema_revision": manifest["schema_revision"], "examples": out}


def load(engine: Engine, content: bytes, expected_sha256: str, by: str, confirmed: Mapping | None = None) -> dict:
    """Load every example of the bundle, all or nothing. Returns a count report; raises BundleRefused otherwise.

    The whole load is one transaction (`run_transaction`: `engine.begin()` to its commit), from the lock below to the
    stored CSV of the last example: every project, paper, reading, record, value, result and stored file of every
    example in the bundle, and nothing outside the seven tables of migration 0011. A failure anywhere rolls all of it
    back. Two loads take the same lock, so the second waits, then finds the first one's versions and is refused.
    With `confirmed` (the preview the person agreed to), the preview is taken again inside the transaction, after the
    lock, and a difference refuses the load."""
    manifest, examples = read(content, expected_sha256)
    papers_listed = json.loads(PAPER_MANIFEST.read_text(encoding="utf-8"))["papers"]

    def run(conn: Connection) -> dict:
        conn.execute(text("SELECT pg_advisory_xact_lock(hashtext(:k))"), dict(k=LOCK_KEY))
        revision = conn.execute(text("SELECT version_num FROM alembic_version")).scalar()
        if revision != manifest["schema_revision"]:
            raise BundleRefused(f"the database is at schema {revision}, the bundle at {manifest['schema_revision']}")
        if confirmed is not None and preview(conn, manifest, examples) != confirmed:
            raise BundleRefused("the database changed between the check you confirmed and the load")
        return {"bundle_sha256": expected_sha256,
                "examples": [_load_example(conn, e, expected_sha256, by, papers_listed) for e in examples]}

    return run_transaction(engine, run)


def status(engine: Engine) -> list[dict]:
    """Every example's version this database holds, with its counts, results and stored files: read only (a read-only
    transaction), for the owner to see what a load left before retrying one. Uploaded papers are not examples and
    are not listed (stop 7 proposal, 2026-12-02): their counts here would read 0, as only imported readings count."""
    with engine.begin() as c:
        c.execute(text("SET TRANSACTION READ ONLY"))
        rows = c.execute(text(
            "SELECT p.id, p.slug, p.version, p.kind, p.created_at, p.created_by, p.bundle_sha256, p.run_id, "
            "(SELECT count(*) FROM project_paper pp WHERE pp.project_id = p.id) AS papers, "
            "(SELECT count(*) FROM reading r JOIN project_paper pp ON pp.id = r.project_paper_id "
            " WHERE pp.project_id = p.id AND r.kind = 'imported') AS readings, "
            "(SELECT count(*) FROM reader_record rr JOIN reading r ON r.id = rr.reading_id AND r.kind = 'imported' "
            " JOIN project_paper pp ON pp.id = r.project_paper_id WHERE pp.project_id = p.id) AS records, "
            "(SELECT count(*) FROM reader_value v JOIN reader_record rr ON rr.id = v.record_id "
            " JOIN reading r ON r.id = rr.reading_id AND r.kind = 'imported' JOIN project_paper pp ON pp.id = r.project_paper_id "
            " WHERE pp.project_id = p.id) AS \"values\", "
            "(SELECT count(*) FROM project_result x WHERE x.project_id = p.id AND x.kind = 'stored') AS stored_results, "
            "(SELECT count(*) FROM project_result x WHERE x.project_id = p.id AND x.kind = 're_run') AS re_runs "
            f"FROM project p WHERE p.slug NOT IN ({HIDDEN_SLUGS}) ORDER BY p.slug, p.version")).mappings().all()
        files = c.execute(text("SELECT f.project_id, f.name, octet_length(f.content) AS bytes, f.sha256 FROM project_file f "
                               f"JOIN project p ON p.id = f.project_id WHERE p.slug NOT IN ({HIDDEN_SLUGS}) "
                               "ORDER BY f.project_id, f.name")).mappings().all()
    out = []
    for r in rows:
        d = {k: r[k] for k in r.keys() if k != "id"}
        d["created_at"] = str(d["created_at"])
        d["files"] = [{"name": f["name"], "bytes": f["bytes"], "sha256": f["sha256"]} for f in files
                      if f["project_id"] == r["id"]]
        out.append(d)
    return out


# --- one example -----------------------------------------------------------------------------------------------------

def _load_example(conn: Connection, e: Mapping, bundle_sha: str, by: str, papers_listed: Mapping) -> dict:
    from hypocurate import profiles as P
    from hypocurate.offline import plan as PL

    slug, version = e["slug"], e["version"]
    latest, kinds = conn.execute(text("SELECT max(version), array_agg(DISTINCT kind) FROM project WHERE slug = :s"),
                                 dict(s=slug)).one()
    # A bundle never adds an example version to a slug that holds a project of another kind, an upload's (the second
    # model's round 1 on the rollback patch, item 3, applied to merge 2 by the owner, 2026-12-03)
    other = sorted(set(kinds or []) - {EXAMPLE_KIND})
    if other:
        raise BundleRefused(f"{slug}: the slug belongs to a project of another kind ({', '.join(other)})")
    if version != (latest or 0) + 1:
        raise BundleRefused(f"{slug}: version {version} does not follow the latest loaded ({latest or 'none'})")
    if version > 1 and not (e.get("replace_reason") or "").strip():
        raise BundleRefused(f"{slug}: a corrected version needs its reason")
    profile = P.load(e["profile"])
    if P.fingerprint(profile) != e["profile_sha256"]:
        raise BundleRefused(f"{slug}: the profile {e['profile']} in this code is not the bundle's")
    test = e["test"]
    run_id, plan_key, plan_sha = None, None, None
    if "run_freeze_fingerprint" in test:
        run_id, _ = match_run(conn, test["run_freeze_fingerprint"])
        if run_id is None:
            raise BundleRefused(f"{slug}: no completed run has the dataset freeze {test['run_freeze_fingerprint'][:12]}…")
    else:
        plan_key, plan_sha = test["plan_key"], test["plan_sha256"]
        if PL.fingerprint(PL.load(plan_key, profile)) != plan_sha:
            raise BundleRefused(f"{slug}: the locked plan {plan_key} in this code is not the bundle's")
    pid = conn.execute(text(
        "INSERT INTO project (slug, version, replaces_version, replace_reason, bundle_sha256, kind, title, claim, "
        "profile, profile_sha256, run_id, plan_key, plan_sha256, plan_after_data, created_by) VALUES (:s, :v, :rv, "
        ":why, :b, 'example', :t, :c, :p, :ph, :run, :pk, :psha, :after, :by) RETURNING id"),
        dict(s=slug, v=version, rv=version - 1 if version > 1 else None,
             why=e.get("replace_reason") if version > 1 else None, b=bundle_sha, t=e["title"], c=e["claim"],
             p=e["profile"], ph=e["profile_sha256"], run=run_id, pk=plan_key, psha=plan_sha,
             after=bool(e["plan_after_data"]), by=by)).scalar_one()
    counts = {"slug": slug, "version": version, "project_id": pid, "run_id": run_id, "papers": 0, "readings": 0,
              "records": 0, "values": 0}
    for paper in e["papers"]:
        _load_paper(conn, pid, slug, paper, by, papers_listed, counts)
    counts["result"] = _load_result(conn, pid, slug, e["result"], run_id, by)
    counts["records_csv"] = _store_records_csv(conn, pid, slug, run_id, by)
    return counts


def _store_records_csv(conn: Connection, pid: int, slug: str, run_id: int | None, by: str) -> dict:
    """The version's records CSV, built once now and stored (owner, 2026-11-29; the open address serves these bytes
    and never rebuilds them)."""
    from hypocurate.projects import steps
    body = steps.records_csv(conn, pid, run_id)
    if not body:
        raise BundleRefused(f"{slug}: its records CSV is empty")
    data = body.encode("utf-8")
    digest = hashlib.sha256(data).hexdigest()
    conn.execute(text("INSERT INTO project_file (project_id, name, content, sha256, built_by, code_version) VALUES "
                      "(:p, 'records.csv', :c, :h, :by, :cv)"), dict(p=pid, c=data, h=digest, by=by, cv=code_version()))
    return {"bytes": len(data), "sha256": digest}


def check_stored_files(engine: Engine) -> list[dict]:
    """For the rehearsal (owner, 2026-11-29): every example version's stored records CSV against a fresh build now
    (an uploaded paper has no stored CSV and is not an example, so it is not listed; stop 7 proposal, 2026-12-02).
    `equal` is byte equality; `equal_after_first_line` sets aside the grain-size CSV's first line, which names the code
    version that built it, so a build by a later commit differs there only."""
    from hypocurate.projects import steps
    out = []
    with engine.connect() as c:
        versions = c.execute(text("SELECT p.id, p.slug, p.version, p.run_id, f.content, f.code_version FROM project p "
                                  "LEFT JOIN project_file f ON f.project_id = p.id AND f.name = 'records.csv' "
                                  f"WHERE p.slug NOT IN ({HIDDEN_SLUGS}) ORDER BY p.slug, p.version")).all()
        for v in versions:
            fresh = (steps.records_csv(c, v.id, v.run_id) or "").encode("utf-8")
            stored = bytes(v.content) if v.content is not None else None
            rest = (lambda b: b.split(b"\n", 1)[1] if b and b.startswith(b"#") and b"\n" in b else b)
            out.append({"slug": v.slug, "version": v.version, "stored": stored is not None,
                        "built_by_code": v.code_version, "equal": stored == fresh,
                        "equal_after_first_line": stored is not None and rest(stored) == rest(fresh)})
    return out


def stored_file(engine: Engine, project_id: int, name: str) -> bytes | None:
    with engine.connect() as c:
        return c.execute(text("SELECT content FROM project_file WHERE project_id = :p AND name = :n"),
                         dict(p=project_id, n=name)).scalar()


def _load_paper(conn, pid, slug, paper, by, papers_listed, counts) -> None:
    data_file, doc_id = paper.get("data_file"), None
    if data_file:
        listed = papers_listed.get(data_file)
        on_disk = REPO / data_file
        if listed is None or not on_disk.is_file() or listed["sha256"] != paper["pdf_sha256"] \
                or sha256(on_disk.read_bytes()) != paper["pdf_sha256"]:
            raise BundleRefused(f"{slug}: {data_file} is not the listed paper the bundle names")
    else:
        doc_id = conn.execute(text("SELECT min(id) FROM document WHERE pdf_sha256 = :h"),
                              dict(h=paper["pdf_sha256"])).scalar()
        if doc_id is None:
            raise BundleRefused(f"{slug}: no stored document has the PDF {paper['pdf_sha256'][:12]}…")
    pp = conn.execute(text(
        "INSERT INTO project_paper (project_id, position, label, data_file, document_id, pdf_sha256, pages, material, "
        "title, first_author, year, journal, doi) VALUES (:p, :pos, :l, :f, :d, :h, :pages, :m, :ti, :fa, :y, :j, :doi) "
        "RETURNING id"),
        dict(p=pid, pos=paper["position"], l=paper["label"], f=data_file, d=doc_id, h=paper["pdf_sha256"],
             pages=paper.get("pages"), m=paper.get("material"), ti=paper.get("title"), fa=paper.get("first_author"),
             y=paper.get("year"), j=paper.get("journal"), doi=paper.get("doi"))).scalar_one()
    counts["papers"] += 1
    reading = paper.get("reading")
    if reading is None:
        return
    rid = conn.execute(text(
        "INSERT INTO reading (project_paper_id, kind, reader, reader_sha256, profile, profile_sha256, read_at, cost_usd, "
        "cost_source, source_sha256, paper_info, imported_by) VALUES (:pp, 'imported', :r, :rh, :p, :ph, :at, :c, :cs, "
        ":src, CAST(:info AS jsonb), :by) RETURNING id"),
        dict(pp=pp, r=reading["reader"], rh=reading["reader_sha256"], p=reading["profile"],
             ph=reading["profile_sha256"], at=reading["read_at"], c=reading.get("cost_usd"),
             cs=reading.get("cost_source"), src=reading["source_sha256"], info=json.dumps(reading["paper_info"]),
             by=by)).scalar_one()
    counts["readings"] += 1
    for rec in reading["records"]:
        rec_id = conn.execute(text(
            "INSERT INTO reader_record (reading_id, position, label, possible_duplicate, seen_only_in_figures) "
            "VALUES (:r, :pos, :l, :dup, CAST(:seen AS jsonb)) RETURNING id"),
            dict(r=rid, pos=rec["position"], l=rec["label"], dup=bool(rec["possible_duplicate"]),
                 seen=json.dumps(rec.get("seen_only_in_figures") or []))).scalar_one()
        counts["records"] += 1
        for v in rec["values"]:
            raw = v["raw"]
            cols = {c: raw.get(c) for c in VALUE_COLUMNS}
            cols["labels"] = list(raw.get("labels") or [])
            if cols["value"] is not None and not math.isfinite(cols["value"]):
                cols["value"] = None          # stored as given in raw; the typed column holds finite numbers only
            conn.execute(text(
                "INSERT INTO reader_value (record_id, position, field, text, unit, value, low, high, tag, labels, "
                "status, page, location, quote, figure, formula, used, raw) VALUES (:rec, :pos, :field, :text, :unit, "
                ":value, :low, :high, :tag, :labels, :status, :page, :location, :quote, :figure, :formula, :used, "
                "CAST(:raw AS jsonb))"),
                dict(rec=rec_id, pos=v["position"], used=bool(v["used"]), raw=json.dumps(raw), **cols))
            counts["values"] += 1


def code_version() -> str:
    """The code's commit: Render's RENDER_GIT_COMMIT on the site, else the repository's HEAD, else 'unknown'."""
    import os
    import subprocess

    if os.environ.get("RENDER_GIT_COMMIT"):
        return os.environ["RENDER_GIT_COMMIT"]
    try:
        out = subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True, text=True, timeout=10)
        return out.stdout.strip() or "unknown"
    except (OSError, subprocess.SubprocessError):
        return "unknown"


def _load_result(conn, pid, slug, result, run_id, by) -> dict:
    code = code_version()
    if run_id is not None:
        numbers, dataset = run_numbers(conn, run_id)
        expected = result.get("expected") or {}
        for key, want in expected.items():
            got = numbers["pooled"].get(key)
            if got is None or not math.isfinite(got) or not math.isfinite(want) \
                    or abs(got - want) > NUMBER_TOLERANCE * max(1.0, abs(want)):
                raise BundleRefused(f"{slug}: the run's {key} is {got}, the bundle expects {want}")
    else:
        numbers, dataset = result["numbers"], result["dataset_sha256"]
    conn.execute(text(
        "INSERT INTO project_result (project_id, kind, computed_by, code_version, dataset_sha256, numbers) "
        "VALUES (:p, 'stored', :by, :cv, :d, CAST(:n AS jsonb))"),
        dict(p=pid, by=by, cv=code, d=dataset, n=json.dumps(numbers, sort_keys=True)))
    return {"dataset_sha256": dataset}


def run_numbers(conn: Connection, run_id: int) -> tuple[dict, str]:
    """A site run's stored result: its pooled primary analysis and its sensitivity analyses, and its freeze."""
    dataset = conn.execute(text("SELECT fingerprint FROM run_snapshot WHERE run_id = :r"), dict(r=run_id)).scalar_one()
    rows = conn.execute(text(
        "SELECT ar.scope, s.key, ar.estimate, ar.std_error, ar.p_value, ar.n_records, ar.n_alloys, ar.n_groups, "
        "ar.resid_df FROM analysis_result ar JOIN analysis_set s ON s.id = ar.analysis_set_id "
        "WHERE ar.run_id = :r AND ar.scope IN ('pooled', 'sensitivity') ORDER BY s.key"), dict(r=run_id)).mappings().all()
    pooled = next(dict(r) for r in rows if r["scope"] == "pooled" and r["key"] == "primary")
    sensitivity = {r["key"]: dict(r) for r in rows if r["scope"] == "sensitivity"}
    keep = ("estimate", "std_error", "p_value", "n_records", "n_alloys", "n_groups", "resid_df")
    return ({"source": f"run {run_id}", "pooled": {k: pooled[k] for k in keep},
             "sensitivity": {k: {c: v[c] for c in keep} for k, v in sensitivity.items()}}, dataset)
