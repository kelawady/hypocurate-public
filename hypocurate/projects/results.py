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


def _fit(rows: list[dict]) -> dict:
    obs = [st.Observation(r["record"], r["alloy"], r["paper DOI"] or r["source document"] or r["record"],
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
    rows = _grain_rows(engine, run_id)
    out = {"no_plan": {**_fit(rows), "points": _points_used(rows)}, "per_rule": []}
    for name, words, keep in rules:
        out["per_rule"].append({"rule": name, "words": words, **_fit([r for r in rows if keep(r)])})
    out["all_rules"] = _fit([r for r in rows if all(keep(r) for _, _, keep in rules)])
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
            "SELECT pp.label AS paper, rr.id AS rid, rr.position, rr.label, rr.possible_duplicate, v.position AS vpos, "
            "v.used, v.raw FROM project_paper pp JOIN reading r ON r.project_paper_id = pp.id "
            "JOIN reader_record rr ON rr.reading_id = r.id JOIN reader_value v ON v.record_id = rr.id "
            "WHERE pp.project_id = :p ORDER BY pp.position, rr.position, v.position"), dict(p=project_id)).all()
    papers: dict[str, dict] = {}
    for row in rows:
        pid = "Paper" + row.paper.split()[-1]
        rec = papers.setdefault(pid, {}).setdefault(row.rid, {"index": row.position, "label": row.label,
                                                              "dup": row.possible_duplicate, "values": [],
                                                              "used": {}})
        if row.used:
            rec["used"][row.raw["field"]] = len(rec["values"])
        rec["values"].append(row.raw)
    built = [(pid, [_R2(r["index"], r["label"], r["dup"], r["values"], r["used"]) for r in recs.values()], {})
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
            "observations": [(o.predictor, o.outcome) for o in obs]}


def same(a, b) -> bool:
    if a is None or b is None:
        return a is b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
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
    when = "fixed before the test" if plan_after_data else "fixed before the data were read"
    if label == "Supported":
        return [f"Under the plan {when}, the slope is clearly above zero, as the claim says."]
    if label == "Not supported":
        return [f"Under the plan {when}, the data do not show the effect: the slope is not clearly above zero.",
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
           "reruns": reruns(engine, project["id"])}
    if project["run_id"] is not None:
        from hypocurate.pipeline import plot as run_plot
        comp = grain_comparison(engine, project["run_id"])
        out["comparison"] = comp
        d = run_plot.data(engine, project["run_id"]) or {}
        used = [(p["x"], p["y"]) for p in d.get("points", []) if p["use"] == run_plot.USED]
        faint = [(p["x"], p["y"]) for p in d.get("points", []) if p["use"] != run_plot.USED]
        if used and r["k"] is not None:
            x0, y0 = PP.mean_point(used)
            lines = [{"k": r["k"], "x0": x0, "y0": y0, "label": f"Under the plan: {r['k']:.1f}"}]
            np_pts, npk = comp["no_plan"]["points"], comp["no_plan"]["k"]
            if np_pts and npk is not None:
                nx, ny = PP.mean_point(np_pts)
                lines.append({"k": npk, "x0": nx, "y0": ny, "label": f"Without the rules: {npk:.1f}", "light": True})
            # The records the plan left out are not drawn: they stretch the axes until the used ones cannot be read
            # (owner, 2026-11-29: plotted only if that stays readable).
            out["plot"] = PP.svg(used, lines, "1/√(grain size), µm^-0.5", "Yield strength, MPa", x_from_zero=True)
            out["plot_left_out"] = len(faint)
    else:
        out["plot_note"] = ("The plot is drawn from the records as stored in this database, through the same test; "
                            "it waits for a correction to how the records are stored (the paper-level facts each "
                            "reading holds).")
    return out


def reruns(engine: Engine, project_id: int) -> list[dict]:
    with engine.connect() as c:
        return [dict(r) for r in c.execute(text(
            "SELECT computed_at, computed_by, matches_stored, numbers FROM project_result WHERE project_id = :p "
            "AND kind = 're_run' ORDER BY computed_at DESC LIMIT 5"), dict(p=project_id)).mappings().all()]
