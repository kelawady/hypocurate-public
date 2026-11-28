"""The freeze of reader version 2 (owner, 2026-11-28), before the 16 held-out papers are read.

`fingerprints(profile, plan)` hashes everything that decides what a version 2 reading returns, how its values are
checked, labelled and chosen, and how they are tested and scored. It is pinned in a test and the freeze report when
the owner approves the freeze; after that, any change to these parts fails that test and needs the owner's decision.

Covered, beyond the profile's own fingerprint (owner: the files outside it are fingerprinted too):
- `instructions`: the reading instructions (`profiles/<name>.reading.md`, a companion file);
- `reference_table`: the Marsh table with its mapping rule and the 14 papers' mappings (`<name>.reference.json`);
- `mapping_code`: the code that applies the mapping rule (`reader/v2/reference.py`);
- `figure_rules`: the axis-title, unit and label rules (`<name>.figures.json`);
- `prompt`: the version 2 text reading as sent (system prompt, request text, output schema, model, effort, limit),
  and the Figure Reader's by-eye requests (texts and schemas);
- `code`: version 2's code (`reader/v2/*.py` other than this file), the plan runner (`offline/run_v2.py`) and what it
  relies on outside Stage A's pins (the profile loader, the plan checker, plan v1's runner functions, the loading
  categories, the statistics module);
- `stage_a_tools`: the frozen Stage A pieces version 2 runs (the formula pass and the figure tool), by their own pins;
- `plan`: the plan's fingerprint (plan v2 or v2.1, whichever the owner locks).
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Mapping

from hypocurate import profiles as P
from hypocurate.reader import read as RD

ROOT = Path(__file__).resolve().parents[2]
V2_CODE = ("reader/v2/__init__.py", "reader/v2/units.py", "reader/v2/quotes.py", "reader/v2/records.py",
           "reader/v2/reference.py", "reader/v2/read.py", "reader/v2/by_eye.py", "reader/v2/figure_pass.py",
           "reader/v2/figures.py", "offline/run_v2.py",
           # what the plan runner relies on outside version 2 and Stage A's pins (added at the freeze report):
           "profiles/__init__.py", "offline/plan.py", "offline/run.py", "offline/categories.py",
           "pipeline/statistics.py")


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _files(paths) -> str:
    h = hashlib.sha256()
    for rel in paths:
        h.update(rel.encode() + b"\0" + (ROOT / rel).read_bytes() + b"\0")
    return h.hexdigest()


def _companion(name: str) -> str:
    return _sha((P.HERE / name).read_bytes())


def prompt_settings() -> dict:
    """The model, effort and output limit a version 2 text reading is sent with."""
    from hypocurate.reader.v2 import read as RD2
    return {"model": RD.READER_MODEL, "effort": RD.READER_EFFORT, "max_tokens": RD2.V2_MAX_TOKENS}


def fingerprints(profile: Mapping, plan_fingerprint: str) -> dict:
    from hypocurate.reader.freeze import formula_pass_fingerprints
    from hypocurate.reader.v2 import by_eye as BE
    from hypocurate.reader.v2 import read as RD2

    tags = RD.TEXT_ONLY_TAGS
    placeholder = RD.Paper("PLACEHOLDER", Path("/dev/null"))
    ask = [b for b in RD.user_content(placeholder, "parsed", "") if b["type"] == "text"][-1]["text"]
    prompt = {"system": RD2.system_prompt(profile, tags), "ask": ask, "schema": RD2.output_schema(profile, tags),
              **prompt_settings(),
              "by_eye": {"traces": [BE.TRACES_ASK, BE.TRACES_SCHEMA], "plot": [BE.PLOT_ASK, BE.PLOT_SCHEMA]}}
    stage_a_profile = P.load("spall_strength")
    parts = {
        "profile": profile["fingerprint"],
        "instructions": _sha(P.instructions(profile).encode("utf-8")),
        "reference_table": _companion(profile["reference_table"]),
        "mapping_code": _files(("reader/v2/reference.py",)),
        "figure_rules": _companion(f"{profile['profile']}.figures.json"),
        "prompt": _sha(json.dumps(prompt, sort_keys=True, ensure_ascii=False).encode("utf-8")),
        "code": _files(V2_CODE),
        "stage_a_tools": _sha(json.dumps(formula_pass_fingerprints(stage_a_profile), sort_keys=True).encode("utf-8")
                              + _files(("reader/figures/plots.py", "reader/figures/traces.py",
                                        "reader/figures/locate.py", "reader/figures/reader_model.py",
                                        "reader/figures/pixels.py", "reader/figures/figure_worker.py")).encode()),
        "plan": plan_fingerprint,
    }
    parts["version_2"] = _sha(json.dumps(parts, sort_keys=True).encode("utf-8"))
    return parts
