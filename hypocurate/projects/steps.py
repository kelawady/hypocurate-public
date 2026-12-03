"""The Claim, Plan, Dataset and Export steps of a project (Stage B merge 1, step 8; owner, 2026-11-29): each shows its
headline, the main facts in plain words, and the detail folded.

The spall plan's rules are written in plain words from the locked plan itself, one row per part, the way the
grain-size run page writes its plan panel; every number comes from the plan, never from text here. The Dataset step
leads with its counts: records kept, records left out by reason, records that entered the test."""
from __future__ import annotations

import csv
import io
from typing import Mapping

from sqlalchemy import text
from sqlalchemy.engine import Connection, Engine

# The spall plan's reasons a record is left out, in plain words (the keys are offline.run_v2's decision reasons).
REASON_WORDS = {
    "outcome_or_predictor_missing": "no spall strength or no strain rate",
    "outside_band": "initial temperature outside the plan's band",
    "scope_not_confirmed": "temperature not stated, and the paper reports tests away from room temperature",
    "category_excluded": "not a flyer-plate impact experiment",
    "possible_duplicate_material_has_own_records": "possible duplicate (a figure point; its paper has its own records "
                                                    "of the material)",
}
TRANSFORM_WORDS = {"log10": "log₁₀ of", "identity": "", "inverse_square_root": "1/√ of"}
ALTERNATIVE_WORDS = {"greater": "k > 0", "less": "k < 0"}
VALUE_TAG_WORDS = {"stated": "printed in the paper", "calculated": "calculated", "figure": "measured from a figure",
                   "figure_by_eye": "read from a figure by eye"}


def _field(name: str) -> str:
    return name.replace("_", " ")


def _band_words(rule: Mapping) -> str:
    words = f"initial temperature {rule['low']:g}–{rule['high']:g} K"
    if rule.get("unstated") == "assign_if_paper_states_none":
        words += (f"; a record without a temperature is taken as {rule['assigned_value']:g} K when "
                  f"{rule['assigned_when']}")
    elif rule.get("unstated") == "exclude":
        words += "; a record without a temperature is left out"
    return words


def _category_words(rule: Mapping) -> str:
    cats = ", ".join(_field(c) for c in rule["categories"])
    n = len(rule.get("label_map") or {})
    words = (f"{_field(rule['field'])}: {cats} only; the reader reports the experiment as the paper describes it, and "
             f"code maps each description to a category by a fixed list of {n} descriptions")
    if rule.get("unmapped") == "exclude":
        words += "; a description not on the list is left out"
    if rule.get("exclude_explosively_driven"):
        words += "; explosively driven experiments are left out"
    return words


def spall_plan_rows(plan: Mapping) -> list[dict]:
    """The locked spall plan's rules, one plain row per part (owner, 2026-11-29: a plain table, like grain size's)."""
    model, suff = plan["model"], plan["sufficiency"]
    rules = []
    for r in plan["eligibility"]:
        if r["rule"] == "finite_positive":
            rules.append(" and ".join(_field(f) for f in r["fields"]) + " both present and above zero")
        elif r["rule"] == "band":
            rules.append(_band_words(r))
        elif r["rule"] == "category":
            rules.append(_category_words(r))
        else:
            rules.append(_field(r["name"]))
    out, pred = model["outcome"], model["predictor"]
    model_words = (f"{TRANSFORM_WORDS.get(out['transformation'], out['transformation'])} {_field(out['field'])} = "
                   f"a baseline for each {model['baseline']} + k × "
                   f"{TRANSFORM_WORDS.get(pred['transformation'], pred['transformation'])} {_field(pred['field'])}; "
                   f"only {model['baseline']}s with at least {model['min_distinct_predictor_values']} distinct "
                   f"{_field(pred['field'])}s").replace("  ", " ")
    test_words = (f"one-sided, {ALTERNATIVE_WORDS.get(model['alternative'], model['alternative'])} at the "
                  f"{model['alpha']:g} level, with t on (informative {model['cluster']}s − 1) degrees of freedom; "
                  f"standard errors grouped by {model['cluster']} (cluster-robust, with the small-sample correction)")
    if suff["option"] == "fixed_minimum":
        m = suff["minimums"]
        minimum = (f"{m['min_records']} records, {m['min_materials']} materials, {m['min_groups']} informative papers "
                   f"(papers whose records help estimate k), {m['min_resid_df']} residual degrees of freedom")
    else:
        minimum = ("use what is available: the minimums are waived, never the validity checks, and the result is "
                   "labelled exploratory")
    tags = ", ".join(VALUE_TAG_WORDS.get(t, _field(t)) for t in plan["tags_in_primary"])
    values = (f"values {tags}; every label the reader gives is kept in the main set "
              f"({len(plan['labels_in_primary'])} labels), and each sensitivity set leaves one kind out or puts one "
              f"back")
    sets = plan.get("sensitivity") or []
    rows = [("The question as tested", plan["question_as_tested"]),
            ("Which records count", "; ".join(rules)),
            ("Which values count", values),
            ("Possible duplicates", plan["duplicate_rule"]["rule"]),
            ("The model", model_words),
            ("The test", test_words),
            ("Enough data", minimum),
            ("Sensitivity sets", f"{len(sets)} sets, each one named change from the main set; shown beside the "
                                 f"verdict, never changing it")]
    return [{"part": a, "setting": b} for a, b in rows]


