"""The figure tool's image worker (Stage A, A9). Runs in the parse environment (pymupdf, Pillow, numpy), never imported
by the package; the trusted caller gives it paths and JSON, and it writes images and arrays under a scratch directory.

    <parse python> -I figure_worker.py array <png> <out.npy>
    <parse python> -I figure_worker.py crop <pdf> <page> <x0,y0,x1,y1 in PDF points> <dpi> <out.png> <out.npy>
    <parse python> -I figure_worker.py marks <png> <marks.json> <out.png>
    <parse python> -I figure_worker.py overlay <png> <points.json> <out.png>
    <parse python> -I figure_worker.py figures <pdf> <out.json>
    <parse python> -I figure_worker.py numbered <png> <points.json> <out.png>
    <parse python> -I figure_worker.py pages <pdf> <dpi> <out_dir>   (each page with a figure caption, as PNG; JSON list)
    <parse python> -I figure_worker.py faded <png> <points.json> <out.png>   (one trace over the faded figure)

`marks.json`: {"x": [col, ...], "y": [row, ...], "frame": [x0, x1, y0, y1]}: code's tick candidates, drawn as numbered
markers (x candidates numbered from 1 below the frame, y candidates from 101 left of it) so the Figure Reader can say
which are ticks and what value each carries. `points.json`: {"curves": {name: [[col, row], ...]}, "colours": {name:
[r, g, b]}}: code's measurement drawn over the figure, for the Figure Reader's inspection (it can only veto).
"""
import json
import sys


def _load(path):
    import numpy as np
    from PIL import Image

    return np.asarray(Image.open(path).convert("RGB"))


def array(png, out):
    import numpy as np

    np.save(out, _load(png))


def crop(pdf, page, box, dpi, out_png, out_npy):
    import numpy as np
    import pymupdf

    doc = pymupdf.open(pdf)
    x0, y0, x1, y1 = [float(v) for v in box.split(",")]
    pix = doc[int(page) - 1].get_pixmap(clip=pymupdf.Rect(x0, y0, x1, y1), dpi=int(dpi))
    pix.save(out_png)
    np.save(out_npy, _load(out_png))


def _font(size):
    from PIL import ImageFont

    try:
        return ImageFont.load_default(size=size)
    except TypeError:  # an older Pillow
        return ImageFont.load_default()


def _label(d, xy, text, colour, font):
    box = d.textbbox(xy, text, font=font)
    d.rectangle([box[0] - 2, box[1] - 1, box[2] + 2, box[3] + 1], fill=(255, 255, 255), outline=colour)
    d.text(xy, text, fill=colour, font=font)


def marks(png, marks_json, out):
    from PIL import Image, ImageDraw

    m = json.load(open(marks_json))
    im = Image.open(png).convert("RGB")
    big = im.resize((im.width * 2, im.height * 2))
    d = ImageDraw.Draw(big)
    font = _font(22)
    x0, x1, y0, y1 = [2 * v for v in m["frame"]]
    for i, c in enumerate(m["x"], 1):  # x candidates: a magenta line down from the frame, the number staggered below
        c2 = 2 * c
        drop = 40 + 32 * ((i - 1) % 3)
        d.line([(c2, y1 + 2), (c2, y1 + drop)], fill=(255, 0, 255), width=2)
        _label(d, (c2 - 10, y1 + drop + 2), str(i), (200, 0, 200), font)
    for i, r in enumerate(m["y"], 101):  # y candidates: a green line into the frame, the number inside it
        r2 = 2 * r
        reach = 40 + 60 * ((i - 101) % 2)
        d.line([(x0 + 2, r2), (x0 + reach, r2)], fill=(0, 160, 0), width=2)
        _label(d, (x0 + reach + 4, r2 - 12), str(i), (0, 130, 0), font)
    for i, r in enumerate(m.get("y2", []), 201):  # a right-hand y axis: an orange line into the frame from the right
        r2 = 2 * r
        reach = 40 + 60 * ((i - 201) % 2)
        d.line([(x1 - 2, r2), (x1 - reach, r2)], fill=(230, 120, 0), width=2)
        _label(d, (x1 - reach - 52, r2 - 12), str(i), (200, 90, 0), font)
    big.save(out)


