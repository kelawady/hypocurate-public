"""The command-line entry point (PRD Section 12). Step 2: `version` and `check-db`.
Step 4: `sources register` and `sources test`. Step 8a: the curation workflow at registration
(`sources curate | proposals | accept | reject | seal-curation | export-curation`). Step 8b: `run`, `dispatch`
and `show` (owner, A9, Q10): a query is created, submitted, confirmed by a named person and dispatched here,
and the run itself executes in the guarded process (`access.guarded`); the child's error text is never printed."""
from __future__ import annotations

import argparse
import json
import os
import sys

from hypocurate.config import load_settings
from hypocurate.db.engine import database_reachable, make_engine


DATABASE_PROMPT = "Database address (hidden; it is not shown, stored or kept in the history): "


def ask_database_address() -> str:
    """Owner, 2026-11-29: the live load and its check ask for the database address at a hidden prompt when DATABASE_URL
    is not set for them, so the address (which holds the password) is never in a command, a file or the history. It is
    passed to this command's settings only, not put in the environment."""
    import getpass
    return getpass.getpass(DATABASE_PROMPT).strip()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="hypocurate")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("version", help="print the deployed version")
    sub.add_parser("check-db", help="check that the database answers")
    sources = sub.add_parser("sources", help="register the frozen sources; test a connection")
    sources_sub = sources.add_subparsers(dest="sources_command", required=True)
    register = sources_sub.add_parser("register", help="register and seal the frozen sources")
    register.add_argument("keys", nargs="*", help="source keys (default: all)")
    register.add_argument("--by", help="the name of the person registering (recorded with each version sealed)")
    test = sources_sub.add_parser("test", help="read a source and show sample records")
    test.add_argument("key")
    test.add_argument("-n", type=int, default=5, help="number of sample records (default 5)")
    curate = sources_sub.add_parser("curate", help="ask the Curator for values the documentation states (costs money)")
    curate.add_argument("key")
    curate.add_argument("--ceiling", help="the most this curation may cost, in USD (refused above it)")
    listing = sources_sub.add_parser("proposals", help="list the Curator's proposals and decisions")
    listing.add_argument("key")
    for name in ("accept", "reject"):
        p = sources_sub.add_parser(name, help=f"{name} one proposal that passed the checks")
        p.add_argument("proposal", type=int)
        p.add_argument("--by", required=True, help="the name of the person deciding")
        p.add_argument("--note")
    seal = sources_sub.add_parser("seal-curation", help="seal the accepted values into a new source version")
    seal.add_argument("key")
    export = sources_sub.add_parser("export-curation", help="write the curated version's curation.json")
    export.add_argument("key")
    export.add_argument("--out", help="the file to write (default: print it)")
    run = sub.add_parser("run", help="create, dispatch and run a query to its end (may cost money: model calls)")
    run.add_argument("claim", help="the hypothesis in words")
    run.add_argument("--sources", required=True, help="comma-separated source keys, e.g. mpea,tamu_fcc")
    run.add_argument("--by", required=True, help="the name of the person confirming the domain")
    run.add_argument("--domain", default="grain_size_strengthening")
    run.add_argument("--sufficiency", default="fixed_minimum", choices=("fixed_minimum", "use_available"))
    run.add_argument("--fixed-plan", action="store_true", help="the reference plan, Planner bypassed (14.1a)")
    run.add_argument("--test-data", action="store_true", help="mark the run as a test with constructed data")
    run.add_argument("--ceiling", help="the most this run's model calls may cost, in USD (refused above it)")
    run.add_argument("--queue", action="store_true", help="dispatch and return at once; a worker runs it (step 9b)")
    dispatch = sub.add_parser("dispatch", help="dispatch a submitted query by its number and run it (may cost money)")
    dispatch.add_argument("number", help="the query number, e.g. Q-0002")
    dispatch.add_argument("--by", help="the name of the person confirming the domain and dispatching (required "
                                       "without --again; with --again, recorded if given)")
    dispatch.add_argument("--ceiling", help="the most this run's model calls may cost, in USD")
    dispatch.add_argument("--queue", action="store_true", help="dispatch and return at once; a worker runs it")
    dispatch.add_argument("--again", action="store_true",
                          help="a new run of a query whose earlier run ended (refused while another run is open)")
    confirm = sub.add_parser("confirm", help="show a waiting run's question as tested; a named person confirms it, "
                                             "and the run goes on (may cost money)")
    confirm.add_argument("run", type=int)
    confirm.add_argument("--by", required=True, help="the name of the person confirming")
    confirm.add_argument("--queue", action="store_true", help="record the confirmation; a worker runs the rest")
    sub.add_parser("queue", help="list the queued, waiting and running runs, with their claims and heartbeats")
    worker = sub.add_parser("worker", help="the background worker: claims runs and works them (PRD 12)")
    worker.add_argument("--once", action="store_true", help="claim one run, if there is one, work it and stop")
    cancel = sub.add_parser("cancel", help="cancel a queued or waiting run")
    cancel.add_argument("run", type=int)
    cancel.add_argument("--by", required=True, help="the name of the person cancelling")
    show = sub.add_parser("show", help="print a run's outcome and summary")
    show.add_argument("run", type=int)
    export = sub.add_parser("export", help="write a run's workbook (PRD 11, 12), or with --csv its records")
    export.add_argument("run", type=int)
    export.add_argument("--out", required=True, help="the file to write")
    export.add_argument("--csv", action="store_true", help="the records as CSV instead of the workbook")
    from hypocurate.documents.cli import add_parser as add_documents  # Sprint 2 pilot (R2)
    add_documents(sub)
    from hypocurate.scoring.cli import add_parser as add_scoring  # Sprint 2 pilot (R7)
    add_scoring(sub)
    from hypocurate.projects.cli import add_parser as add_examples  # Stage B merge 1 (step 3)
    add_examples(sub)
    args = parser.parse_args(argv)

    environ = None
    if args.command == "examples" and not os.environ.get("DATABASE_URL"):
        environ = {**os.environ, "DATABASE_URL": ask_database_address()}
    settings = load_settings(web=False, environ=environ)
    if args.command == "version":
        print(settings.version)
        return 0
    engine = make_engine(settings.database_url)
    try:
        return _command(args, engine)
    finally:
        engine.dispose()       # Stage B item 27: no pooled connection outlives the command


