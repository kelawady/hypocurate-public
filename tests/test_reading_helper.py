"""The reader's helper program at the start of every reading (owner, 2026-12-03, after the first live re-read failed
on Render: the helper link the Dockerfile makes under /tmp was not there at run time, because the worker's /tmp
started empty).

The frozen reader starts its helper Python at one fixed path (`reader/read.py`, `reader/figures/plots.py`); those
files are inside reader version 2's fingerprint and do not change. The reading process now makes that path itself at
the start of every reading, before the paper is opened and before any request: a link to the Python it runs on. A
helper already there that can import what it needs is left as it is. If the link cannot be made, or the helper cannot
import what it needs, the reading fails before any request, in plain words, with no server path.

Each test starts from an empty folder standing in for a fresh /tmp: the helper's path is pointed into it in the
reading modules (their values in memory; no file changes), and nothing exists there before the reading starts."""
from __future__ import annotations

import os
import stat
import sys
from pathlib import Path

import pytest

from hypocurate.reader import read as RD
from hypocurate.reader.figures import plots as PL
from hypocurate.reading import freeze as FZ
from hypocurate.reading import helper as H
from test_reading_access import Responder, _do_job, planted_world, w  # noqa: F401 (fixture)


def _target(tmp_path) -> str:
    """What the link points at in this environment. In the image (and CI's test image) the Python the tests run on has
    the helper's packages, as on Render. In the Codespace the packages are in the parse venv (/tmp/hc-parse), whose
    Python cannot be reached through a link (a venv is found from the path it was started by), so a two-line wrapper
    that starts it by its own path stands in. Neither available: the test fails, it is not skipped."""
    import subprocess
    check = ["-I", "-c", "import " + ", ".join(H.NEEDS)]
    if subprocess.run([sys.executable, *check], capture_output=True).returncode == 0:
        return sys.executable
    venv = "/tmp/hc-parse/venv/bin/python"
    wrapper = tmp_path / "parse-python"
    wrapper.write_text(f'#!/bin/sh\nexec {venv} "$@"\n')
    wrapper.chmod(0o755)
    assert subprocess.run([str(wrapper), *check], capture_output=True).returncode == 0, "no Python with " + str(H.NEEDS)
    return str(wrapper)


@pytest.fixture
def fresh_tmp(tmp_path, monkeypatch):
    """The helper's path inside an empty folder, as on a worker whose /tmp has just been mounted."""
    tmp = tmp_path / "fresh-tmp"
    tmp.mkdir()
    path = tmp / "hc-parse" / "venv" / "bin" / "python"
    monkeypatch.setattr(H, "TARGET", _target(tmp_path))
    monkeypatch.setattr(H, "HELPER", str(path))
    monkeypatch.setattr(PL, "PARSE_PYTHON", str(path))
    monkeypatch.setattr(RD, "PARSE_PYTHON_DEFAULT", str(path))
    monkeypatch.delenv("HYPOCURATE_PARSE_PYTHON", raising=False)
    assert not os.path.lexists(path) and not any(tmp.iterdir())
    return path


def _make_folders(path: Path):
    """hc-parse, venv and bin as real folders, owned by this user, writable by no one else (as ensure() makes them)."""
    for d in (path.parents[2], path.parents[1], path.parent):
        d.mkdir(exist_ok=True)
        d.chmod(0o755)


def _events(w, j):
    from sqlalchemy import text
    with w.e.connect() as c:
        return [(r.kind, r.stage) for r in c.execute(text(
            "SELECT kind, stage FROM reading_event WHERE job_id = :j ORDER BY id"), dict(j=j))]


def _one(w, sql, **kw):
    from sqlalchemy import text
    with w.e.connect() as c:
        return c.execute(text(sql), kw).scalar()


def test_the_helper_s_path_is_the_one_the_frozen_reader_starts_and_its_target_is_the_running_python():
    assert H.TARGET == sys.executable
    assert H.HELPER == PL.PARSE_PYTHON == RD.PARSE_PYTHON_DEFAULT == "/tmp/hc-parse/venv/bin/python"
    assert FZ.check() == FZ.V2_FROZEN == "d0bbac372ec54ca8130d88636c4b5cdb561fbd3c7d4147b22bcb40cd669274e1"


