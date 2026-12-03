"""The Result screen's computations (Stage B merge 1, step 5; owner, 2026-11-29). No model call.

- **The comparison without the plan** (register 'result_comparison_without_plan'): the same model and code as the
  plan's test (`statistics.descriptive_fit`), on every record of the frozen pool that gives both values, with the
  plan's eligibility rules switched off. Only what the model needs to run stays on: both values present, and at least
  two distinct predictor values per material. It is a comparison, not a second test: no p-value, no verdict.
  For grain size each scope rule of the locked plan (phase, test type, temperature) is also applied alone. For spall
  the comparison is stored with the result and not shown (owner, 2026-11-29).
- **Re-run the test** for the spall example: plan v2.1's test, with the frozen offline code, on the records as stored
  in this database, compared with the stored result. (The grain-size example's re-run waits for the owner's decision
  on reading a finished run's frozen data: see the merge 1 plan.)
- **The cautions**: at most three, chosen by code from stored facts, in a fixed order of priority.
"""
from __future__ import annotations

import csv
import io
import math
from typing import Mapping

from sqlalchemy import Engine, text

from hypocurate.pipeline import statistics as st

CAUTION_LIMIT = 3
SHARE_CAUTION = 0.3          # one paper or dataset carries at least this share of the slope information
RERUN_TOLERANCE = 1e-9       # relative; a re-run equals the stored result within this


# --- grain size: the comparison without the plan -----------------------------------------------------------------

def _grain_rows(engine: Engine, run_id: int) -> list[dict]:
    """The run's stored records, as its records export gives them (the same rows as Stage A's C3)."""
    from hypocurate.pipeline import workbook
    body = workbook.records_csv(engine, run_id) or ""
    lines = [line for line in body.splitlines() if not line.startswith("#")]
    return [r for r in csv.DictReader(io.StringIO("\n".join(lines))) if r.get("grain_size") and r.get("yield_strength")]


def _points_used(rows: list[dict]) -> list[tuple[float, float]]:
    """The records a fit uses: those of materials with at least two distinct grain sizes (as `statistics.design`)."""
    sizes: dict[str, set] = {}
    for r in rows:
        sizes.setdefault(r["alloy"], set()).add(float(r["grain_size"]))
    return [(float(r["grain_size"]) ** -0.5, float(r["yield_strength"])) for r in rows if len(sizes[r["alloy"]]) >= 2]


def comparison_group(row: Mapping, grouping: Mapping[str, str]) -> str:
    """A record's group in the comparison: the test's own, under the locked plan's primary grouping for the record's
    source (`eligibility.group_in`; MPEA and the pilot by paper, Texas A&M by the whole dataset; owner, 2026-11-29).
    A record with no group under it (a paper-grouped record without a DOI, which the test leaves out under its rule
    'group_unknown') is its own group here, so the comparison keeps every record that gives both values."""
    from hypocurate.pipeline import eligibility
    from hypocurate.sources.normalize import doi_group_key
    doi = (row.get("paper DOI") or "").strip()
    found = eligibility.group_in({"source": row["source"], "paper": doi_group_key(doi) if doi else None,
                                  "batch": None}, grouping)
    return found if found is not None else f"record:{row['record']}"


def _fit(rows: list[dict], grouping: Mapping[str, str]) -> dict:
    obs = [st.Observation(r["record"], r["alloy"], comparison_group(r, grouping),
                          float(r["grain_size"]), float(r["yield_strength"])) for r in rows]
    d = st.descriptive_fit(obs, "inverse_square_root")
    return {"k": d["estimate"], "se": d["std_error"], "records_used": d["n_records_used"],
            "records_given": d["n_records_given"], "materials": d["n_alloys_used"], "groups": d["n_groups"],
            "label": d["label"]}


