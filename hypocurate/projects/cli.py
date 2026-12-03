"""`hypocurate examples ...`: load the example projects from a hashed bundle, and see what a database holds (Stage B
merge 1, step 3; the review of the merge 1 packet, points 2 and 5; owner, 2026-11-29).

- `load-bundle`: the person gives the bundle's SHA-256 (printed by scripts/build_example_bundle.py); the load refuses
  any other file. Before writing anything it prints where it is about to write (host, port and database name, never
  the user's password), the schema revision, the bundle's contents, the run each example matches and the documents it
  finds, and which versions become public at once; then it asks the person to type yes. Anything else writes nothing.
  Everything in the bundle then loads in one transaction or nothing does.
- `status`: read only; every example's version, its counts, results and stored files (uploads are not examples).
- `check-files`: every example version's stored records CSV against a fresh build.

No line these commands print holds the database address or its password (`scrub`)."""
from __future__ import annotations

import json
from pathlib import Path
from urllib.parse import quote, unquote

from sqlalchemy import Engine
from sqlalchemy.engine import make_url

CONFIRM_PROMPT = "Type yes to write this to the database; anything else stops with nothing written: "
NOT_CONFIRMED = "not confirmed, nothing written"
LOST_DURING_LOAD = ("the connection to the database failed during the load: {error}\n"
                    "The load is one transaction: either all of the bundle was written or none of it. Run "
                    "'hypocurate examples status' to see which, before trying again.")
UNREACHABLE = "could not reach the database, nothing written: {error}"
FAILED = "failed, nothing written: {error}"


def add_parser(sub) -> None:
    ex = sub.add_parser("examples", help="the example projects: load them from a hashed bundle; see what is loaded")
    ex_sub = ex.add_subparsers(dest="examples_command", required=True)
    load = ex_sub.add_parser("load-bundle", help="load an example bundle (all or nothing; a correction is a new version)")
    load.add_argument("bundle", help="the bundle (.zip)")
    load.add_argument("--sha256", required=True, help="the bundle's SHA-256, as its builder printed it")
    load.add_argument("--by", required=True, help="who loads it (stored with every row)")
    load.add_argument("--expect-run", type=int, help="refuse unless a site run's example matches this run number")
    status = ex_sub.add_parser("status", help="read only: every example version, its counts, results and stored files")
    check = ex_sub.add_parser("check-files", help="compare every example version's stored records CSV with a fresh build")
    for p in (load, status, check):
        p.add_argument("--expect-host", help="refuse unless the database's host is this one (not secret)")
        p.add_argument("--expect-port", type=int, help="refuse unless the database's port is this one")
        p.add_argument("--expect-database", help="refuse unless the database's name is this one")


def destination_refusal(args, url: str) -> str | None:
    """The owner's binding to the exact database (the review of packet version 2, point 2): each expected part that
    is given must equal the address's own; a mismatch is refused before anything is read or written."""
    d = destination(url)
    wanted = {"host": getattr(args, "expect_host", None), "port": getattr(args, "expect_port", None),
              "database": getattr(args, "expect_database", None)}
    wrong = [f"{k} is {d[k]}, expected {w}" for k, w in wanted.items()
             if w is not None and (str(d[k]).lower() != str(w).strip().lower())]
    return None if not wrong else "the database is not the expected one: " + "; ".join(wrong)


def run_refusal(args, seen: dict) -> str | None:
    expect = getattr(args, "expect_run", None)
    if expect is None:
        return None
    wrong = [f"{e['slug']} would be loaded against run {e['run']['used']}, expected run {expect}"
             for e in seen["examples"] if "run" in e and e["run"]["used"] != expect]
    return "; ".join(wrong) or None


def scrub(message: str, url: str) -> str:
    """The message with the database address, its password (as written and URL-decoded) and the user's password in
    any quoted form replaced by '***'."""
    secrets = {url}
    try:
        pw = make_url(url).password
    except Exception:
        pw = None
    if pw:
        secrets |= {pw, quote(pw, safe=""), unquote(pw)}
    for s in sorted((s for s in secrets if s), key=len, reverse=True):
        message = message.replace(s, "***")
    return message


def destination(url: str) -> dict:
    u = make_url(url)
    return {"host": u.host, "port": u.port or 5432, "database": u.database}


def _first_line(error: BaseException) -> str:
    orig = getattr(error, "orig", None)
    text = str(orig if orig is not None else error).strip()
    return (text.splitlines() or [type(error).__name__])[0]


