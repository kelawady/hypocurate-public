"""Drafting an offline plan (Stage A, A5): code counts, the Planner proposes, the owner decides, code locks.

The Planner (CLAUDE.md rule 2) fills the template's parameters and sees **counts only**: how many reference records
fall in each temperature band, how many name each experiment type, how many report each field, how many materials
have at least two distinct strain rates. It never sees an outcome value or a predictor value. Its proposal is advice:
code turns it into a plan (`build`), the owner reviews and edits it, and only then is it locked.

Counted from the reference records of the papers that will be read. The reader's own records do not exist yet: the
plan is fixed before any of them is gathered (CLAUDE.md rule 3; owner, 2026-11-27).
"""
from __future__ import annotations

import json
from collections import Counter
from typing import Mapping

from hypocurate import profiles as P
from hypocurate.offline import plan as PL
from hypocurate.reader.client import ReaderClient
from hypocurate.scoring.profile_score import text_key

PLANNER_MODEL = "claude-opus-5-5"   # as the app's Planner (agents/settings.py)
PLANNER_EFFORT = "high"
PLANNER_MAX_TOKENS = 16000
BANDS_K = ((0, 290), (290, 300), (300, 400), (400, 600), (600, 10_000))


def counts(reference: list, profile: Mapping) -> dict:
    """Counts only; no outcome or predictor value leaves this function."""
    outcome, predictor = profile["test"]["outcome"]["field"], profile["test"]["predictor"]["field"]
    bands = Counter()
    for r in reference:
        c = r.cells.get("initial_temperature")
        if c is None or c.value is None:
            bands["not reported"] += 1
        else:
            bands[next(f"{lo}–{hi} K" for lo, hi in BANDS_K if lo <= c.value < hi)] += 1
    kinds = Counter((r.cells["experiment_type"].text if "experiment_type" in r.cells else "not reported")
                    for r in reference)
    both = [r for r in reference if outcome in r.cells and predictor in r.cells]
    distinct: dict[str, set] = {}
    for r in both:
        t = r.cells.get("initial_temperature")
        if t is not None and t.value is not None and 290 <= t.value < 300:
            distinct.setdefault(text_key(r.cells["material"].text), set()).add(r.cells[predictor].text)
    return {
        "records": len(reference),
        "papers": len({r.paper for r in reference}),
        "materials": len({text_key(r.cells["material"].text) for r in reference if "material" in r.cells}),
        "records_by_initial_temperature": dict(sorted(bands.items())),
        "records_by_experiment_type_as_written": dict(kinds.most_common()),
        "records_reporting": {name: sum(name in r.cells for r in reference)
                              for name in (outcome, predictor, "initial_temperature", "experiment_type")},
        "records_reporting_both_outcome_and_predictor": len(both),
        "materials_with_two_or_more_distinct_predictor_values_at_290_300_K": sum(len(v) >= 2 for v in distinct.values()),
    }


PROPOSAL_SCHEMA = {
    "type": "object", "additionalProperties": False,
    "required": ["question_as_tested", "temperature_band", "experiment_types", "tags_in_primary", "sensitivity",
                 "open_questions"],
    "properties": {
        "question_as_tested": {"type": "string"},
        "temperature_band": {"type": "object", "additionalProperties": False,
                             "required": ["low_K", "high_K", "unstated", "reason"],
                             "properties": {"low_K": {"type": "number"}, "high_K": {"type": "number"},
                                            "unstated": {"type": "string", "enum": list(PL.UNSTATED)},
                                            "reason": {"type": "string"}}},
        "experiment_types": {"type": "object", "additionalProperties": False, "required": ["words", "reason"],
                             "properties": {"words": {"type": "array", "items": {"type": "string"}},
                                            "reason": {"type": "string"}}},
        "tags_in_primary": {"type": "array", "items": {"type": "string",
                                                        "enum": ["stated", "calculated", "figure", "figure_by_eye"]}},
        "sensitivity": {"type": "array", "items": {
            "type": "object", "additionalProperties": False, "required": ["name", "kind", "description"],
            "properties": {"name": {"type": "string"},
                           "kind": {"type": "string", "enum": list(PL.SENSITIVITY_KINDS)},
                           "description": {"type": "string"}}}},
        "open_questions": {"type": "array", "items": {"type": "string"}},
    },
}

PLANNER_SYSTEM = """You draft the parameters of an evidence plan for one claim. The plan is fixed before any record is
gathered; code then applies it to every record and runs a fixed statistical test that you do not choose. You see
counts of the records available, never their values. Propose parameters that make the question as tested a fair,
well-defined version of the claim, and say plainly where a choice needs the owner's decision. Return only the JSON
the output format asks for."""


