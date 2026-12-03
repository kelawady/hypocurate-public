"""The Records screen (Stage B merge 1, step 6; owner, 2026-11-29), read-only. No model call.

Spall (reader version 2's records): one table per paper, one row per record (shot or sample); possible duplicates
hidden by default with their count; a value the paper states once for a series is shown in a line above the paper's
table and plain in its cells; every other value carries the tags of decision 2:
  C calculated or derived by code; F read from a figure (by eye included); A assumed or looked up; ! needs a person's
  look. A printed value carries no tag; a value may carry two.
A strain rate derived from a velocity trace is shown as an estimate (decision 1). A value the known-issues list names
carries its note, marked as found after the read (decision 2b). An uploaded paper's screen (merge 2) carries a fixed
line instead.

Grain size (run 11): the run's records that the test used, each with its source, from the run's records export."""
from __future__ import annotations

import csv
import io
import json
from functools import lru_cache
from pathlib import Path
from typing import Mapping

from sqlalchemy import Engine, text

REVIEW = ("unverified", "unit unverified", "unit reinterpreted", "readings disagree", "cross-check disagrees",
          "conflict", "not strictly the field", "outside plausible range", "possible duplicate", "range midpoint")
TAG_WORDS = {"C": "calculated", "F": "from a figure", "A": "assumed or looked up", "!": "needs a person's look"}
TABLE_FIELDS = (("spall_strength", "Spall strength (GPa)"), ("strain_rate", "Strain rate (s^-1)"),
                ("initial_temperature", "Temperature (K)"), ("material", "Material"))
GROUP_FIELDS = ("material", "initial_temperature")   # a value shared by a group of shots, stated once above the table
MAIN_FIELDS = ("spall_strength", "strain_rate")       # a row without either is folded
SIGNIFICANT_FIGURES = 3                               # a value's display precision (register 'records_number_display')
SUPERSCRIPT = str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻")


def significant_digits(text: str | None) -> int | None:
    """How many significant digits a printed number shows ('2.15' 3, '0.0075' 2, '10^4' 1); None if not a number."""
    import re
    m = re.search(r"[0-9]+(?:\.[0-9]+)?", text or "")
    if not m:
        return None
    if re.search(r"(?<![0-9.])10\s*\^", text or "") and not re.search(r"[0-9.]+\s*[x×*]\s*10", text or ""):
        return 1                      # a bare power of ten: one digit
    digits = m.group(0).replace(".", "").lstrip("0")
    return max(1, len(digits))


def shown(raw: Mapping) -> str:
    """A value at a sensible precision (owner, 2026-11-29): three significant figures, never more digits than a printed
    value shows; a strain rate as a power of ten (3.08 × 10⁵). The full stored value stays in the side panel."""
    import math
    v = raw.get("value")
    if not isinstance(v, (int, float)) or not math.isfinite(v) or raw.get("field") == "material":
        return str(raw.get("text") or "")
    printed = raw.get("tag") == "stated" and not raw.get("formula")
    most = SIGNIFICANT_FIGURES
    sig = min(most, significant_digits(raw.get("text")) or most) if printed else most
    if v == 0:
        return "0"
    if raw.get("field") == "strain_rate":
        e = math.floor(math.log10(abs(v)))
        m = round(v / 10 ** e, sig - 1)
        if abs(m) >= 10:
            m, e = m / 10, e + 1
        power = "10" + str(e).translate(SUPERSCRIPT)
        return power if sig == 1 and m == 1 else f"{m:.{sig - 1}f} × {power}"
    return f"{float(f'{v:.{sig}g}'):g}" if abs(v) < 1e6 else f"{v:.{sig}g}"
TRACE_FORMULA = "strain_rate_from_unloading"
ESTIMATE_WORDS = "an estimate from the velocity trace's unloading slope, not a measured value"
KNOWN = Path(__file__).with_name("known_issues.json")


def tags(raw: Mapping) -> list[str]:
    """Decision 2's tags of one value, from its stored tag, labels and formula."""
    labels = set(raw.get("labels") or [])
    out = []
    if raw.get("tag") == "calculated" or "derived" in labels or raw.get("formula"):
        out.append("C")
    if raw.get("tag") in ("figure", "figure_by_eye") or {"from figure", "by eye"} & labels:
        out.append("F")
    if raw.get("tag") in ("reference", "assumed") or {"assumed room temperature", "reference value"} & labels:
        out.append("A")
    if labels & set(REVIEW):
        out.append("!")
    return out


def is_estimate(raw: Mapping) -> bool:
    return raw.get("field") == "strain_rate" and raw.get("formula") == TRACE_FORMULA


@lru_cache(maxsize=1)
def known_issues() -> dict:
    return json.loads(KNOWN.read_text(encoding="utf-8"))


