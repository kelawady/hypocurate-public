"""Mapping an experiment description to a coded category (Stage A; owner, 2026-11-27).

The profile lists the categories and the word rules (`profile["categories"]`). The plan holds a fixed map from the
labels of the human-curated table to a category (`label_map` in its category rule), written before the lock.

`classify(text, rule, profile)`:
1. a description equal to a label in the plan's map (after `text_key`) takes that label's category and its
   explosively-driven flag;
2. otherwise the profile's description rules are tried in order; the first rule with any of its words or phrases in
   the description (whole words, after `reader.values.normalize`) gives the category, and the description is
   explosively driven when it holds any of the profile's explosive words;
3. otherwise the description cannot be mapped: `None`, which eligibility records as "scope not confirmed".

A flyer plate's launch does not change its category: an explosively launched flyer is flyer-plate impact, flagged as
explosively driven (owner, 2026-11-27). The flag is used only by the sensitivity set that drops such records.
"""
from __future__ import annotations

import re
from typing import Mapping

from hypocurate.reader.values import normalize
from hypocurate.scoring.profile_score import text_key


def has_phrase(text: str, phrase: str) -> bool:
    return re.search(rf"(?<![a-z0-9]){re.escape(normalize(phrase))}(?![a-z0-9])", normalize(text)) is not None


def classify(text: str | None, rule: Mapping, profile: Mapping) -> tuple[str, bool] | None:
    if text is None or not str(text).strip():
        return None
    by_label = {text_key(k): v for k, v in rule.get("label_map", {}).items()}
    hit = by_label.get(text_key(text))
    if hit is not None:
        return hit["category"], bool(hit["explosively_driven"])
    cats = profile["categories"]
    explosive = any(has_phrase(text, w) for w in cats["explosively_driven_words"])
    for r in cats["description_rules"]:
        if any(has_phrase(text, w) for w in r["any_words"]):
            return r["category"], explosive
    return None
