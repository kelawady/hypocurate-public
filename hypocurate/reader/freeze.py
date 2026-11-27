"""The freeze of the text-only reader (Stage A; owner, 2026-11-27).

The text-only reader is developed on the development papers only. Before the 22 test papers are read, it is frozen:
`fingerprints(profile)` hashes everything that decides what a text-only reading returns and how its values are
checked and scored, and the result is pinned in `tests/test_reader_freeze.py` and the review record. After the
freeze, no change to text-only reading may be motivated by a test paper; any change to these parts fails that test
and needs the owner's decision.

What is covered:
- `instructions`: the profile's reading instructions (`profiles/<name>.reading.md`);
- `prompt`: the system prompt, the request's text, the output schema, the model, the effort and the output limit, as
  sent for a text-only reading (`read.system_prompt`, `read.user_content` with a placeholder paper,
  `records.output_schema`);
- `checking_code`: the source of the code that parses, converts, checks and chooses values
  (`reader/values.py`, `reader/records.py`, `reader/read.py`, `reader/client.py`);
- `scoring_code`: the source of the scorer, the reference loader and the re-check of saved readings
  (`scoring/profile_score.py`, `scoring/reference_table.py`, `reader/compare.py`), so the test papers are scored by
  the code fixed before they were read.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Mapping

from hypocurate import profiles as P
from hypocurate.reader import read as RD
from hypocurate.reader import records as R

ROOT = Path(__file__).resolve().parents[1]
CHECKING_CODE = ("reader/values.py", "reader/records.py", "reader/read.py", "reader/client.py")
SCORING_CODE = ("scoring/profile_score.py", "scoring/reference_table.py", "reader/compare.py")


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _files(paths) -> str:
    h = hashlib.sha256()
    for rel in paths:
        h.update(rel.encode() + b"\0" + (ROOT / rel).read_bytes() + b"\0")
    return h.hexdigest()


def fingerprints(profile: Mapping) -> dict:
    tags = RD.TEXT_ONLY_TAGS
    placeholder = RD.Paper("PLACEHOLDER", Path("/dev/null"))
    ask = [b for b in RD.user_content(placeholder, "parsed", "") if b["type"] == "text"][-1]["text"]
    prompt = {"system": RD.system_prompt(profile, tags), "ask": ask, "schema": R.output_schema(profile, tags),
              "model": RD.READER_MODEL, "effort": RD.READER_EFFORT, "max_tokens": RD.READER_MAX_TOKENS}
    parts = {
        "instructions": _sha(P.instructions(profile).encode("utf-8")),
        "prompt": _sha(json.dumps(prompt, sort_keys=True, ensure_ascii=False).encode("utf-8")),
        "checking_code": _files(CHECKING_CODE),
        "scoring_code": _files(SCORING_CODE),
        "profile": profile["fingerprint"],
    }
    parts["text_only_reader"] = _sha(json.dumps(parts, sort_keys=True).encode("utf-8"))
    return parts


FORMULA_PASS_CODE = ("reader/agent.py", "reader/formulas.py")


def formula_pass_fingerprints(profile: Mapping) -> dict:
    """The freeze of the formula pass (configuration B; owner, 2026-11-27: the same discipline as the text-only
    reader): its prompt (system prompt, the tool, the additions schema, model, effort, limit) and its code, fixed
    before the test papers' pass. Pinned in `tests/test_reader_freeze.py`."""
    from hypocurate.reader import agent as A

    prompt = {"system": "\n\n".join([RD.ROLE, P.instructions(profile), RD.field_definitions(profile),
                                     A.FORMULA_PASS_NOTE]),
              "tool": A.calculate_tool(profile), "schema": A.additions_schema(profile), "model": RD.READER_MODEL,
              "effort": RD.READER_EFFORT, "max_tokens": RD.READER_MAX_TOKENS, "max_turns": A.MAX_TURNS}
    parts = {"prompt": _sha(json.dumps(prompt, sort_keys=True, ensure_ascii=False).encode("utf-8")),
             "code": _files(FORMULA_PASS_CODE), "text_only_reader": fingerprints(profile)["text_only_reader"]}
    parts["formula_pass"] = _sha(json.dumps(parts, sort_keys=True).encode("utf-8"))
    return parts
