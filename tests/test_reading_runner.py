"""Stage B merge 2, step 2: the site's reading runner and the frozen-reader check (merge 2 plan, sections 0 and 4).

The runner calls reader version 2's frozen functions in the outside runner's order; the replay report
(~/hc-work/stage-b/m2_replay/, outside the repository, because it runs the outside runner) shows the same requests
and the same saved files for the 14 development and diagnosed papers. These tests check what the repository can:

- the site's pin equals the freeze test's, and the deployed files give it; a changed reader is refused before any
  request;
- the five stages run in order, and the figures one at a time with an event for each;
- every event carries counts, stage numbers and figure names only;
- a paper with no usable text reading ends after stage 2, and no figure request is sent.

The helper Python that renders pages and extracts page text (pymupdf) is not in the test image until step 8; here
the page text and the figure locations are fixed, and everything else runs as on the site, including the frozen text
reading of a real PDF and the assembly. Step 8 adds the end-to-end test inside the image.
"""
from __future__ import annotations

import json
import shutil
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

from hypocurate import profiles as P
from hypocurate.reader import read as RD
from hypocurate.reader.figures import locate as LOC
from hypocurate.reader.v2 import figure_pass as FP2
from hypocurate.reading import freeze as FZ
from hypocurate.reading import runner as SR

REPO = Path(__file__).resolve().parents[1]
PDF = REPO / "data/papers/spall/Paper3.pdf"
QUOTE = "The spall strength was 1.52 GPa"
PAGES = {"pages": [{"page": 1, "text": f"Results. {QUOTE} for shot S1 at 300 m/s."}]}
ANSWER = {"paper": {"non_ambient_tests": "no", "quote": None}, "notes": "",
          "records": [{"label": "Shot S1", "seen_only_in_figures": [], "spalled": "yes", "spalled_quote": None,
                       "values": [{"field": "spall_strength", "text": "1.52 GPa", "unit": "GPa", "tag": "stated",
                                   "page": 1, "location": "Results", "quote": QUOTE, "figure": None,
                                   "scope": "shot", "caveat": None}]}]}
FIGURES = [{"figure": 2, "panel": None, "kind": "data_plot", "box": [0.1, 0.1, 0.9, 0.5], "x_quantity": "strain rate",
            "y_quantity": "spall strength", "page": 1, "bbox_pt": [50, 60, 500, 400], "name": "Paper3_fig2"},
           {"figure": 3, "panel": "a", "kind": "velocity_trace", "box": [0.1, 0.5, 0.9, 0.9], "x_quantity": "time",
            "y_quantity": "velocity", "page": 1, "bbox_pt": [50, 400, 500, 700], "name": "Paper3_fig3a"}]
ALLOWED_DETAIL = {"outcome", "values", "combined", "figures", "figure", "done", "of", "read", "failed", "records",
                  "reason"}   # step 5: a figure none of whose readings worked carries the figure code's reason, scrubbed


class Stand:
    """A stand-in for the site's client: answers each purpose, records what it was asked."""

    def __init__(self, text_answer=ANSWER, stop_reason="end_turn"):
        self.asked, self.text_answer, self.stop_reason = [], text_answer, stop_reason

    def send(self, **kw):
        self.asked.append(kw["purpose"])
        if kw["purpose"] == "read_paper":
            text, stop = json.dumps(self.text_answer), self.stop_reason
        elif kw["purpose"] == "tool_turn":
            text, stop = json.dumps({"additions": [], "notes": "none"}), "end_turn"
        else:
            text, stop = "{}", "end_turn"
        return NS(content=[{"type": "text", "text": text}], stop_reason=stop, served_model="stand-in", usage={},
                  cost=Decimal("0.01"), seconds=0.0, request_id="stand-in")


