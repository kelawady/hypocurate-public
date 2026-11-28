"""The reader with tools (Stage A, A8 and A10; owner, 2026-11-27): one reader per paper, calling fixed tools that
trusted code runs. The text-only reader (`read.py`) is frozen and unchanged; this module adds the tool loop beside it.

**The loop** (`read_with_tools`). Each turn is one request through the Stage A ledger (`client.ReaderClient`), with
the paper as a document block marked for the provider's cache. The model may call the tools; code runs each call and
returns its result as text (a JSON object). No path, SQL or code reaches the model (CLAUDE.md rule 14). At most
`MAX_TURNS` requests per paper; the final turn's answer is the structured records.

**Calculated values are never typed by the model.** Its final answer cites a calculation by the id code gave it; code
puts in the value it computed itself, with the formula and the checked inputs. A cited calculation that was refused,
or an id that does not exist, gives the value the status `calculation_refused` or `unknown_calculation`. Stated
values are checked exactly as in text-only reading (`records.check_value`). Code applies the source priority
(`records.chosen`), and the reader is never told the claim or its direction.

**Tools** (each enabled per configuration):
- `calculate`: the formula tool (`formulas.calculate`);
- `read_figure`: the figure tool (A9), not yet enabled.
"""
from __future__ import annotations

import base64
import hashlib
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Mapping

from hypocurate import profiles as P
from hypocurate.reader import formulas as F
from hypocurate.reader import read as RD
from hypocurate.reader import records as R
from hypocurate.reader.client import ReaderClient

MAX_TURNS = 12
CONFIGURATIONS = {"text_and_formulas": ("calculate",)}

TOOLS_NOTE = """## This reading

You have a tool, `calculate`, that computes a value from a named formula. Code does the arithmetic; you never compute
a value yourself. Use it when the paper does not state a value but states every input of a formula for it, as a
number in its text or a table (for example a spall strength from the density, the bulk sound speed and the pullback
velocity, or a strain rate from the unloading rate of the free-surface velocity before spall). Give each input exactly as the
paper writes it, with its unit, page, location and a quote that contains it. Never use as an input a value you
calculated, or one you remember from outside the paper.

For a spall strength from a pullback, say where the paper shows that the free-surface velocity recovers after its
minimum (the spall signal comes back): a quote of the sentence. Without it the tool refuses.

The tool answers with a calculation id. In your final answer, record such a value with the tag "calculated" and that
id in "calculation"; leave "text" as the tool's value and "quote" empty. Record stated values as before. Do not
estimate values from plots; list a field seen only in a figure in "seen_only_in_figures".

Call the tool as often as you need, several calls at a time if you like, then give the final answer."""


def calculate_tool(profile: Mapping) -> dict:
    names = list(profile["reading"]["formulas"])
    inputs = sorted({i.name for n in names for i in F.LIBRARY[n].inputs})
    nullable = {"anyOf": [{"type": "string"}, {"type": "null"}]}
    return {
        "name": "calculate",
        "description": "Compute a value from a named formula. Code does the arithmetic and checks every input's quote "
                       "against the paper. Returns a calculation id and the value, or the reason it refused.",
        "strict": True,
        "input_schema": {
            "type": "object", "additionalProperties": False, "required": ["formula", "inputs", "recovery_quote"],
            "properties": {
                "formula": {"type": "string", "enum": names,
                            "description": "; ".join(f"{n}: inputs {', '.join(i.name for i in F.LIBRARY[n].inputs)}"
                                                     for n in names)},
                "inputs": {"type": "array", "items": {
                    "type": "object", "additionalProperties": False,
                    "required": ["name", "text", "unit", "page", "location", "quote"],
                    "properties": {"name": {"type": "string", "enum": inputs}, "text": {"type": "string"},
                                   "unit": {"type": "string"}, "page": {"type": "integer"},
                                   "location": {"type": "string"}, "quote": {"type": "string"}}}},
                "recovery_quote": nullable,
            }},
    }


def output_schema(profile: Mapping, tags: tuple) -> dict:
    """The text-only schema with one more key per value: the calculation id it cites (or null)."""
    s = json.loads(json.dumps(R.output_schema(profile, tags)))
    value = s["properties"]["records"]["items"]["properties"]["values"]["items"]
    value["properties"]["calculation"] = {"anyOf": [{"type": "string"}, {"type": "null"}]}
    value["required"].append("calculation")
    return s


@dataclass
class ToolResult:
    id: str
    tool: str
    request: dict
    result: dict


