"""The Figure Reader's model calls (Stage A, A9; CLAUDE.md rule 2): it reads what code is bad at, from images code
made, and never supplies a measured value. Each call is one request through the Stage A ledger (`purpose
figure_reader`), with a strict output schema, to `FIGURE_MODEL` (Opus, owner 2026-11-27).

- `read_ticks`: which of code's numbered candidate marks are tick marks, and the value each carries; whether an axis
  is logarithmic; a multiplier written at the end of an axis.
- `describe_curves`: each curve's approximate colour and line style, for curves the request names.

The overlay inspection (veto only) and the reading by eye (cross-check and separate fallback) follow in A9.
"""
from __future__ import annotations

import base64
import json
from pathlib import Path
from typing import Mapping

from hypocurate.reader.client import ReaderClient

FIGURE_MODEL = "claude-opus-5-5"
FIGURE_EFFORT = "medium"
FIGURE_MAX_TOKENS = 8000

SYSTEM = """You help code read a scientific figure. Code measures positions in the image; you read what code cannot:
printed labels, numbers and the look of each curve. Answer only what the image shows. Return only the JSON the output
format asks for."""


def image(path: Path) -> dict:
    data = base64.standard_b64encode(Path(path).read_bytes()).decode("ascii")
    return {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": data}}


def _ask(client: ReaderClient, content: list, schema: dict, paper: str, profile: str, note: str) -> tuple[dict, object]:
    reply = client.send(model=FIGURE_MODEL, system=SYSTEM, messages=[{"role": "user", "content": content}],
                        max_tokens=FIGURE_MAX_TOKENS, purpose="figure_reader", paper=paper, profile=profile,
                        note=note, output_config={"effort": FIGURE_EFFORT,
                                                  "format": {"type": "json_schema", "schema": schema}})
    if reply.stop_reason != "end_turn":
        raise RuntimeError(f"the Figure Reader stopped with {reply.stop_reason}")
    text = "".join(b.get("text", "") for b in reply.content if b.get("type") == "text")
    return json.loads(text), reply


def _pairs() -> dict:
    return {"type": "array", "items": {"type": "object", "additionalProperties": False, "required": ["mark", "value"],
                                       "properties": {"mark": {"type": "integer"}, "value": {"type": "number"}}}}


TICKS_SCHEMA = {
    "type": "object", "additionalProperties": False,
    "required": ["x", "y", "y2", "x_log", "y_log", "y2_log", "x_multiplier", "y_multiplier", "y2_multiplier",
                 "x_title", "y_title", "y2_title"],
    "properties": {"x": _pairs(), "y": _pairs(), "y2": _pairs(), "x_log": {"type": "boolean"},
                   "y_log": {"type": "boolean"}, "y2_log": {"type": "boolean"}, "x_multiplier": {"type": "number"},
                   "y_multiplier": {"type": "number"}, "y2_multiplier": {"type": "number"},
                   "x_title": {"type": "string"}, "y_title": {"type": "string"}, "y2_title": {"type": "string"}},
}

TICKS_ASK = """Code has drawn its candidate tick marks on this figure's frame: magenta lines numbered 1, 2, 3 … below
the bottom edge (x axis), green lines numbered 101, 102 … inside the left edge (y axis), and, if the figure has a
second y axis on the right, orange lines numbered 201, 202 … inside the right edge. Some candidates are real tick
marks with a printed number beside them; others are not ticks (for example a curve touching the frame, or a minor
tick without a number). For an axis the figure does not have, give an empty list, false, 1 and an empty title.

For each axis, list the candidates that sit at a tick mark with a printed number, and the number printed there, as
the axis shows it (for a label like 10⁻² give 0.01). Leave out candidates that are not at a numbered tick. Say whether
the axis is logarithmic. If the axis shows a multiplier (such as "×10³" at its end), give it; otherwise 1. Give each
axis's title as printed."""


def read_ticks(client: ReaderClient, marks_png: Path, paper: str, profile: str, note: str = "") -> tuple[dict, object]:
    return _ask(client, [image(marks_png), {"type": "text", "text": TICKS_ASK}], TICKS_SCHEMA, paper, profile,
                f"read_ticks {note}".strip())


CURVES_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["curves"],
    "properties": {"curves": {"type": "array", "items": {
        "type": "object", "additionalProperties": False, "required": ["name", "rgb", "style", "seen"],
        "properties": {"name": {"type": "string"},
                       "rgb": {"type": "array", "items": {"type": "integer"}},
                       "style": {"type": "string", "enum": ["solid", "dashed", "dotted", "dash-dot"]},
                       "seen": {"type": "boolean"}}}}},
}


