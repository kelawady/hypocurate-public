"""The reader's PDF worker (Stage A). Runs in the parse environment (pymupdf), never imported by the package.

    <parse python> -I pdf_worker.py text <pdf>      ->  {"pages": [{"page": 1, "text": "..."}, ...], "sha256": "..."}

It reads one PDF given on the command line by the trusted caller and prints JSON on standard output. It needs only
the standard library and pymupdf, so it runs isolated (`-I`) without the hypocurate package on its path. The text is
pymupdf's plain text per page: it is used only to check that a quote occurs in the paper, never sent to a model in
the direct-PDF reading.
"""
import hashlib
import json
import sys


def text(path):
    import pymupdf

    data = open(path, "rb").read()
    doc = pymupdf.open(stream=data, filetype="pdf")
    pages = [{"page": i + 1, "text": page.get_text("text")} for i, page in enumerate(doc)]
    return {"pages": pages, "sha256": hashlib.sha256(data).hexdigest(), "page_count": doc.page_count}


if __name__ == "__main__":
    command, path = sys.argv[1], sys.argv[2]
    if command != "text":
        sys.exit(f"unknown command {command!r}")
    json.dump(text(path), sys.stdout, ensure_ascii=False)
