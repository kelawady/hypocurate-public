"""The offline evidence run (Stage A, A7): the locked plan applied to a record set, frozen, and tested.

**Records** (`reader_records`, `reference_records`): every record found is kept (CLAUDE.md rule 4). A reader record's
value for a field is the one code chose among its verified candidates by the profile's source priority, restricted to
the set's `tags_in_primary` (`reader.records.chosen`); a field whose best candidates disagree is a conflict and has no
value. A human-curated record's value is its cell, tagged `stated` (the table does not say how a value was obtained).

**Eligibility** (`decide`): the plan's rules in order; each record gets the first rule it fails, or `eligible`:
- `finite_positive`: `outcome_or_predictor_missing` (no value of an allowed tag) or `not_finite_positive`;
- `band`: `outside_band`; with no stated value, `assign_if_paper_states_none` assigns the rule's value, labelled
  `assigned_by_decision`, only when the record's paper states no value for any of its records and reports no
  non-ambient test (the reader's answer, or a stated value outside the band); otherwise `scope_not_confirmed`;
- `category`: `scope_not_confirmed` when the description cannot be mapped (`offline.categories`),
  `category_excluded` for another category, `explosively_driven_excluded` under that sensitivity set.

**Freeze** (`freeze`): the SHA-256 of the plan's fingerprint, the run's name, the set's name and its members with the
values the test uses, in stable order; computed before any statistic (CLAUDE.md rule 3, offline).

**Test** (`test`): the app's own statistics (`pipeline/statistics.py`, unchanged since A1): `design` with the
profile's transformations, `analysis_entry`, `pooled_withheld`, `decision`. Materials are the plan's same-material
rule (`profile_score.material_key` of the label within one paper's records, prefixed by nothing: the same key across
papers counts as the same material). Groups are papers. Sensitivity sets never change the verdict.

**Without the plan** (`descriptive`): every record with a finite positive outcome and predictor of any verified tag,
`statistics.descriptive_fit`, labelled "descriptive; not the plan's test", no verdict.
"""
from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass, field
from typing import Iterable, Mapping

from hypocurate import profiles as P
from hypocurate.offline import categories
from hypocurate.offline import plan as PL
from hypocurate.pipeline import statistics as st
from hypocurate.reader import records as R
from hypocurate.scoring.profile_score import material_key

ELIGIBLE = "eligible"


@dataclass
class Rec:
    identity: str            # stable: source|paper|index
    source: str              # "reader" or "reference"
    paper: str
    label: str
    material: str | None
    values: dict             # field -> (value, tag, text) for numbers; (None, tag, text) for text
    candidates: object = None  # the reader's CheckedRecord, to re-choose values per set
    paper_info: dict = field(default_factory=dict)


def _values_from_choice(picks: Mapping) -> dict:
    return {k: (p["value"].value, p["value"].tag, p["value"].text) for k, p in picks.items() if p["status"] == "used"}


def reader_records(readings: Iterable[Mapping], profile: Mapping) -> list[Rec]:
    out = []
    for s in readings:
        if s["outcome"] != "read":
            continue
        for rec in R.from_saved(s["records"]):
            values = _values_from_choice(R.chosen(rec, profile))
            mat = values.get(P.fields_with_role(profile, "material")[0])
            out.append(Rec(f"reader|{s['paper_id']}|{rec.index:04d}", "reader", s["paper_id"], rec.label,
                           None if mat is None else mat[2], values, rec, dict(s.get("paper") or {})))
    return out


def reference_records(reference: Iterable, profile: Mapping) -> list[Rec]:
    material = P.fields_with_role(profile, "material")[0]
    out = []
    for r in reference:
        values = {k: (c.value, "stated", c.text) for k, c in r.cells.items()}
        out.append(Rec(f"reference|{r.paper}|{r.row:04d}", "reference", r.paper, r.label,
                       r.cells[material].text if material in r.cells else None, values))
    return out


def _values_for(rec: Rec, profile: Mapping, tags: Iterable[str]) -> dict:
    allowed = set(tags)
    if rec.candidates is None:  # human-curated: every value is tagged stated
        return {k: v for k, v in rec.values.items() if v[1] in allowed}
    restricted = R.CheckedRecord(rec.candidates.index, rec.candidates.label,
                                 [v for v in rec.candidates.values if v.tag in allowed])
    return _values_from_choice(R.chosen(restricted, profile))