def command(args, engine: Engine) -> int:
    """Runs an examples command. Every printed error is one line, scrubbed of the address and the password; no
    traceback is printed."""
    url = engine.url.render_as_string(hide_password=False)
    say = (lambda m: print(scrub(m, url)))
    try:
        return _command(args, engine, say)
    except _LostDuringLoad as e:
        say(LOST_DURING_LOAD.format(error=_first_line(e.error)))
        return 2
    except Exception as e:              # noqa: BLE001 - one plain line, never a traceback holding the address
        from sqlalchemy.exc import OperationalError
        if isinstance(e, OperationalError):
            say(UNREACHABLE.format(error=_first_line(e)))
        else:
            say(FAILED.format(error=f"{type(e).__name__}: {_first_line(e)}"))
        return 2


class _LostDuringLoad(Exception):
    def __init__(self, error: BaseException):
        super().__init__(str(error))
        self.error = error


def _command(args, engine: Engine, say) -> int:
    from hypocurate.projects import bundle as B

    refusal = destination_refusal(args, engine.url.render_as_string(hide_password=False))
    if refusal:
        say(f"refused, nothing read or written: {refusal}")
        return 1
    if args.examples_command == "check-files":
        report = B.check_stored_files(engine)
        say(json.dumps(report, indent=1))
        return 0 if report and all(r["stored"] and r["equal_after_first_line"] for r in report) else 1
    if args.examples_command == "status":
        report = B.status(engine)
        say(json.dumps(report, indent=1, default=str))
        return 0

    content = Path(args.bundle).read_bytes()
    sha = args.sha256.strip().lower()
    try:
        manifest, examples = B.read(content, sha)
    except B.BundleRefused as e:
        say(f"refused, nothing written: {e}")
        return 1
    with engine.begin() as c:                       # read only: where the load would write and what it matches
        c.exec_driver_sql("SET TRANSACTION READ ONLY")
        seen = B.preview(c, manifest, examples)
    refusal = run_refusal(args, seen)
    if refusal:
        say(f"refused, nothing written: {refusal}")
        return 1
    say(describe(engine, sha, examples, seen, B.manifest_sha256(content)))
    if input(CONFIRM_PROMPT).strip() != "yes":
        say(NOT_CONFIRMED)
        return 1
    from sqlalchemy.exc import DBAPIError, OperationalError
    try:
        report = B.load(engine, content, sha, by=args.by, confirmed=seen)
    except B.BundleRefused as e:
        say(f"refused, nothing written: {e}")
        return 1
    except DBAPIError as e:
        if e.connection_invalidated or isinstance(e, OperationalError):
            raise _LostDuringLoad(e) from None
        raise
    say(json.dumps(report, indent=1, default=str))
    return 0


def describe(engine: Engine, sha: str, examples, seen: dict, manifest_sha: str | None = None) -> str:
    """What the person confirms: where, the schema, the bundle's contents, what each example matches, what becomes
    public. No password."""
    from hypocurate.projects.bundle import RUN_RULE, contents_lines
    from hypocurate.web.app import OPEN_PROJECT_SLUGS
    d = destination(engine.url.render_as_string(hide_password=False))
    lines = ["About to write to:",
             f"  host {d['host']}, port {d['port']}, database {d['database']}",
             f"  schema revision {seen['schema_revision']} (the bundle's: {seen['bundle_schema_revision']})",
             f"The bundle {sha}:"]
    if manifest_sha:
        lines.append(f"  its contents (manifest) {manifest_sha}")
    lines += contents_lines(examples)
    lines.append("In this database:")
    for e in seen["examples"]:
        now = e["loaded_now"]
        lines.append(f"  {e['slug']}: loaded now: {'version ' + str(now) if now else 'none'}; "
                     f"this load writes version {e['version']}")
        if "run" in e:
            r = e["run"]
            others = [i for i in r["all_completed"] if i != r["used"]]
            lines.append(f"    run: {('run ' + str(r['used'])) if r['used'] else 'NONE FOUND (the load will refuse)'} "
                         f"(completed), dataset freeze {r['freeze']}")
            if r["result"]:
                n = r["result"]
                lines.append(f"    its stored result: slope {n['estimate']:.1f} ± {n['std_error']:.1f}, "
                             f"{n['n_records']} records, {n['n_groups']} papers")
            if others:
                lines.append(f"    also completed with that freeze: {', '.join('run ' + str(i) for i in others)} "
                             f"(not used; the rule: {RUN_RULE})")
        if e["documents"]["named"]:
            lines.append(f"    documents: {e['documents']['found']} of the {e['documents']['named']} it names found")
        public = e["slug"] in OPEN_PROJECT_SLUGS
        lines.append(f"    public at once when loaded: {'yes' if public else 'no'}"
                     + (" (its address is on the published list)" if public else " (not on the published list)"))
    return "\n".join(lines)
