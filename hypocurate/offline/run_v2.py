"""The offline evidence run under plan v2 (reader version 2; owner, 2026-11-28). Plan v1's runner (`offline/run.py`)
is unchanged; this module applies a format 2 plan, reusing its eligibility logic, freeze, statistics and calibration.

**What plan v2 adds** (`docs/reviews/v2_plan_draft.md`, locked):
- **Values by tag and by label.** A reader value enters a set when its tag is among the set's tags and every label it
  carries (inherited ones included; `alternate` aside, which only marks the choice) is among the set's labels. Code
  then chooses among the values that entered, by the profile's source priority and preferences (`v2/records.choose`),
  so a set that drops a label lets the next candidate be used. A reference value carries code's own tag ("reference",
  not a paper's source tag) and enters through its label `reference value`, which plan v2's primary set includes.
  `outside plausible range` enters only in the set that adds it back.
- **The duplicate rule.** A possible-duplicate record (a new record made from a figure point,
  `Record2.possible_duplicate`) is left out, as `duplicate_of_eligible_record`, when an eligible record of the same paper and
  material that is not a possible duplicate has the same outcome and predictor within the plan's tolerance. It stays
  in the records and is counted; the set `keep_possible_duplicates` puts it back.
- **Sensitivity kinds** `drop_labels`, `add_labels`, `keep_possible_duplicates`, and `tags_in_primary` with labels.

**The human-curated records carry no labels** (plan v2): their values are tagged "stated" with no label, so under plan
v2 they meet plan v1's eligibility and are expected to give plan v1's results.
"""
from __future__ import annotations

import copy
import math
from dataclasses import dataclass, field
from typing import Iterable, Mapping

from hypocurate import profiles as P
from hypocurate.offline import categories
from hypocurate.offline import plan as PL
from hypocurate.offline import run as R1
from hypocurate.pipeline import statistics as st
from hypocurate.reader.v2 import records as V2
from hypocurate.reader.v2 import units as U
from hypocurate.scoring.profile_score import material_key

ELIGIBLE = R1.ELIGIBLE
DUPLICATE = "duplicate_of_eligible_record"
# plan v2.1 (owner, 2026-11-28, decision 1 after round 1): a possible duplicate is left out when its paper has any
# record of the same material that did not come from a figure point
DUPLICATE_OWN = "possible_duplicate_material_has_own_records"
DUPLICATE_KINDS = PL.DUPLICATE_KINDS
POSSIBLE_DUPLICATE = "possible duplicate"


@dataclass
class Rec2:
    identity: str
    source: str                 # "reader" or "reference"
    paper: str
    label: str
    material: str | None
    values: dict                # human-curated: field -> (value, "stated", text)
    record: object = None       # the reader's version 2 record (`v2/records.Record2`)
    paper_info: dict = field(default_factory=dict)
    possible_duplicate: bool = False


@dataclass(frozen=True)
class SetSpec:
    rules: list
    tags: tuple
    labels: frozenset
    drop_most_influential: bool = False
    duplicate_rule: bool = True
    duplicate_kind: str = "same_values_within_tolerance"
    # plan v2.1 (owner, 2026-11-28, decision 5 after round 1): a set's tags and labels act on the outcome and predictor
    # values only (inherited labels included); other fields use the primary set's. None: every field (plan v2).
    primary_view: "SetSpec | None" = None


def reader_records(papers: Iterable[tuple], profile: Mapping) -> list[Rec2]:
    """`papers`: (paper id, [Record2], the reader's answer about the paper as a whole)."""
    material = P.fields_with_role(profile, "material")[0]
    out = []
    for pid, recs, info in papers:
        for r in recs:
            m = r.used.get(material)
            dup = bool(r.possible_duplicate)
            out.append(Rec2(f"reader|{pid}|{r.index:04d}", "reader", pid, r.label, None if m is None else m.text, {},
                            r, dict(info or {}), dup))
    return out


def reference_records(reference: Iterable, profile: Mapping) -> list[Rec2]:
    return [Rec2(r.identity, "reference", r.paper, r.label, r.material, r.values)
            for r in R1.reference_records(reference, profile)]


LABEL_SETS_SCOPES = PL.LABEL_SETS_SCOPES


def values_for(rec: Rec2, spec: SetSpec, profile: Mapping) -> dict:
    """{field: (value, tag, text)} the set uses for one record."""
    if spec.primary_view is not None:
        t = profile["test"]
        keep = (t["outcome"]["field"], t["predictor"]["field"])
        own = _values_for(rec, spec, profile)
        base = _values_for(rec, spec.primary_view, profile)
        return {**{k: v for k, v in base.items() if k not in keep}, **{k: v for k, v in own.items() if k in keep}}
    return _values_for(rec, spec, profile)


