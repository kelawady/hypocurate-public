"""Build the bundle of the two finished examples (Stage B merge 1, step 3; owner, 2026-11-29). No model call.

    python scripts/build_example_bundle.py OUT.zip [--version-of SLUG=N:"reason" ...]

Reads, outside the repository: reader version 2's final records of the 30 spall papers (~/hc-work/spall/reads/v2_r2v4
for the 14 development and diagnosed papers, v2_ho for the 16 held-out ones), the Stage A ledger for each paper's
reading date and cost, and the saved page counts. Reads from the database given by DATABASE_URL: the 10 papers of the
pilot's frozen evidence (snapshot S2), behind run 11. Prints the bundle's SHA-256, which the load command needs.

Grain size (run 11): the site run is found at load time by its dataset freeze fingerprint, and its stored result is
taken from the run itself and checked against the numbers expected here. Spall (30 papers): plan v2.1's test is run on
the records here, with the frozen code, and its numbers are stored; the comparison without the plan is stored with
them (the owner, 2026-11-29: stored, not shown on the spall Result)."""
import argparse
import hashlib
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from sqlalchemy import text

from hypocurate import profiles as P
from hypocurate.db.engine import make_engine
from hypocurate.offline import plan as PL
from hypocurate.offline import run as R1
from hypocurate.offline import run_v2 as R2
from hypocurate.pipeline import statistics as st

PAPER_INFO = Path(__file__).resolve().parent.parent / "data/papers/paper_info.json"


def paper_info(key: str) -> dict:
    """The paper's title, first author, year, journal and DOI from data/papers/paper_info.json (by its file or 'doi:')."""
    info = json.loads(PAPER_INFO.read_text())["papers"]
    if key not in info:
        sys.exit(f"{key}: no entry in {PAPER_INFO.name}")
    return {k: info[key][k] for k in ("title", "first_author", "year", "journal", "doi")}
from hypocurate.projects import bundle as B
from hypocurate.reader.v2 import records as V2

H = Path.home() / "hc-work/spall"
HELD_OUT = {1, 2, 4, 5, 6, 8, 9, 14, 19, 20, 21, 23, 24, 26, 29, 30}
V2_FROZEN = "d0bbac372ec54ca8130d88636c4b5cdb561fbd3c7d4147b22bcb40cd669274e1"
SPALL_PROFILE = "spall_strength_v2_1"
GRAIN_PROFILE = "grain_size_strengthening"
# Run 11 (live): its dataset freeze fingerprint, read from the live database by the owner (2026-11-30, read only; runs
# 11 and 12 both completed with it, 77 records). A freeze is particular to its database: the plan it covers holds the
# question's hypothesis version id, so a run rebuilt elsewhere has another (run 16 of the scratch databases: 7831…).
# Rehearsals on a scratch database name their own run's freeze with --grain-run-freeze.
RUN11_FREEZE = "e872ac75edb3dc010214775bd34fb69d4ce1aa66ac4a78f009f81b9b9134ee8f"
RUN11_EXPECTED = {"estimate": 419.73474127880974, "std_error": 62.309086460668425, "n_records": 77}


def doc_path(n):
    return H / ("reads/v2_ho" if n in HELD_OUT else "reads/v2_r2v4") / f"Paper{n}.v2_records.json"


class _R2:  # a Record2-like view of a saved version 2 record (as the round reports read them)
    def __init__(self, d):
        self.index, self.label = d["index"], d["label"]
        self.values = [V2.Value2(**x) for x in d["values"]]
        self.used = {k: self.values[i] for k, i in d["used"].items()}
        self.possible_duplicate = bool(d.get("possible_duplicate"))


def ledger_by_paper():
    rows = [json.loads(l) for l in open(H / "ledger.jsonl") if l.strip()]
    reserve = {r["request_id"]: r for r in rows if r["kind"] == "reserve"}
    cost, last = defaultdict(float), {}
    for r in rows:
        q = reserve.get(r["request_id"], {})
        if r["kind"] != "finish" or q.get("profile") not in ("spall_strength_v2", SPALL_PROFILE):
            continue
        cost[q.get("paper")] += float(r["cost"])
        last[q.get("paper")] = max(last.get(q.get("paper"), ""), r["at"])
    return cost, last


