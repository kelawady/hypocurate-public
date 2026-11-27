"""Scoring saved readings against the reference, per paper and mode (Stage A, A6 and later).

`score_readings(paths, reference, profile)` loads saved readings (`read.save`), takes the values code chose
(`profile_score.reader_records`), scores them against the reference records of the same papers, and returns, per
mode: the metrics at the profile's tolerance and its side tolerances, by field group, with cost and time from the
readings. Only aggregate numbers leave this function.
"""
from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path
from typing import Iterable, Mapping

from hypocurate.reader import records as R
from hypocurate.scoring import profile_score as S


def load(path: Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def recheck(saved: dict, profile: Mapping, check_pages: list) -> dict:
    """The saved answer checked again by the current code (the model's answer is unchanged; only code's checks are
    re-applied), so every reading is scored under the same checks whatever version ran when it was read."""
    if saved["outcome"] != "read":
        return saved
    answer = json.loads(saved["raw_answer"])
    tags = tuple(sorted({"stated"}))  # text-only readings
    checked = R.check(answer.get("records", []), profile, tags, R.PaperText(check_pages))
    counts: dict[str, int] = {}
    for rec in checked:
        for v in rec.values:
            counts[v.status] = counts.get(v.status, 0) + 1
    return {**saved, "records": [r.as_dict() for r in checked], "status_counts": dict(sorted(counts.items())),
            "rechecked": True}


def score_readings(paths: Iterable[Path], reference: list, profile: Mapping, pages_for=None) -> dict:
    """`pages_for(saved)` gives the pages a reading's quotes are checked against; when given, every reading is
    re-checked by the current code first (`recheck`)."""
    by_mode: dict[str, list] = {}
    for path in paths:
        saved = load(path)
        if pages_for is not None:
            saved = recheck(saved, profile, pages_for(saved))
        by_mode.setdefault(saved["mode"], []).append(saved)
    tol = profile["scoring"]["tolerance_relative"]
    out = {}
    for mode, readings in sorted(by_mode.items()):
        papers = sorted({s["paper_id"] for s in readings})
        reads = {s["paper_id"]: S.reader_records(s["paper_id"], R.from_saved(s["records"]), profile)
                 for s in readings if s["outcome"] == "read"}
        entry = {"papers": papers,
                 "outcomes": {s["paper_id"]: s["outcome"] for s in readings},
                 "cost_usd": str(sum((Decimal(s["cost"]) for s in readings), Decimal(0))),
                 "model_seconds": round(sum(s["seconds"] for s in readings), 1),
                 "records_read": sum(len(s["records"]) for s in readings),
                 "value_statuses": {},
                 "by_tolerance": {}}
        for s in readings:
            for k, v in s["status_counts"].items():
                entry["value_statuses"][k] = entry["value_statuses"].get(k, 0) + v
        for t in [tol, *profile["scoring"]["side_tolerances"]]:
            summary = S.summarize(S.score(reference, reads, profile, papers, t), profile)
            entry["by_tolerance"][str(t)] = {"all": summary["all"], "by_group": summary["by_group"],
                                             "records": summary["records"],
                                             "unverified_given": summary["unverified_given"]}
        out[mode] = entry
    return out
