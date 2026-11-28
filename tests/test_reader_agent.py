"""The reader with tools (hypocurate/reader/agent.py; Stage A): the tool loop through the ledger, code's value for a
calculated value, refused and unknown calculations, the limit on turns, and what the model is sent. A fake SDK; no
model call; made-up paper text."""
import json
from decimal import Decimal

import pytest

from hypocurate import profiles as P
from hypocurate.reader import agent as A
from hypocurate.reader import ledger as L
from hypocurate.reader import read as RD
from hypocurate.reader.client import ReaderClient
from test_reader_core import USAGE, FakeMessage, FakeSDK

PROFILE = P.load("spall_strength")
PAGES = [{"page": 2, "text": "The density was 8.93 g/cm3 and the bulk sound speed 3.94 km/s. The pullback velocity "
                             "was 200 m/s. The free-surface velocity recovers after the minimum in every shot."}]


class ToolMessage(FakeMessage):
    def __init__(self, calls, usage=USAGE):
        super().__init__("", stop="tool_use", usage=usage)
        self.content = [{"type": "tool_use", "id": f"tu{i}", "name": n, "input": a} for i, (n, a) in enumerate(calls)]


def inp(name, text, unit, quote):
    return {"name": name, "text": text, "unit": unit, "page": 2, "location": "p. 2", "quote": quote}


GOOD = ("calculate", {"formula": "spall_acoustic", "recovery_quote": "recovers after the minimum in every shot",
                      "inputs": [inp("initial_density", "8.93", "g/cm3", "density was 8.93 g/cm3"),
                                 inp("bulk_sound_speed", "3.94", "km/s", "bulk sound speed 3.94 km/s"),
                                 inp("spall_pullback_velocity", "200", "m/s", "pullback velocity was 200 m/s")]})
NO_RECOVERY = ("calculate", {**GOOD[1], "recovery_quote": None})


def final(*values):
    return json.dumps({"paper": {"non_ambient_tests": "no", "quote": None},
                       "records": [{"label": "S1", "values": list(values), "seen_only_in_figures": []}], "notes": ""})


def value(cid, field="spall_strength", text="9.99"):
    return {"field": field, "text": text, "unit": "GPa", "tag": "calculated", "page": 2, "location": "p. 2",
            "quote": None, "figure": None, "calculation": cid}


@pytest.fixture
def paper(tmp_path):
    pdf = tmp_path / "PaperX.pdf"
    pdf.write_bytes(b"%PDF-1.4 made-up bytes")
    return RD.Paper("PaperX", pdf)


def run(paper, tmp_path, *outcomes):
    sdk = FakeSDK(*outcomes)
    led = L.Ledger(tmp_path / "ledger.jsonl")
    r = A.read_with_tools(paper, PROFILE, ReaderClient(led, sdk_client=sdk), configuration="text_and_formulas",
                          page_text={"pages": PAGES})
    return r, sdk, led


def test_a_calculated_value_is_code_s_not_the_model_s(paper, tmp_path):
    r, sdk, led = run(paper, tmp_path, ToolMessage([GOOD]), FakeMessage(final(value("calc-1"))))
    v = r.records[0].values[0]
    assert r.outcome == "read" and r.turns == 2 and v.status == "verified" and v.tag == "calculated"
    assert v.value == pytest.approx(0.5 * 8930 * 3940 * 200 * 1e-9) and v.text != "9.99"
    assert v.measurement["formula"] == "spall_acoustic" and len(v.measurement["inputs"]) == 3
    assert [e["kind"] for e in led.entries()] == ["reserve", "finish"] * 2
    assert Decimal(r.cost) == led.verify()["spent"]


def test_the_tool_result_goes_back_to_the_model_as_text_without_paths(paper, tmp_path):
    _, sdk, _ = run(paper, tmp_path, ToolMessage([GOOD]), FakeMessage(final(value("calc-1"))))
    second = sdk.sent[1]["messages"]
    result = second[-1]["content"][0]
    assert result["type"] == "tool_result" and json.loads(result["content"])["status"] == "verified"
    assert str(tmp_path) not in json.dumps(second)


