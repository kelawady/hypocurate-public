"""The reader's helper program, made at the start of every reading (owner, 2026-12-03).

The frozen reader starts a helper Python at one fixed path to open the paper and cut figure crops
(`reader/read.py`, PARSE_PYTHON_DEFAULT; `reader/figures/plots.py`, PARSE_PYTHON). Those files are inside reader
version 2's fingerprint and do not change. The image's Dockerfile makes that path as a link at build time, under /tmp;
on Render the worker's /tmp starts empty, so the link was not there and the first live re-read failed before any
request. The reading process therefore makes the path itself, at the start of every reading, before the paper is
opened and before any request:
- if nothing is there (or a link pointing nowhere), it makes a link to the Python the reading process runs on, which
  has the helper's packages from requirements.lock, under a name of its own, then renames it over the path in one
  step, so the path is never removed and two readings at once cannot find it missing;
- whatever is there must then start and import what the helper needs; a helper already there that does is left as
  it is;
- otherwise the reading fails before any request, with UNAVAILABLE: plain words, no path.
"""
from __future__ import annotations

import os
import subprocess
import sys
import threading

HELPER = "/tmp/hc-parse/venv/bin/python"      # the frozen reader's fixed path; a test checks it equals both of theirs
# The Python the reading process runs on: fixed here, never read from a setting (owner, 2026-12-03). The worker starts
# each reading as [sys.executable, "-m", "hypocurate.reading.child"] (reading/jobs.py, start_child), and render.yaml
# starts the worker as `python -m hypocurate.worker`, so in the image this is /usr/local/bin/python. Only tests change it.
TARGET = sys.executable
NEEDS = ("pymupdf", "PIL", "numpy")            # what the helper scripts import (pdf_worker.py, figure_worker.py)
CHECK_SECONDS = 120
UNAVAILABLE = ("The reader's helper program could not be started, so the paper was not read. No request was sent and "
               "nothing was spent.")


class HelperUnavailable(Exception):
    """The helper cannot be made or cannot import what it needs. Its words are shown as they are: no path."""


def ensure() -> str:
    """'present' (a working helper was already there) or 'made'; HelperUnavailable otherwise."""
    path = HELPER
    made = False
    try:
        if not os.path.exists(path):                          # nothing there, or a link pointing nowhere
            os.makedirs(os.path.dirname(path), exist_ok=True)
            # Made under a name of its own, then renamed over the path in one step: the path is never removed, so a
            # reading starting at the same moment never finds it missing (owner, 2026-12-03: two readings at once).
            new = f"{path}.{os.getpid()}.{threading.get_ident()}.new"
            if os.path.lexists(new):
                os.unlink(new)
            os.symlink(TARGET, new)
            os.replace(new, path)
            made = True
        done = subprocess.run([path, "-I", "-c", "import " + ", ".join(NEEDS)], capture_output=True,
                              timeout=CHECK_SECONDS)
    except (OSError, subprocess.SubprocessError):
        raise HelperUnavailable(UNAVAILABLE) from None
    if done.returncode != 0:
        raise HelperUnavailable(UNAVAILABLE)
    return "made" if made else "present"
