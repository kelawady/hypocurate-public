"""The reader's records: the output schema the model fills, and the checks code applies to every value (Stage A).

**What the model returns** (`output_schema(profile, tags)`, a strict JSON schema built from the profile): one answer
about the paper as a whole (does it report any test at a non-ambient initial temperature, with a quote if so; the
plan's temperature rule uses it), and a list of records, each with the paper's label for it and its candidate values. A value names a profile field, gives the text
as written and the unit as written, its source tag, the page, a location in words, and a quote (stated values) or a
figure identifier (figure values). It may also list the fields it saw only in a figure (text-only reading).

**What code decides** (`check(...)`; CLAUDE.md rules 1, 2 and 4, owner 2026-11-27). Nothing is dropped: every value is
kept with a status, and only values with the status `verified` may be used.

- `missing_quote`: a stated value without a quote. A quote is required for every stated value and for every formula
  input. A figure value carries its figure identifier and measurement record instead, and is not refused for having
  no quote.
- `missing_figure`: a figure value (or a reading by eye) without its figure identifier or its record.
- `quote_not_found`: the quote does not occur in the paper's text (after `values.normalize`; also tried with all
  whitespace removed, because PDF text gains and loses spaces, and with letters and digits only for a quote of at
  least 12 of them; `PaperText.find`).
- `number_not_in_quote`: the quote is found, but the value's number is not in it.
- `not_readable`: the text holds no single readable value (`values.parse`), for a number field.
- `unit_not_convertible`: the unit as written is not in the conversion table.
- `tag_not_allowed`: a tag the reading mode does not allow (for example `calculated` in a text-only reading, where
  code, not the model, would have to do the arithmetic).
- `unknown_field`: a field the profile does not have.
- `verified`: everything above passed.

**Source priority** (`chosen(...)`): for each record and field, the verified candidates are ranked by the profile's
`source_priority`. If the best-ranked candidates disagree beyond the profile's scoring tolerance, the field is
`conflict` and no value is used (conflicting values are preserved, never pooled; rule 4).
"""
from __future__ import annotations

import math
import re
from dataclasses import asdict, dataclass, field
from typing import Mapping

from hypocurate.reader import values as V

STATUSES = ("verified", "missing_quote", "missing_figure", "quote_not_found", "number_not_in_quote", "not_readable",
            "unit_not_convertible", "tag_not_allowed", "unknown_field")
FIGURE_TAGS = ("figure", "figure_by_eye")


def _nullable_string() -> dict:
    return {"anyOf": [{"type": "string"}, {"type": "null"}]}


def output_schema(profile: Mapping, tags: tuple) -> dict:
    names = [f["name"] for f in profile["fields"]]
    value = {"type": "object", "additionalProperties": False,
             "required": ["field", "text", "unit", "tag", "page", "location", "quote", "figure"],
             "properties": {"field": {"type": "string", "enum": names},
                            "text": {"type": "string"},
                            "unit": {"type": "string"},
                            "tag": {"type": "string", "enum": list(tags)},
                            "page": {"type": "integer"},
                            "location": {"type": "string"},
                            "quote": _nullable_string(),
                            "figure": _nullable_string()}}
    record = {"type": "object", "additionalProperties": False,
              "required": ["label", "values", "seen_only_in_figures"],
              "properties": {"label": {"type": "string"},
                             "values": {"type": "array", "items": value},
                             "seen_only_in_figures": {"type": "array", "items": {"type": "string", "enum": names}}}}
    paper = {"type": "object", "additionalProperties": False, "required": ["non_ambient_tests", "quote"],
             "properties": {"non_ambient_tests": {"type": "string", "enum": ["yes", "no"]},
                            "quote": _nullable_string()}}
    return {"type": "object", "additionalProperties": False, "required": ["paper", "records", "notes"],
            "properties": {"paper": paper, "records": {"type": "array", "items": record},
                           "notes": {"type": "string"}}}


@dataclass
class CheckedValue:
    field: str
    text: str
    unit: str
    tag: str
    page: int | None
    location: str
    quote: str | None
    figure: str | None
    status: str
    value: float | None = None          # converted to the profile's unit
    uncertainty: float | None = None
    low: float | None = None
    high: float | None = None
    bound: str | None = None
    quote_match: str | None = None      # "exact" or "spaces_removed"
    measurement: dict | None = None     # a figure value's measurement record (A9)


@dataclass
class CheckedRecord:
    index: int
    label: str
    values: list = field(default_factory=list)
    seen_only_in_figures: list = field(default_factory=list)

    def as_dict(self) -> dict:
        return {"index": self.index, "label": self.label, "seen_only_in_figures": list(self.seen_only_in_figures),
                "values": [asdict(v) for v in self.values]}


class PaperText:
    """The paper's own text (pymupdf, per page), normalized once for quote lookup."""

    def __init__(self, pages: list[dict]):
        self.pages = {p["page"]: V.normalize(p["text"]) for p in pages}
        self.all = " ".join(self.pages[k] for k in sorted(self.pages))
        self.all_compact = self.all.replace(" ", "")
        self.all_alnum = _alnum(self.all)

    def find(self, quote: str) -> str | None:
        """How the quote was found: "exact" (after normalize), "spaces_removed", or "letters_and_digits": only letters
        and digits compared, for a quote of at least `ALNUM_MIN` of them. The last level is for PDF fonts whose text
        layer replaces brackets, ± and < with control characters, and table footnote letters glued to the next word
        (found on Paper 22, 2026-11-27). None when not found."""
        q = V.normalize(quote)
        if not q:
            return None
        if q in self.all:
            return "exact"
        if q.replace(" ", "") in self.all_compact:
            return "spaces_removed"
        a = _alnum(q)
        if len(a) >= ALNUM_MIN and a in self.all_alnum:
            return "letters_and_digits"
        return None


