"""A re-read beside the stored reading of the same paper (Stage B merge 2, step 5; merge 2 plan, section 1, step 5).

Code compares, value by value, what each reading uses: for every record (matched by its label, ignoring case and
spacing) and every field, the value the reading uses. Possible duplicates are left out, as on the Records screen.
Two numbers agree when they differ by at most COMPARE_TOLERANCE of the larger (2%, Stage A's A11 tolerance); two texts
agree when they are the same once case and spacing are set aside. A value only one reading has is counted apart. The
comparison never changes either reading.
"""
from __future__ import annotations

import math

from sqlalchemy import Engine, text

COMPARE_TOLERANCE = 0.02


def _label(s: str) -> str:
    return " ".join((s or "").lower().split())


def _used(engine: Engine, reading_id: int) -> dict[tuple[str, str], dict]:
    with engine.connect() as c:
        rows = c.execute(text(
            "SELECT rr.label, v.field, v.text, v.unit, v.value FROM reader_record rr JOIN reader_value v "
            "ON v.record_id = rr.id AND v.used WHERE rr.reading_id = :r AND NOT rr.possible_duplicate "
            "ORDER BY rr.position, v.field"), dict(r=reading_id)).all()
    out: dict[tuple[str, str], dict] = {}
    for r in rows:
        out.setdefault((_label(r.label), r.field), {"record": r.label, "field": r.field, "text": r.text,
                                                     "unit": r.unit, "value": r.value})
    return out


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
    new, stored = _used(engine, row.new_id), _used(engine, row.stored_id)
    both = sorted(set(new) & set(stored))
    differ = [{"record": stored[k]["record"], "field": k[1], "stored": stored[k], "new": new[k]}
              for k in both if not agree(new[k], stored[k])]
    return {"new_values": len(new), "stored_values": len(stored), "both": len(both), "agree": len(both) - len(differ),
            "differ": differ, "only_new": len(set(new) - set(stored)), "only_stored": len(set(stored) - set(new)),
            "new_records": len({k[0] for k in new}), "stored_records": len({k[0] for k in stored}),
            "records_in_both": len({k[0] for k in new} & {k[0] for k in stored}), "tolerance": COMPARE_TOLERANCE}
