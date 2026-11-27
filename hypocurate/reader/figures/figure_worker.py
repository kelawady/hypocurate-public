"""The figure tool's image worker (Stage A, A9). Runs in the parse environment (pymupdf, Pillow, numpy), never imported
by the package; the trusted caller gives it paths and JSON, and it writes images and arrays under a scratch directory.

    <parse python> -I figure_worker.py array <png> <out.npy>
    <parse python> -I figure_worker.py crop <pdf> <page> <x0,y0,x1,y1 in PDF points> <dpi> <out.png> <out.npy>
    <parse python> -I figure_worker.py marks <png> <marks.json> <out.png>
    <parse python> -I figure_worker.py overlay <png> <points.json> <out.png>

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
    big.save(out)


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


if __name__ == "__main__":
    cmd, args = sys.argv[1], sys.argv[2:]
    {"array": array, "crop": crop, "marks": marks, "overlay": overlay}[cmd](*args)