def issues_for(paper_label: str, raw: Mapping) -> list[dict]:
    """The known-issues entries that name this value (by paper, field and source)."""
    out = []
    for e in known_issues()["entries"]:
        if e["paper"] != paper_label or e["field"] != raw.get("field"):
            continue
        m, fig, quote = e["match"], raw.get("figure") or "", raw.get("quote") or ""
        if ("figure" in m and fig == m["figure"]) or ("figure_prefix" in m and fig.startswith(m["figure_prefix"])) \
                or ("quote_contains" in m and m["quote_contains"] in quote):
            out.append(e)
    return out


def _cell(raw: Mapping, value_id: int, paper_label: str) -> dict:
    series = "series value" in (raw.get("labels") or [])
    return {"id": value_id, "text": shown(raw), "unit": raw.get("unit") or "", "tags": [] if series else tags(raw),
            "series": series, "estimate": is_estimate(raw), "issues": issues_for(paper_label, raw)}


def spall_papers(engine: Engine, project_id: int, reading_id: int | None = None) -> list[dict]:
    """The paper list: each paper's records shown (possible duplicates aside; those with neither a spall strength nor a
    strain rate are shown folded, the rest in the table), possible duplicates hidden, and values needing a look ('!')."""
    with engine.connect() as c:
        rows = c.execute(text(
            "WITH main AS (SELECT DISTINCT record_id FROM reader_value WHERE used AND field = ANY(CAST(:main AS text[]))) "
            "SELECT pp.position, pp.label, pp.material, count(DISTINCT rr.id) FILTER (WHERE NOT rr.possible_duplicate) "
            "AS shown, count(DISTINCT rr.id) FILTER (WHERE NOT rr.possible_duplicate AND m.record_id IS NOT NULL) "
            "AS in_tables, count(DISTINCT rr.id) FILTER (WHERE rr.possible_duplicate) AS hidden, "
            "count(v.id) FILTER (WHERE v.used AND NOT rr.possible_duplicate AND NOT ('series value' = ANY(v.labels)) "
            "AND v.labels && CAST(:review AS text[])) AS to_look "
            "FROM project_paper pp JOIN reading r ON r.project_paper_id = pp.id AND (r.id = CAST(:rid AS bigint) OR (CAST(:rid AS bigint) IS NULL AND r.kind = 'imported')) JOIN reader_record rr "
            "ON rr.reading_id = r.id LEFT JOIN main m ON m.record_id = rr.id LEFT JOIN reader_value v ON v.record_id = rr.id "
            "WHERE pp.project_id = :p GROUP BY pp.position, pp.label, pp.material ORDER BY pp.position"),
            dict(p=project_id, review=list(REVIEW), main=list(MAIN_FIELDS), rid=reading_id)).mappings().all()
    return [dict(r) for r in rows]


def spall_paper(engine: Engine, project_id: int, position: int, show_duplicates: bool,
                reading_id: int | None = None) -> dict | None:
    with engine.connect() as c:
        paper = c.execute(text("SELECT id, position, label, material, title FROM project_paper WHERE project_id = :p "
                               "AND position = :pos"), dict(p=project_id, pos=position)).mappings().one_or_none()
        if paper is None:
            return None
        rows = c.execute(text(
            "SELECT rr.id AS rid, rr.position, rr.label, rr.possible_duplicate, v.id AS vid, v.raw FROM reading r "
            "JOIN reader_record rr ON rr.reading_id = r.id JOIN reader_value v ON v.record_id = rr.id "
            "WHERE r.project_paper_id = :pp AND (r.id = CAST(:rid AS bigint) OR (CAST(:rid AS bigint) IS NULL AND r.kind = 'imported')) AND v.used ORDER BY rr.position, v.position"),
            dict(pp=paper["id"], rid=reading_id)).all()
    records: dict[int, dict] = {}
    series: dict[tuple, dict] = {}
    hidden = 0
    for row in rows:
        rec = records.setdefault(row.rid, {"label": row.label, "dup": row.possible_duplicate, "cells": {}})
        rec["cells"][row.raw["field"]] = _cell(row.raw, row.vid, paper["label"])
        if "series value" in (row.raw.get("labels") or []) and not row.possible_duplicate \
                and row.raw["field"] in dict(TABLE_FIELDS):
            key = (row.raw["field"], row.raw.get("text"), row.raw.get("quote"))
            s = series.setdefault(key, {"field_key": row.raw["field"],
                                        "field": dict(TABLE_FIELDS)[row.raw["field"]].split(" (")[0],
                                        "text": shown(row.raw), "unit": row.raw.get("unit") or "",
                                        "quote": row.raw.get("quote"), "shots": 0})
            s["shots"] += 1
    rows_shown = []
    for rec in records.values():
        if rec["dup"] and not show_duplicates:
            hidden += 1
            continue
        if rec["dup"]:
            for cell in rec["cells"].values():
                if "!" not in cell["tags"]:
                    cell["tags"] = cell["tags"] + ["!"]
        rows_shown.append(rec)
    notes = {}
    for rec in rows_shown:
        for cell in rec["cells"].values():
            for e in cell["issues"]:
                notes[e["note"]] = e
    full = [r for r in rows_shown if any(f in r["cells"] for f in MAIN_FIELDS)]
    empty = [r for r in rows_shown if not any(f in r["cells"] for f in MAIN_FIELDS)]
    groups = [x for x in series.values() if x["field_key"] in GROUP_FIELDS and x["shots"] > 1]
    other = [x for x in series.values() if x not in groups]
    return {"paper": dict(paper), "records": full, "empty": empty, "hidden": hidden, "notes": list(notes.values()),
            "series": sorted(groups, key=lambda x: (x["field"], -x["shots"])),
            "series_other": sorted(other, key=lambda x: (x["field"], -x["shots"]))}