def spall_example():
    prof = P.load(SPALL_PROFILE)
    plan = PL.load(SPALL_PROFILE, prof)
    cost, last = ledger_by_paper()
    papers, for_test = [], []
    for n in range(1, 31):
        pid, f = f"Paper{n}", doc_path(n)
        raw_bytes = f.read_bytes()
        d = json.loads(raw_bytes)
        data_file = f"data/papers/spall/{pid}.pdf"
        pdf_sha = hashlib.sha256((B.REPO / data_file).read_bytes()).hexdigest()
        pages = json.loads((H / f"texts/{pid}.pages.json").read_text())["page_count"]
        mats = Counter(r["values"][r["used"]["material"]]["text"] for r in d["records"]
                       if not r.get("possible_duplicate") and "material" in r["used"])
        records = [{"position": r["index"], "label": r["label"], "possible_duplicate": bool(r.get("possible_duplicate")),
                    "seen_only_in_figures": r.get("seen_only_in_figures") or [],
                    "values": [{"position": j, "used": r["used"].get(v["field"]) == j, "raw": v}
                               for j, v in enumerate(r["values"])]} for r in d["records"]]
        papers.append({"position": n, "label": f"Paper {n}", "data_file": data_file, "pdf_sha256": pdf_sha,
                       "pages": pages, "material": mats.most_common(1)[0][0][:200] if mats else None,
                       **paper_info(data_file),
                       "reading": {"reader": "reader version 2", "reader_sha256": V2_FROZEN, "profile": SPALL_PROFILE,
                                   "profile_sha256": P.fingerprint(prof), "read_at": last[pid],
                                   "cost_usd": round(cost[pid], 6),
                                   "cost_source": "Stage A ledger: every version 2 reading of this paper",
                                   "source_sha256": hashlib.sha256(raw_bytes).hexdigest(),
                                   "paper_info": d.get("paper") or {}, "records": records}})
        for_test.append((pid, [_R2(r) for r in d["records"]], d.get("paper") or {}))
    recs = R2.reader_records(for_test, prof)
    t = R2.test(recs, plan, prof, "spall-30")
    noplan = R2.descriptive(recs, plan, prof, "spall-30-no-plan")
    decisions = R2.decide(recs, R2.sets_of(plan)["primary"], prof, plan["duplicate_rule"]["tolerance"])
    obs = R1.observations(recs, decisions)
    info = st.slope_information([(o.identity, o.alloy, o.group, o.predictor) for o in obs],
                                plan["model"]["predictor"]["transformation"])
    total = sum(info.values()) or 1
    sets = {name: {"eligible": x["eligible"], "papers": x["analysis"]["counts"].get("n_groups"),
                   "materials": x["analysis"]["counts"].get("n_alloys"), "k": x["analysis"].get("estimate"),
                   "se": x["analysis"].get("std_error"), "p": x["analysis"].get("p_value"),
                   "freeze_fingerprint": x["freeze_fingerprint"]} for name, x in t["sets"].items()}
    primary = t["sets"]["primary"]
    numbers = {"source": "plan v2.1's test, offline code, on these records", "plan_fingerprint": t["plan_fingerprint"],
               "primary": {**sets["primary"], "reasons": primary["reasons"]},
               "decision": {k: primary["decision"].get(k) for k in ("outcome_wording", "verdict_wording", "label")},
               "sets": sets,
               "no_plan": {"label": noplan["descriptive"]["label"], "records_with_both": noplan["records_with_both"],
                           **{k: noplan["descriptive"].get(k) for k in ("n_records_used", "n_groups", "n_alloys_used",
                                                                         "estimate", "std_error")}},
               "slope_shares": {k: round(v / total, 4) for k, v in sorted(info.items(), key=lambda x: -x[1]) if v > 0},
               # the primary set's records as the test used them (material, strain rate, spall strength), for the plot
               "observations": [[o.alloy, o.predictor, o.outcome] for o in obs]}
    return {"slug": "spall-strength-30-papers", "version": 1, "replace_reason": None,
            "title": "Spall strength and strain rate in metals", "claim": "Spall strength rises with strain rate.",
            "profile": SPALL_PROFILE, "profile_sha256": P.fingerprint(prof),
            "test": {"plan_key": SPALL_PROFILE, "plan_sha256": PL.fingerprint(plan)},
            "plan_after_data": True, "papers": papers,
            "result": {"dataset_sha256": primary["freeze_fingerprint"], "numbers": numbers}}


