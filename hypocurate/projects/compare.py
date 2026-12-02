"""A re-read beside the stored reading of the same paper (Stage B merge 2, step 5; merge 2 plan, section 1, step 5).

Code compares, value by value, what each reading uses. Possible duplicates are left out, as on the Records screen.
Records are paired one to one, never two to one (`pair_labels`, owner, 2026-12-02, step 10a):
1. by the label with case and spacing set aside, where that label is on exactly one record on each side;
2. among the records left, by the label with one or more leading words from COMPARE_LABEL_PREFIXES ("Expt.", "Shot",
   "Serial number", "No." ...) and every character that is not a letter or a digit taken away, where the result is
   not empty and is on exactly one record on each side.
Anything else is not paired: it is listed as not matched, never guessed. For every pair and every field both records
have, the values are compared: two numbers agree when they differ by at most COMPARE_TOLERANCE of the larger (2%,
Stage A's A11 tolerance); two texts agree when they are the same once case and spacing are set aside. A value only one
reading has is counted apart. The comparison never changes either reading.
"""
from __future__ import annotations

import math
import re
from collections import Counter

from sqlalchemy import Engine, text

COMPARE_TOLERANCE = 0.02
# The leading words the second pass sets aside, as the reader has been seen to name the same shot ("1" and "Expt. 1";
# "1 (379 m/s)" and "Serial number 1 (379 m/s)"). Each may end with a full stop; several may follow one another.
COMPARE_LABEL_PREFIXES = ("experiment", "expt", "exp", "shot", "test", "run", "sample", "specimen", "serial number",
                          "number", "no", "#")

_PREFIX_RX = re.compile(
    r"^(?:(?:" + "|".join(r"\s+".join(map(re.escape, w.split())) + (r"\b" if w[-1].isalnum() else "")
                          for w in COMPARE_LABEL_PREFIXES) + r")\.?\s*)+")


def _label(s: str) -> str:
    return " ".join((s or "").lower().split())


def loose_label(s: str) -> str:
    """The second pass's form of a label: leading words from COMPARE_LABEL_PREFIXES set aside, then letters and digits
    only. An empty result pairs with nothing."""
    return "".join(ch for ch in _PREFIX_RX.sub("", _label(s)) if ch.isalnum())


def pair_labels(stored: list[str], new: list[str]) -> list[tuple[int, int, str]]:
    """(index in stored, index in new, 'exact' or 'loose') for each pair; one to one, never two to one."""
    pairs: list[tuple[int, int, str]] = []
    left_s, left_n = list(range(len(stored))), list(range(len(new)))
    for how, key in (("exact", _label), ("loose", loose_label)):
        ks = {i: key(stored[i]) for i in left_s}
        kn = {j: key(new[j]) for j in left_n}
        cs, cn = Counter(ks.values()), Counter(kn.values())
        by_key = {k: j for j, k in kn.items() if k and cn[k] == 1}
        for i in left_s:
            k = ks[i]
            if k and cs[k] == 1 and k in by_key:
                pairs.append((i, by_key[k], how))
        paired_s, paired_n = {p[0] for p in pairs}, {p[1] for p in pairs}
        left_s = [i for i in left_s if i not in paired_s]
        left_n = [j for j in left_n if j not in paired_n]
    return pairs


def _records(engine: Engine, reading_id: int) -> list[dict]:
    """The reading's records that are not possible duplicates and use at least one value, in order, each with the
    value it uses for each field."""
    with engine.connect() as c:
        rows = c.execute(text(
            "SELECT rr.id, rr.label, v.field, v.text, v.unit, v.value FROM reader_record rr JOIN reader_value v "
            "ON v.record_id = rr.id AND v.used WHERE rr.reading_id = :r AND NOT rr.possible_duplicate "
            "ORDER BY rr.position, v.field, v.position"), dict(r=reading_id)).all()
    out: dict[int, dict] = {}
    for r in rows:
        rec = out.setdefault(r.id, {"label": r.label, "values": {}})
        rec["values"].setdefault(r.field, {"record": r.label, "field": r.field, "text": r.text, "unit": r.unit,
                                           "value": r.value})
    return list(out.values())


def agree(a: dict, b: dict) -> bool:
    x, y = a.get("value"), b.get("value")
    if x is not None and y is not None and math.isfinite(x) and math.isfinite(y):
        top = max(abs(x), abs(y))
        return top == 0 or abs(x - y) <= COMPARE_TOLERANCE * top
    return _label(a.get("text")) == _label(b.get("text")) and (a.get("unit") or "") == (b.get("unit") or "")


def compare(engine: Engine, job_id: int) -> dict | None:
    """The comparison of a finished re-read with the stored (imported) reading of its paper; None before it finished."""
    with engine.connect() as c:
        row = c.execute(text(
            "SELECT g.id AS new_id, s.id AS stored_id FROM reading g JOIN reading_job j ON j.id = g.job_id "
            "JOIN project_paper pp ON pp.project_id = j.project_id AND pp.position = j.paper_position "
            "LEFT JOIN reading s ON s.project_paper_id = pp.id AND s.kind = 'imported' WHERE g.job_id = :j"),
            dict(j=job_id)).one_or_none()
    if row is None or row.stored_id is None:
        return None
    new, stored = _records(engine, row.new_id), _records(engine, row.stored_id)
    pairs = pair_labels([r["label"] for r in stored], [r["label"] for r in new])
    both, differ = 0, []
    for i, j, _ in pairs:
        s, n = stored[i]["values"], new[j]["values"]
        for field in sorted(set(s) & set(n)):
            both += 1
            if not agree(n[field], s[field]):
                differ.append({"record": stored[i]["label"], "new_record": new[j]["label"], "field": field,
                               "stored": s[field], "new": n[field]})
    new_values = sum(len(r["values"]) for r in new)
    stored_values = sum(len(r["values"]) for r in stored)
    paired_s, paired_n = {p[0] for p in pairs}, {p[1] for p in pairs}
    return {"new_values": new_values, "stored_values": stored_values, "both": both, "agree": both - len(differ),
            "differ": differ, "only_new": new_values - both, "only_stored": stored_values - both,
            "new_records": len(new), "stored_records": len(stored), "records_in_both": len(pairs),
            "records_by_loose_label": sum(1 for p in pairs if p[2] == "loose"),
            "not_matched_stored": [r["label"] for k, r in enumerate(stored) if k not in paired_s],
            "not_matched_new": [r["label"] for k, r in enumerate(new) if k not in paired_n],
            "tolerance": COMPARE_TOLERANCE}
