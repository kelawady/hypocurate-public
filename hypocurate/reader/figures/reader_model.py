"""The Figure Reader's model calls (Stage A, A9; CLAUDE.md rule 2): it reads what code is bad at, from images code
made, and never supplies a measured value. Each call is one request through the Stage A ledger (`purpose
figure_reader`), with a strict output schema, to `FIGURE_MODEL` (Opus, owner 2026-11-27).

- `read_ticks`: which of code's numbered candidate marks are tick marks, and the value each carries; whether an axis
  is logarithmic; a multiplier written at the end of an axis.
- `describe_curves`: each curve's approximate colour and line style, for curves the request names.

- `describe_traces`: each velocity trace's label, colour, style, whether it is the paper's own, an anchor point on it,
  and the Figure Reader's own reading of it by eye (a cross-check and a separate fallback, never merged with code's).
- `inspect_traces`: code's measurement of each trace drawn over the faded figure; the verdict can only veto it.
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
    return {"type": "array", "items": {"type": "object", "additionalProperties": False,
                                       "required": ["mark", "value", "position"],
                                       "properties": {"mark": {"anyOf": [{"type": "integer"}, {"type": "null"}]},
                                                      "value": {"type": "number"},
                                                      "position": {"type": "number"}}}}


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

For each axis, list every printed tick label: the number printed (as the axis shows it; for a label like 10⁻² give
0.01), the candidate mark it sits on (its number, or null if no candidate is at it), and where the tick is, as a
fraction of the image's width (x axis) or height (y axes, measured from the top). Leave out candidates that are not at a numbered tick. Say whether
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


def apply_snapped(answer: Mapping, candidates: Mapping, width: int, height: int) -> dict:
    """{axis: (positions, values)}: each printed label's tick, checked against code's candidates by `pixels.snap`
    (multipliers applied): a tick mark, or, when none is near, the centre of the printed label that code found (labels
    are centred on their ticks). A label that snaps to neither is dropped."""
    from hypocurate.reader.figures import pixels as X

    out = {}
    for axis, base, extent in (("x", 1, width), ("y", 101, height), ("y2", 201, height)):
        ps, vs = [], []
        mult = answer.get(f"{axis}_multiplier", 1) or 1
        for p in answer.get(axis, []):
            # the marks were drawn on a twice-enlarged image, but positions are fractions: scale to this image
            pos = p["position"] * extent
            mark = None if p.get("mark") is None else p["mark"] - base
            at = X.snap(pos, candidates.get(axis, []), mark, extent)
            if at is None:  # no tick mark near the label: the centre of the printed label, found by code
                at = X.snap(pos, candidates.get(f"{axis}_labels", []), None, extent)
            if at is not None:
                ps.append(at)
                vs.append(p["value"] * mult)
        out[axis] = (ps, vs)
    return out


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
        "required": ["name", "from_this_paper", "axis", "marker", "markers", "labels", "uncircled_markers"],
        "properties": {"name": {"type": "string"}, "from_this_paper": {"type": "boolean"},
                       "axis": {"type": "string", "enum": ["left", "right"]},
                       "marker": {"type": "string"},
                       "markers": {"type": "array", "items": {"type": "integer"}},
                       "labels": {"type": "array", "items": {
                           "type": "object", "additionalProperties": False, "required": ["number", "label"],
                           "properties": {"number": {"type": "integer"}, "label": {"type": "string"}}}},
                       "uncircled_markers": {"type": "integer"}}}}},
}

MARKERS_ASK = """Code has circled and numbered in green every compact blob it found inside this plot's frame. Some are
data markers; others are not (a legend symbol, a letter, a blob where lines cross).

For each data series in the plot (its name from the legend, or a short description if it has none): whether it is
this paper's own data (false when the legend or caption credits it to other work, such as "Chen et al." or a
reference number), which y axis it
belongs to (left, or right for a second axis), what its marker looks like, the numbers of the circled blobs that are
its data markers (not its legend symbol), any label printed next to a marker (for example a sample name or "0.58 µs"),
given with that marker's number, and how many of its data markers code did not circle. Leave out numbers that are not
data markers."""


def identify_markers(client: ReaderClient, numbered_png: Path, paper: str, profile: str, note: str = "",
                     paper_head: str = "") -> tuple[dict, object]:
    """`paper_head`: the first lines of the paper's first page (its title and authors), so that a series credited to
    the paper's own authors is not taken for other work."""
    head = (f"The figure is from the paper whose first page begins:\n{paper_head}\n\n" if paper_head else "")
    return _ask(client, [image(numbered_png), {"type": "text", "text": head + MARKERS_ASK}], MARKERS_SCHEMA, paper,
                profile, f"identify_markers {note}".strip())