# The Plan step's caution when a plan was written after some data were seen (owner, 2026-11-29: plain words a newcomer
# can follow; the plan's own account stays in the folded detail). Shown only when the project's plan_after_data is
# true; a plan not listed here gets the general sentence.
AFTER_DATA_WORDS = {
    "spall_strength_v2_1": ("This plan was written after the reader's results on 14 of the 30 papers were known, and "
                            "before the other 16 were read. So this test is not blind."),
}
AFTER_DATA_GENERAL = "This plan was written after some of the data had been seen. So this test is not blind."


def after_data_words(plan_key: str | None) -> str:
    return AFTER_DATA_WORDS.get(plan_key or "", AFTER_DATA_GENERAL)


def spall_sets(plan: Mapping) -> list[dict]:
    return [{"name": _field(s["name"]), "description": s["description"]} for s in plan.get("sensitivity") or []]


def dataset_counts(p: Mapping) -> dict | None:
    """The Dataset step's counts, first (owner, 2026-11-29): records kept, left out by reason, entered the test."""
    if p["run"] is not None:
        r, ch = p["result"], (p["run"].get("checkpoints") or {}).get("dataset_freeze") or {}
        return {"entered": r["records"], "materials": r["materials"], "groups": r["groups"],
                "materials_word": r["materials_word"], "groups_word": r["groups_word"],
                "frozen_at": ch.get("at"), "per_source": [s for s in p["run"].get("per_source") or []
                                                          if s.get("records")]}
    pr = ((p["stored"] or {}).get("numbers") or {}).get("primary") or {}
    reasons = dict(pr.get("reasons") or {})
    entered = reasons.pop("eligible", pr.get("eligible"))
    left = sorted(({"why": REASON_WORDS.get(k, _field(k)), "n": n} for k, n in reasons.items() if n),
                  key=lambda x: -x["n"])
    return {"kept": (entered or 0) + sum(x["n"] for x in left), "left_out": left, "entered": entered,
            "materials": pr.get("materials"), "groups": pr.get("papers"), "materials_word": "materials",
            "groups_word": "papers"}


CSV_FIELDS = ("spall_strength", "strain_rate", "initial_temperature", "material", "experiment_type")


def spall_records_csv(engine: Engine, project_id: int, reading_id: int | None = None) -> str:
    """Every record kept for a read project, one row each, with the value used for each main field, its unit, its
    tags and labels and where it came from. Possible duplicates are included and marked. The stored (imported)
    readings, or one reading (an upload's, merge 2: built when asked for, signed in only)."""
    with engine.connect() as c:
        return spall_records_csv_in(c, project_id, reading_id)


def records_csv(conn: Connection, project_id: int, run_id: int | None) -> str | None:
    """A project version's records CSV, as stored when the version is loaded (records_file): its run's records CSV
    for an example tested by a site run, otherwise built from its readings."""
    if run_id is not None:
        from hypocurate.pipeline import workbook
        return workbook.records_csv(conn.engine, run_id)
    return spall_records_csv_in(conn, project_id)


def spall_records_csv_in(c: Connection, project_id: int, reading_id: int | None = None) -> str:
    from hypocurate.pipeline.workbook import csv_cell
    from hypocurate.projects.records import tags
    rows = c.execute(text(
        "SELECT pp.label AS paper, pp.doi, rr.id AS rid, rr.label AS shot, rr.possible_duplicate, v.field, v.raw "
        "FROM project_paper pp JOIN reading r ON r.project_paper_id = pp.id AND (r.id = CAST(:rid AS bigint) OR "
        "(CAST(:rid AS bigint) IS NULL AND r.kind = 'imported')) JOIN reader_record rr "
        "ON rr.reading_id = r.id LEFT JOIN reader_value v ON v.record_id = rr.id AND v.used "
        "WHERE pp.project_id = :p ORDER BY pp.position, rr.position, v.field"), dict(p=project_id, rid=reading_id)).all()
    records: dict[int, dict] = {}
    for x in rows:
        rec = records.setdefault(x.rid, {"paper": x.paper, "doi": x.doi or "", "shot": x.shot,
                                         "possible duplicate": "yes" if x.possible_duplicate else "no"})
        if x.field in CSV_FIELDS and x.raw:
            raw = x.raw
            rec[x.field] = raw.get("value") if raw.get("value") is not None else raw.get("text")
            rec[f"{x.field} unit"] = raw.get("unit") or ""
            rec[f"{x.field} tags"] = " ".join(tags(raw))
            rec[f"{x.field} labels"] = "; ".join(raw.get("labels") or [])
            rec[f"{x.field} source"] = "; ".join(str(s) for s in (
                f"p. {raw['page']}" if raw.get("page") else None, raw.get("location"), raw.get("figure"),
                raw.get("formula")) if s)
    head = ["paper", "doi", "shot", "possible duplicate"]
    for f in CSV_FIELDS:
        head += [f, f"{f} unit", f"{f} tags", f"{f} labels", f"{f} source"]
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=head, extrasaction="ignore", lineterminator="\n")
    w.writeheader()
    for rec in records.values():
        w.writerow({k: csv_cell(v) for k, v in rec.items()})
    return buf.getvalue()