@dataclass
class AgentResult:
    paper_id: str
    configuration: str
    outcome: str
    model: str
    turns: int
    cost: str
    seconds: float
    records: list
    calculations: list = field(default_factory=list)
    raw_answer: str | None = None
    paper: dict | None = None
    notes: str = ""
    request_ids: list = field(default_factory=list)
    fingerprints: dict = field(default_factory=dict)

    def counts(self) -> dict:
        c: dict[str, int] = {}
        for r in self.records:
            for v in r.values:
                c[f"{v.tag}:{v.status}"] = c.get(f"{v.tag}:{v.status}", 0) + 1
        return dict(sorted(c.items()))

    def as_dict(self) -> dict:
        return {"paper_id": self.paper_id, "configuration": self.configuration, "outcome": self.outcome,
                "model": self.model, "turns": self.turns, "cost": self.cost, "seconds": self.seconds,
                "request_ids": self.request_ids, "fingerprints": self.fingerprints, "notes": self.notes,
                "paper": self.paper, "status_counts": self.counts(),
                "calculations": [asdict(c) for c in self.calculations],
                "records": [r.as_dict() for r in self.records], "raw_answer": self.raw_answer}


def _run_tool(block: Mapping, profile: Mapping, text: R.PaperText, n: int) -> ToolResult:
    args = dict(block.get("input") or {})
    cid = f"calc-{n}"
    if block.get("name") != "calculate":
        return ToolResult(cid, str(block.get("name")), args, {"status": "unknown_tool"})
    inputs = {}
    for i in args.get("inputs") or []:
        inputs[i.get("name")] = {k: i.get(k) for k in ("text", "unit", "page", "location", "quote")}
    rq = args.get("recovery_quote")
    calc = F.calculate({"formula": args.get("formula"), "inputs": inputs,
                        "recovery": {"quote": rq} if rq else None}, text, profile)
    return ToolResult(cid, "calculate", args, calc.as_dict())


def _tool_text(t: ToolResult) -> str:
    r = t.result
    if r.get("status") == "verified":
        return json.dumps({"calculation": t.id, "status": "verified", "value": r["outputs"]})
    return json.dumps({"calculation": t.id, "status": r.get("status"), "reason": r.get("detail", "")})


def check_answer(answer: Mapping, profile: Mapping, tags: tuple, text: R.PaperText, tools: Mapping) -> list:
    fields = {f["name"]: f for f in profile["fields"]}
    out = []
    for i, r in enumerate(answer.get("records", [])):
        rec = R.CheckedRecord(index=i, label=str(r.get("label", "")),
                              seen_only_in_figures=[n for n in r.get("seen_only_in_figures", []) if n in fields])
        for raw in r.get("values", []):
            if raw.get("tag") == "calculated":
                rec.values.append(_calculated_value(raw, tools, fields))
            else:
                rec.values.append(R.check_value(raw, fields, tags, text))
        out.append(rec)
    return out


def _calculated_value(raw: Mapping, tools: Mapping, fields: Mapping) -> R.CheckedValue:
    v = R.CheckedValue(field=raw.get("field", ""), text=str(raw.get("text", "")), unit=str(raw.get("unit", "")),
                       tag="calculated", page=raw.get("page"), location=str(raw.get("location", "")), quote=None,
                       figure=None, status="verified")
    if v.field not in fields:
        v.status = "unknown_field"
        return v
    t = tools.get(raw.get("calculation") or "")
    if t is None:
        v.status = "unknown_calculation"
        return v
    if t.result.get("status") != "verified" or v.field not in t.result.get("outputs", {}):
        v.status = "calculation_refused"
        v.measurement = {"calculation": t.id, **t.result}
        return v
    v.value = t.result["outputs"][v.field]   # code's value, never the model's text
    v.text, v.unit = repr(v.value), fields[v.field]["unit"]
    v.measurement = {"calculation": t.id, "formula": t.result["formula"], "inputs": t.result["inputs"],
                     "recovery": t.result.get("recovery")}
    return v


