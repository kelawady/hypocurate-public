"""Reader version 2, the text reading (owner, 2026-11-28, fix 2): each value's scope (shot or series) and caveat, each
record's spall statement; series values labelled, a caveat labelled "not strictly the field", a series spall value
never carried to a shot the paper says did not spall. A fake SDK; made-up text. No model call."""
import json
from decimal import Decimal

import pytest

from hypocurate import profiles as P
from hypocurate.reader import read as RD
from hypocurate.reader import records as R
from hypocurate.reader.client import ReaderClient
from hypocurate.reader.v2 import quotes as Q
from hypocurate.reader.v2 import read as RD2
from hypocurate.reader.v2 import records as V2
from tests.test_reader_core import FakeMessage, FakeSDK, ledger

PROFILE = P.load("spall_strength_v2")
PAGES = [{"page": 1, "text": "All shots were loaded at a strain rate of about 3×10^5 s−1. Shot 1 spall strength "
                             "1.20 GPa. Shot 2 did not spall. The loading rate, not strictly a strain rate, was 10^6 "
                             "s−1."}]


def val(field, text, unit, quote, scope="shot", caveat=None):
    return {"field": field, "text": text, "unit": unit, "tag": "stated", "page": 1, "location": "p. 1",
            "quote": quote, "figure": None, "scope": scope, "caveat": caveat}


def rec(label, spalled, quote, *values):
    return {"label": label, "values": list(values), "seen_only_in_figures": [], "spalled": spalled,
            "spalled_quote": quote}


SERIES_RATE = val("strain_rate", "3×10^5", "s⁻¹", "at a strain rate of about 3×10^5 s−1", scope="series")
ANSWER = {"paper": {"non_ambient_tests": "no", "quote": None}, "notes": "", "records": [
    rec("Shot 1", "yes", "Shot 1 spall strength 1.20 GPa",
        val("spall_strength", "1.20", "GPa", "Shot 1 spall strength 1.20 GPa"), SERIES_RATE),
    rec("Shot 2", "no", "Shot 2 did not spall",
        val("spall_strength", "1.20", "GPa", "Shot 1 spall strength 1.20 GPa", scope="series"), SERIES_RATE),
    rec("Shot 3", "not stated", None,
        val("strain_rate", "10^6", "s⁻¹", "was 10^6 s−1", caveat="The loading rate, not strictly a strain rate"))]}


def test_the_schema_asks_for_scope_caveat_and_spalled_and_keeps_stage_a_s_fields():
    s = RD2.output_schema(PROFILE, RD.TEXT_ONLY_TAGS)
    rec_s = s["properties"]["records"]["items"]
    val_s = rec_s["properties"]["values"]["items"]
    assert {"scope", "caveat"} <= set(val_s["required"]) and val_s["properties"]["scope"]["enum"] == ["shot", "series"]
    assert {"spalled", "spalled_quote"} <= set(rec_s["required"])
    assert rec_s["properties"]["spalled"]["enum"] == ["yes", "no", "not stated"]
    stage_a = R.output_schema(PROFILE, RD.TEXT_ONLY_TAGS)
    assert "scope" not in stage_a["properties"]["records"]["items"]["properties"]["values"]["items"]["properties"]


def test_the_prompt_carries_the_version_2_instructions():
    text = RD2.system_prompt(PROFILE, RD.TEXT_ONLY_TAGS)
    for words in ("give its scope", "caveat", "did not spall", "with a caret", "purity", "A rate standing in for the strain rate"):
        assert words in text, words


@pytest.fixture
def paper(tmp_path):
    pdf = tmp_path / "PaperX.pdf"
    pdf.write_bytes(b"%PDF-1.4 made-up bytes for a test")
    return RD.Paper("PaperX", pdf)


def test_a_version_2_reading_and_its_assembly(paper, tmp_path):
    sdk = FakeSDK(FakeMessage(json.dumps(ANSWER)))
    led = ledger(tmp_path)
    result = RD2.read(paper, PROFILE, ReaderClient(led, sdk_client=sdk), page_text={"pages": PAGES})
    assert result["outcome"] == "read" and Decimal(result["cost"]) == led.verify()["spent"]
    assert sdk.sent[0]["output_config"]["format"]["schema"] == RD2.output_schema(PROFILE, RD.TEXT_ONLY_TAGS)
    assert [r["spalled"] for r in result["v2"]] == ["yes", "no", "not stated"]
    # the saved reading is Stage A's shape: the frozen formula and figure passes accept it
    records = R.from_saved(result["records"])
    out = V2.assemble_saved(records, result["v2"], PROFILE, Q.Located(R.PaperText(PAGES)))
    s1, s2, s3 = out
    assert s1.used["spall_strength"].labels == [] and V2.SERIES in s1.used["strain_rate"].labels
    # Shot 2: the paper says it did not spall, so the series spall strength is not carried; the strain rate is
    spall2 = [v for v in s2.values if v.field == "spall_strength"]
    assert spall2[0].status == RD2.NOT_CARRIED and "spall_strength" not in s2.used
    assert V2.SERIES in spall2[0].labels and s2.used["strain_rate"].value == pytest.approx(3e5)
    assert RD2.NOT_STRICTLY in s3.used["strain_rate"].labels