def _paper_facts(records: list[Rec], band: Mapping, profile: Mapping, tags) -> dict:
    """Per paper: does it state the band's field for any record, and does it report a non-ambient test?"""
    facts: dict[str, dict] = {}
    for r in records:
        f = facts.setdefault(r.paper, {"states_any": False, "non_ambient": False})
        v = _values_for(r, profile, tags).get(band["field"])
        if v is not None and v[0] is not None:
            f["states_any"] = True
            if not band["low"] <= v[0] <= band["high"]:
                f["non_ambient"] = True
        if r.paper_info.get("non_ambient_tests") == "yes":
            f["non_ambient"] = True
    return facts


def decide(records: list[Rec], rules: list, tags, profile: Mapping) -> dict:
    """{identity: (reason, used)}; `used` holds the outcome, predictor and any assigned value."""
    t = profile["test"]
    outcome, predictor = t["outcome"]["field"], t["predictor"]["field"]
    bands = [r for r in rules if r["rule"] == "band"]
    facts = {id(b): _paper_facts(records, b, profile, tags) for b in bands}
    out = {}
    for r in records:
        vals = _values_for(r, profile, tags)
        used = {"assigned": {}}
        reason = ELIGIBLE
        for rule in rules:
            kind = rule["rule"]
            if kind == "finite_positive":
                got = [vals.get(f, (None,))[0] for f in rule["fields"]]
                if any(g is None for g in got):
                    reason = "outcome_or_predictor_missing"
                elif not all(math.isfinite(g) and g > 0 for g in got):
                    reason = "not_finite_positive"
            elif kind == "band":
                v = vals.get(rule["field"])
                if v is not None and v[0] is not None:
                    if not rule["low"] <= v[0] <= rule["high"]:
                        reason = "outside_band"
                elif rule["unstated"] == "assign_if_paper_states_none":
                    f = facts[id(rule)][r.paper]
                    if f["states_any"] or f["non_ambient"]:
                        reason = "scope_not_confirmed"
                    else:
                        used["assigned"][rule["field"]] = rule["assigned_value"]
                else:
                    reason = "scope_not_confirmed"
            elif kind == "category":
                text = vals.get(rule["field"], (None, None, None))[2]
                got = categories.classify(text, rule, profile)
                if got is None:
                    reason = "scope_not_confirmed"
                elif got[0] not in rule["categories"]:
                    reason = "category_excluded"
                elif got[1] and rule["exclude_explosively_driven"]:
                    reason = "explosively_driven_excluded"
            elif kind in ("allowed_values", "floor"):
                raise PL.PlanError(f"rule {kind} is not used by an offline plan yet")
            if reason != ELIGIBLE:
                break
        if reason == ELIGIBLE:
            used.update(outcome=vals[outcome][0], predictor=vals[predictor][0])
        out[r.identity] = (reason, used)
    return out


def sets_of(plan: Mapping) -> dict:
    """{set name: (rules, tags, drop_most_influential)}: the primary set and each sensitivity set."""
    primary = (plan["eligibility"], plan["tags_in_primary"], False)
    out = {"primary": primary}
    for s in plan["sensitivity"]:
        rules, tags, drop = list(plan["eligibility"]), list(plan["tags_in_primary"]), False
        if s["kind"] == "tags_in_primary":
            tags = list(s["tags"])
        elif s["kind"] == "replace_rule":
            rules = [s["with"] if r["name"] == s["rule"] else r for r in rules]
        elif s["kind"] == "drop_rule":
            rules = [r for r in rules if r["name"] != s["rule"]]
        elif s["kind"] == "without_most_influential_paper":
            drop = True
        out[s["name"]] = (rules, tags, drop)
    return out


def observations(records: list[Rec], decisions: Mapping) -> list[st.Observation]:
    by_id = {r.identity: r for r in records}
    return [st.Observation(i, material_key(by_id[i].material or ""), by_id[i].paper, used["predictor"], used["outcome"])
            for i, (reason, used) in sorted(decisions.items()) if reason == ELIGIBLE]


