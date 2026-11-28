"""Version 2 text reading (owner, 2026-11-28, fix 2): Stage A's text-only reader with three things more in its answer,
asked for by profile v2's reading instructions:

- each value's **scope**: "shot" (given for this experiment alone) or "series" (stated once for a group and repeated
  in this record); code labels a series value `series value`;
- each value's **caveat**: the paper's words when it says the quantity is not strictly the field (Paper 13's loading
  rate); code labels it `not strictly the field`;
- each record's **spalled**: "yes", "no" or "not stated", with a quote; a series spall strength or pullback velocity
  is never carried to a record the paper says did not spall (code sets it apart as `not_carried`).

Stage A's reader (`reader/read.py`) is frozen and unchanged: this module reuses its role text, field definitions, model,
effort, output limit and PDF mode, and saves a reading Stage A's formula and figure passes accept unchanged (the
values checked by Stage A's checks), with the version 2 answers beside it under "v2". Version 2 assembly
(`v2/records.py`) then reads both. The reader is never told the claim, its direction, the plan or other papers' values.
"""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
from typing import Mapping

from hypocurate import profiles as P
from hypocurate.reader import read as RD
from hypocurate.reader import records as R
from hypocurate.reader.client import ReaderClient

SCOPES = ("shot", "series")
SPALLED = ("yes", "no", "not stated")
SPALL_FIELDS = ("spall_strength", "spall_pullback_velocity")
NOT_CARRIED = "not_carried"
NOT_STRICTLY = "not strictly the field"


def output_schema(profile: Mapping, tags: tuple) -> dict:
    """Stage A's schema with `scope` and `caveat` on every value and `spalled` with its quote on every record."""
    s = copy.deepcopy(R.output_schema(profile, tags))
    rec = s["properties"]["records"]["items"]
    val = rec["properties"]["values"]["items"]
    val["properties"]["scope"] = {"type": "string", "enum": list(SCOPES)}
    val["properties"]["caveat"] = {"anyOf": [{"type": "string"}, {"type": "null"}]}
    val["required"] = list(val["required"]) + ["scope", "caveat"]
    rec["properties"]["spalled"] = {"type": "string", "enum": list(SPALLED)}
    rec["properties"]["spalled_quote"] = {"anyOf": [{"type": "string"}, {"type": "null"}]}
    rec["required"] = list(rec["required"]) + ["spalled", "spalled_quote"]
    return s


def system_prompt(profile: Mapping, tags: tuple) -> str:
    return RD.system_prompt(profile, tags)     # profile v2's reading instructions carry the version 2 asks


def extras(answer: Mapping) -> list:
    """Per record, in the answer's order: spalled, its quote, and per value its scope and caveat."""
    out = []
    for r in answer.get("records", []):
        out.append({"spalled": r.get("spalled", "not stated"), "spalled_quote": r.get("spalled_quote"),
                    "values": [{"scope": v.get("scope", "shot"), "caveat": v.get("caveat")}
                               for v in r.get("values", [])]})
    return out


def labels_for(value: Mapping, extra: Mapping, record_extra: Mapping) -> tuple:
    """(labels, status or None) for one of the reader's values from its version 2 answers."""
    labels = []
    if extra.get("scope") == "series":
        labels.append("series value")
    if extra.get("caveat"):
        labels.append(NOT_STRICTLY)
    status = None
    if (record_extra.get("spalled") == "no" and value.get("field") in SPALL_FIELDS
            and extra.get("scope") == "series"):
        status = NOT_CARRIED
    return labels, status


def read(paper: RD.Paper, profile: Mapping, client: ReaderClient, *, tags: tuple = RD.TEXT_ONLY_TAGS,
         page_text: dict | None = None) -> dict:
    """One version 2 text reading, as a saved-reading dict (Stage A's shape, plus "v2")."""
    pages = (page_text or RD.pdf_text(paper))["pages"]
    system = system_prompt(profile, tags)
    schema = output_schema(profile, tags)
    content = RD.user_content(paper, "pdf", None)
    fingerprints = {"pdf": hashlib.sha256(paper.bytes()).hexdigest(), "profile": profile["fingerprint"],
                    "prompt": hashlib.sha256((system + json.dumps(schema, sort_keys=True)).encode()).hexdigest()}
    reply = client.send(model=RD.READER_MODEL, system=system, messages=[{"role": "user", "content": content}],
                        max_tokens=RD.READER_MAX_TOKENS, purpose="read_paper", paper=paper.paper_id,
                        profile=profile["profile"], note=f"v2 mode=pdf tags={','.join(tags)}",
                        output_config={"effort": RD.READER_EFFORT,
                                       "format": {"type": "json_schema", "schema": schema}})
    text = "".join(b.get("text", "") for b in reply.content if b.get("type") == "text")
    base = dict(paper_id=paper.paper_id, mode="pdf", model=RD.READER_MODEL, served_model=reply.served_model,
                raw_answer=text, cost=str(reply.cost), seconds=round(reply.seconds, 1), request_id=reply.request_id,
                stop_reason=reply.stop_reason, fingerprints=fingerprints)
    outcome, records, about, v2 = "read", [], None, []
    if reply.stop_reason == "refusal":
        outcome = "refused"
    elif reply.stop_reason == "max_tokens":
        outcome = "truncated"
    else:
        try:
            answer = json.loads(text)
        except json.JSONDecodeError:
            outcome = "unreadable_answer"
        else:
            paper_text = R.PaperText(pages)
            records = R.check(answer.get("records", []), profile, tags, paper_text)
            about = dict(answer.get("paper") or {})
            q = about.get("quote")
            about["quote_found"] = None if not q else paper_text.find(q) is not None
            v2 = extras(answer)
    result = RD.ReadResult(outcome=outcome, records=records, paper=about, **base).as_dict()
    result["v2"] = v2
    return result


def save(result: Mapping, directory: Path) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{result['paper_id']}.v2_text.json"
    path.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    return path