def grain_comparison(engine: Engine, run_id: int) -> dict:
    """The comparison without the plan, and each of the plan's scope rules alone, from the locked plan's own scope."""
    from hypocurate.pipeline import narrowing
    with engine.connect() as c:
        plan = c.execute(text("SELECT content FROM plan WHERE run_id = :r"), dict(r=run_id)).scalar_one()
    scope = plan.get("scope", {})
    rt_low, rt_high = narrowing.RT_MIN, narrowing.RT_MAX
    rules = []
    if scope.get("phase_class"):
        allowed = set(scope["phase_class"])
        rules.append(("Phase", f"{', '.join(sorted(allowed))} only", lambda r: r["phase_class"] in allowed))
    if scope.get("test_type"):
        types = set(scope["test_type"])
        rules.append(("Test type", f"{', '.join(sorted(types))} only", lambda r: r["test_type"] in types))
    if "room temperature" in scope.get("temperature_band", []):
        rules.append(("Temperature", f"room temperature only ({rt_low:g} to {rt_high:g} °C, a number stated)",
                      lambda r: r["test_temperature"] != "" and rt_low <= float(r["test_temperature"]) <= rt_high))
    from hypocurate.pipeline import eligibility
    grouping = eligibility.settings(plan).grouping
    rows = _grain_rows(engine, run_id)
    out = {"no_plan": {**_fit(rows, grouping), "points": _points_used(rows)}, "per_rule": []}
    for name, words, keep in rules:
        out["per_rule"].append({"rule": name, "words": words, **_fit([r for r in rows if keep(r)], grouping)})
    out["all_rules"] = _fit([r for r in rows if all(keep(r) for _, _, keep in rules)], grouping)
    return out


# --- spall: the records as stored, through the frozen offline code -------------------------------------------------

def _spall_records(engine: Engine, project_id: int):
    """Version 2's records as stored in this database, rebuilt into the offline code's own types."""
    from hypocurate import profiles as P
    from hypocurate.offline import run_v2 as R2
    from hypocurate.reader.v2 import records as V2

    class _R2:
        def __init__(self, index, label, dup, values, used):
            self.index, self.label = index, label
            self.values = [V2.Value2(**v) for v in values]
            self.used = {f: self.values[i] for f, i in used.items()}
            self.possible_duplicate = dup

    with engine.connect() as c:
        rows = c.execute(text(
            "SELECT pp.label AS paper, r.paper_info, rr.id AS rid, rr.position, rr.label, rr.possible_duplicate, "
            "v.position AS vpos, v.used, v.raw FROM project_paper pp JOIN reading r ON r.project_paper_id = pp.id "
            "AND r.kind = 'imported' "
            "JOIN reader_record rr ON rr.reading_id = r.id JOIN reader_value v ON v.record_id = rr.id "
            "WHERE pp.project_id = :p ORDER BY pp.position, rr.position, v.position"), dict(p=project_id)).all()
    papers: dict[str, dict] = {}
    info: dict[str, dict] = {}
    for row in rows:
        pid = "Paper" + row.paper.split()[-1]
        info[pid] = row.paper_info or {}
        rec = papers.setdefault(pid, {}).setdefault(row.rid, {"index": row.position, "label": row.label,
                                                              "dup": row.possible_duplicate, "values": [],
                                                              "used": {}})
        if row.used:
            rec["used"][row.raw["field"]] = len(rec["values"])
        rec["values"].append(row.raw)
    # each reading's paper-level facts go with its records, as the offline test was given them (correction A)
    built = [(pid, [_R2(r["index"], r["label"], r["dup"], r["values"], r["used"]) for r in recs.values()], info[pid])
             for pid, recs in papers.items()]
    return built, P, R2


def spall_test(engine: Engine, project: Mapping) -> dict:
    """Plan v2.1's test on the stored records: the primary set's numbers, its freeze fingerprint, its observations,
    and the comparison without the plan."""
    from hypocurate.offline import plan as PL
    built, P, R2 = _spall_records(engine, project["id"])
    prof = P.load(project["profile"])
    plan = PL.load(project["plan_key"], prof)
    recs = R2.reader_records(built, prof)
    t = R2.test(recs, plan, prof, "spall-30")
    primary = t["sets"]["primary"]
    decisions = R2.decide(recs, R2.sets_of(plan)["primary"], prof, plan["duplicate_rule"]["tolerance"])
    from hypocurate.offline import run as R1
    obs = R1.observations(recs, decisions)
    noplan = R2.descriptive(recs, plan, prof, "spall-30-no-plan")
    a = primary["analysis"]
    return {"primary": {"eligible": primary["eligible"], "papers": a["counts"].get("n_groups"),
                        "materials": a["counts"].get("n_alloys"), "k": a.get("estimate"), "se": a.get("std_error"),
                        "p": a.get("p_value")},
            "dataset_sha256": primary["freeze_fingerprint"],
            "no_plan": {k: noplan["descriptive"].get(k) for k in ("n_records_used", "n_groups", "estimate",
                                                                  "std_error")},
            "observations": [[o.alloy, o.predictor, o.outcome] for o in obs]}