def read_with_tools(paper: RD.Paper, profile: Mapping, client: ReaderClient, *, configuration: str,
                    page_text: dict | None = None) -> AgentResult:
    tools_enabled = CONFIGURATIONS[configuration]
    F.check_profile(profile)
    tags = ("stated", "calculated")
    pages = (page_text or RD.pdf_text(paper))["pages"]
    text = R.PaperText(pages)
    system = "\n\n".join([RD.ROLE, P.instructions(profile), RD.field_definitions(profile), TOOLS_NOTE])
    schema = output_schema(profile, tags)
    tools = [calculate_tool(profile)] if "calculate" in tools_enabled else []
    data = base64.standard_b64encode(paper.bytes()).decode("ascii")
    messages = [{"role": "user", "content": [
        {"type": "document", "source": {"type": "base64", "media_type": "application/pdf", "data": data},
         "cache_control": {"type": "ephemeral"}},
        {"type": "text", "text": "Read this paper and return its records: one record for every experiment it "
                                 "reports, every row of every table included. Do not sample or abridge."}]}]
    fingerprints = {"pdf": hashlib.sha256(paper.bytes()).hexdigest(), "profile": profile["fingerprint"],
                    "prompt": hashlib.sha256((system + json.dumps([schema, tools], sort_keys=True)).encode()).hexdigest()}
    results: dict[str, ToolResult] = {}
    cost, seconds, request_ids, n = 0.0, 0.0, [], 0
    for turn in range(1, MAX_TURNS + 1):
        reply = client.send(model=RD.READER_MODEL, system=system, messages=messages, max_tokens=RD.READER_MAX_TOKENS,
                            purpose="tool_turn" if turn > 1 else "read_paper", paper=paper.paper_id,
                            profile=profile["profile"], tools=tools or None,
                            note=f"configuration={configuration} turn={turn}",
                            output_config={"effort": RD.READER_EFFORT,
                                           "format": {"type": "json_schema", "schema": schema}})
        cost += float(reply.cost)
        seconds += reply.seconds
        request_ids.append(reply.request_id)
        base = dict(paper_id=paper.paper_id, configuration=configuration, model=RD.READER_MODEL, turns=turn,
                    cost=f"{cost:.6f}", seconds=round(seconds, 1), request_ids=request_ids,
                    fingerprints=fingerprints, calculations=list(results.values()))
        if reply.stop_reason == "tool_use":
            calls = [b for b in reply.content if b.get("type") == "tool_use"]
            # The assistant's turn goes back unchanged (thinking blocks included), without the SDK's empty fields.
            messages.append({"role": "assistant", "content": [{k: v for k, v in b.items() if v is not None}
                                                              for b in reply.content]})
            answers = []
            for b in calls:
                n += 1
                t = _run_tool(b, profile, text, n)
                results[t.id] = t
                answers.append({"type": "tool_result", "tool_use_id": b["id"], "content": _tool_text(t)})
            messages.append({"role": "user", "content": answers})
            continue
        text_out = "".join(b.get("text", "") for b in reply.content if b.get("type") == "text")
        base["calculations"] = list(results.values())
        if reply.stop_reason == "refusal":
            return AgentResult(outcome="refused", records=[], raw_answer=text_out, **base)
        if reply.stop_reason == "max_tokens":
            return AgentResult(outcome="truncated", records=[], raw_answer=text_out, **base)
        try:
            answer = json.loads(text_out)
        except json.JSONDecodeError:
            return AgentResult(outcome="unreadable_answer", records=[], raw_answer=text_out, **base)
        checked = check_answer(answer, profile, tags, text, results)
        about = dict(answer.get("paper") or {})
        return AgentResult(outcome="read", records=checked, raw_answer=text_out, paper=about,
                           notes=str(answer.get("notes", ""))[:2000], **base)
    return AgentResult(paper_id=paper.paper_id, configuration=configuration, outcome="too_many_turns",
                       model=RD.READER_MODEL, turns=MAX_TURNS, cost=f"{cost:.6f}", seconds=round(seconds, 1),
                       records=[], calculations=list(results.values()), request_ids=request_ids,
                       fingerprints=fingerprints)


