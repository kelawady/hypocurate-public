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
    # Shots 1 and 2 carry the same spall strength with the same quote, so it is a series value on both, whatever scope
    # the reading gave Shot 1's (owner, 2026-11-28, before the freeze: scope decided by the quote; this assertion was
    # `labels == []` before that rule)
    assert s1.used["spall_strength"].labels == [V2.SERIES] and V2.SERIES in s1.used["strain_rate"].labels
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
                     "fields_both": 2, "fields_agree": 1, "fields_disagree": 1, "fields_filled": 1,
                     "paired_by_label_exact": 2, "paired_by_label": 2, "paired_by_matcher": 0,
                     "paired_by_safety_net": 0, "unpaired": 1, "possible_duplicate": 0}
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


# --- pairing the two readings (owner, 2026-11-28, after round 2: a bug fix) ----------------------------------------

P21 = P.load("spall_strength_v2_1")


def shot(label, material, spall, rate, *more):
    vs = [val("material", material, "", "x"), val("spall_strength", spall, "GPa", "x"),
          val("strain_rate", rate, "s⁻¹", "x")] if rate is not None else [val("material", material, "", "x"),
                                                                          val("spall_strength", spall, "GPa", "x")]
    return rec(label, "not stated", None, *vs, *more)


def two(first, second):
    return {"paper": {}, "notes": "", "records": first}, {"paper": {}, "notes": "", "records": second}


def test_labels_pair_with_case_spaces_and_punctuation_ignored_paper_17():
    a, b = two([shot("Exp. 2010 PDV 1", "Cu", "1.2", "1e5"), shot("Exp. 2010 PDV 2", "Cu", "1.3", "2e5")],
               [shot("Exp. 2010, PDV 1", "Cu", "1.2", "1e5"), shot("exp 2010 pdv-2", "Cu", "1.3", "2e5")])
    both, st = RD2.combine(a, b, 0.02, P21)
    assert len(both["records"]) == 2 and st["records_paired"] == 2 and st["records_added"] == 0
    assert st["paired_by_label"] == 2 and st["paired_by_label_exact"] == 0
    assert st["paired_by_matcher"] == st["paired_by_safety_net"] == st["unpaired"] == 0


def test_a_decimal_point_between_digits_is_kept_in_the_label():
    assert RD2._label_key("Shot 1.5") != RD2._label_key("Shot 15")
    assert RD2._label_key("Exp. 2010, PDV-1") == RD2._label_key("exp 2010 pdv 1")
    # two first-reading "Shot" records, so the matcher's word "shot" identifies neither
    a, b = two([shot("Shot 1.5", "Cu", "1.2", "1e5"), shot("Shot 2.5", "Cu", "1.4", "3e5")],
               [shot("Shot 15", "Cu", "1.9", "9e5")])
    both, st = RD2.combine(a, b, 0.02, P21)
    assert len(both["records"]) == 3 and st["unpaired"] == 1 and st["paired_by_label"] == 0


def test_labels_pair_by_the_decision_7_matcher_when_exactly_one_record_matches():
    a, b = two([shot("H-free, 1st shot", "CrMnFeCoNi", "2.15", "1e4"),
                shot("H-charged, 1st shot", "CrMnFeCoNi", "2.18", "1e4")],
               [shot("H-free 1st", "CrMnFeCoNi", "2.15", "1e4")])
    both, st = RD2.combine(a, b, 0.02, P21)
    assert len(both["records"]) == 2 and st["paired_by_matcher"] == 1 and st["unpaired"] == 0
    # by a printed quantity: the impact velocity in the label equals exactly one first-reading record's
    v391, v571 = val("impact_velocity", "391", "m/s", "x"), val("impact_velocity", "571", "m/s", "x")
    a, b = two([shot("Shot (391 m/s)", "Ta", "5.1", None, v391), shot("Shot (571 m/s)", "Ta", "5.6", None, v571)],
               [shot("391 m/s shot", "Ta", "5.2", None)])
    both, st = RD2.combine(a, b, 0.02, P21)
    assert len(both["records"]) == 2 and st["paired_by_matcher"] == 1