def _command(args, engine) -> int:
    if args.command == "check-db":
        reachable = database_reachable(engine)
        print("database reachable" if reachable else "database NOT reachable")
        return 0 if reachable else 1
    if args.command == "worker":
        from hypocurate import worker as background
        return background.run(once=args.once, engine=engine)
    if args.command == "export":  # step 10b: the same functions as the website's download
        from hypocurate.pipeline import workbook
        data = workbook.records_csv(engine, args.run) if args.csv else workbook.build(engine, args.run)
        if data is None:
            print(f"error: no run {args.run}", file=sys.stderr)
            return 1
        content = data.encode("utf-8") if isinstance(data, str) else data
        with open(args.out, "wb") as f:
            f.write(content)
        print(json.dumps({"run": args.run, "written": args.out, "bytes": len(content)}))
        return 0
    if args.command == "scoring":
        from hypocurate.scoring.cli import command as scoring_command
        return scoring_command(args, engine)
    if args.command == "examples":
        from hypocurate.projects.cli import command as examples_command
        return examples_command(args, engine)
    if args.command == "documents":
        from hypocurate.documents.cli import command as documents_command
        return documents_command(args, engine)
    if args.command in ("run", "dispatch", "show", "confirm", "cancel", "queue"):
        from hypocurate.cli_runs import command
        return command(args, engine)
    return _sources(args, engine)


def _sources(args, engine) -> int:
    from hypocurate.sources.connection import test_connection
    from hypocurate.sources.record import AdapterError
    from hypocurate.sources.versions import SOURCES, RegistrationError, UnsealedVersion, register

    if args.sources_command in ("curate", "proposals", "accept", "reject", "seal-curation", "export-curation"):
        return _curation(args, engine)
    try:
        if args.sources_command == "register":
            for key in args.keys or list(SOURCES):
                r = register(engine, key, by=args.by)
                state = "registered and sealed" if r.created else "already registered"
                print(f"{r.key}: {state}; version {r.version_id} ({r.label}); fingerprint {r.fingerprint}")
            return 0
        report = test_connection(engine, args.key, args.n)
        # Assigned values carry status "assigned_from_source" or "assigned_by_decision" and their
        # citation in this output.
        print(json.dumps(report.to_json(), indent=2, ensure_ascii=False))
        return 0
    except (RegistrationError, UnsealedVersion, AdapterError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1


def _curation(args, engine) -> int:
    from hypocurate.access.guarded import GuardedRunError, run_guarded
    from hypocurate.sources import curation
    from hypocurate.sources.versions import UnsealedVersion

    try:
        if args.sources_command == "curate":
            try:
                out = run_guarded("hypocurate.sources.curation:curate_guarded",
                                  {"key": args.key, "ceiling": args.ceiling}, timeout=900)
            except GuardedRunError:
                # The child's error text may hold anything; it stays out of the output.
                print("error: the curation did not finish (see the process log)", file=sys.stderr)
                return 1
        elif args.sources_command == "proposals":
            out = curation.proposals(engine, args.key)
        elif args.sources_command in ("accept", "reject"):
            out = curation.decide(engine, args.proposal, args.sources_command + "ed", args.by, args.note)
        elif args.sources_command == "seal-curation":
            r = curation.seal_curation(engine, args.key)
            out = {"key": r.key, "version": r.version_id, "label": r.label, "fingerprint": r.fingerprint,
                   "created": r.created}
        else:
            content = curation.curation_file(engine, args.key)
            if args.out:
                with open(args.out, "wb") as f:
                    f.write(content)
                out = {"written": args.out, "bytes": len(content)}
            else:
                sys.stdout.write(content.decode("utf-8"))
                return 0
    except (curation.CurationRefused, UnsealedVersion) as refused:
        print(f"error: {refused}", file=sys.stderr)
        return 1
    print(json.dumps(out, indent=2, ensure_ascii=False, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
