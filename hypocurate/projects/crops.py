"""The figure crop in the Records side panel (Stage B merge 2, step 5; owner, 2026-12-01: signed-in visitors only).

A figure value names its figure (`raw["figure"]`, e.g. "Paper1_fig9"). Where that figure sits on its page comes from:
- a live reading: its own locator's positions, stored with the reading (`paper_info["site_figure_boxes"]`);
- a stored (imported) reading: `data/papers/spall/figure_boxes.json`, the frozen locator's positions from the stored
  rounds, copied unchanged (owner, 2026-12-01); its SHA-256 is pinned here and checked before it is used.
The crop is cut on request from the paper's PDF (an example's file under data/papers/, or an upload's stored PDF) at
CROP_DPI, at most CROP_MAX_PIXELS. It is an image for the visitor; it is never sent to a model.
"""
from __future__ import annotations

import hashlib
import json
from functools import lru_cache
from pathlib import Path

from sqlalchemy import Engine, text

REPO = Path(__file__).resolve().parents[2]
FIGURE_BOXES = REPO / "data/papers/spall/figure_boxes.json"
FIGURE_BOXES_SHA256 = "37e40360dffef18261a35f08285eb747956d4d7abe1f74c4b89c07bc03388b02"
CROP_DPI = 150
CROP_MAX_PIXELS = 4_000_000


class BoxesChanged(Exception):
    """The positions file is not the pinned one."""


@lru_cache(maxsize=1)
def stored_boxes() -> dict[str, dict]:
    data = FIGURE_BOXES.read_bytes()
    if hashlib.sha256(data).hexdigest() != FIGURE_BOXES_SHA256:
        raise BoxesChanged(f"{FIGURE_BOXES.name} is not the pinned file")
    return {f["name"]: f for paper in json.loads(data)["papers"].values() for f in paper["figures"]}


def box_for(figure: str | None, live_boxes: list | None) -> dict | None:
    """{"page", "bbox_pt"} for a figure name, from the live reading's own positions or the stored file."""
    if not figure:
        return None
    if live_boxes is not None:
        found = next((b for b in live_boxes if b.get("name") == figure), None)
    else:
        found = stored_boxes().get(figure)
    if not found or not found.get("bbox_pt") or len(found["bbox_pt"]) != 4 or not found.get("page"):
        return None
    return {"page": int(found["page"]), "bbox_pt": [float(x) for x in found["bbox_pt"]]}


def _value(engine: Engine, project_id: int, value_id: int):
    with engine.connect() as c:
        return c.execute(text(
            "SELECT v.raw, r.kind, r.paper_info -> 'site_figure_boxes' AS boxes, pp.data_file, u.pdf "
            "FROM reader_value v JOIN reader_record rr ON rr.id = v.record_id JOIN reading r ON r.id = rr.reading_id "
            "JOIN project_paper pp ON pp.id = r.project_paper_id LEFT JOIN uploaded_pdf u ON u.id = pp.uploaded_pdf_id "
            "WHERE v.id = :v AND pp.project_id = :p"), dict(v=value_id, p=project_id)).one_or_none()


def available(engine: Engine, project_id: int, value_id: int) -> bool:
    row = _value(engine, project_id, value_id)
    return row is not None and box_for(row.raw.get("figure"), row.boxes if row.kind != "imported" else None) is not None


def render(pdf: bytes, page: int, bbox_pt: list[float], dpi: int = CROP_DPI) -> bytes:
    import pymupdf
    doc = pymupdf.open(stream=pdf, filetype="pdf")
    try:
        if not 1 <= page <= doc.page_count:
            raise ValueError("no such page")
        pg = doc[page - 1]
        rect = pymupdf.Rect(*bbox_pt) & pg.rect
        if rect.is_empty:
            raise ValueError("the box is outside the page")
        scale = dpi / 72
        while rect.width * scale * rect.height * scale > CROP_MAX_PIXELS:
            scale *= 0.8
        return pg.get_pixmap(clip=rect, matrix=pymupdf.Matrix(scale, scale)).tobytes("png")
    finally:
        doc.close()


def crop(engine: Engine, project_id: int, value_id: int) -> bytes | None:
    """The PNG of the figure the value was read from, or None when there is no box for it."""
    row = _value(engine, project_id, value_id)
    if row is None:
        return None
    box = box_for(row.raw.get("figure"), row.boxes if row.kind != "imported" else None)
    if box is None:
        return None
    pdf = (REPO / row.data_file).read_bytes() if row.data_file else bytes(row.pdf)
    return render(pdf, box["page"], box["bbox_pt"])