def freeze(plan_fp: str, run: str, set_name: str, obs: list[st.Observation]) -> str:
    members = [[o.identity, o.alloy, o.group, repr(o.predictor), repr(o.outcome)] for o in obs]
    body = json.dumps({"plan": plan_fp, "run": run, "set": set_name, "members": members}, sort_keys=True)
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def app_view(plan: Mapping) -> dict:
    """The plan as the app's statistics helpers read it (flat minimums, alloys = materials, the model's alpha)."""
    m = plan["sufficiency"]["minimums"]
    option = {"fixed_minimum": "fixed_minimum", "use_what_is_available": "use_available"}[plan["sufficiency"]["option"]]
    return {"sufficiency": {"option": option, "min_records": m["min_records"], "min_alloys": m["min_materials"],
                            "min_groups": m["min_groups"], "min_resid_df": m["min_resid_df"]},
            "model": {"alpha": plan["model"]["alpha"]}}


def _most_influential(obs: list[st.Observation], transformation: str) -> str | None:
    info = st.slope_information([(o.identity, o.alloy, o.group, o.predictor) for o in obs], transformation)
    if not info:
        return None
    top = max(info.values())
    return sorted(g for g, v in info.items() if v >= top - st.RELATIVE_ZERO * top)[0]


def test(records: list[Rec], plan: Mapping, profile: Mapping, run: str) -> dict:
    """Every set of the plan on one record set: decisions, freeze, analyses, and the decision from the primary set."""
    plan_fp = PL.fingerprint(plan)
    tx, ty = plan["model"]["predictor"]["transformation"], plan["model"]["outcome"]["transformation"]
    view = app_view(plan)
    results, withheld = {}, None
    for name, (rules, tags, drop) in sets_of(plan).items():
        decisions = decide(records, rules, tags, profile)
        obs = observations(records, decisions)
        dropped = None
        if drop:
            dropped = _most_influential(obs, tx)
            obs = [o for o in obs if o.group != dropped]
        fp = freeze(plan_fp, run, name, obs)
        d = st.design(obs, tx, ty)
        if name == "primary":
            withheld = st.pooled_withheld(d, view)
        entry = st.analysis_entry(d, view, withheld)
        reasons: dict[str, int] = {}
        for reason, _ in decisions.values():
            reasons[reason] = reasons.get(reason, 0) + 1
        assigned = sum(bool(u["assigned"]) for reason, u in decisions.values() if reason == ELIGIBLE)
        results[name] = {"freeze_fingerprint": fp, "reasons": dict(sorted(reasons.items())),
                         "eligible": len(obs), "assigned_by_decision": assigned, "dropped_paper": dropped,
                         "analysis": entry}
    primary = results["primary"]
    results["primary"]["decision"] = st.decision(primary["analysis"], view, primary["freeze_fingerprint"])
    results["primary"]["calibration"] = calibration(plan)
    return {"run": run, "plan_fingerprint": plan_fp, "records_stored": len(records), "sets": results}


def calibration(plan: Mapping) -> dict:
    """CLAUDE.md rule 11: a flag, not a gate. The estimated method needs the smallest effect that matters for its
    effect world; a plan that fixes none gets 'calibration unavailable' with that reason (nothing is invented)."""
    cal = plan["calibration"]
    if not cal.get("methods"):
        return {"status": "unavailable", "reason": cal.get("unavailable_because")}
    if "smallest_effect" not in cal:
        return {"status": "unavailable", "reason": "the locked plan fixes no smallest effect, which the "
                                                    "calibration's effect world needs"}
    return {"status": "unavailable", "reason": "offline calibration is not run in Stage A"}


def descriptive(records: list[Rec], plan: Mapping, profile: Mapping, run: str) -> dict:
    t = profile["test"]
    outcome, predictor = t["outcome"]["field"], t["predictor"]["field"]
    obs = []
    for r in records:
        vals = _values_for(r, profile, P.SOURCE_TAGS)
        y, x = vals.get(outcome, (None,))[0], vals.get(predictor, (None,))[0]
        if y is not None and x is not None and math.isfinite(y) and math.isfinite(x) and y > 0 and x > 0:
            obs.append(st.Observation(r.identity, material_key(r.material or ""), r.paper, x, y))
    out = st.descriptive_fit(obs, plan["model"]["predictor"]["transformation"],
                             plan["model"]["outcome"]["transformation"])
    return {"run": run, "records_stored": len(records), "records_with_both": len(obs),
            "freeze_fingerprint": freeze(PL.fingerprint(plan), run, "without_plan", obs), "descriptive": out}