def numbered(png, points_json, out):
    """Code's candidate markers, each circled and numbered, for the Figure Reader to identify."""
    from PIL import Image, ImageDraw

    pts = json.load(open(points_json))["points"]
    im = Image.open(png).convert("RGB")
    d = ImageDraw.Draw(im)
    font = _font(max(14, im.width // 70))
    for i, (c, r) in enumerate(pts, 1):
        d.ellipse([c - 9, r - 9, c + 9, r + 9], outline=(0, 200, 0), width=2)
        _label(d, (c + 10, r - 22), str(i), (0, 140, 0), font)
    im.save(out)


def overlay(png, points_json, out):
    from PIL import Image, ImageDraw

    p = json.load(open(points_json))
    im = Image.open(png).convert("RGB")
    d = ImageDraw.Draw(im)
    for name, pts in p["curves"].items():
        colour = tuple(p.get("colours", {}).get(name, (0, 0, 0)))
        for c, r in pts:
            d.ellipse([c - 3, r - 3, c + 3, r + 3], outline=(0, 0, 0), fill=colour)
        if pts:
            d.text((pts[0][0] + 5, pts[0][1] - 14), name, fill=(0, 0, 0))
    im.save(out)


def faded(png, points_json, out):
    """Code's tracing of one trace (`{"points": [[col, row], ...]}`) as a thin magenta line over the figure faded to
    40%: consecutive points joined when they are at most 6 columns apart."""
    from PIL import Image, ImageDraw

    pts = json.load(open(points_json))["points"]
    im = Image.open(png).convert("RGB")
    im = Image.blend(im, Image.new("RGB", im.size, (255, 255, 255)), 0.6)
    d = ImageDraw.Draw(im)
    for (c0, r0), (c1, r1) in zip(pts, pts[1:]):
        if abs(c1 - c0) <= 6:
            d.line([(c0, r0), (c1, r1)], fill=(230, 0, 200), width=2)
        else:
            d.ellipse([c1 - 1, r1 - 1, c1 + 1, r1 + 1], fill=(230, 0, 200))
    im.save(out)


CAPTION = r"^\s*(FIG\.|Fig\.|Figure|FIGURE)\s*(\d+)"


def figures(pdf, out):
    """Where each figure is: for every caption ("Fig. N" at the start of a text block), the region above it holding
    images or vector drawings, in the caption's column, up to the previous text paragraph. Written as JSON:
    [{"page", "figure", "caption", "bbox": [x0, y0, x1, y1] in PDF points, "kind": "raster" | "vector" | "mixed",
    "n_images", "n_paths"}]. The first caption of a number is kept (later ones are mentions in the text)."""
    import re

    import pymupdf

    doc = pymupdf.open(pdf)
    found, seen = [], set()
    for pno, page in enumerate(doc, 1):
        width = page.rect.width
        blocks = page.get_text("dict")["blocks"]
        images = [pymupdf.Rect(b["bbox"]) for b in blocks if b["type"] == 1]
        images += [pymupdf.Rect(r) for r in (info["bbox"] for info in page.get_image_info()) if r]
        paths = [pymupdf.Rect(d["rect"]) for d in page.get_drawings() if d["rect"].width * d["rect"].height > 0
                 or d["rect"].width > 2 or d["rect"].height > 2]
        texts = [b for b in blocks if b["type"] == 0]
        for b in texts:
            text = " ".join(s["text"] for line in b["lines"] for s in line["spans"]).strip()
            m = re.match(CAPTION, text)
            if not m or m.group(2) in seen:
                continue
            cap = pymupdf.Rect(b["bbox"])
            # the caption's column: full width if the caption is wide, else its half of the page
            if cap.width > 0.6 * width:
                col0, col1 = 0, width
            else:
                col0, col1 = (0, width / 2 + 10) if cap.x0 < width / 2 - 10 else (width / 2 - 10, width)
            above = [r for r in images + paths if r.y1 <= cap.y0 + 2 and r.x0 >= col0 - 5 and r.x1 <= col1 + 5
                     and cap.y0 - r.y1 < 400]
            if not above:
                continue
            # stop at the nearest prose block above the caption (a long text block of the same column)
            prose = [pymupdf.Rect(t["bbox"]) for t in texts
                     if pymupdf.Rect(t["bbox"]).y1 <= cap.y0 and pymupdf.Rect(t["bbox"]).x0 >= col0 - 5
                     and pymupdf.Rect(t["bbox"]).x1 <= col1 + 5 and len(t["lines"]) >= 4
                     and pymupdf.Rect(t["bbox"]).width > 0.8 * (col1 - col0) * 0.7]
            # ... or at another caption above it in the same column (stacked figures)
            caps_above = [pymupdf.Rect(t["bbox"]).y1 for t in texts
                          if re.match(CAPTION, " ".join(sp["text"] for ln in t["lines"] for sp in ln["spans"]).strip())
                          and pymupdf.Rect(t["bbox"]).y1 <= cap.y0 - 5 and pymupdf.Rect(t["bbox"]).x0 >= col0 - 5
                          and pymupdf.Rect(t["bbox"]).x1 <= col1 + 5]
            ceiling = max([r.y1 for r in prose] + caps_above, default=0)
            region = [r for r in above if r.y0 >= ceiling - 2]
            if not region:
                continue
            box = region[0]
            for r in region[1:]:
                box |= r
            box = pymupdf.Rect(max(box.x0 - 12, 0), max(box.y0 - 8, 0), min(box.x1 + 8, width), cap.y0)
            n_img = sum(1 for r in images if r.intersects(box))
            n_path = sum(1 for r in paths if r.intersects(box))
            kind = "raster" if n_path < 20 else ("vector" if n_img == 0 else "mixed")
            seen.add(m.group(2))
            found.append({"page": pno, "figure": int(m.group(2)), "caption": text[:300], "bbox": [round(v, 1) for v in box],
                          "kind": kind, "n_images": n_img, "n_paths": n_path})
    with open(out, "w") as f:
        json.dump(found, f, indent=1)


def pages(pdf, dpi, out_dir):
    """Each page whose text holds a figure caption, rendered as `page_<n>.png`; `pages.json` lists them with the
    page size in PDF points."""
    import os
    import re

    import pymupdf

    doc = pymupdf.open(pdf)
    listed = []
    for pno, page in enumerate(doc, 1):
        if not re.search(r"(?m)^\s*(FIG\.|Fig\.|Figure|FIGURE)\s*\d+", page.get_text()):
            continue
        path = os.path.join(out_dir, f"page_{pno}.png")
        page.get_pixmap(dpi=int(dpi)).save(path)
        listed.append({"page": pno, "png": path, "width": page.rect.width, "height": page.rect.height})
    with open(os.path.join(out_dir, "pages.json"), "w") as f:
        json.dump(listed, f, indent=1)


if __name__ == "__main__":
    cmd, args = sys.argv[1], sys.argv[2:]
    {"array": array, "crop": crop, "marks": marks, "overlay": overlay, "figures": figures, "pages": pages, "numbered": numbered,
     "faded": faded}[cmd](*args)