def test_the_safety_net_pairs_a_record_whose_three_values_equal_exactly_one_first_record_paper_25():
    # labels no matcher step can pair (the readings name the shots differently), so the safety net decides
    a, b = two([shot("Shot 1", "Mg", "0.80", "2e5"), shot("Shot 2", "Mg", "0.95", "4e5")],
               [shot("First sample (type I)", "mg", "0.805", "2.02e5"), shot("Second sample (type I)", "Mg", "950", None)])
    b["records"][1]["values"][1]["unit"] = "MPa"          # the same spall strength in another unit, but no rate:
    both, st = RD2.combine(a, b, 0.02, P21)              # not all three values given, so not the safety net
    assert st["paired_by_safety_net"] == 1 and st["unpaired"] == 1 and len(both["records"]) == 3
    assert not any("possible duplicate" in v.get("v2_labels", []) for r in both["records"] for v in r["values"])


def test_the_safety_net_adds_a_record_matching_several_first_records_as_a_possible_duplicate():
    a, b = two([shot("Shot 1", "Mg", "0.80", "2e5"), shot("Shot 2", "Mg", "0.80", "2e5")],
               [shot("Shot A (type I)", "Mg", "0.80", "2e5"), shot("Shot B (type I)", "Mg", "0.99", "2e5")])
    both, st = RD2.combine(a, b, 0.02, P21)
    assert st["possible_duplicate"] == 1 and st["unpaired"] == 2 and len(both["records"]) == 4
    dup, other = both["records"][2], both["records"][3]
    assert all("possible duplicate" in v["v2_labels"] for v in dup["values"])
    assert not any(v.get("v2_labels") for v in other["values"])
    # assembled, every value it came in with carries the label, so the record is a possible duplicate (A1's rule)
    raws = [dict(v, labels=v["v2_labels"]) for v in dup["values"]]
    located = Q.Located(R.PaperText(PAGES))
    assert V2.assemble(2, dup["label"], raws, P21, located).possible_duplicate


def test_the_safety_net_uses_the_profile_s_duplicate_tolerance():
    assert P21["duplicates"]["tolerance"] == 0.02
    a, b = two([shot("Shot 1", "Mg", "0.80", "2e5")], [shot("Sample one", "Mg", "0.83", "2e5")])  # 3.75% apart
    both, st = RD2.combine(a, b, 0.02, P21)
    assert st["paired_by_safety_net"] == 0 and st["unpaired"] == 1


def test_a_possible_duplicate_keeps_its_flag_when_the_formula_pass_or_a_figure_adds_values_paper_25():
    # a bug found re-assembling round 2 (2026-11-28): Stage A's formula pass appends calculated values (no labels) to
    # the records it is given, and a figure point may complete a record; the record's flag is decided by the values
    # the reading gave it, not by values added after the reading
    from types import SimpleNamespace
    from hypocurate.reader.v2 import figure_pass as FP
    a, b = two([shot("Shot 1", "Mg", "0.80", "2e5"), shot("Shot 2", "Mg", "0.80", "2e5")],
               [shot("Shot A (type I)", "Mg", "0.80", "2e5")])
    both, _ = RD2.combine(a, b, 0.02, P21)
    extras = RD2.extras(both)
    calc = {"field": "bulk_modulus", "text": "158.8", "unit": "GPa", "tag": "calculated", "page": 1,
            "location": "formula", "quote": None, "figure": None, "measurement": {"formula": "bulk_modulus"}}
    recs = [SimpleNamespace(index=k, label=r["label"], seen_only_in_figures=[],
                            values=list(r["values"]) + ([calc] if k == 2 else [])) for k, r in enumerate(both["records"])]
    rows = V2.base_raws(recs, extras)
    point = FP.Item(2, "label", [{"field": "spall_pullback_velocity", "text": "130", "unit": "m/s", "tag": "figure",
                                  "page": None, "location": "fig. 2", "quote": None, "figure": "fig2",
                                  "measurement": {"kind": "trace"}, "labels": ["from figure"]}], "fig2", "Shot A")
    rows = V2.with_figures(rows, [point])
    located = Q.Located(R.PaperText(PAGES))
    out = V2.assemble_all(rows, P21, located)
    assert [r.possible_duplicate for r in out] == [False, False, True]
    # a record of the reading's own values without the label stays not a duplicate, whatever is added to it
    assert not V2.assemble(0, "x", [dict(calc, labels=["possible duplicate"])] + [dict(v, labels=[]) for v in
                                                                                  a["records"][0]["values"]],
                           P21, located).possible_duplicate


