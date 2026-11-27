"""The evidence plan of an offline run (Stage A): its format, its checks and its fingerprint.

A plan fixes, before any record is read, everything that decides which records count and how they are tested:

- `claim` (as stated) and `question_as_tested` (what code will test, in words);
- `eligibility`: rules from the coded menu (`profiles.ELIGIBILITY_RULES`) with their parameters;
- `tags_in_primary`: which source tags may enter the primary set (verified values only, always);
- `model`: the profile's test, copied in so the plan states it whole (it must equal the profile's);
- `sufficiency`: the option and the minimums (CLAUDE.md rule 7);
- `calibration`: the methods, or "unavailable" with the reason (CLAUDE.md rule 11: a flag, not a gate);
- `sensitivity`: named changes from the primary set, each from `SENSITIVITY_KINDS`; they never change the verdict;
- `runs`: the record sets the plan is applied to, each tested on its own (never pooled together): the reader's and
  the human-curated records, each under the plan and without it (owner, 2026-11-27).

Band rule, a value not stated (`unstated`): `exclude`, or `assign_if_paper_states_none`: the record is assigned the
rule's `assigned_value`, labelled as assigned by decision, only when its paper states no initial temperature for any of
its records and reports no non-ambient test; otherwise it is excluded as scope not confirmed (owner, 2026-11-27).

Category rule: the record's description is mapped by `offline.categories.classify` (the plan's `label_map` first,
then the profile's word rules); kept when its category is listed (and, with `exclude_explosively_driven`, when it is
not explosively driven); an unmapped description is excluded as scope not confirmed.

`check(plan, profile)` refuses a plan that breaks any rule, as a whole. `fingerprint(plan)` is the SHA-256 of its
canonical JSON; the locked plan's fingerprint is pinned in a test and the register.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Mapping

from hypocurate import profiles as P

FORMAT = 1
HERE = Path(__file__).resolve().parent / "plans"
UNSTATED = ("exclude", "assign_if_paper_states_none")
MATCHES = ("contains_word",)
SENSITIVITY_KINDS = ("drop_rule", "replace_rule", "tags_in_primary", "without_most_influential_paper")
RUNS = ("reader_records_under_plan", "reference_records_under_plan", "reader_records_without_plan",
        "reference_records_without_plan")
MODEL_KEYS = ("model", "outcome", "predictor", "baseline", "cluster", "alpha", "alternative",
              "min_distinct_predictor_values")


class PlanError(ValueError):
    pass


def _need(cond: bool, message: str) -> None:
    if not cond:
        raise PlanError(message)


def canonical(plan: Mapping) -> str:
    return P.canonical(P._plain(plan))


def fingerprint(plan: Mapping) -> str:
    return hashlib.sha256(canonical(plan).encode("utf-8")).hexdigest()


def check_rule(rule: Mapping, fields: Mapping, where: str, profile_categories: Mapping) -> None:
    kind = rule.get("rule")
    _need(kind in P.ELIGIBILITY_RULES, f"{where}: rule must be one of {P.ELIGIBILITY_RULES}")
    _need(isinstance(rule.get("name"), str) and P.NAME.match(rule["name"]), f"{where}: a lower-case name")
    if kind == "finite_positive":
        _need(rule.get("fields") and all(fields.get(n, {}).get("kind") == "number" for n in rule["fields"]),
              f"{where}: finite_positive needs number fields")
    elif kind == "band":
        f = fields.get(rule.get("field"), {})
        _need(f.get("kind") == "number", f"{where}: band needs a number field")
        _need(isinstance(rule.get("low"), (int, float)) and isinstance(rule.get("high"), (int, float))
              and rule["low"] <= rule["high"], f"{where}: band needs low <= high")
        _need(rule.get("unstated") in UNSTATED, f"{where}: unstated must be one of {UNSTATED}")
        if rule["unstated"] == "assign_if_paper_states_none":
            _need(isinstance(rule.get("assigned_value"), (int, float)) and rule["low"] <= rule["assigned_value"]
                  <= rule["high"], f"{where}: an assigned value inside the band")
            _need(isinstance(rule.get("assigned_when"), str) and rule["assigned_when"].strip(),
                  f"{where}: when the value is assigned, in words")
    elif kind == "allowed_values":
        _need(fields.get(rule.get("field"), {}).get("kind") == "text", f"{where}: allowed_values needs a text field")
        _need(rule.get("match") in MATCHES, f"{where}: match must be one of {MATCHES}")
        _need(isinstance(rule.get("words"), list) and rule["words"] and all(isinstance(w, str) and w.strip()
              for w in rule["words"]), f"{where}: a non-empty list of words")
        _need(rule.get("unstated") in ("exclude",), f"{where}: unstated must be 'exclude'")
    elif kind == "category":
        _need(fields.get(rule.get("field"), {}).get("kind") == "text", f"{where}: category needs a text field")
        cats = profile_categories.get("names", {})
        _need(isinstance(rule.get("categories"), list) and rule["categories"]
              and set(rule["categories"]) <= set(cats), f"{where}: categories from the profile's list")
        _need(isinstance(rule.get("exclude_explosively_driven"), bool), f"{where}: exclude_explosively_driven")
        lm = rule.get("label_map")
        _need(isinstance(lm, dict) and lm and all(isinstance(v, dict) and v.get("category") in cats
              and isinstance(v.get("explosively_driven"), bool) and isinstance(v.get("why"), str) and v["why"].strip()
              for v in lm.values()), f"{where}: label_map {{label: {{category, explosively_driven, why}}}}")
        _need(rule.get("unmapped") == "exclude", f"{where}: an unmapped description is excluded (scope not confirmed)")
    elif kind == "floor":
        _need(fields.get(rule.get("field"), {}).get("kind") == "number", f"{where}: floor needs a number field")
        _need(isinstance(rule.get("minimum"), (int, float)), f"{where}: floor needs a minimum")


def check(plan: Mapping, profile: Mapping) -> None:
    _need(plan.get("plan_format") == FORMAT, f"plan_format must be {FORMAT}")
    _need(plan.get("profile") == profile["profile"], "the plan names another profile")
    _need(plan.get("profile_fingerprint") == profile["fingerprint"], "the plan was made for another profile version")
    for key in ("claim", "question_as_tested"):
        _need(isinstance(plan.get(key), str) and plan[key].strip(), f"{key}: text")
    fields = {f["name"]: f for f in profile["fields"]}
    rules = plan.get("eligibility")
    _need(isinstance(rules, list) and rules, "eligibility: a non-empty list")
    names = [r.get("name") for r in rules]
    _need(len(set(names)) == len(names), "eligibility: rule names must be unique")
    cats = P._plain(profile.get("categories") or {})
    for i, r in enumerate(rules):
        check_rule(r, fields, f"eligibility[{i}]", cats)
    outcome, predictor = profile["test"]["outcome"]["field"], profile["test"]["predictor"]["field"]
    _need(any(r["rule"] == "finite_positive" and {outcome, predictor} <= set(r["fields"]) for r in rules),
          "eligibility: the outcome and the predictor must be finite and positive (a log needs it)")
    tags = plan.get("tags_in_primary")
    _need(isinstance(tags, list) and tags and set(tags) <= set(P.SOURCE_TAGS), "tags_in_primary: source tags")
    model = plan.get("model", {})
    _need({k: P._plain(model.get(k)) for k in MODEL_KEYS} == {k: P._plain(profile["test"][k]) for k in MODEL_KEYS},
          "model: must equal the profile's test")
    suff = plan.get("sufficiency", {})
    _need(suff.get("option") in P.SUFFICIENCY_OPTIONS, f"sufficiency.option: one of {P.SUFFICIENCY_OPTIONS}")
    m = suff.get("minimums", {})
    _need(set(m) == set(P.MINIMUM_KEYS) and all(isinstance(m[k], int) and m[k] >= 0 for k in P.MINIMUM_KEYS),
          "sufficiency.minimums")
    cal = plan.get("calibration")
    _need(isinstance(cal, Mapping) and (cal.get("methods") == ["estimated"] or
          (cal.get("methods") == [] and isinstance(cal.get("unavailable_because"), str))),
          "calibration: {'methods': ['estimated']} or {'methods': [], 'unavailable_because': ...}")
    sens = plan.get("sensitivity", [])
    snames = [s.get("name") for s in sens]
    _need(len(set(snames)) == len(snames) and all(isinstance(n, str) and P.NAME.match(n) for n in snames),
          "sensitivity: unique lower-case names")
    for s in sens:
        kind = s.get("kind")
        _need(kind in SENSITIVITY_KINDS, f"sensitivity {s.get('name')}: kind must be one of {SENSITIVITY_KINDS}")
        if kind in ("drop_rule", "replace_rule"):
            _need(s.get("rule") in names, f"sensitivity {s['name']}: names no rule of the plan")
            _need(not any(r["name"] == s["rule"] and r["rule"] == "finite_positive" for r in rules),
                  f"sensitivity {s['name']}: the finite-positive rule cannot be dropped or replaced")
        if kind == "replace_rule":
            check_rule(s.get("with", {}), fields, f"sensitivity {s['name']}", cats)
        if kind == "tags_in_primary":
            _need(isinstance(s.get("tags"), list) and set(s["tags"]) <= set(P.SOURCE_TAGS),
                  f"sensitivity {s['name']}: source tags")
    _need(plan.get("runs") == list(RUNS), f"runs: exactly {list(RUNS)}")


def load(name: str, profile: Mapping) -> dict:
    path = HERE / f"{name}.json"
    plan = json.loads(path.read_text(encoding="utf-8"))
    check(plan, profile)
    return plan