def test_from_an_empty_tmp_a_whole_reading_makes_the_helper_and_runs_through_the_figures(w, tmp_path, monkeypatch,
                                                                                       fresh_tmp):
    _, j = planted_world(w)
    status, sdk = _do_job(w, j, tmp_path / "work", monkeypatch)
    assert status == "finished"
    assert fresh_tmp.is_symlink() and os.readlink(fresh_tmp) == H.TARGET
    ev = _events(w, j)
    assert [s for k, s in ev if k == "stage_finished"] == [1, 2, 3, 4, 5]
    assert ("figures_located", 4) in ev                        # stage 4's crops went through plots.py's helper
    crops = list((tmp_path / "work").rglob("*.png"))
    assert crops                                               # the helper cut the figure crop from the paper
    assert sdk.sent                                            # the replayed reading went on to its requests


def test_a_helper_already_there_that_works_is_left_as_it_is(w, fresh_tmp):
    _make_folders(fresh_tmp)
    os.symlink(H.TARGET, fresh_tmp)
    before = os.lstat(fresh_tmp)
    assert H.ensure() == "present"
    after = os.lstat(fresh_tmp)
    assert (before.st_ino, before.st_mtime_ns, os.readlink(fresh_tmp)) == (after.st_ino, after.st_mtime_ns,
                                                                              H.TARGET)


def test_a_reading_that_loses_the_race_to_make_the_link_carries_on(fresh_tmp, monkeypatch):
    """Another reading makes the link between this one's look and its own rename: the rename replaces it with the same
    link in one step, and the reading carries on."""
    real = os.symlink

    def other_reading_first(src, dst):
        if not os.path.lexists(fresh_tmp):
            real(src, str(fresh_tmp))                          # the other reading's link, made just before
        real(src, dst)
    monkeypatch.setattr(H.os, "symlink", other_reading_first)
    assert H.ensure() == "made"
    assert os.readlink(fresh_tmp) == H.TARGET
    assert sorted(p.name for p in fresh_tmp.parent.iterdir()) == ["python"]    # no name of its own left behind


def test_a_link_pointing_nowhere_is_replaced_in_one_step_and_the_path_is_never_removed(fresh_tmp, monkeypatch):
    """Two readings at once must never find the path missing: the dead link is replaced by a rename, never removed."""
    _make_folders(fresh_tmp)
    os.symlink(str(fresh_tmp.parent / "gone"), fresh_tmp)
    real_unlink, real_replace, seen = os.unlink, os.replace, []

    def unlink(p):
        assert os.fspath(p) != str(fresh_tmp), "the helper's path was removed"
        real_unlink(p)

    def replace(src, dst):
        seen.append((os.fspath(dst), os.path.lexists(dst)))
        real_replace(src, dst)
    monkeypatch.setattr(H.os, "unlink", unlink)
    monkeypatch.setattr(H.os, "replace", replace)
    assert H.ensure() == "made"
    assert seen == [(str(fresh_tmp), True)]                    # the dead link was still there until the rename
    assert os.readlink(fresh_tmp) == H.TARGET