def test_version_2_reads_with_its_own_output_limit_stage_a_s_unchanged(paper, tmp_path):
    # owner, 2026-11-28, after round 2: 3 of 28 readings stopped at Stage A's 64,000 tokens; version 2 sends its
    # readings (streamed) with the reader model's streamed maximum; Stage A's limit, frozen, is unchanged
    assert RD2.V2_MAX_TOKENS == 128_000 and RD.READER_MAX_TOKENS == 64_000
    sdk = FakeSDK(FakeMessage(json.dumps(ANSWER)))
    RD2.read(paper, PROFILE, ReaderClient(ledger(tmp_path), sdk_client=sdk), page_text={"pages": PAGES})
    assert sdk.sent[0]["max_tokens"] == RD2.V2_MAX_TOKENS
    from hypocurate.reader.v2 import freeze as FZ
    assert FZ.prompt_settings()["max_tokens"] == RD2.V2_MAX_TOKENS


def test_the_matcher_works_in_both_directions_paper_7():
    # owner, 2026-11-28, before the freeze (a bug fix): two records pair when all of one label's IDs, quantities and
    # words are in the other's, in either direction, and exactly one record fits
    v = {n: val("impact_velocity", f"approximately {n}", "m/s", "x") for n in (391, 571, 187)}
    a, b = two([shot("391 m/s spall shot", "AZ31B", "0.9", None, v[391]),
                shot("571 m/s spall shot", "AZ31B", "1.0", None, v[571]),
                shot("Recovery 187 m/s", "AZ31B", "0.1", None, v[187])],
               [shot("Spall shot, peak free-surface velocity 391.0 m/s (shock stress 1.68 GPa)", "AZ31B-4E", "0.9",
                     None, v[391]),
                shot("Recovery experiment, 187 m/s", "AZ31B-4E", "0.1", None, v[187])])
    both, st = RD2.combine(a, b, 0.02, P21)
    assert st["paired_by_matcher"] == 2 and st["unpaired"] == 0 and len(both["records"]) == 3
    # a short label that fits several records in the other direction pairs with none of them
    a, b = two([shot("Spall shot", "Mg", "0.8", None), shot("Spall shot B", "Mg", "0.9", None)],
               [shot("Spall shot at 391 m/s", "Mg", "1.5", None)])
    both, st = RD2.combine(a, b, 0.02, P21)
    assert st["paired_by_matcher"] == 0 and st["unpaired"] == 1


def test_a_bare_number_in_a_label_is_an_identifier_when_pairing_readings_so_nothing_pairs_by_elimination():
    # "Shot 3 (type I)" must not pair with the one first-reading record left over ("Shot 2")
    a, b = two([shot("Shot 1", "Mg", "0.80", "2e5"), shot("Shot 2", "Mg", "0.95", "4e5")],
               [shot("Shot 1 (type I)", "Mg", "0.81", "2e5"), shot("Shot 3 (type I)", "Mg", "1.30", "9e5")])
    both, st = RD2.combine(a, b, 0.02, P21)
    assert st["paired_by_matcher"] == 1 and st["unpaired"] == 1 and len(both["records"]) == 3
    assert both["records"][2]["label"] == "Shot 3 (type I)"
    # the figure-point matcher (decision 7) is unchanged: there a bare number is not an identifier
    from hypocurate.reader.v2 import figure_pass as FP
    from hypocurate.reader.figures import plots as L
    rules = L.figure_rules(P21)
    assert FP.label_parts("Shot 3", [(0, {}, "Shot 2")], rules) is not None
    assert FP.label_parts("Shot 3", [(0, {}, "Shot 2")], rules, numbers_as_ids=True) is None