ALNUM_MIN = 12


def _alnum(text: str) -> str:
    return re.sub(r"[^0-9a-z]+", "", text)


def _number_in(quote: str, written: str) -> bool:
    """The value's number appears in the quote: as written, as any number of the quote equal to it, or, for a quote
    copied from a damaged text layer ("70030 m/s" for "700±30 m/s"), as the value's letters and digits in the
    quote's."""
    if V.normalize(written).replace(" ", "") in V.normalize(quote).replace(" ", ""):
        return True
    w = _alnum(V.normalize(V.strip_approximation(written)))
    if w and w in _alnum(V.normalize(quote)):
        return True
    wanted = V.numbers_in(written)
    if not wanted:
        return False
    have = V.numbers_in(quote)
    return any(math.isclose(w, h, rel_tol=1e-9, abs_tol=0.0) for w in wanted[:1] for h in have)


def check_value(raw: Mapping, profile_fields: Mapping, allowed_tags: tuple, text: PaperText) -> CheckedValue:
    v = CheckedValue(field=raw.get("field", ""), text=str(raw.get("text", "")), unit=str(raw.get("unit", "")),
                     tag=raw.get("tag", ""), page=raw.get("page"), location=str(raw.get("location", "")),
                     quote=raw.get("quote"), figure=raw.get("figure"), status="verified",
                     measurement=raw.get("measurement"))
    f = profile_fields.get(v.field)
    if f is None:
        v.status = "unknown_field"
        return v
    if v.tag not in allowed_tags:
        v.status = "tag_not_allowed"
        return v
    if v.tag in FIGURE_TAGS:
        if not v.figure or not v.measurement:
            v.status = "missing_figure"
            return v
    else:  # stated (calculated values come from the formula tool with their quoted inputs, A8)
        if not v.quote or not v.quote.strip():
            v.status = "missing_quote"
            return v
        v.quote_match = text.find(v.quote)
        if v.quote_match is None:
            v.status = "quote_not_found"
            return v
        if f["kind"] == "number" and not _number_in(v.quote, v.text):
            v.status = "number_not_in_quote"
            return v
    if f["kind"] == "number":
        parsed = V.parse(v.text)
        if parsed is None:
            v.status = "not_readable"
            return v
        converted = V.convert(parsed, v.unit or _unit_in_text(v.text), f["unit"])
        if converted is None:
            v.status = "unit_not_convertible"
            return v
        v.value, v.uncertainty, v.low, v.high, v.bound = (converted.value, converted.uncertainty, converted.low,
                                                           converted.high, converted.bound)
    return v


def _unit_in_text(text: str) -> str:
    """A unit written inside the value's text ("110 HV"), when the unit field is empty."""
    parts = V._clean(text).split(" ", 1)
    return parts[1] if len(parts) == 2 else ""


def check(raw_records: list, profile: Mapping, allowed_tags: tuple, text: PaperText) -> list[CheckedRecord]:
    fields = {f["name"]: f for f in profile["fields"]}
    out = []
    for i, r in enumerate(raw_records):
        rec = CheckedRecord(index=i, label=str(r.get("label", "")),
                            seen_only_in_figures=[n for n in r.get("seen_only_in_figures", []) if n in fields])
        rec.values = [check_value(v, fields, allowed_tags, text) for v in r.get("values", [])]
        out.append(rec)
    return out


def _agree(a: CheckedValue, b: CheckedValue, tolerance: float) -> bool:
    if a.value is None or b.value is None:
        return V.normalize(a.text) == V.normalize(b.text)
    return abs(a.value - b.value) <= tolerance * min(abs(a.value), abs(b.value))


def chosen(record: CheckedRecord, profile: Mapping) -> dict:
    """Per field: {"status": "used" | "conflict", "value": CheckedValue | None, "candidates": n}. Only verified
    candidates count; the best-ranked tag present wins; disagreement among its candidates is a conflict."""
    order = list(profile["source_priority"])
    tol = profile["scoring"]["tolerance_relative"]
    by_field: dict[str, list] = {}
    for v in record.values:
        if v.status == "verified":
            by_field.setdefault(v.field, []).append(v)
    out = {}
    for name, cands in by_field.items():
        best = min(order.index(c.tag) for c in cands)
        top = [c for c in cands if order.index(c.tag) == best]
        if all(_agree(top[0], c, tol) for c in top[1:]):
            out[name] = {"status": "used", "value": top[0], "candidates": len(cands)}
        else:
            out[name] = {"status": "conflict", "value": None, "candidates": len(cands)}
    return out


def from_saved(records: list) -> list[CheckedRecord]:
    """Checked records back from a saved reading (`ReadResult.as_dict()["records"]`), as they were checked."""
    out = []
    for r in records:
        rec = CheckedRecord(index=r["index"], label=r["label"], seen_only_in_figures=list(r["seen_only_in_figures"]))
        rec.values = [CheckedValue(**v) for v in r["values"]]
        out.append(rec)
    return out
