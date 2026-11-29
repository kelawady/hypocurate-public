"""`hypocurate examples load-bundle`: load the example projects from a hashed bundle (Stage B merge 1, step 3).

The person gives the bundle's SHA-256 (printed by scripts/build_example_bundle.py); the load refuses any other file.
Everything in the bundle loads in one transaction or nothing does."""
from __future__ import annotations

import json
from pathlib import Path

from sqlalchemy import Engine


def add_parser(sub) -> None:
    ex = sub.add_parser("examples", help="the example projects: load them from a hashed bundle")
    ex_sub = ex.add_subparsers(dest="examples_command", required=True)
    load = ex_sub.add_parser("load-bundle", help="load an example bundle (all or nothing; a correction is a new version)")
    load.add_argument("bundle", help="the bundle (.zip)")
    load.add_argument("--sha256", required=True, help="the bundle's SHA-256, as its builder printed it")
    load.add_argument("--by", required=True, help="who loads it (stored with every row)")
    ex_sub.add_parser("check-files", help="compare every version's stored records CSV with a fresh build")


def command(args, engine: Engine) -> int:
    """Runs an examples command. A database that cannot be reached (Render refuses an address it does not allow) is
    one plain message: nothing was written."""
    from sqlalchemy.exc import OperationalError
    try:
        return _command(args, engine)
    except OperationalError as e:
        first = str(e.orig if getattr(e, "orig", None) is not None else e).strip().splitlines()[0]
        print(f"could not reach the database, nothing written: {first}")
        return 2


def _command(args, engine: Engine) -> int:
    from hypocurate.projects.bundle import BundleRefused, check_stored_files, load

    if args.examples_command == "check-files":
        report = check_stored_files(engine)
        print(json.dumps(report, indent=1))
        return 0 if report and all(r["stored"] and r["equal_after_first_line"] for r in report) else 1

    try:
        report = load(engine, Path(args.bundle).read_bytes(), args.sha256.strip().lower(), by=args.by)
    except BundleRefused as e:
        print(f"refused, nothing written: {e}")
        return 1
    print(json.dumps(report, indent=1, default=str))
    return 0