@pytest.fixture
def fixed(monkeypatch):
    """The two helper-Python calls fixed: page text, and where the figures are; one figure read per call."""
    monkeypatch.setattr(RD, "pdf_text", lambda paper: PAGES)
    located = []

    def locate(pdf, paper, profile, client, scratch):
        client.send(purpose="figure_reader", paper=paper, model="m", system="", messages=[], max_tokens=1,
                    profile=profile)
        located.append(profile)
        return [dict(f) for f in FIGURES], 0.01

    monkeypatch.setattr(LOC, "locate_figures", locate)
    calls = []

    def read_figures(pdf, paper_id, profile, client, located_list, scratch, saved_traces=None, save_to=None):
        calls.append([f["name"] for f in located_list])
        return [], [{"figure": f["name"], "error": "stand-in"} for f in located_list], 0.0

    monkeypatch.setattr(FP2, "read_figures", read_figures)
    return NS(located=located, calls=calls)


def events_of(tmp_path, client, **kw):
    seen = []
    out = SR.read_paper(PDF, "Paper3", client, tmp_path / "work", on_event=lambda k, s, d: seen.append((k, s, d)),
                        **kw)
    return out, seen


# --- the frozen reader -----------------------------------------------------------------------------------------------

def test_the_site_pin_equals_the_freeze_test_s_pin():
    import test_reader_v2_freeze as T
    assert FZ.V2_FROZEN == T.V2_FROZEN


def test_the_deployed_reader_is_version_2_as_frozen():
    assert FZ.check() == FZ.V2_FROZEN


