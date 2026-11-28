"""Where a paper's figures are (Stage A, A9; the method used on the development papers, moved here unchanged from
the development script): each page with a figure caption is rendered at `PAGE_DPI`, the Figure Reader names each
figure on it, its panel, its kind and its box (`reader_model.locate`), and code keeps the data plots and velocity
traces, each box widened by `MARGIN` of the page. Nothing is measured here."""
from __future__ import annotations

import json
from pathlib import Path

from hypocurate.reader.client import ReaderClient
from hypocurate.reader.figures import plots as L
from hypocurate.reader.figures import reader_model as M

PAGE_DPI = 100
MARGIN = (0.02, 0.015)          # added to each side of the Figure Reader's box (share of the page: x, y)
KINDS = ("data_plot", "velocity_trace")


def locate_figures(pdf: Path, paper: str, profile: str, client: ReaderClient, scratch: Path) -> tuple[list, float]:
    """[{figure, panel, kind, box, x_quantity, y_quantity, page, bbox_pt, name}], cost. `bbox_pt` in PDF points."""
    pages_dir = scratch / f"{paper}_pages"
    pages_dir.mkdir(parents=True, exist_ok=True)
    L.worker("pages", str(pdf), str(PAGE_DPI), str(pages_dir))
    found, cost = [], 0.0
    for pg in json.loads((pages_dir / "pages.json").read_text()):
        ans, r = M.locate(client, Path(pg["png"]), paper, profile, note=f"p{pg['page']}")
        cost += float(r.cost)
        for f in ans["figures"]:
            if f["kind"] not in KINDS or len(f["box"]) != 4:
                continue
            left, top, right, bottom = f["box"]
            mx, my = MARGIN
            box = [max(0.0, left - mx) * pg["width"], max(0.0, top - my) * pg["height"],
                   min(1.0, right + mx) * pg["width"], min(1.0, bottom + my) * pg["height"]]
            found.append({**f, "page": pg["page"], "bbox_pt": box,
                          "name": f"{paper}_fig{f['figure']}{f['panel'] or ''}"})
    return found, cost