def test_eight_readings_starting_at_once_all_get_the_helper(tmp_path, monkeypatch):
    """Eight threads call ensure() at the same moment on an empty /tmp, twenty times over (with a dead link half the
    times): none fails, and one working link is left, with nothing else beside it. (One worker runs one reading at a
    time, and each Render instance has its own /tmp; this covers the race anyway.)"""
    import threading
    target = _target(tmp_path)
    monkeypatch.setattr(H, "TARGET", target)
    for n in range(20):
        path = tmp_path / f"round-{n}" / "hc-parse" / "venv" / "bin" / "python"
        (tmp_path / f"round-{n}").mkdir()                     # this round's fresh /tmp (on a real machine it exists)
        if n % 2:
            _make_folders(path)
            os.symlink(str(path.parent / "gone"), path)
        monkeypatch.setattr(H, "HELPER", str(path))
        start, out = threading.Barrier(8), []

        def one():
            start.wait()
            try:
                out.append(H.ensure())
            except Exception as e:  # noqa: BLE001
                out.append(e)
        threads = [threading.Thread(target=one) for _ in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        assert all(r in ("made", "present") for r in out), out
        assert os.readlink(path) == target
        assert sorted(p.name for p in path.parent.iterdir()) == ["python"]


def test_the_check_runs_the_helper_with_the_frozen_reader_s_isolation_flag(fresh_tmp, monkeypatch):
    """The check starts the helper exactly as the frozen reader does: the helper's path, then -I."""
    import inspect
    seen = []
    real = H.subprocess.run

    def watch(args, **kw):
        seen.append(list(args[:2]))
        return real(args, **kw)
    monkeypatch.setattr(H.subprocess, "run", watch)
    H.ensure()
    assert seen == [[str(fresh_tmp), "-I"]]
    assert '[python or os.environ.get("HYPOCURATE_PARSE_PYTHON", PARSE_PYTHON_DEFAULT), "-I",' in inspect.getsource(RD)
    assert '[PARSE_PYTHON, "-I", str(WORKER), *args]' in inspect.getsource(PL)


def test_a_link_left_pointing_nowhere_is_made_again(fresh_tmp):
    _make_folders(fresh_tmp)
    os.symlink(str(fresh_tmp.parent / "gone"), fresh_tmp)
    assert H.ensure() == "made"
    assert os.readlink(fresh_tmp) == H.TARGET


def _marker(path: Path) -> Path:
    return path.parents[3] / "STARTED"                         # beside the fresh /tmp: written only if started


def _program(path: Path, at: Path):
    at.write_text(f"#!/bin/sh\ntouch {_marker(path)}\nexit 0\n")
    at.chmod(0o755)


def _cannot_import(path: Path, monkeypatch):
    """The intended link, but the helper lacks what it needs."""
    _make_folders(path)
    os.symlink(H.TARGET, path)
    monkeypatch.setattr(H, "NEEDS", H.NEEDS + ("no_such_module_for_the_helper",))


def _regular_program(path: Path, monkeypatch):
    """An unexpected program at the path itself (not a link)."""
    _make_folders(path)
    _program(path, path)


def _link_to_another_program(path: Path, monkeypatch):
    _make_folders(path)
    other = path.parents[3] / "other-program"
    _program(path, other)
    os.symlink(str(other), path)


def _folder_is_a_link(path: Path, monkeypatch):
    real = path.parents[3] / "elsewhere"
    (real / "venv" / "bin").mkdir(parents=True)
    os.symlink(str(real), path.parents[2])                     # /tmp/hc-parse is a link


def _folder_writable_by_others(path: Path, monkeypatch):
    _make_folders(path)
    path.parent.chmod(0o777)                                   # bin writable by everyone
    os.symlink(H.TARGET, path)


def _conflicting_setting(path: Path, monkeypatch):
    other = path.parents[3] / "other-python"
    _program(path, other)
    monkeypatch.setenv("HYPOCURATE_PARSE_PYTHON", str(other))


def _locked_parent(path: Path, monkeypatch):
    path.parent.parent.mkdir(parents=True)
    path.parent.parent.chmod(stat.S_IRUSR | stat.S_IXUSR)       # the link's folder cannot be made


CASES = [_cannot_import, _regular_program, _link_to_another_program, _folder_is_a_link, _folder_writable_by_others,
         _conflicting_setting, _locked_parent]
REASONS = ["could not import", "is not a link", "leads to", "is not a real folder", "writable by group or others",
           "HYPOCURATE_PARSE_PYTHON is set to"]                # each case's own rule, as the log names it
CASE_IDS = ["a helper that cannot import what it needs", "an unexpected program at the path",
            "a link to another program", "a folder on the way that is a link", "a folder writable by others",
            "HYPOCURATE_PARSE_PYTHON set to another program", "a link that cannot be made"]


@pytest.mark.parametrize("make", CASES, ids=CASE_IDS)
def test_a_helper_that_cannot_be_used_fails_the_reading_before_any_request_in_plain_words(w, tmp_path, monkeypatch,
                                                                                          fresh_tmp, make):
    make(fresh_tmp, monkeypatch)
    try:
        _, j = planted_world(w)
        sdk = Responder()
        status, _ = _do_job(w, j, tmp_path / "work", monkeypatch, sdk=sdk)
    finally:
        if fresh_tmp.parent.parent.is_dir():
            fresh_tmp.parent.parent.chmod(0o755)
    assert status == "failed"
    assert not _marker(fresh_tmp).exists()                     # nothing unexpected was started
    assert (sdk.sent, sdk.counted) == ([], [])                 # no request and no token count reached the provider
    assert _one(w, "SELECT count(*) FROM model_call WHERE reading_job_id = :j", j=j) == 0
    assert _one(w, "SELECT end_reason FROM reading_job WHERE id = :j", j=j) == "error"
    error = _one(w, "SELECT error FROM reading_job WHERE id = :j", j=j)
    assert error == H.UNAVAILABLE
    for leak in ("/tmp", "hc-parse", "python", "Errno", "Traceback", str(tmp_path)):
        assert leak not in error
    assert not [k for k, s in _events(w, j) if k == "stage_started"]
    assert not (tmp_path / "work" / "reading").exists()        # the paper was not opened


@pytest.mark.parametrize("make, reason", list(zip(CASES[:-1], REASONS)), ids=CASE_IDS[:-1])
def test_ensure_refuses_without_starting_anything_unexpected_and_logs_the_detail(fresh_tmp, monkeypatch, caplog, make,
                                                                                 reason):
    make(fresh_tmp, monkeypatch)
    with caplog.at_level("WARNING", logger="hypocurate.reading.helper"):
        with pytest.raises(H.HelperUnavailable) as e:
            H.ensure()
    assert str(e.value) == H.UNAVAILABLE
    assert not _marker(fresh_tmp).exists()                     # never started
    assert "reading helper refused:" in caplog.text            # the detail goes to the server's log
    assert reason in caplog.text                               # refused by this case's own rule


def _venv(at: Path, marker: Path | None = None) -> Path:
    """A separate environment on the same Python binary (no pip): its own packages, and, if asked, a start-up file
    (.pth) that writes the marker the moment its Python starts."""
    import subprocess
    subprocess.run([sys.executable, "-m", "venv", "--without-pip", str(at)], check=True, capture_output=True)
    if marker is not None:
        site = next(at.glob("lib/python*/site-packages"))
        (site / "zz_marker.pth").write_text(f"import pathlib; pathlib.Path({str(marker)!r}).touch()\n")
    return at / "bin" / "python"


def test_an_override_to_another_environment_on_the_same_python_is_refused_and_never_started(fresh_tmp, monkeypatch,
                                                                                             caplog):
    import subprocess
    marker = fresh_tmp.parents[3] / "STARTED"
    other = _venv(fresh_tmp.parents[3] / "other-venv", marker)
    assert os.path.realpath(other) == os.path.realpath(sys.executable)    # the same binary underneath
    subprocess.run([str(other), "-c", "pass"], check=True)              # the trap works: started, it writes the marker
    assert marker.exists()
    marker.unlink()
    monkeypatch.setenv("HYPOCURATE_PARSE_PYTHON", str(other))
    with caplog.at_level("WARNING", logger="hypocurate.reading.helper"):
        with pytest.raises(H.HelperUnavailable):
            H.ensure()
    assert not marker.exists()                                           # never started
    assert "HYPOCURATE_PARSE_PYTHON is set to" in caplog.text
    assert not os.path.lexists(fresh_tmp)                                # refused before anything was made


def test_an_override_to_an_environment_without_the_helper_s_packages_is_refused(fresh_tmp, monkeypatch):
    other = _venv(fresh_tmp.parents[3] / "bare-venv")
    monkeypatch.setenv("HYPOCURATE_PARSE_PYTHON", str(other))
    with pytest.raises(H.HelperUnavailable):
        H.ensure()


def test_an_override_that_is_exactly_the_helper_s_path_is_allowed(fresh_tmp, monkeypatch):
    monkeypatch.setenv("HYPOCURATE_PARSE_PYTHON", H.HELPER)
    assert H.ensure() == "made"


def test_with_no_override_the_helper_is_made(fresh_tmp, monkeypatch):
    monkeypatch.delenv("HYPOCURATE_PARSE_PYTHON", raising=False)
    assert H.ensure() == "made"


def test_each_folder_is_checked_before_anything_is_made_inside_it(fresh_tmp):
    """hc-parse is a link to an empty folder elsewhere: refused, and nothing is made inside that folder."""
    elsewhere = fresh_tmp.parents[3] / "elsewhere"
    elsewhere.mkdir()
    os.symlink(str(elsewhere), fresh_tmp.parents[2])
    with pytest.raises(H.HelperUnavailable):
        H.ensure()
    assert list(elsewhere.iterdir()) == []


def test_a_rename_that_fails_leaves_no_name_of_its_own_behind(fresh_tmp, monkeypatch):
    def fails(src, dst):
        raise OSError(5, "Input/output error")
    monkeypatch.setattr(H.os, "replace", fails)
    with pytest.raises(H.HelperUnavailable):
        H.ensure()
    assert sorted(p.name for p in fresh_tmp.parent.iterdir()) == []