def grain_example(engine, run_freeze: str = RUN11_FREEZE):
    prof = P.load(GRAIN_PROFILE)
    with engine.connect() as c:
        docs = c.execute(text(
            "WITH ev AS (SELECT unnest(event_ids) id FROM evidence_snapshot WHERE name = 'S2') "
            "SELECT DISTINCT d.id, d.doi, d.pdf_sha256, (SELECT max(p.pages) FROM document_parse p "
            "WHERE p.document_id = d.id) AS pages FROM evidence_state_event e JOIN ev ON ev.id = e.id "
            "JOIN extraction_output eo ON eo.id = e.extraction_output_id "
            "JOIN document_parse dp ON dp.id = eo.document_parse_id JOIN document d ON d.id = dp.document_id "
            "ORDER BY d.doi")).all()
    if len(docs) != 10:
        sys.exit(f"expected the pilot's 10 papers behind snapshot S2, found {len(docs)}")
    papers = [{"position": i, "label": f"doi:{d.doi}", "data_file": None, "pdf_sha256": d.pdf_sha256,
               "pages": d.pages, "material": None, "reading": None, **paper_info(f"doi:{d.doi}")}
              for i, d in enumerate(docs, start=1)]
    return {"slug": "grain-size-fcc-run-11", "version": 1, "replace_reason": None,
            "title": "Grain size and yield strength in FCC high-entropy alloys",
            "claim": "Yield strength rises as grain size falls.", "profile": GRAIN_PROFILE,
            "profile_sha256": P.fingerprint(prof), "test": {"run_freeze_fingerprint": run_freeze},
            "plan_after_data": False, "papers": papers, "result": {"expected": RUN11_EXPECTED}}


def freeze_argument(value: str) -> str:
    if not re.fullmatch(r"[0-9a-f]{64}", value):
        raise argparse.ArgumentTypeError("a dataset freeze fingerprint is 64 lowercase hexadecimal characters")
    return value


def arguments(argv=None) -> argparse.Namespace:
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--version-of", action="append", default=[],
                    help='SLUG=N:"reason": build that example as version N, replacing N-1, with the reason')
    ap.add_argument("--grain-run-freeze", type=freeze_argument, default=RUN11_FREEZE,
                    help="the dataset freeze the grain-size example names (default: the live run 11's); for "
                         "rehearsals on a scratch database only")
    return ap.parse_args(argv)


def main():
    a = arguments()
    engine = make_engine(os.environ["DATABASE_URL"])
    with engine.connect() as c:
        schema = c.execute(text("SELECT version_num FROM alembic_version")).scalar()
    examples = [grain_example(engine, a.grain_run_freeze), spall_example()]
    for spec in a.version_of:
        m = re.match(r"^([a-z0-9-]+)=(\d+):(.+)$", spec)
        if not m:
            sys.exit(f"--version-of {spec!r}: SLUG=N:reason")
        for e in examples:
            if e["slug"] == m.group(1):
                e["version"], e["replace_reason"] = int(m.group(2)), m.group(3).strip()
    content = B.make(examples, schema)
    Path(a.out).write_bytes(content)
    print(B.sha256(content))
    print(f"  its contents (manifest) {B.manifest_sha256(content)}")
    print("\n".join(B.contents_lines(examples)))     # the load prints the same lines before it asks to confirm
    if a.grain_run_freeze != RUN11_FREEZE:
        print(f"  NOT FOR THE LIVE DATABASE: the grain-size example names the freeze {a.grain_run_freeze}, "
              f"not the live run 11's ({RUN11_FREEZE[:12]}…)")


if __name__ == "__main__":
    main()
