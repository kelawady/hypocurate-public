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
# Format 2 (plan v2, reader version 2; owner, 2026-11-28): format 1 plus labels (`labels_in_primary`, inherited by
# derived values), the duplicate rule and the label sensitivity kinds. A format 1 plan is checked as before.
FORMATS = (1, 2)
SENSITIVITY_KINDS_V2 = ("drop_labels", "add_labels", "keep_possible_duplicates")
HERE = Path(__file__).resolve().parent / "plans"
UNSTATED = ("exclude", "assign_if_paper_states_none")
DUPLICATE_KINDS = ("same_values_within_tolerance", "material_has_record_not_from_figure")
LABEL_SETS_SCOPES = ("all_fields", "outcome_and_predictor")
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
    _need(plan.get("plan_format") in FORMATS, f"plan_format must be one of {FORMATS}")
    v2 = plan["plan_format"] == 2
    _need(not v2 or profile.get("format") == 2, "a format 2 plan needs a format 2 profile")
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
        kinds = SENSITIVITY_KINDS + (SENSITIVITY_KINDS_V2 if v2 else ())
        _need(kind in kinds, f"sensitivity {s.get('name')}: kind must be one of {kinds}")
        if kind == "drop_labels":
            _need(isinstance(s.get("labels"), list) and s["labels"] and set(s["labels"]) <= set(plan["labels_in_primary"]),
                  f"sensitivity {s['name']}: labels of the primary set")
        if kind == "add_labels":
            _need(isinstance(s.get("labels"), list) and s["labels"] and set(s["labels"]) <= set(profile["labels"])
                  and not set(s["labels"]) & set(plan["labels_in_primary"]),
                  f"sensitivity {s['name']}: profile labels not in the primary set")
        if kind in ("drop_rule", "replace_rule"):
            _need(s.get("rule") in names, f"sensitivity {s['name']}: names no rule of the plan")
            _need(not any(r["name"] == s["rule"] and r["rule"] == "finite_positive" for r in rules),
                  f"sensitivity {s['name']}: the finite-positive rule cannot be dropped or replaced")
        if kind == "replace_rule":
            check_rule(s.get("with", {}), fields, f"sensitivity {s['name']}", cats)
            if "also_drop_labels" in s:      # plan v2.1 (owner, 2026-11-28): exclude_assigned_temperature
                _need(v2 and isinstance(s["also_drop_labels"], list) and s["also_drop_labels"]
                      and set(s["also_drop_labels"]) <= set(plan["labels_in_primary"]),
                      f"sensitivity {s['name']}: also_drop_labels are labels of the primary set (format 2)")
        if kind == "tags_in_primary":
            _need(isinstance(s.get("tags"), list) and set(s["tags"]) <= set(P.SOURCE_TAGS),
                  f"sensitivity {s['name']}: source tags")
            if v2 and "labels" in s:
                _need(isinstance(s["labels"], list) and set(s["labels"]) <= set(plan["labels_in_primary"]),
                      f"sensitivity {s['name']}: labels of the primary set")
    _need(plan.get("runs") == list(RUNS), f"runs: exactly {list(RUNS)}")
    if v2:
        _check_v2(plan, profile)


def _check_v2(plan: Mapping, profile: Mapping) -> None:
    labels = plan.get("labels_in_primary")
    _need(isinstance(labels, list) and set(labels) <= set(profile["labels"]) and len(set(labels)) == len(labels),
          "labels_in_primary: distinct labels of the profile")
    for never in ("outside plausible range", "alternate"):
        _need(never not in labels, f"labels_in_primary: {never!r} never enters the primary set")
    dup = plan.get("duplicate_rule", {})
    _need(dup.get("tolerance") == profile["duplicates"]["tolerance"] and isinstance(dup.get("rule"), str),
          "duplicate_rule: the rule, with the profile's duplicate tolerance")
    # plan v2.1 (owner, 2026-11-28, decisions 1 and 5 after round 1); absent in plan v2, which keeps its defaults
    _need(dup.get("kind", DUPLICATE_KINDS[0]) in DUPLICATE_KINDS, f"duplicate_rule.kind: one of {DUPLICATE_KINDS}")
    _need(plan.get("label_sets_scope", LABEL_SETS_SCOPES[0]) in LABEL_SETS_SCOPES,
          f"label_sets_scope: one of {LABEL_SETS_SCOPES}")
    _need(plan.get("label_inheritance") is True, "label_inheritance: true (a derived value carries its inputs' labels)")
    hr = plan.get("human_records", {})
    _need(hr.get("labels") == "none" and isinstance(hr.get("statement"), str), "human_records: labels none, a statement")
    groups = plan.get("paper_groups", {})
    _need(set(groups) == {"development", "diagnosed", "held_out"}, "paper_groups: development, diagnosed, held_out")
    allp = [x for g in groups.values() for x in g]
    _need(len(allp) == len(set(allp)), "paper_groups: a paper in one group only")


def load(name: str, profile: Mapping) -> dict:
    path = HERE / f"{name}.json"
    plan = json.loads(path.read_text(encoding="utf-8"))
    check(plan, profile)
    return plan