def _values_for(rec: Rec2, spec: SetSpec, profile: Mapping) -> dict:
    if rec.record is None:          # human-curated: tagged "stated", no labels
        return {k: v for k, v in rec.values.items() if v[1] in spec.tags}
    admit_outside = U.OUTSIDE_RANGE in spec.labels
    kept = []
    for v in rec.record.values:
        if v.status != "usable":
            continue
        tag_ok = (v.tag in spec.tags or (v.tag == V2.REFERENCE_TAG and V2.REFERENCE_VALUE in spec.labels)
                  or (v.tag == V2.ASSUMED_TAG and V2.ASSUMED_ROOM in spec.labels))
        if tag_ok and set(v.labels) - {V2.ALTERNATE} <= spec.labels:
            c = copy.copy(v)
            c.labels = sorted(set(v.labels) - {V2.ALTERNATE, V2.CONFLICT})
            kept.append(c)
    used = V2.choose(kept, profile, admit_outside_range=admit_outside)
    return {k: (v.value, v.tag, v.text) for k, v in used.items()}


def _paper_facts(records: list, band: Mapping, spec: SetSpec, profile: Mapping) -> dict:
    facts: dict[str, dict] = {}
    for r in records:
        f = facts.setdefault(r.paper, {"states_any": False, "non_ambient": False})
        v = values_for(r, spec, profile).get(band["field"])
        if v is not None and v[0] is not None:
            f["states_any"] = True
            if not band["low"] <= v[0] <= band["high"]:
                f["non_ambient"] = True
        if r.paper_info.get("non_ambient_tests") == "yes":
            f["non_ambient"] = True
    return facts


def decide(records: list, spec: SetSpec, profile: Mapping, tolerance: float) -> dict:
    """{identity: (reason, used)}: plan v1's rules (as `offline/run.decide`) on the set's values, then the duplicate
    rule."""
    t = profile["test"]
    outcome, predictor = t["outcome"]["field"], t["predictor"]["field"]
    facts = {id(b): _paper_facts(records, b, spec, profile) for b in spec.rules if b["rule"] == "band"}
    out = {}
    for r in records:
        vals = values_for(r, spec, profile)
        used = {"assigned": {}}
        reason = ELIGIBLE
        for rule in spec.rules:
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
            else:
                raise PL.PlanError(f"rule {kind} is not used by an offline plan")
            if reason != ELIGIBLE:
                break
        if reason == ELIGIBLE:
            used.update(outcome=vals[outcome][0], predictor=vals[predictor][0])
        out[r.identity] = (reason, used)
    if spec.duplicate_rule:
        if spec.duplicate_kind == "material_has_record_not_from_figure":
            _duplicates_by_material(records, out)
        else:
            _duplicates(records, out, tolerance)
    return out


def _duplicates_by_material(records: list, decisions: dict) -> None:
    """Plan v2.1: an eligible possible duplicate is left out when its paper holds any record of the same material that
    did not come from a figure point (eligible or not); a material whose only records are figure-point records keeps
    them, labelled."""
    own = {(r.paper, material_key(r.material or "")) for r in records if not r.possible_duplicate}
    for r in records:
        reason, used = decisions[r.identity]
        if reason == ELIGIBLE and r.possible_duplicate and (r.paper, material_key(r.material or "")) in own:
            decisions[r.identity] = (DUPLICATE_OWN, used)


def _close(a: float, b: float, tol: float) -> bool:
    return abs(a - b) <= tol * min(abs(a), abs(b))


def _duplicates(records: list, decisions: dict, tol: float) -> None:
    keep = {}
    for r in records:
        reason, used = decisions[r.identity]
        if reason == ELIGIBLE and not r.possible_duplicate:
            keep.setdefault((r.paper, material_key(r.material or "")), []).append(used)
    for r in records:
        reason, used = decisions[r.identity]
        if reason != ELIGIBLE or not r.possible_duplicate:
            continue
        for u in keep.get((r.paper, material_key(r.material or "")), []):
            if _close(u["outcome"], used["outcome"], tol) and _close(u["predictor"], used["predictor"], tol):
                decisions[r.identity] = (DUPLICATE, used)
                break


