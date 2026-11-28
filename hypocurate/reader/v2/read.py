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
from decimal import Decimal
import json
from pathlib import Path
from typing import Mapping

from hypocurate import profiles as P
from hypocurate.reader import read as RD
from hypocurate.reader import records as R
from hypocurate.reader import values as V
from hypocurate.reader.client import ReaderClient

SCOPES = ("shot", "series")
SPALLED = ("yes", "no", "not stated")
SPALL_FIELDS = ("spall_strength", "spall_pullback_velocity")
NOT_CARRIED = "not_carried"
NOT_STRICTLY = "not strictly the field"
READINGS_DISAGREE = "readings disagree"     # owner, 2026-11-28, decision 2 after round 1 (profile/plan v2.1)
ALTERNATE_READING = "alternate"             # status of the second reading's value where the two disagree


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
    """Per record, in the answer's order: spalled, its quote, and per value its scope and caveat (and, in a combined
    reading, the labels and status `combine` gave it)."""
    out = []
    for r in answer.get("records", []):
        out.append({"spalled": r.get("spalled", "not stated"), "spalled_quote": r.get("spalled_quote"),
                    "values": [{"scope": v.get("scope", "shot"), "caveat": v.get("caveat"),
                                "labels": list(v.get("v2_labels", [])), "status": v.get("v2_status")}
                               for v in r.get("values", [])]})
    return out


def labels_for(value: Mapping, extra: Mapping, record_extra: Mapping) -> tuple:
    """(labels, status or None) for one of the reader's values from its version 2 answers."""
    labels = []
    if extra.get("scope") == "series":
        labels.append("series value")
    if extra.get("caveat"):
        labels.append(NOT_STRICTLY)
    labels += [x for x in extra.get("labels", []) if x not in labels]
    status = extra.get("status")
    if (record_extra.get("spalled") == "no" and value.get("field") in SPALL_FIELDS
            and extra.get("scope") == "series"):
        status = NOT_CARRIED
    return labels, status


def _same(a: Mapping, b: Mapping, tol: float) -> bool:
    """Two readings' values of one field agree: numbers within the tolerance (central values), else the same text."""
    pa, pb = V.parse(str(a.get("text", ""))), V.parse(str(b.get("text", "")))
    if pa is not None and pb is not None and V.unit_key(a.get("unit")) == V.unit_key(b.get("unit")):
        x, y = pa.value, pb.value
        return x == y or (min(abs(x), abs(y)) > 0 and abs(x - y) <= tol * min(abs(x), abs(y)))
    return V.normalize(str(a.get("text", ""))) == V.normalize(str(b.get("text", "")))


def combine(first: Mapping, second: Mapping, tol: float) -> tuple[dict, dict]:
    """Two version 2 readings of one paper combined (owner, 2026-11-28, decision 2 after round 1). Records are paired
    by their label (`label_key`). A field one reading lacks is filled from the other; a record only one reading has
    is added. Where both give the field and its values differ, the first reading's values are used and the second's
    are kept with the status `alternate` (never used); all of them carry the label `readings disagree`.
    Returns (the combined answer, agreement counts)."""
    from hypocurate.scoring.profile_score import label_key
    out = copy.deepcopy(dict(first))
    recs = out.get("records", [])
    by = {}
    for k, r in enumerate(recs):
        by.setdefault(label_key(r.get("label", "")), k)
    stats = {"records_first": len(recs), "records_second": len(second.get("records", [])), "records_paired": 0,
             "records_added": 0, "fields_both": 0, "fields_agree": 0, "fields_disagree": 0, "fields_filled": 0}
    for r2 in second.get("records", []):
        k = by.get(label_key(r2.get("label", "")))
        if k is None:
            recs.append(copy.deepcopy(r2))
            stats["records_added"] += 1
            continue
        stats["records_paired"] += 1
        r1 = recs[k]
        if r1.get("spalled", "not stated") == "not stated" and r2.get("spalled") in ("yes", "no"):
            r1["spalled"], r1["spalled_quote"] = r2["spalled"], r2.get("spalled_quote")
        f1 = {}
        for v in r1.get("values", []):
            f1.setdefault(v["field"], []).append(v)
        f2 = {}
        for v in r2.get("values", []):
            f2.setdefault(v["field"], []).append(v)
        for name, vs2 in f2.items():
            vs1 = f1.get(name)
            if not vs1:
                r1["values"].extend(copy.deepcopy(vs2))
                stats["fields_filled"] += 1
                continue
            stats["fields_both"] += 1
            if all(any(_same(a, b, tol) for a in vs1) for b in vs2) and all(any(_same(a, b, tol) for b in vs2)
                                                                           for a in vs1):
                stats["fields_agree"] += 1
                continue
            stats["fields_disagree"] += 1
            for a in vs1:
                a["v2_labels"] = sorted(set(a.get("v2_labels", [])) | {READINGS_DISAGREE})
            for b in vs2:
                if any(_same(a, b, tol) for a in vs1):
                    continue
                c = copy.deepcopy(b)
                c["v2_labels"] = sorted(set(c.get("v2_labels", [])) | {READINGS_DISAGREE, "alternate"})
                c["v2_status"] = ALTERNATE_READING
                r1["values"].append(c)
    return out, stats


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


def combined_result(first: Mapping, second: Mapping, profile: Mapping, pages: list,
                    tags: tuple = RD.TEXT_ONLY_TAGS) -> dict:
    """The saved-reading dict of two readings combined (`combine`): Stage A's shape, so the frozen formula pass takes
    it; checked by Stage A's checks; the version 2 answers under "v2"; both raw answers and the agreement counts kept.
    When one reading is not usable, the other is used alone (and said so)."""
    ok = [r for r in (first, second) if r["outcome"] == "read"]
    base = copy.deepcopy(dict(first if first["outcome"] == "read" else second))
    base["cost"] = str(sum(Decimal(str(r["cost"])) for r in (first, second)))
    base["readings"] = [{"outcome": r["outcome"], "cost": r["cost"], "request_id": r["request_id"],
                         "raw_answer": r["raw_answer"]} for r in (first, second)]
    if len(ok) < 2:
        base["combined"] = {"used": "one reading", "outcome_first": first["outcome"],
                            "outcome_second": second["outcome"]}
        return base
    a1, a2 = json.loads(first["raw_answer"]), json.loads(second["raw_answer"])
    both, stats = combine(a1, a2, profile["scoring"]["tolerance_relative"])
    text = R.PaperText(pages)
    base["records"] = [r.as_dict() for r in R.check(both.get("records", []), profile, tags, text)]
    p1, p2 = dict(first.get("paper") or {}), dict(second.get("paper") or {})
    base["paper"] = p1 if p1.get("non_ambient_tests") == "yes" or p2.get("non_ambient_tests") != "yes" else p2
    base["v2"] = extras(both)
    base["raw_answer"] = json.dumps(both)
    base["combined"] = {"used": "two readings", **stats}
    base["status_counts"] = None
    return base


def save(result: Mapping, directory: Path) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{result['paper_id']}.v2_text.json"
    path.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    return path
