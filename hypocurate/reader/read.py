"""Reading one paper under one profile (Stage A): a paper and a profile go in, labelled records come out.

Two ways to give the paper to the model, compared in A6 (owner, 2026-11-27):

- `pdf`: the PDF itself, as a document block. The paper's text from pymupdf is used only to check quotes; it is not
  sent to the model.
- `parsed`: the Docling parse (the Sprint 2 parse worker, `documents.store.run_parser`), rendered as text with page,
  text-block and table-row markers. Quotes are checked against pymupdf's text and the parse's own text.

Everything else is the same: the system prompt (the reader's role, the profile's reading instructions, its field
definitions and the reading mode's note), the strict output schema (`records.output_schema`), the model, the effort
and the output limit. The reader is never told the claim, its direction, a plan or another paper's values (CLAUDE.md
rule 2): only the profile's reading text, which `tests/test_profiles.py` checks for direction words.

Text-only reading (`tags=("stated",)`): no tools, so no calculated or figure values. Fields seen only in a figure are
listed per record. The formula and figure tools (A8, A9) add their tags.

The result (`ReadResult`) holds the raw answer, every value with its status (`records.check`), the cost and time from
the ledger, the model that produced the values, and the fingerprints of the PDF, the profile and the prompt. It is
written to a directory outside the repository given by the caller.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping

from hypocurate import profiles as P
from hypocurate.reader import records as R
from hypocurate.reader.client import ReaderClient

READER_MODEL = "claude-sonnet-5-5"   # as the Sprint 2 Extractor (agents/settings.py); register entry to follow
READER_EFFORT = "high"
READER_MAX_TOKENS = 64000
MODES = ("pdf", "parsed")
TEXT_ONLY_TAGS = ("stated",)
WORKER = Path(__file__).resolve().parent / "pdf_worker.py"
PARSE_PYTHON_DEFAULT = "/tmp/hc-parse/venv/bin/python"

ROLE = """You record what one scientific paper reports, value by value, so that every value can be checked against the
paper later. Follow the reading instructions and the field definitions below. Return only the JSON the output format
asks for."""

TEXT_ONLY_NOTE = """## This reading

You have no tools in this reading. Record stated values only, with the tag "stated": values written in the text or in
a table. Do not calculate any value, and do not estimate values from plots. When a field's value for a record appears
only in a figure, list that field in the record's "seen_only_in_figures"."""


@dataclass
class Paper:
    paper_id: str
    pdf: Path

    def bytes(self) -> bytes:
        return self.pdf.read_bytes()


def field_definitions(profile: Mapping) -> str:
    lines = ["## Field definitions", ""]
    for f in profile["fields"]:
        unit = "" if f["unit"] in ("text", "1") else f" (profile unit {f['unit']}; record the unit as written)"
        lines.append(f"- `{f['name']}`{unit}: {f['definition']}")
    return "\n".join(lines)


def system_prompt(profile: Mapping, tags: tuple) -> str:
    parts = [ROLE, P.instructions(profile), field_definitions(profile)]
    if tags == TEXT_ONLY_TAGS:
        parts.append(TEXT_ONLY_NOTE)
    return "\n\n".join(parts)


def pdf_text(paper: Paper, python: str | None = None) -> dict:
    done = subprocess.run([python or os.environ.get("HYPOCURATE_PARSE_PYTHON", PARSE_PYTHON_DEFAULT), "-I",
                           str(WORKER), "text", str(paper.pdf)], capture_output=True, timeout=600, check=True)
    return json.loads(done.stdout)


def parsed_text(paper: Paper) -> tuple[str, dict]:
    from hypocurate.documents.store import run_parser  # the Sprint 2 parse worker, unchanged
    from hypocurate.pipeline.extraction.model_extractor import render_document  # its renderer, unchanged

    result = run_parser(paper.bytes())
    if result.get("status") != "parsed":
        raise RuntimeError(f"parse failed: {result.get('attempts')}")
    return render_document(result), result