def sets_of(plan: Mapping) -> dict:
    """{set name: SetSpec}: the primary set and each sensitivity set of a format 2 plan."""
    base_rules, base_tags = list(plan["eligibility"]), tuple(plan["tags_in_primary"])
    base_labels = frozenset(plan["labels_in_primary"])
    kind = plan["duplicate_rule"].get("kind", DUPLICATE_KINDS[0])
    if kind not in DUPLICATE_KINDS:
        raise PL.PlanError(f"duplicate_rule.kind must be one of {DUPLICATE_KINDS}")
    scope = plan.get("label_sets_scope", "all_fields")
    if scope not in LABEL_SETS_SCOPES:
        raise PL.PlanError(f"label_sets_scope must be one of {LABEL_SETS_SCOPES}")
    primary = SetSpec(base_rules, base_tags, base_labels, duplicate_kind=kind)
    out = {"primary": primary}
    for s in plan["sensitivity"]:
        rules, tags, labels, drop, dup = list(base_rules), base_tags, base_labels, False, True
        k = s["kind"]
        if k == "tags_in_primary":
            tags = tuple(s["tags"])
            labels = frozenset(s.get("labels", base_labels))
        elif k == "replace_rule":
            rules = [s["with"] if r["name"] == s["rule"] else r for r in rules]
            # plan v2.1: exclude_assigned_temperature also drops `assumed room temperature`, in every field
            labels = base_labels - set(s.get("also_drop_labels", []))
        elif k == "drop_rule":
            rules = [r for r in rules if r["name"] != s["rule"]]
        elif k == "without_most_influential_paper":
            drop = True
        elif k == "drop_labels":
            labels = base_labels - set(s["labels"])
        elif k == "add_labels":
            labels = base_labels | set(s["labels"])
        elif k == "keep_possible_duplicates":
            dup = False
        else:
            raise PL.PlanError(f"sensitivity kind {k} is not known")
        narrow = (scope == "outcome_and_predictor" and (tags, labels) != (base_tags, base_labels)
                  and k in ("tags_in_primary", "drop_labels", "add_labels"))
        out[s["name"]] = SetSpec(rules, tags, labels, drop, dup, kind,
                                 SetSpec(base_rules, base_tags, base_labels, duplicate_kind=kind) if narrow else None)
    return out


def test(records: list, plan: Mapping, profile: Mapping, run: str) -> dict:
    """Every set of plan v2 on one record set: decisions, freeze, analyses, and the decision from the primary set."""
    plan_fp = PL.fingerprint(plan)
    tol = plan["duplicate_rule"]["tolerance"]
    tx, ty = plan["model"]["predictor"]["transformation"], plan["model"]["outcome"]["transformation"]
    view = R1.app_view(plan)
    results, withheld = {}, None
    for name, spec in sets_of(plan).items():
        decisions = decide(records, spec, profile, tol)
        obs = R1.observations(records, decisions)
        dropped = None
        if spec.drop_most_influential:
            dropped = R1._most_influential(obs, tx)
            obs = [o for o in obs if o.group != dropped]
        fp = R1.freeze(plan_fp, run, name, obs)
        d = st.design(obs, tx, ty)
        if name == "primary":
            withheld = st.pooled_withheld(d, view)
        entry = st.analysis_entry(d, view, withheld)
        reasons: dict[str, int] = {}
        for reason, _ in decisions.values():
            reasons[reason] = reasons.get(reason, 0) + 1
        assigned = sum(bool(u["assigned"]) for reason, u in decisions.values() if reason == ELIGIBLE)
        results[name] = {"freeze_fingerprint": fp, "reasons": dict(sorted(reasons.items())), "eligible": len(obs),
                         "assigned_by_decision": assigned, "dropped_paper": dropped, "analysis": entry}
    primary = results["primary"]
    primary["decision"] = st.decision(primary["analysis"], view, primary["freeze_fingerprint"])
    primary["calibration"] = R1.calibration(plan)
    return {"run": run, "plan_fingerprint": plan_fp, "records_stored": len(records), "sets": results}


def descriptive(records: list, plan: Mapping, profile: Mapping, run: str) -> dict:
    """Without the plan: every record with a finite positive outcome and predictor from any value code can use (every
    tag and label, `outside plausible range` aside), `statistics.descriptive_fit`, no verdict."""
    t = profile["test"]
    outcome, predictor = t["outcome"]["field"], t["predictor"]["field"]
    spec = SetSpec([], tuple(P.SOURCE_TAGS), frozenset(profile["labels"]) - {U.OUTSIDE_RANGE}, duplicate_rule=False)
    obs = []
    for r in records:
        vals = values_for(r, spec, profile)
        y, x = vals.get(outcome, (None,))[0], vals.get(predictor, (None,))[0]
        if y is not None and x is not None and math.isfinite(y) and math.isfinite(x) and y > 0 and x > 0:
            obs.append(st.Observation(r.identity, material_key(r.material or ""), r.paper, x, y))
    out = st.descriptive_fit(obs, plan["model"]["predictor"]["transformation"],
                             plan["model"]["outcome"]["transformation"])
    return {"run": run, "records_stored": len(records), "records_with_both": len(obs),
            "freeze_fingerprint": R1.freeze(PL.fingerprint(plan), run, "without_plan", obs), "descriptive": out}
