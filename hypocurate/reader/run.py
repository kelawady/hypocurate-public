"""Reading a list of papers (Stage A): `python -m hypocurate.reader.run --papers P1,P2 --out DIR [--mode pdf]`.

The papers are read from `--papers-dir` (default `~/hc-work/spall/papers/<id>.pdf`), the results written to `--out`
(outside the repository), every request through the Stage A ledger. A paper whose reading fails with an error is
recorded as a failure in `failures.json` and the run goes on; nothing is retried or re-read (owner, 2026-11-27: a
test paper that breaks the code is recorded and reported, not fixed and re-read).
"""
from __future__ import annotations

import argparse
import json
import time
import traceback
from pathlib import Path

from hypocurate import profiles as P
from hypocurate.reader import read as RD
from hypocurate.reader.client import ReaderClient
from hypocurate.reader.ledger import Ledger


def main(argv=None) -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--papers", required=True)
    a.add_argument("--out", required=True)
    a.add_argument("--mode", default="pdf", choices=RD.MODES)
    a.add_argument("--profile", default="spall_strength")
    a.add_argument("--papers-dir", default=str(Path.home() / "hc-work" / "spall" / "papers"))
    args = a.parse_args(argv)
    profile = P.load(args.profile)
    ledger = Ledger()
    client = ReaderClient(ledger)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    failures = []
    for pid in [p.strip() for p in args.papers.split(",") if p.strip()]:
        paper = RD.Paper(pid, Path(args.papers_dir) / f"{pid}.pdf")
        started = time.monotonic()
        try:
            r = RD.read(paper, profile, client, mode=args.mode, page_text=RD.pdf_text(paper))
            RD.save(r, out)
            print(pid, args.mode, r.outcome, "cost", r.cost, "model s", r.seconds,
                  "wall s", round(time.monotonic() - started, 1), "records", len(r.records), r.counts(), flush=True)
        except Exception as error:
            failures.append({"paper": pid, "error": type(error).__name__, "detail": traceback.format_exc()[-2000:]})
            print(pid, "FAILED", type(error).__name__, flush=True)
    (out / "failures.json").write_text(json.dumps(failures, indent=1), encoding="utf-8")
    print("ledger total", ledger.verify()["total"], flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
