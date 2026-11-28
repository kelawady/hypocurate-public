"""Version 2: the Figure Reader reads a figure by eye when code cannot calibrate it (owner, 2026-11-28; CLAUDE.md rule 2,
Figure Reader version 2: "A figure that code cannot calibrate is read by the Figure Reader alone, with the label
'by eye'"). One request per figure through the Stage A ledger (`purpose figure_reader`), with Stage A's model, effort,
system text and strict-schema request (`figures.reader_model._ask`, unchanged).

The Figure Reader is shown one crop that trusted code cut from the paper, with its caption, and asked for what the
figure prints and shows: the axis titles and any multiplier, and for each velocity trace (or each data series) its
label and values read by eye. It is never told the claim, its direction, the plan or any other value. Code converts the
values to the profile's units and labels every one `by eye`.
"""
from __future__ import annotations

from pathlib import Path

from hypocurate.reader.client import ReaderClient
from hypocurate.reader.figures import reader_model as M

_NUM = {"type": "number"}
_NULLNUM = {"anyOf": [{"type": "number"}, {"type": "null"}]}
_STR = {"type": "string"}

TRACES_SCHEMA = {
    "type": "object", "additionalProperties": False,
    "required": ["x_title", "y_title", "x_multiplier", "y_multiplier", "label_quantity", "traces"],
    "properties": {
        "x_title": _STR, "y_title": _STR, "x_multiplier": _NUM, "y_multiplier": _NUM, "label_quantity": _STR,
        "traces": {"type": "array", "items": {
            "type": "object", "additionalProperties": False,
            "required": ["label", "from_this_paper", "peak", "t_peak", "minimum", "t_minimum", "recovers"],
            "properties": {"label": _STR, "from_this_paper": {"type": "boolean"}, "peak": _NULLNUM,
                           "t_peak": _NULLNUM, "minimum": _NULLNUM, "t_minimum": _NULLNUM,
                           "recovers": {"type": "boolean"}}}}}}

TRACES_ASK = """This figure shows free-surface velocity traces (velocity against time). Read it by eye.

- The axis titles as printed (with their units), and any multiplier printed with an axis (for example "×10^3"); 1 if
  none.
- What the trace labels state, if they all state one quantity (for example "impact velocity"), else "".
- For each trace: its label as printed; whether it is this paper's own measurement (false for a trace the legend or
  caption marks as from another work, a simulation or a model); the first peak of the velocity and its time; the
  first minimum after the peak (the pullback minimum) and its time; and whether the velocity goes up again after that
  minimum. Read the numbers on the axes' own scales, before any multiplier. Leave a number empty (null) when the trace
  does not show it."""

PLOT_SCHEMA = {
    "type": "object", "additionalProperties": False,
    "required": ["x_title", "y_title", "y2_title", "x_multiplier", "y_multiplier", "y2_multiplier", "x_log", "y_log",
                 "series"],
    "properties": {
        "x_title": _STR, "y_title": _STR, "y2_title": _STR, "x_multiplier": _NUM, "y_multiplier": _NUM,
        "y2_multiplier": _NUM, "x_log": {"type": "boolean"}, "y_log": {"type": "boolean"},
        "series": {"type": "array", "items": {
            "type": "object", "additionalProperties": False, "required": ["name", "from_this_paper", "axis", "points"],
            "properties": {"name": _STR, "from_this_paper": {"type": "boolean"},
                           "axis": {"type": "string", "enum": ["left", "right"]},
                           "points": {"type": "array", "items": {
                               "type": "object", "additionalProperties": False, "required": ["x", "y", "label"],
                               "properties": {"x": _NUM, "y": _NUM,
                                              "label": {"anyOf": [{"type": "string"}, {"type": "null"}]}}}}}}}}}

PLOT_ASK = """This figure is a plot of data points. Read it by eye.

- The axis titles as printed (with their units; "" for a right axis the plot does not have), any multiplier printed
  with an axis (1 if none), and whether each axis is logarithmic.
- For each data series (each marker style in the legend): its name as the legend prints it; whether it is this paper's
  own data (false for data the legend or caption marks as from another work, a simulation or a model); which axis its
  values are read on; and every marker: its x and y values read on the axes' own scales (before any multiplier), and
  the label printed next to it, if any. Do not draw fitted lines or curves as points."""


def _content(png: Path, ask: str, caption: str, paper_head: str) -> list:
    head = f"The figure is from the paper whose first page begins:\n{paper_head}\n\n" if paper_head else ""
    cap = f"Its caption: {caption}\n\n" if caption else ""
    return [M.image(png), {"type": "text", "text": head + cap + ask}]


def read_traces(client: ReaderClient, png: Path, paper: str, profile: str, caption: str = "", note: str = "",
                paper_head: str = "") -> tuple[dict, object]:
    return M._ask(client, _content(png, TRACES_ASK, caption, paper_head), TRACES_SCHEMA, paper, profile,
                  f"v2 traces_by_eye {note}".strip())


def read_plot(client: ReaderClient, png: Path, paper: str, profile: str, caption: str = "", note: str = "",
              paper_head: str = "") -> tuple[dict, object]:
    return M._ask(client, _content(png, PLOT_ASK, caption, paper_head), PLOT_SCHEMA, paper, profile,
                  f"v2 plot_by_eye {note}".strip())
