"""One paper read by reader version 2 on the site, stage by stage (merge 2 plan, sections 0 and 4).

The order and every call are the outside runner's (`~/hc-work/spall/scripts/v2_round.py`, which produced the stored
readings), for one paper:

1. the first text reading (`reader/v2/read.read`, profile v2.1);
2. the second, independent text reading, and the two combined (`combined_result`), saved as the runner saves it;
3. Stage A's formula pass on the saved combined reading (`reader/agent.formula_pass`, profile v1, as frozen);
4. the figures: located by Stage A's frozen locator (`reader/figures/locate.locate_figures`) unless a saved location
   list is given, then read one figure at a time with version 2's figure pass (`reader/v2/figure_pass.read_figures`);
5. assembly at no cost (`reader/v2/records`), exactly as the outside runner assembles.

Each stage's output is written to `work` and read back, as the outside runner does between its parts, so the frozen
functions receive what they received there. Two differences from the outside runner, neither of which changes a
record (the replay report shows it):

- the outside runner reads every paper's text, then every paper's formulas, then every paper's figures; here one
  paper goes through all five stages;
- when neither text reading is usable, the outside runner still read the paper's figures and then discarded them at
  assembly; here the reading ends after stage 2, with no records, and no figure request is sent.

A fresh reading locates the figures and reads every trace again; the outside runner reused saved locations and saved
trace readings (`located`, `saved_traces`, kept here for the replay proof only).

`on_event(kind, stage, detail)` is the site's own progress record: it is called between the frozen calls, never from
inside them, with counts, stage numbers and figure names only (and, for a figure none of whose readings worked, the
frozen figure code's own short reason, which names the step that failed, never a value).

A refusal by the client (a stop asked, or a cap in step 6) must end the reading. Version 2's figure pass records any
error inside a figure as a failed figure and goes on, except one whose class is named BudgetExceeded; so the client
keeps its refusal (`client.refusal`) and the runner raises it again after each figure (owner, 2026-12-01, found in
step 5). The figure pass itself is unchanged.
"""
from __future__ import annotations

import json
import subprocess
from decimal import Decimal
from pathlib import Path
from typing import Callable

from hypocurate import profiles as P
from hypocurate.reader import agent as AG
from hypocurate.reader import read as RD
from hypocurate.reader import records as R
from hypocurate.reader.figures import locate as LOC
from hypocurate.reader.v2 import figure_pass as FP2
from hypocurate.reader.v2 import quotes as Q
from hypocurate.reader.v2 import read as RD2
from hypocurate.reader.v2 import records as V2
from hypocurate.reading import freeze as FZ

STAGES = {1: "First reading of text and tables",
          2: "Second, independent reading",
          3: "Formulas and assumed constants",
          4: "Reading the figures",
          5: "Combining the readings and labelling every value"}

Event = Callable[[str, "int | None", dict], None]
FIGURE_REASON_MAX = 160      # the frozen figure code's reason for a figure not read, as shown on the Reading screen


def figure_reason(error: str) -> str:
    """The frozen figure code's reason, with anything quoted and every number replaced, so no value read from the
    paper or the model's answer can reach an event: "ValueError: could not convert string to float: '…'"."""
    import re
    text = re.sub(r"'[^']*'|\"[^\"]*\"", "'…'", str(error))
    text = re.sub(r"[-+]?\d[\d.,eE+-]*", "#", text)
    return text[:FIGURE_REASON_MAX]


def _quiet(kind: str, stage: int | None, detail: dict) -> None:
    return None


def _count_values(reading: dict) -> int:
    return sum(len(r.get("values", [])) for r in reading.get("records", []))


class PdfUnreadable(Exception):
    """The paper's PDF cannot be read: it cannot be opened, or it has no pages. Raised before stage 1, so no request
    is sent (owner, 2026-12-03, after the second model's review of the upload's acceptance claim). Its words are
    shown on the Reading screen as they are: they hold no path or command."""


NOT_OPENED = "The PDF could not be opened."
NO_PAGES = "The PDF has no pages."