def same(a, b) -> bool:
    """A re-run's value against the stored one: both missing agree; one missing differs; numbers agree within
    RERUN_TOLERANCE (relative, absolute below 1); a number that is not finite agrees with nothing, itself included
    (the review of the merge 1 packet, point 6, found an infinite stored value agreeing with any finite one)."""
    if a is None or b is None:
        return a is b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        if not (math.isfinite(a) and math.isfinite(b)):
            return False
        return abs(a - b) <= RERUN_TOLERANCE * max(1.0, abs(b))
    return a == b


def compare_spall(stored: Mapping, again: Mapping) -> list[str]:
    """What differs between the stored result and a re-run; an empty list when they are the same."""
    diffs = []
    for key in ("eligible", "papers", "materials", "k", "se", "p"):
        if not same(again["primary"].get(key), stored["primary"].get(key)):
            diffs.append(f"{key}: stored {stored['primary'].get(key)}, re-run {again['primary'].get(key)}")
    return diffs


# --- the cautions --------------------------------------------------------------------------------------------------

def cautions(engine: Engine, project: Mapping) -> list[str]:
    """At most three, in this order of priority, each from a stored fact:
    1. the plan was written after some data were seen (project.plan_after_data);
    2. the simulation check found the method over-confident (a run's calibration flag);
    3. leaving out the most influential paper changes the slope's sign (a stored sensitivity set);
    4. one paper or dataset carries at least 30% of the slope information (a stored share)."""
    out = []
    if project["plan_after_data"]:
        out.append("The plan was written after some of the data had been seen, so this test is not blind.")
    if project["run_id"] is not None:
        with engine.connect() as c:
            flag = c.execute(text("SELECT bool_or(confidence_flag = 'over_confident') FROM calibration_result "
                                  "WHERE run_id = :r"), dict(r=project["run_id"])).scalar()
            share = c.execute(text("SELECT largest_paper_share FROM analysis_result WHERE run_id = :r AND "
                                   "scope = 'pooled'"), dict(r=project["run_id"])).scalar()
        if flag:
            out.append("The simulation check found the method over-confident, so the uncertainty shown may be too small.")
    else:
        n = (project["stored"] or {}).get("numbers", {})
        base = n.get("primary", {}).get("k")
        drop = n.get("sets", {}).get("without_most_influential_paper", {}).get("k")
        if base is not None and drop is not None and (base > 0) != (drop > 0):
            out.append(f"Leaving out the most influential paper turns the slope from {base:+.3f} to {drop:+.3f}.")
        shares = n.get("slope_shares", {})
        share = max(shares.values()) if shares else None
    if share is not None and share >= SHARE_CAUTION:
        out.append(f"One paper or dataset carries {share:.0%} of the information about the slope.")
    return out[:CAUTION_LIMIT]


def plain_verdict(label: str | None, plan_after_data: bool) -> list[str]:
    """One plain sentence for the verdict, and for 'Not supported' the sentence the owner asked for."""
    # owner, 2026-11-29: a plan written after some data were seen is "the plan's rules", not "fixed before the test"
    when = "the plan's rules" if plan_after_data else "the plan fixed before the data were read"
    if label == "Supported":
        return [f"Under {when}, the slope is clearly above zero, as the claim says."]
    if label == "Not supported":
        return [f"Under {when}, the data do not show the effect: the slope is not clearly above zero.",
                "This is not evidence that the effect is absent."]
    return ["No verdict was reached."]


def finite(x) -> bool:
    return isinstance(x, (int, float)) and math.isfinite(x)


# --- the Result screen ---------------------------------------------------------------------------------------------

def slope_words(project: Mapping) -> dict:
    """The slope's unit or, for spall, what the slope is in plain words (owner, 2026-11-29)."""
    if project["run_id"] is not None:
        return {"unit": "MPa·µm^0.5", "what": "the rise in yield strength per unit of 1/√(grain size)",
                "groups_word": "papers or datasets", "materials_word": "alloys"}
    return {"unit": "", "what": "the exponent in a log-log fit of spall strength against strain rate",
            "groups_word": "papers", "materials_word": "materials"}


