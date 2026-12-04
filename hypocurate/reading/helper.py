"""The reader's helper program, made at the start of every reading (owner, 2026-12-03).

The frozen reader starts a helper Python at one fixed path to open the paper and cut figure crops
(`reader/read.py`, PARSE_PYTHON_DEFAULT; `reader/figures/plots.py`, PARSE_PYTHON). Those files are inside reader
version 2's fingerprint and do not change. The image's Dockerfile makes that path as a link at build time, under /tmp;
on Render the worker's /tmp starts empty, so the link was not there and the first live re-read failed before any
request. The reading process therefore makes the path itself, at the start of every reading, before the paper is
opened and before any request.

Nothing at the path is ever started before it is shown to be the intended interpreter (the second model's review of
f613566, round 1):
- HYPOCURATE_PARSE_PYTHON must be unset, or exactly the string HELPER: `reader/read.py` reads it at each call and
  would start it instead of the helper. It is never compared by real file and never started (the second model's
  review of 7751f96: another environment can share the same binary with its own packages and start-up code);
- the three folders on the way (hc-parse, venv, bin) are walked in order, and each, whether found or just made, must
  be a real folder, not a link, owned by the user the reading runs as (or by root, as in an image built by the
  Dockerfile), and not writable by group or others, before anything is made inside it;
- if nothing is at the path, or a link pointing nowhere, a link to TARGET is made under a name of its own and renamed
  over the path in one step (so the path is never removed and two readings at once cannot find it missing); if the
  rename fails, that name is removed;
- whatever is then at the path must be a link whose real file is TARGET's; an existing such link is kept as it is;
- only then is it started, with -I as the frozen reader starts it, and it must import what the helper scripts need.
Anything else: HelperUnavailable with UNAVAILABLE (plain words, no path) for the visitor; the detail goes to the log.
"""
from __future__ import annotations

import logging
import os
import stat
import subprocess
import sys
import threading

HELPER = "/tmp/hc-parse/venv/bin/python"      # the frozen reader's fixed path; a test checks it equals both of theirs
# The Python the reading process runs on: fixed here, never read from a setting (owner, 2026-12-03). The worker starts
# each reading as [sys.executable, "-m", "hypocurate.reading.child"] (reading/jobs.py, start_child), and render.yaml
# starts the worker as `python -m hypocurate.worker`, so in the image this is /usr/local/bin/python. Only tests change it.
TARGET = sys.executable
FOLDERS = 3                                    # hc-parse, venv, bin: the folders between /tmp and the helper
PARSE_PYTHON_SETTING = "HYPOCURATE_PARSE_PYTHON"
NEEDS = ("pymupdf", "PIL", "numpy")            # what the helper scripts import (pdf_worker.py, figure_worker.py)
CHECK_SECONDS = 120
UNAVAILABLE = ("The reader's helper program could not be started, so the paper was not read. No request was sent and "
               "nothing was spent.")
log = logging.getLogger("hypocurate.reading.helper")


class HelperUnavailable(Exception):
    """The helper cannot be made or used. Its words are shown as they are: no path."""


def _refuse(detail: str):
    log.warning("reading helper refused: %s", detail)       # the server's log; the visitor sees UNAVAILABLE only
    raise HelperUnavailable(UNAVAILABLE)


def _folders(path: str) -> list[str]:
    out, d = [], os.path.dirname(path)
    for _ in range(FOLDERS):
        out.append(d)
        d = os.path.dirname(d)
    return out[::-1]


def _check_folders(path: str) -> None:
    for d in _folders(path):
        _check_folder(d)


def _check_folder(d: str) -> None:
    st = os.lstat(d)
    if not stat.S_ISDIR(st.st_mode):
        _refuse(f"{d} is not a real folder")
    if st.st_uid not in (os.geteuid(), 0):
        _refuse(f"{d} is owned by uid {st.st_uid}")
    if st.st_mode & (stat.S_IWGRP | stat.S_IWOTH):
        _refuse(f"{d} is writable by group or others (mode {stat.S_IMODE(st.st_mode):o})")


def ensure() -> str:
    """'present' (the intended helper was already there) or 'made'; HelperUnavailable otherwise."""
    path, target = HELPER, os.path.realpath(TARGET)
    setting = os.environ.get(PARSE_PYTHON_SETTING)
    if setting is not None and setting != HELPER:
        _refuse(f"{PARSE_PYTHON_SETTING} is set to {setting!r}, which is not the helper's path {HELPER}")
    made = False
    try:
        if not os.path.exists(path):                          # nothing there, or a link pointing nowhere
            for d in _folders(path):                          # hc-parse, then venv, then bin: each checked
                if not os.path.lexists(d):                    # before anything is made inside it
                    try:
                        os.mkdir(d, 0o755)
                    except FileExistsError:                   # made meanwhile by another reading; checked next
                        pass
                _check_folder(d)
            new = f"{path}.{os.getpid()}.{threading.get_ident()}.new"
            if os.path.lexists(new):
                os.unlink(new)
            os.symlink(TARGET, new)
            try:
                os.replace(new, path)
            except OSError:
                os.unlink(new)                                # this attempt's own name is not left behind
                raise
            made = True
        _check_folders(path)
        if not os.path.islink(path):
            _refuse(f"{path} is not a link")
        if os.path.realpath(path) != target:
            _refuse(f"{path} leads to {os.path.realpath(path)}, not {target}")
        done = subprocess.run([path, "-I", "-c", "import " + ", ".join(NEEDS)], capture_output=True,
                              timeout=CHECK_SECONDS)
    except HelperUnavailable:
        raise
    except (OSError, subprocess.SubprocessError) as e:
        _refuse(f"{type(e).__name__}: {e}")
    if done.returncode != 0:
        _refuse(f"{path} could not import {', '.join(NEEDS)}")
    return "made" if made else "present"