def user_content(paper: Paper, mode: str, rendered: str | None) -> list:
    ask = {"type": "text", "text": "Read this paper and return its records: one record for every experiment it "
                                   "reports, every row of every table included. Do not sample or abridge."}
    if mode == "pdf":
        data = base64.standard_b64encode(paper.bytes()).decode("ascii")
        return [{"type": "document", "source": {"type": "base64", "media_type": "application/pdf", "data": data}},
                ask]
    return [{"type": "text", "text": "The paper, as parsed (page, text-block and table-row markers):\n\n" + rendered},
            ask]


@dataclass
class ReadResult:
    paper_id: str
    mode: str
    outcome: str                 # "read", or why not: "refused", "truncated", "unreadable_answer"
    model: str
    served_model: str | None
    records: list
    raw_answer: str | None
    cost: str
    seconds: float
    request_id: str | None
    stop_reason: str | None
    fingerprints: dict
    notes: str = ""
    paper: dict | None = None    # the answer about the paper as a whole (non-ambient tests), with its quote's check

    def counts(self) -> dict:
        c: dict[str, int] = {}
        for r in self.records:
            for v in r.values:
                c[v.status] = c.get(v.status, 0) + 1
        return dict(sorted(c.items()))

    def as_dict(self) -> dict:
        return {"paper_id": self.paper_id, "mode": self.mode, "outcome": self.outcome, "model": self.model,
                "served_model": self.served_model, "cost": self.cost, "seconds": self.seconds,
                "request_id": self.request_id, "stop_reason": self.stop_reason, "fingerprints": self.fingerprints,
                "notes": self.notes, "paper": self.paper, "status_counts": self.counts(), "records": [r.as_dict() for r in self.records],
                "raw_answer": self.raw_answer}


def read(paper: Paper, profile: Mapping, client: ReaderClient, *, mode: str, tags: tuple = TEXT_ONLY_TAGS,
         page_text: dict | None = None) -> ReadResult:
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}")
    pages = (page_text or pdf_text(paper))["pages"]
    rendered = parse_result = None
    check_pages = list(pages)
    if mode == "parsed":
        rendered, parse_result = parsed_text(paper)
        check_pages.append({"page": 0, "text": rendered})
    system = system_prompt(profile, tags)
    schema = R.output_schema(profile, tags)
    content = user_content(paper, mode, rendered)
    fingerprints = {"pdf": hashlib.sha256(paper.bytes()).hexdigest(), "profile": profile["fingerprint"],
                    "prompt": hashlib.sha256((system + json.dumps(schema, sort_keys=True)).encode()).hexdigest()}
    if parse_result is not None:
        fingerprints["parse"] = hashlib.sha256(json.dumps(parse_result, sort_keys=True).encode()).hexdigest()
    reply = client.send(model=READER_MODEL, system=system, messages=[{"role": "user", "content": content}],
                        max_tokens=READER_MAX_TOKENS, purpose="read_paper", paper=paper.paper_id,
                        profile=profile["profile"], note=f"mode={mode} tags={','.join(tags)}",
                        output_config={"effort": READER_EFFORT,
                                       "format": {"type": "json_schema", "schema": schema}})
    text = "".join(b.get("text", "") for b in reply.content if b.get("type") == "text")
    base = dict(paper_id=paper.paper_id, mode=mode, model=READER_MODEL, served_model=reply.served_model,
                raw_answer=text, cost=str(reply.cost), seconds=round(reply.seconds, 1), request_id=reply.request_id,
                stop_reason=reply.stop_reason, fingerprints=fingerprints)
    if reply.stop_reason == "refusal":
        return ReadResult(outcome="refused", records=[], **base)
    if reply.stop_reason == "max_tokens":
        return ReadResult(outcome="truncated", records=[], **base)
    try:
        answer = json.loads(text)
    except json.JSONDecodeError:
        return ReadResult(outcome="unreadable_answer", records=[], **base)
    paper_text = R.PaperText(check_pages)
    checked = R.check(answer.get("records", []), profile, tags, paper_text)
    about = dict(answer.get("paper") or {})
    quote = about.get("quote")
    about["quote_found"] = None if not quote else paper_text.find(quote) is not None
    return ReadResult(outcome="read", records=checked, notes=str(answer.get("notes", ""))[:2000], paper=about, **base)


def save(result: ReadResult, directory: Path) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{result.paper_id}.{result.mode}.json"
    path.write_text(json.dumps(result.as_dict(), ensure_ascii=False, indent=1), encoding="utf-8")
    return path