def spall_value(engine: Engine, project_id: int, value_id: int, reading_id: int | None = None) -> dict | None:
    """The side panel: where the value came from, the other readings of the same field on the record, and the inputs
    a derived value used (assumed or looked-up constants among them), with any known-issues note."""
    with engine.connect() as c:
        row = c.execute(text(
            "SELECT v.id, v.raw, v.used, rr.id AS rid, rr.label AS record, rr.possible_duplicate, pp.label AS paper, "
            "pp.position, r.kind AS reading_kind, r.paper_info -> 'site_figure_boxes' AS boxes FROM reader_value v JOIN reader_record rr ON rr.id = v.record_id JOIN reading r "
            "ON r.id = rr.reading_id AND (r.id = CAST(:rid AS bigint) OR (CAST(:rid AS bigint) IS NULL AND r.kind = 'imported')) JOIN project_paper pp ON pp.id = r.project_paper_id "
            "WHERE v.id = :v AND pp.project_id = :p"), dict(v=value_id, p=project_id, rid=reading_id)).one_or_none()
        if row is None:
            return None
        others = c.execute(text("SELECT id, raw, used FROM reader_value WHERE record_id = :r AND field = :f AND id <> :v "
                                "ORDER BY position"), dict(r=row.rid, f=row.raw["field"], v=row.id)).all()
    raw = row.raw
    from hypocurate.projects import crops
    return {"id": row.id, "record": row.record, "paper": row.paper, "position": row.position, "raw": raw,
            "crop": crops.box_for(raw.get("figure"), row.boxes if row.reading_kind != "imported" else None) is not None,
            "tags": tags(raw), "estimate": is_estimate(raw), "series": "series value" in (raw.get("labels") or []),
            "issues": issues_for(row.paper, raw),
            "others": [{"id": o.id, "raw": o.raw, "tags": tags(o.raw), "issues": issues_for(row.paper, o.raw)}
                       for o in others],
            "inputs": raw.get("inputs") or {}}


# --- grain size: the run's records the test used, with their sources ---------------------------------------------

def grain_records(engine: Engine, run_id: int) -> list[dict]:
    from hypocurate.pipeline import workbook
    body = workbook.records_csv(engine, run_id) or ""
    rows = csv.DictReader(io.StringIO("\n".join(l for l in body.splitlines() if not l.startswith("#"))))
    out = []
    for r in rows:
        if (r.get("used in the test") or "").strip().lower() not in ("yes", "true"):
            continue
        out.append({"record": r["record"], "alloy": r["alloy"], "grain_size": r["grain_size"],
                    "yield_strength": r["yield_strength"], "test_type": r["test_type"],
                    "temperature": r.get("test_temperature", ""), "source": r["source"], "doi": r.get("paper DOI", ""),
                    "reference": r.get("paper reference", ""), "provenance": r.get("value provenance", ""),
                    # the pilot's columns are in the export only when a run used the pilot's extracted source
                    "extraction": r.get("extraction method", "")})
    return out


def spall_counts(engine: Engine, project_id: int, reading_id: int | None = None) -> dict:
    """The Records headline's counts: papers, records shown (possible duplicates aside), values needing a look, and,
    for the folded detail, every value stored with what it includes. The stored (imported) readings, or one reading
    (an upload's, merge 2)."""
    papers = spall_papers(engine, project_id, reading_id)
    with engine.connect() as c:
        total = c.execute(text("SELECT count(*), count(*) FILTER (WHERE NOT v.used) FROM reader_value v JOIN reader_record rr "
                               "ON rr.id = v.record_id JOIN reading r ON r.id = rr.reading_id AND (r.id = CAST(:rid AS bigint) OR (CAST(:rid AS bigint) IS NULL AND r.kind = 'imported')) "
                               "JOIN project_paper pp ON pp.id = r.project_paper_id WHERE pp.project_id = :p"), dict(p=project_id, rid=reading_id)).one()
    return {"papers": len(papers), "shown": sum(x["shown"] for x in papers), "in_tables": sum(x["in_tables"] for x in papers), "hidden": sum(x["hidden"] for x in papers),
            "to_look": sum(x["to_look"] for x in papers), "values": total[0], "not_used": total[1]}