def read_paper(pdf: Path, paper_id: str, client, work: Path, *, on_event: Event = _quiet,
               located: list | None = None, saved_traces: Path | None = None) -> dict:
    """Read one paper; return {"outcome", "records" (the assembled v2_records dict, or None), "failures", "costs"}.
    Exceptions from the client (a refusal by a cap, a stop) propagate unchanged after the stage's own files are
    written; the caller ends the reading."""
    p2 = P.load(FZ.PROFILE)
    p1 = P.load(FZ.FORMULA_PROFILE)
    work.mkdir(parents=True, exist_ok=True)
    scratch = work / "scratch"
    scratch.mkdir(exist_ok=True)
    paper = RD.Paper(paper_id, pdf)
    try:
        pages = RD.pdf_text(paper)
    except subprocess.CalledProcessError:
        raise PdfUnreadable(NOT_OPENED) from None
    if not pages.get("pages") or pages.get("page_count") == 0:
        raise PdfUnreadable(NO_PAGES)
    costs: dict[str, str] = {}
    failures: list[dict] = []

    # 1 and 2: two text readings, combined (owner, 2026-11-28, decision 2 after round 1)
    (work / "readings").mkdir(exist_ok=True)
    on_event("stage_started", 1, {})
    first = RD2.read(paper, p2, client, page_text=pages)
    (work / "readings" / f"{paper_id}.first.json").write_text(json.dumps(first, ensure_ascii=False))
    on_event("stage_finished", 1, {"outcome": first["outcome"], "values": _count_values(first)})
    on_event("stage_started", 2, {})
    second = RD2.read(paper, p2, client, page_text=pages)
    (work / "readings" / f"{paper_id}.second.json").write_text(json.dumps(second, ensure_ascii=False))
    res = RD2.combined_result(first, second, p2, pages["pages"])
    RD2.save(res, work)
    costs["text"] = str(res["cost"])
    on_event("stage_finished", 2, {"outcome": second["outcome"], "values": _count_values(second),
                                   "combined": res.get("combined") if isinstance(res.get("combined"), dict) else None})

    base = json.loads((work / f"{paper_id}.v2_text.json").read_text())
    if base["outcome"] != "read":
        return {"outcome": base["outcome"], "records": None, "failures": failures, "costs": costs}

    # 3: Stage A's formula pass on the saved combined reading
    on_event("stage_started", 3, {})
    r = AG.formula_pass(paper, p1, client, base, page_text=pages)
    AG.save(r, work / "formulas")
    costs["formulas"] = str(r.cost)
    on_event("stage_finished", 3, {"outcome": r.outcome})

    # 4: the figures, one at a time
    on_event("stage_started", 4, {})
    figure_cost = Decimal(0)
    if located is None:
        located, locate_cost = LOC.locate_figures(paper.pdf, paper_id, p2["profile"], client, scratch)
        figure_cost += Decimal(str(locate_cost))
    on_event("figures_located", 4, {"figures": len(located)})
    readings: list = []
    for k, fig in enumerate(located, start=1):
        got, failed, cost = FP2.read_figures(paper.pdf, paper_id, p2, client, [fig], scratch,
                                             saved_traces=saved_traces, save_to=work / "figures" / paper_id)
        refusal = getattr(client, "refusal", None)
        if refusal is not None:              # swallowed inside the figure pass: raised again here
            raise refusal
        readings += got
        failures += [{"paper": paper_id, **f} for f in failed]
        figure_cost += Decimal(str(cost))
        detail = {"figure": fig["name"], "done": k, "of": len(located), "read": len(got)}
        if failed and not got:
            detail["reason"] = figure_reason(failed[0].get("error", ""))
        on_event("figure_finished", 4, detail)
    (work / "figures").mkdir(exist_ok=True)
    (work / "figures" / f"{paper_id}.readings.json").write_text(json.dumps(readings, default=str))
    costs["figures"] = str(figure_cost)
    on_event("stage_finished", 4, {"figures": len(located), "read": len(readings), "failed": len(failures)})

    # 5: assembly, at no cost (the outside runner's assembly, unchanged)
    on_event("stage_started", 5, {})
    text = json.loads((work / f"{paper_id}.v2_text.json").read_text())
    fpath = work / "formulas" / f"{paper_id}.text_and_formulas.json"
    recs = R.from_saved((json.loads(fpath.read_text()) if fpath.exists() else text)["records"])
    loc = Q.Located(R.PaperText(RD.pdf_text(RD.Paper(paper_id, pdf))["pages"]))
    rows = V2.base_raws(recs, text["v2"])
    rpath = work / "figures" / f"{paper_id}.readings.json"
    saved_readings = [tuple(x) for x in json.loads(rpath.read_text())] if rpath.exists() else []
    first_pass = V2.assemble_all(rows, p2, loc)
    items, counts = FP2.items_for(saved_readings, first_pass, p2)
    rows_f = V2.with_figures(rows, items)
    assumed = V2.assume_room_temperature(rows_f, text.get("paper") or {}, p2)
    final = V2.assemble_all(rows_f, p2, loc)
    boxes = [{k: f.get(k) for k in ("name", "page", "bbox_pt", "kind")} for f in located]
    result = {"paper_id": paper_id, "paper": text.get("paper"), "figures": counts, "profile": FZ.PROFILE,
              "assumed_room_temperature": assumed, "combined": text.get("combined"),
              "records": [x.as_dict() for x in final]}
    (work / f"{paper_id}.v2_records.json").write_text(json.dumps(result, indent=1, default=str))
    on_event("stage_finished", 5, {"records": len(final)})
    return {"outcome": "read", "records": result, "failures": failures, "costs": costs, "figure_boxes": boxes}