TRACES_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["label_quantity", "traces"],
    "properties": {
        "label_quantity": {"type": "string"},
        "traces": {"type": "array", "items": {
            "type": "object", "additionalProperties": False,
            "required": ["label", "rgb", "style", "from_this_paper", "visible", "anchor"],
            "properties": {"label": {"type": "string"}, "rgb": {"type": "array", "items": {"type": "integer"}},
                           "style": {"type": "string", "enum": ["solid", "dashed", "dotted", "dash-dot"]},
                           "from_this_paper": {"type": "boolean"}, "visible": {"type": "boolean"},
                           "anchor": {"anyOf": [{"type": "null"}, {
                               "type": "object", "additionalProperties": False, "required": ["x", "y"],
                               "properties": {"x": {"type": "number"}, "y": {"type": "number"}}}]},
                           "by_eye": {"anyOf": [{"type": "null"}, {
                               "type": "object", "additionalProperties": False,
                               "required": ["peak", "t_peak", "minimum", "t_minimum"],
                               "properties": {k: {"type": "number"}
                                              for k in ("peak", "t_peak", "minimum", "t_minimum")}}]}}}}},
}

TRACES_ASK = """This figure shows velocity traces (velocity against time). For each trace: its label as printed (in the
legend or next to the trace: a shot or sample name, or a number such as an impact velocity or a temperature), its
colour as an approximate RGB triple (0-255), its line style, whether it is this paper's own data, and whether you can
see it. Then say what the labels state, as a quantity with its unit (for example "impact velocity, m/s"; use the
caption if it says), or "sample name" if they are names.

For each trace also give an anchor: one point that lies on that trace's own ink where it is clearly apart from every
other trace (not where traces overlap or cross), as fractions of the image's width and height measured from its top
left corner (x to the right, y downwards, each 0 to 1). Give null if there is no such point.

Finally, read each trace by eye: the level it holds before its first clear dip (its peak or plateau), the lowest point
of that first dip, and the time of each, as numbers on the axes' printed scales (before any multiplier written at the
end of an axis). Give null if the trace has no clear dip or you cannot read it."""


def describe_traces(client: ReaderClient, png: Path, paper: str, profile: str, caption: str = "", note: str = "",
                    paper_head: str = "") -> tuple[dict, object]:
    head = (f"The figure is from the paper whose first page begins:\n{paper_head}\n\n" if paper_head else "")
    cap = f"Its caption: {caption}\n\n" if caption else ""
    return _ask(client, [image(png), {"type": "text", "text": head + cap + TRACES_ASK}], TRACES_SCHEMA, paper,
                profile, f"describe_traces {note}".strip())


INSPECT_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["overlays"],
    "properties": {"overlays": {"type": "array", "items": {
        "type": "object", "additionalProperties": False, "required": ["image", "follows", "problem"],
        "properties": {"image": {"type": "integer"}, "follows": {"type": "boolean"}, "problem": {"type": "string"}}}}},
}

INSPECT_ASK = """Each numbered image is the same figure, faded, with code's tracing of one trace drawn over it as a thin
magenta line; the trace it should follow is named above each image. For each image say whether the magenta line
follows that trace everywhere it is drawn: false if any part of it runs along another trace, the legend, text, an axis
or a grid line, or jumps between traces; give the problem in a few words (or "" when it follows). Judge only where the
line goes; a line that covers only part of the trace can still follow it."""


def inspect_traces(client: ReaderClient, overlays: list, paper: str, profile: str, note: str = "") -> tuple[dict, object]:
    """`overlays`: [(trace label, overlay png)], numbered from 1 in that order."""
    content: list = []
    for i, (label, png) in enumerate(overlays, 1):
        content += [{"type": "text", "text": f"Image {i}: the trace {label!r}"}, image(png)]
    content.append({"type": "text", "text": INSPECT_ASK})
    return _ask(client, content, INSPECT_SCHEMA, paper, profile, f"inspect_traces {note}".strip())