def planner_request(claim: str, profile: Mapping, n: Mapping) -> str:
    return "\n\n".join([
        f"## The claim\n\n{claim}",
        "## The fixed test (not yours to change)\n\n" + profile["display"]["model_words"] + ". Ordinary least squares "
        "with one baseline per material; standard errors clustered by paper; one-sided test of k > 0 at "
        f"{profile['test']['alpha']}; only materials with at least "
        f"{profile['test']['min_distinct_predictor_values']} distinct strain rates. Minimum evidence (fixed): "
        + json.dumps(dict(profile["test"]["sufficiency"]["minimums"])) + ".",
        "## What you choose\n\n"
        "1. `question_as_tested`: the claim as code will test it, in one sentence, naming the band and the kinds of "
        "experiment.\n"
        "2. `temperature_band`: the initial-temperature band in K for the primary set, and what to do with a record "
        "whose paper states no temperature (`exclude`, or `assign_by_decision`: count it as inside the band, labelled "
        "as assigned).\n"
        "3. `experiment_types`: words; a record is kept when its experiment type contains one of them as a word.\n"
        "4. `tags_in_primary`: which value sources may enter the primary set: stated, calculated, figure (measured "
        "from a plot by code), figure_by_eye (read by eye by a model when measurement failed).\n"
        "5. `sensitivity`: named one-change variants of the primary set. Kinds: drop_rule, replace_rule, "
        "tags_in_primary, without_most_influential_paper. They are reported beside the result and never change it.\n"
        "6. `open_questions`: what the owner should decide.",
        "## Counts of the records available (reference records of the 30 papers)\n\n" + json.dumps(n, indent=1,
                                                                                                   ensure_ascii=False),
    ])


def propose(claim: str, profile: Mapping, n: Mapping, client: ReaderClient) -> tuple[dict, object]:
    reply = client.send(model=PLANNER_MODEL, system=PLANNER_SYSTEM,
                        messages=[{"role": "user", "content": planner_request(claim, profile, n)}],
                        max_tokens=PLANNER_MAX_TOKENS, purpose="plan_draft", paper="-", profile=profile["profile"],
                        output_config={"effort": PLANNER_EFFORT,
                                       "format": {"type": "json_schema", "schema": PROPOSAL_SCHEMA}})
    if reply.stop_reason != "end_turn":
        raise RuntimeError(f"the Planner stopped with {reply.stop_reason}")
    text = "".join(b.get("text", "") for b in reply.content if b.get("type") == "text")
    return json.loads(text), reply


def build(claim: str, proposal: Mapping, profile: Mapping, label_map: Mapping) -> dict:
    """The plan code builds from a proposal, the profile and the label map. The owner's edits come after."""
    t = profile["test"]
    band = proposal["temperature_band"]
    band_rule = {"name": "room_temperature", "rule": "band", "field": "initial_temperature",
                 "low": band["low_K"], "high": band["high_K"], "unstated": band["unstated"]}
    if band["unstated"] == "assign_if_paper_states_none":
        band_rule["assigned_value"] = round((band["low_K"] + band["high_K"]) / 2, 2)
        band_rule["assigned_when"] = ("the paper states no initial temperature for any of its records and reports no "
                                      "non-ambient test")
    sens = []
    for s in proposal["sensitivity"]:
        entry = {"name": s["name"], "kind": s["kind"], "description": s["description"]}
        sens.append(entry)
    return {
        "plan_format": PL.FORMAT,
        "profile": profile["profile"],
        "profile_fingerprint": profile["fingerprint"],
        "claim": claim,
        "question_as_tested": proposal["question_as_tested"],
        "eligibility": [
            {"name": "outcome_and_predictor_positive", "rule": "finite_positive",
             "fields": [t["outcome"]["field"], t["predictor"]["field"]]},
            band_rule,
            {"name": "experiment_category", "rule": "category", "field": "experiment_type",
             "categories": ["flyer_plate_impact"], "exclude_explosively_driven": False,
             "label_map": P._plain(label_map), "unmapped": "exclude"},
        ],
        "tags_in_primary": list(proposal["tags_in_primary"]),
        "model": {k: P._plain(t[k]) for k in PL.MODEL_KEYS},
        "sufficiency": {"option": t["sufficiency"]["option"], "minimums": dict(t["sufficiency"]["minimums"])},
        "calibration": {"methods": ["estimated"]},
        "sensitivity": sens,
        "runs": list(PL.RUNS),
    }