def test_a_refused_or_unknown_calculation_is_not_used(paper, tmp_path):
    r, _, _ = run(paper, tmp_path, ToolMessage([NO_RECOVERY]),
                  FakeMessage(final(value("calc-1"), value("calc-99", field="strain_rate"))))
    assert [v.status for v in r.records[0].values] == ["calculation_refused", "unknown_calculation"]
    assert all(v.value is None for v in r.records[0].values)


def test_the_request_offers_only_the_calculate_tool_with_the_profile_s_formulas(paper, tmp_path):
    _, sdk, _ = run(paper, tmp_path, FakeMessage(final()))
    req = sdk.sent[0]
    assert [t["name"] for t in req["tools"]] == ["calculate"] and req["tools"][0]["strict"] is True
    enum = req["tools"][0]["input_schema"]["properties"]["formula"]["enum"]
    assert enum == list(PROFILE["reading"]["formulas"])
    assert req["messages"][0]["content"][0]["cache_control"] == {"type": "ephemeral"}


def test_the_reader_with_tools_is_not_told_the_claim_or_a_direction(paper, tmp_path):
    from test_profiles import DIRECTION
    _, sdk, _ = run(paper, tmp_path, FakeMessage(final()))
    req = sdk.sent[0]
    words = req["system"] + " ".join(b.get("text", "") for b in req["messages"][0]["content"])
    assert DIRECTION.findall(words) == [] and "PaperX" not in words


def test_the_loop_stops_after_the_turn_limit(paper, tmp_path, monkeypatch):
    monkeypatch.setattr(A, "MAX_TURNS", 3)
    r, sdk, led = run(paper, tmp_path, *[ToolMessage([GOOD])] * 3)
    assert r.outcome == "too_many_turns" and len(sdk.sent) == 3 and r.records == []


def test_the_frozen_text_only_reader_is_untouched():
    from hypocurate.reader.freeze import fingerprints
    from test_reader_freeze import FROZEN
    assert fingerprints(PROFILE) == FROZEN


# --- The additive formula pass ---------------------------------------------------------------------------------

def base_reading():
    from hypocurate.reader import records as R
    stated = R.CheckedValue("material", "Cu", "", "stated", 2, "", "q", None, "verified")
    bad = R.CheckedValue("strain_rate", "1e5", "s-1", "stated", 2, "", "q", None, "quote_not_found")
    rec = R.CheckedRecord(0, "S1", [stated, bad])
    return {"records": [rec.as_dict()], "paper": {"non_ambient_tests": "no"}, "fingerprints": {"prompt": "p"}}


def additions(*items):
    return json.dumps({"additions": [{"record": r, "field": f, "calculation": c} for r, f, c in items], "notes": ""})


def run_pass(paper, tmp_path, *outcomes):
    sdk = FakeSDK(*outcomes)
    led = L.Ledger(tmp_path / "ledger.jsonl")
    r = A.formula_pass(paper, PROFILE, ReaderClient(led, sdk_client=sdk), base_reading(), page_text={"pages": PAGES})
    return r, sdk


def test_the_formula_pass_only_adds_calculated_values(paper, tmp_path):
    r, sdk = run_pass(paper, tmp_path, ToolMessage([GOOD]),
                      FakeMessage(additions((0, "spall_strength", "calc-1"), (7, "strain_rate", "calc-1"))))
    vals = r.records[0].values
    assert [(v.field, v.tag, v.status) for v in vals] == [("material", "stated", "verified"),
                                                           ("strain_rate", "stated", "quote_not_found"),
                                                           ("spall_strength", "calculated", "verified")]
    assert vals[2].value == pytest.approx(0.5 * 8930 * 3940 * 200 * 1e-9)
    assert len(r.records) == 1  # an addition to a record that does not exist adds nothing


def test_the_formula_pass_sees_the_records_already_read(paper, tmp_path):
    _, sdk = run_pass(paper, tmp_path, FakeMessage(additions()))
    shown = sdk.sent[0]["messages"][0]["content"][1]["text"]
    assert "[0] S1: material = Cu" in shown and "strain_rate" not in shown  # only verified values are shown
    assert [t["name"] for t in sdk.sent[0]["tools"]] == ["calculate"]
    from test_profiles import DIRECTION
    assert DIRECTION.findall(sdk.sent[0]["system"] + shown) == []