def save(result: AgentResult, directory: Path) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{result.paper_id}.{result.configuration}.json"
    path.write_text(json.dumps(result.as_dict(), ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    return path


# --- The additive formula pass (owner, 2026-11-27: additive passes, for Stage A and Stage B) ------------------------

FORMULA_PASS_NOTE = """## This pass

The paper has already been read. Its records are listed below, each with its index, its label and the values already
recorded from the paper. Your task in this pass is only to add values that the paper does not state but that follow
from a named formula whose every input the paper states, for the same experiment (for example a spall strength from
the density, the bulk sound speed and the pullback velocity, a strain rate from the unloading rate of the
free-surface velocity before spall, or a bulk sound speed or moduli from the sound speeds).

Use the tool `calculate` for each such value. Code does the arithmetic and checks every input's quote against the
paper; you never compute a value yourself. Give each input exactly as the paper writes it, with its unit, page,
location and a quote that contains it. Never use as an input a value you calculated, or one you remember from outside
the paper. For a spall strength from a pullback, quote where the paper shows that the free-surface velocity recovers
after its minimum (the spall signal comes back); without it the tool refuses.

Then list your additions: for each, the record's index, the field, and the calculation id the tool gave you. Add
nothing for a field a record already has. If no value can be calculated, return an empty list."""


def additions_schema(profile: Mapping) -> dict:
    names = [f["name"] for f in profile["fields"]]
    item = {"type": "object", "additionalProperties": False, "required": ["record", "field", "calculation"],
            "properties": {"record": {"type": "integer"}, "field": {"type": "string", "enum": names},
                           "calculation": {"type": "string"}}}
    return {"type": "object", "additionalProperties": False, "required": ["additions", "notes"],
            "properties": {"additions": {"type": "array", "items": item}, "notes": {"type": "string"}}}


def records_text(records: list) -> str:
    """The records already read, as the formula pass sees them: index, label, and each verified value as written."""
    lines = []
    for r in records:
        vals = "; ".join(f"{v.field} = {v.text} {v.unit}".strip() for v in r.values if v.status == "verified")
        lines.append(f"[{r.index}] {r.label}: {vals}")
    return "\n".join(lines)


def formula_pass(paper: RD.Paper, profile: Mapping, client: ReaderClient, base: Mapping,
                 page_text: dict | None = None) -> AgentResult:
    """Configuration B: the frozen text-only reading `base` (a saved ReadResult) plus calculated values. The base's
    records and statuses are kept as they are; each addition is appended to its record as a calculated candidate."""
    F.check_profile(profile)
    pages = (page_text or RD.pdf_text(paper))["pages"]
    text = R.PaperText(pages)
    records = R.from_saved(base["records"])
    system = "\n\n".join([RD.ROLE, P.instructions(profile), RD.field_definitions(profile), FORMULA_PASS_NOTE])
    schema = additions_schema(profile)
    tools = [calculate_tool(profile)]
    data = base64.standard_b64encode(paper.bytes()).decode("ascii")
    messages = [{"role": "user", "content": [
        {"type": "document", "source": {"type": "base64", "media_type": "application/pdf", "data": data},
         "cache_control": {"type": "ephemeral"}},
        {"type": "text", "text": "The records already read from this paper:\n\n" + records_text(records)
                                 + "\n\nAdd the values that can be calculated."}]}]
    fingerprints = {"pdf": hashlib.sha256(paper.bytes()).hexdigest(), "profile": profile["fingerprint"],
                    "base": base.get("fingerprints", {}).get("prompt"),
                    "prompt": hashlib.sha256((system + json.dumps([schema, tools], sort_keys=True)).encode()).hexdigest()}
    results: dict[str, ToolResult] = {}
    cost, seconds, request_ids, n = 0.0, 0.0, [], 0
    for turn in range(1, MAX_TURNS + 1):
        reply = client.send(model=RD.READER_MODEL, system=system, messages=messages, max_tokens=RD.READER_MAX_TOKENS,
                            purpose="tool_turn", paper=paper.paper_id, profile=profile["profile"], tools=tools,
                            note=f"configuration=formula_pass turn={turn}",
                            output_config={"effort": RD.READER_EFFORT,
                                           "format": {"type": "json_schema", "schema": schema}})
        cost += float(reply.cost)
        seconds += reply.seconds
        request_ids.append(reply.request_id)
        if reply.stop_reason == "tool_use":
            calls = [b for b in reply.content if b.get("type") == "tool_use"]
            messages.append({"role": "assistant", "content": [{k: v for k, v in b.items() if v is not None}
                                                              for b in reply.content]})
            answers = []
            for b in calls:
                n += 1
                t = _run_tool(b, profile, text, n)
                results[t.id] = t
                answers.append({"type": "tool_result", "tool_use_id": b["id"], "content": _tool_text(t)})
            messages.append({"role": "user", "content": answers})
            continue
        base_kw = dict(paper_id=paper.paper_id, configuration="text_and_formulas", model=RD.READER_MODEL,
                       turns=turn, cost=f"{cost:.6f}", seconds=round(seconds, 1), request_ids=request_ids,
                       fingerprints=fingerprints, calculations=list(results.values()), paper=base.get("paper"))
        out_text = "".join(b.get("text", "") for b in reply.content if b.get("type") == "text")
        if reply.stop_reason != "end_turn":
            return AgentResult(outcome="refused" if reply.stop_reason == "refusal" else "truncated",
                               records=records, raw_answer=out_text, **base_kw)
        try:
            answer = json.loads(out_text)
        except json.JSONDecodeError:
            return AgentResult(outcome="unreadable_answer", records=records, raw_answer=out_text, **base_kw)
        fields = {f["name"]: f for f in profile["fields"]}
        by_index = {r.index: r for r in records}
        for a in answer.get("additions", []):
            rec = by_index.get(a.get("record"))
            if rec is None:
                continue  # an index that is not a record: nothing to add to (counted in the notes)
            rec.values.append(_calculated_value({"field": a.get("field"), "calculation": a.get("calculation"),
                                                 "page": None, "location": "formula pass"}, results, fields))
        return AgentResult(outcome="read", records=records, raw_answer=out_text,
                           notes=str(answer.get("notes", ""))[:2000], **base_kw)
    return AgentResult(paper_id=paper.paper_id, configuration="text_and_formulas", outcome="too_many_turns",
                       model=RD.READER_MODEL, turns=MAX_TURNS, cost=f"{cost:.6f}", seconds=round(seconds, 1),
                       records=records, calculations=list(results.values()), request_ids=request_ids,
                       fingerprints=fingerprints, paper=base.get("paper"))