def result_screen(engine: Engine, project: Mapping) -> dict:
    from hypocurate.projects import plot as PP
    r = project["result"]
    out = {"words": slope_words(project), "verdict_sentences": plain_verdict(r["label"], project["plan_after_data"]),
           "cautions": cautions(engine, project), "comparison": None, "plot": None, "plot_note": None,
           "reruns": [{**x, "side_by_side": rerun_numbers(project, x)} for x in reruns(engine, project["id"])],
           "rerun_count": rerun_count(engine, project["id"])}
    if project["run_id"] is not None:
        from hypocurate.pipeline import plot as run_plot
        comp = grain_comparison(engine, project["run_id"])
        out["comparison"] = comp
        d = run_plot.data(engine, project["run_id"]) or {}
        used = [(p["alloy"], p["x"], p["y"]) for p in d.get("points", []) if p["use"] == run_plot.USED and p["alloy"]]
        if used and r["k"] is not None:
            adjusted = PP.baselines_removed(used, r["k"])
            lines = [{"k": r["k"], "x0": 0.0, "y0": 0.0, "label": f"Under the plan: {r['k']:.1f}"}]
            npk = comp["no_plan"]["k"]
            if npk is not None:
                lines.append({"k": npk, "x0": 0.0, "y0": 0.0, "label": f"Without the rules: {npk:.1f}", "light": True})
            out["plot"] = PP.svg(adjusted, lines, "1/√(grain size), µm^-0.5",
                                 "Strength minus alloy baseline, MPa", x_from_zero=True)
            raw = [(x, y) for _, x, y in used]
            x0, y0 = PP.mean_point(raw)
            out["plot_raw"] = PP.svg(raw, [{"k": r["k"], "x0": x0, "y0": y0, "label": f"Slope {r['k']:.1f}"}],
                                     "1/√(grain size), µm^-0.5", "Yield strength, MPa", x_from_zero=True)
            out["plot_left_out"] = sum(1 for p in d.get("points", []) if p["use"] != run_plot.USED)
            out["plot_caption"] = ("Each point is one record the plan's test used: its yield strength minus its own "
                                   "alloy's fitted baseline, so the slope all alloys share is what the eye sees. Each "
                                   "line is a fit's slope; the lighter one is the fit without the plan's rules, its "
                                   "baselines taken from its own fit.")
    else:
        obs = (project["stored"] or {}).get("numbers", {}).get("observations") or []
        if obs and r["k"] is not None:
            logs = [(m, math.log10(x), math.log10(y)) for m, x, y in obs if x > 0 and y > 0]
            adjusted = PP.baselines_removed(logs, r["k"])
            out["plot"] = PP.svg(adjusted, [{"k": r["k"], "x0": 0.0, "y0": 0.0,
                                             "label": f"Under the plan: {r['k']:+.3f}"}],
                                 "log₁₀ strain rate (s^-1)", "log₁₀ spall strength minus baseline")
            raw = [(x, y) for _, x, y in logs]
            x0, y0 = PP.mean_point(raw)
            out["plot_raw"] = PP.svg(raw, [{"k": r["k"], "x0": x0, "y0": y0, "label": f"Slope {r['k']:+.3f}"}],
                                     "log₁₀ strain rate (s^-1)", "log₁₀ spall strength (GPa)")
            out["plot_caption"] = ("Each point is one record the plan's test used: log₁₀ of its spall strength minus "
                                   "its own material's fitted baseline, against log₁₀ of its strain rate. The line is "
                                   "the slope all materials share.")
        else:
            out["plot_note"] = "No plot: the stored result holds no records to draw."
    return out


RERUNS_SHOWN = 20          # the newest re-run in its box, the earlier ones folded (owner, 2026-11-29)