def test_labels_for():
    assert RD2.labels_for({"field": "strain_rate"}, {"scope": "series", "caveat": None}, {"spalled": "no"}) == \
        (["series value"], None)
    assert RD2.labels_for({"field": "spall_pullback_velocity"}, {"scope": "series", "caveat": None},
                          {"spalled": "no"}) == (["series value"], RD2.NOT_CARRIED)
    # a value the paper gives for this shot itself is the paper's statement: kept as given
    assert RD2.labels_for({"field": "spall_strength"}, {"scope": "shot", "caveat": None}, {"spalled": "no"}) == ([], None)
    assert RD2.labels_for({"field": "strain_rate"}, {"scope": "shot", "caveat": "not strictly"},
                          {"spalled": "yes"}) == (["not strictly the field"], None)


# --- two readings combined (owner, 2026-11-28, decision 2 after round 1) ------------------------------------------

def test_two_readings_combined_fill_add_and_label_disagreements():
    first = {"paper": {}, "notes": "", "records": [
        rec("Shot 1", "yes", "q", val("spall_strength", "1.20", "GPa", "Shot 1 spall strength 1.20 GPa")),
        rec("Shot 2", "not stated", None, val("spall_strength", "1.50", "GPa", "x"))]}
    second = {"paper": {}, "notes": "", "records": [
        rec("Shot 1", "yes", "q", val("spall_strength", "1.21", "GPa", "x"), SERIES_RATE),     # agrees; fills a rate
        rec("Shot 2", "no", "Shot 2 did not spall", val("spall_strength", "1.90", "GPa", "y")),  # disagrees
        rec("Shot 3", "not stated", None, val("strain_rate", "10^6", "s⁻¹", "z"))]}                 # added
    both, stats = RD2.combine(first, second, 0.02)
    assert [r["label"] for r in both["records"]] == ["Shot 1", "Shot 2", "Shot 3"]
    assert stats == {"records_first": 2, "records_second": 3, "records_paired": 2, "records_added": 1,
                     "fields_both": 2, "fields_agree": 1, "fields_disagree": 1, "fields_filled": 1}
    s1 = both["records"][0]
    assert [v["field"] for v in s1["values"]] == ["spall_strength", "strain_rate"]       # the rate filled
    assert all(not v.get("v2_labels") for v in s1["values"])
    s2 = both["records"][1]
    assert s2["spalled"] == "no"                                                       # one reading says so
    used, alt = s2["values"]
    assert used["text"] == "1.50" and used["v2_labels"] == [RD2.READINGS_DISAGREE] and "v2_status" not in used
    assert alt["text"] == "1.90" and alt["v2_status"] == RD2.ALTERNATE_READING
    assert set(alt["v2_labels"]) == {RD2.READINGS_DISAGREE, "alternate"}


def test_a_combined_reading_assembles_with_the_first_reading_s_value_used(paper, tmp_path):
    first = {"paper": {"non_ambient_tests": "no", "quote": None}, "notes": "", "records": [
        rec("Shot 1", "yes", "q", val("spall_strength", "1.20", "GPa", "Shot 1 spall strength 1.20 GPa"))]}
    second = {"paper": {"non_ambient_tests": "no", "quote": None}, "notes": "", "records": [
        rec("Shot 1", "yes", "q", val("spall_strength", "1.90", "GPa", "Shot 1 spall strength 1.20 GPa"), SERIES_RATE)]}
    led = ledger(tmp_path)
    r1 = RD2.read(paper, PROFILE, ReaderClient(led, sdk_client=FakeSDK(FakeMessage(json.dumps(first)))),
                  page_text={"pages": PAGES})
    r2 = RD2.read(paper, PROFILE, ReaderClient(led, sdk_client=FakeSDK(FakeMessage(json.dumps(second)))),
                  page_text={"pages": PAGES})
    c = RD2.combined_result(r1, r2, PROFILE, PAGES)
    assert c["combined"]["fields_disagree"] == 1 and Decimal(c["cost"]) == Decimal(r1["cost"]) + Decimal(r2["cost"])
    out = V2.assemble_saved(R.from_saved(c["records"]), c["v2"], PROFILE, Q.Located(R.PaperText(PAGES)))[0]
    sp = out.used["spall_strength"]
    assert sp.value == pytest.approx(1.20) and RD2.READINGS_DISAGREE in sp.labels
    alt = [v for v in out.values if v.field == "spall_strength" and v is not sp][0]
    assert alt.status == RD2.ALTERNATE_READING and not alt.candidate
    assert V2.SERIES in out.used["strain_rate"].labels                                # filled from the second