def test_a_changed_reader_is_refused_before_any_request(tmp_path, monkeypatch):
    copy = tmp_path / "profiles"
    shutil.copytree(P.HERE, copy, ignore=shutil.ignore_patterns("__pycache__"))
    monkeypatch.setattr(P, "HERE", copy)
    f = copy / "spall_strength_v2.reading.md"
    f.write_text(f.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    with pytest.raises(FZ.NotFrozen, match="not the frozen d0bbac37"):
        FZ.check()


# --- the five stages --------------------------------------------------------------------------------------------------

def test_the_five_stages_run_in_the_frozen_order_and_the_figures_one_at_a_time(tmp_path, fixed):
    client = Stand()
    out, seen = events_of(tmp_path, client)
    starts = [s for k, s, _ in seen if k == "stage_started"]
    ends = [s for k, s, _ in seen if k == "stage_finished"]
    assert starts == ends == [1, 2, 3, 4, 5]
    assert client.asked[:2] == ["read_paper", "read_paper"] and client.asked[2] == "tool_turn"
    assert fixed.located == [FZ.PROFILE]                       # located fresh, under version 2's profile
    assert fixed.calls == [["Paper3_fig2"], ["Paper3_fig3a"]]   # one figure per call
    done = [(d["done"], d["of"], d["figure"]) for k, _, d in seen if k == "figure_finished"]
    assert done == [(1, 2, "Paper3_fig2"), (2, 2, "Paper3_fig3a")]
    assert out["outcome"] == "read" and out["records"]["profile"] == FZ.PROFILE
    assert [r["label"] for r in out["records"]["records"]] == ["Shot S1"]
    assert len(out["failures"]) == 2


def test_saved_locations_are_used_without_locating(tmp_path, fixed):
    out, seen = events_of(tmp_path, Stand(), located=[dict(FIGURES[0])])
    assert fixed.located == []
    assert [d["figures"] for k, _, d in seen if k == "figures_located"] == [1]


def test_every_event_carries_counts_stage_numbers_and_figure_names_only(tmp_path, fixed):
    _, seen = events_of(tmp_path, Stand())
    for kind, stage, detail in seen:
        assert set(detail) <= ALLOWED_DETAIL, (kind, detail)
        flat = json.dumps(detail)
        assert QUOTE not in flat and "1.52" not in flat and "Shot S1" not in flat


@pytest.mark.parametrize("stop", ["refusal", "max_tokens"])
def test_a_paper_with_no_usable_text_reading_ends_after_stage_2_with_no_figure_request(tmp_path, fixed, stop):
    client = Stand(stop_reason=stop)
    out, seen = events_of(tmp_path, client)
    assert out["records"] is None and out["outcome"] != "read"
    assert client.asked == ["read_paper", "read_paper"]
    assert [s for k, s, _ in seen if k == "stage_started"] == [1, 2]
    assert fixed.calls == [] and fixed.located == []


def test_a_client_refusal_stops_the_reading_after_writing_what_is_done(tmp_path, fixed):
    """A cap or a stop (step 6) reaches the runner as an exception from the client; the runner lets it through."""
    class Refused(Exception):
        pass

    class StopsAtFormulas(Stand):
        def send(self, **kw):
            if kw["purpose"] == "tool_turn":
                raise Refused("per-paper limit")
            return super().send(**kw)

    with pytest.raises(Refused):
        events_of(tmp_path, StopsAtFormulas())
    assert (tmp_path / "work" / "Paper3.v2_text.json").exists()
    assert fixed.calls == []


def test_a_figure_s_reason_never_carries_a_value_from_the_paper_or_the_answer(tmp_path, fixed, monkeypatch):
    """Owner, 2026-12-01 (Preview 1, point 3): the reason a figure was not read is shown; anything quoted and every
    number in it is replaced, so no value can reach an event."""
    def read_figures(pdf, paper_id, profile, client, located_list, scratch, saved_traces=None, save_to=None):
        return [], [{"figure": located_list[0]["name"], "error":
                     "ValueError: could not convert string to float: '1.52 GPa' at 300 m/s"}], 0.0

    monkeypatch.setattr(FP2, "read_figures", read_figures)
    _, seen = events_of(tmp_path, Stand())
    reasons = [d["reason"] for k, _, d in seen if k == "figure_finished"]
    assert reasons == ["ValueError: could not convert string to float: '…' at # m/s"] * 2
    assert SR.figure_reason("RuntimeError: the Figure Reader stopped with max_tokens") == \
        "RuntimeError: the Figure Reader stopped with max_tokens"


def test_a_refusal_swallowed_inside_the_figure_pass_still_ends_the_reading(tmp_path, fixed, monkeypatch):
    """Found in step 5: version 2's figure pass records any error inside a figure as a failed figure, except one named
    BudgetExceeded. A stop or a cap must still end the reading: the client keeps its refusal and the runner raises it."""
    class Stopped(Exception):
        pass

    class RefusesFigures(Stand):
        refusal = None

        def send(self, **kw):
            if kw["purpose"] == "figure_reader":
                self.refusal = Stopped("a stop was asked")
                raise self.refusal
            return super().send(**kw)

    def read_figures(pdf, paper_id, profile, client, located_list, scratch, saved_traces=None, save_to=None):
        try:                                   # as the frozen pass does: the error is recorded and swallowed
            client.send(purpose="figure_reader", paper=paper_id)
        except Exception as e:
            return [], [{"figure": located_list[0]["name"], "error": f"{type(e).__name__}: {e}"}], 0.0
        return [], [], 0.0

    monkeypatch.setattr(FP2, "read_figures", read_figures)
    monkeypatch.setattr(LOC, "locate_figures", lambda *a: ([dict(f) for f in FIGURES], 0.0))
    with pytest.raises(Stopped):
        events_of(tmp_path, RefusesFigures())


def test_the_reading_runs_with_the_locked_profile_and_the_formula_pass_s_own(tmp_path, fixed, monkeypatch):
    """The two profiles version 2 was frozen with: spall_strength_v2_1 for the readings and assembly, spall_strength
    (v1) for Stage A's formula pass. (v2 and v2.1 send the same prompt; they differ in how records are assembled.)"""
    loaded = []
    real = P.load
    monkeypatch.setattr(P, "load", lambda name, *a, **k: loaded.append(name) or real(name, *a, **k))
    events_of(tmp_path, Stand())
    assert sorted(set(loaded)) == sorted({FZ.PROFILE, FZ.FORMULA_PROFILE}) == ["spall_strength", "spall_strength_v2_1"]