def rerun_numbers(project: Mapping, x: Mapping) -> list[dict]:
    """The stored result and a re-run side by side (owner, 2026-11-29): the slope, its uncertainty and the records."""
    n = x.get("numbers") or {}
    again = n.get("pooled") if project["run_id"] is not None else n.get("primary")
    again = again or {}
    if project["run_id"] is not None:
        got = (again.get("estimate"), again.get("std_error"), again.get("n_records"))
        fmt = "{:.1f}"
    else:
        got = (again.get("k"), again.get("se"), again.get("eligible"))
        fmt = "{:+.3f}"
    r = project["result"]
    stored = (r["k"], r["se"], r["records"])
    def show(v, f):
        return "—" if v is None else f.format(v)
    return [{"what": "Slope", "stored": show(stored[0], fmt), "again": show(got[0], fmt)},
            {"what": "Uncertainty (one standard error)", "stored": show(stored[1], fmt.replace("+", "")),
             "again": show(got[1], fmt.replace("+", ""))},
            {"what": "Records", "stored": show(stored[2], "{:,}"), "again": show(got[2], "{:,}")}]


def rerun_count(engine: Engine, project_id: int) -> int:
    with engine.connect() as c:
        return c.execute(text("SELECT count(*) FROM project_result WHERE project_id = :p AND kind = 're_run'"),
                         dict(p=project_id)).scalar_one()


def reruns(engine: Engine, project_id: int) -> list[dict]:
    with engine.connect() as c:
        return [dict(r) for r in c.execute(text(
            "SELECT computed_at, computed_by, matches_stored, numbers FROM project_result WHERE project_id = :p "
            "AND kind = 're_run' ORDER BY computed_at DESC, id DESC LIMIT :n"), dict(p=project_id, n=RERUNS_SHOWN)
        ).mappings().all()]


# --- grain size: re-run the test from the run's stored records (owner, 2026-11-29: option 2) ------------------------

def grain_frozen_data(engine: Engine, run_id: int) -> tuple[dict, dict]:
    """The run's frozen sets and, for their records, what the statistics read, rebuilt from the stored rows with the
    same value helpers the run's plot uses (no access-layer read). Returns (plan content, data)."""
    from collections.abc import Mapping as _Mapping

    from hypocurate.access import vocabulary as vocab
    from hypocurate.access.allowlist import BATCH_COLUMNS, OUTCOME_FIELDS
    from hypocurate.access.fields import _composition, _number
    from hypocurate.sources.normalize import doi_group_key, identity_hash
    with engine.connect() as c:
        snapshot = c.execute(text("SELECT fingerprint FROM run_snapshot WHERE run_id = :r"), dict(r=run_id)).scalar_one()
        plan = c.execute(text("SELECT content FROM plan WHERE run_id = :r"), dict(r=run_id)).scalar_one()
        members = c.execute(text("SELECT a.key, asr.record_id FROM analysis_set a LEFT JOIN analysis_set_record asr "
                                 "ON asr.analysis_set_id = a.id WHERE a.run_id = :r ORDER BY a.key, asr.record_id"),
                            dict(r=run_id)).all()
        rows = c.execute(text(
            "SELECT rec.id, s.key AS source, rec.source_item_key, rec.item_index, rec.harmonized, rec.reported, "
            "rec.paper_doi, sv.fingerprint AS version_fingerprint FROM record rec JOIN source_version sv "
            "ON sv.id = rec.source_version_id JOIN source s ON s.id = sv.source_id WHERE rec.extraction_run_id = :r "
            "ORDER BY rec.id"), dict(r=run_id)).all()
    outcome_field = (plan.get("variables") or {}).get("outcome", {}).get("field")
    sets: dict[str, list[int]] = {}
    for key, rid in members:
        key = vocab.code(key, vocab.ANALYSIS_SET_KEYS)
        sets.setdefault(key, [])
        if rid is not None:
            sets[key].append(rid)
    inside = {i for ids in sets.values() for i in ids}
    records = []
    for r in rows:
        if r.id not in inside:
            continue
        h = r.harmonized if isinstance(r.harmonized, _Mapping) else {}
        reported = r.reported if isinstance(r.reported, _Mapping) else {}
        batch_column = BATCH_COLUMNS.get(r.source)
        batch = reported.get(batch_column, {}).get("text") if batch_column else None
        doi = r.paper_doi if isinstance(r.paper_doi, str) and r.paper_doi.strip() else None
        records.append({
            "id": r.id, "source": r.source, "version_fingerprint": r.version_fingerprint, "origin": r.source_item_key,
            "item_index": r.item_index, "composition": _composition(h.get("composition")),
            "paper": identity_hash(doi_group_key(doi)) if doi else None,
            "batch": identity_hash(batch) if isinstance(batch, str) and batch.strip() else None,
            "grain_size": _number(h.get("grain_size")),
            "outcome": _number(h.get(outcome_field)) if outcome_field in OUTCOME_FIELDS else None})
    return plan, {"freeze_fingerprint": snapshot, "outcome_field": outcome_field if outcome_field in OUTCOME_FIELDS
                  else None, "sets": sets, "records": records}