def describe_curves(client: ReaderClient, png: Path, curves: list, paper: str, profile: str,
                    note: str = "") -> tuple[dict, object]:
    """`curves`: [{"name", "line"}] as the request names them. Returns each one's approximate RGB colour and style."""
    ask = ("For each of these curves in the figure, give its colour as an approximate RGB triple (0-255), its line "
           "style, and whether you can see it at all:\n" + "\n".join(f"- {c['name']}: {c['line']}" for c in curves))
    return _ask(client, [image(png), {"type": "text", "text": ask}], CURVES_SCHEMA, paper, profile,
                f"describe_curves {note}".strip())


def apply_ticks(answer: Mapping, candidates: Mapping) -> tuple[list, list, list, list]:
    """The Figure Reader's (mark, value) pairs turned into code's positions and values (multipliers applied). A mark
    number that is not a candidate is dropped."""
    xs, xv, ys, yv = [], [], [], []
    for p in answer["x"]:
        i = p["mark"] - 1
        if 0 <= i < len(candidates["x"]):
            xs.append(candidates["x"][i])
            xv.append(p["value"] * answer.get("x_multiplier", 1) or p["value"])
    for p in answer["y"]:
        i = p["mark"] - 101
        if 0 <= i < len(candidates["y"]):
            ys.append(candidates["y"][i])
            yv.append(p["value"] * answer.get("y_multiplier", 1) or p["value"])
    return xs, xv, ys, yv


def apply_right(answer: Mapping, candidates: list) -> tuple[list, list]:
    ys, yv = [], []
    for p in answer.get("y2", []):
        i = p["mark"] - 201
        if 0 <= i < len(candidates):
            ys.append(candidates[i])
            yv.append(p["value"] * answer.get("y2_multiplier", 1) or p["value"])
    return ys, yv


LOCATE_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["figures"],
    "properties": {"figures": {"type": "array", "items": {
        "type": "object", "additionalProperties": False,
        "required": ["figure", "panel", "kind", "box", "x_quantity", "y_quantity"],
        "properties": {"figure": {"type": "integer"}, "panel": {"anyOf": [{"type": "string"}, {"type": "null"}]},
                       "kind": {"type": "string", "enum": ["data_plot", "velocity_trace", "micrograph", "schematic",
                                                           "other"]},
                       "box": {"type": "array", "items": {"type": "number"}},
                       "x_quantity": {"type": "string"}, "y_quantity": {"type": "string"}}}}},
}

LOCATE_ASK = """List every figure panel on this page that has axes. For each: the figure number from its caption, the
panel letter if it has one (else null), its kind (data_plot: markers or lines of a quantity against another;
velocity_trace: velocity against time; or micrograph, schematic, other), its box as fractions of the page width and
height [left, top, right, bottom] including its tick labels and axis titles, and the quantity on each axis as its
title says. Panels without axes (micrographs, photographs, schematics) may be listed with kind only."""


def locate(client: ReaderClient, page_png: Path, paper: str, profile: str, note: str = "") -> tuple[dict, object]:
    return _ask(client, [image(page_png), {"type": "text", "text": LOCATE_ASK}], LOCATE_SCHEMA, paper, profile,
                f"locate {note}".strip())


MARKERS_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["series"],
    "properties": {"series": {"type": "array", "items": {
        "type": "object", "additionalProperties": False,
        "required": ["name", "axis", "marker", "markers", "labels", "uncircled_markers"],
        "properties": {"name": {"type": "string"}, "axis": {"type": "string", "enum": ["left", "right"]},
                       "marker": {"type": "string"},
                       "markers": {"type": "array", "items": {"type": "integer"}},
                       "labels": {"type": "array", "items": {
                           "type": "object", "additionalProperties": False, "required": ["number", "label"],
                           "properties": {"number": {"type": "integer"}, "label": {"type": "string"}}}},
                       "uncircled_markers": {"type": "integer"}}}}},
}

MARKERS_ASK = """Code has circled and numbered in green every compact blob it found inside this plot's frame. Some are
data markers; others are not (a legend symbol, a letter, a blob where lines cross).

For each data series in the plot (its name from the legend, or a short description if it has none): which y axis it
belongs to (left, or right for a second axis), what its marker looks like, the numbers of the circled blobs that are
its data markers (not its legend symbol), any label printed next to a marker (for example a sample name or "0.58 µs"),
given with that marker's number, and how many of its data markers code did not circle. Leave out numbers that are not
data markers."""


def identify_markers(client: ReaderClient, numbered_png: Path, paper: str, profile: str,
                     note: str = "") -> tuple[dict, object]:
    return _ask(client, [image(numbered_png), {"type": "text", "text": MARKERS_ASK}], MARKERS_SCHEMA, paper, profile,
                f"identify_markers {note}".strip())