GRAIN_KEYS = ("n_records", "n_alloys", "n_groups", "resid_df", "estimate", "std_error", "p_value")


def grain_rerun(engine: Engine, run_id: int) -> dict:
    """The run's statistics again, from the rebuilt frozen data, with the same function (`analysis.analyse`), compared
    with every stored analysis of the run (pooled, per source, sensitivity): {"matches", "differences", "pooled"}."""
    from hypocurate.pipeline import analysis
    plan, data = grain_frozen_data(engine, run_id)
    record = analysis.analyse(plan, data)
    with engine.connect() as c:
        stored = c.execute(text(
            "SELECT ar.scope, s.key, src.key AS source, ar.n_records, ar.n_alloys, ar.n_groups, ar.resid_df, ar.estimate, "
            "ar.std_error, ar.p_value FROM analysis_result ar JOIN analysis_set s ON s.id = ar.analysis_set_id "
            "LEFT JOIN source src ON src.id = ar.source_id WHERE ar.run_id = :r"), dict(r=run_id)).mappings().all()
    differences, compared = [], 0
    for a in record["analyses"]:
        match = [s for s in stored if s["scope"] == a.get("scope") and s["key"] == a.get("set")
                 and (s["source"] or None) == (a.get("source") or None)]
        if len(match) != 1:
            differences.append(f"{a.get('scope')} {a.get('set')} {a.get('source') or ''}: no single stored analysis")
            continue
        compared += 1
        for k in GRAIN_KEYS:
            if not same(_value(a, k), match[0][k]):
                differences.append(f"{a.get('scope')} {a.get('set')}: {k} stored {match[0][k]}, re-run {_value(a, k)}")
    if compared != len(stored):
        differences.append(f"{len(stored)} stored analyses, {compared} reproduced")
    pooled = next(a for a in record["analyses"] if a.get("scope") == "pooled")
    return {"matches": not differences, "differences": differences, "compared": compared,
            "pooled": {k: _value(pooled, k) for k in GRAIN_KEYS}, "dataset_sha256": data["freeze_fingerprint"]}


def _value(entry: Mapping, key: str):
    """An analysis entry's number: the estimate, error and p-value at its top level, the counts under 'counts'."""
    return entry.get(key) if key in entry else (entry.get("counts") or {}).get(key)


def rerun(engine: Engine, project: Mapping, by: str) -> dict:
    """Re-run the project's test and store the re-run beside the stored result (append-only), with whether it matches.
    Grain size: every stored analysis of the run again from its stored records (the dataset fingerprint is the run's
    stored freeze; see `grain_frozen_data`). Spall: plan v2.1's test again, its numbers and its freeze fingerprint."""
    import json
    from hypocurate.projects.bundle import code_version
    if project["run_id"] is not None:
        out = grain_rerun(engine, project["run_id"])
        numbers = {"pooled": out["pooled"], "compared": out["compared"], "differences": out["differences"]}
        matches, dataset = out["matches"], out["dataset_sha256"]
    else:
        again = spall_test(engine, project)
        stored = project["stored"]
        differences = compare_spall(stored["numbers"], again)
        if again["dataset_sha256"] != stored["dataset_sha256"]:
            differences.append("dataset fingerprint differs")
        numbers = {"primary": again["primary"], "differences": differences}
        matches, dataset = not differences, again["dataset_sha256"]
    with engine.begin() as c:
        c.execute(text("INSERT INTO project_result (project_id, kind, computed_by, code_version, dataset_sha256, numbers, "
                       "matches_stored) VALUES (:p, 're_run', :by, :cv, :d, CAST(:n AS jsonb), :m)"),
                  dict(p=project["id"], by=by, cv=code_version(), d=dataset, n=json.dumps(numbers, default=str),
                       m=matches))
    return {"matches": matches, "differences": numbers["differences"]}
