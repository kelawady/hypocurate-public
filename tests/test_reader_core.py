"""The Stage A reader's core (hypocurate/reader; owner, 2026-11-27): values parsed and converted by code, every value's
checks and status, the source priority, the strict output schema, the ledger's budget and chain (CLAUDE.md rule 12,
Stage A), and one reading through a fake SDK (no model call; made-up papers and values only)."""
import json
from decimal import Decimal
from pathlib import Path

import anthropic
import httpx2
import pytest

from hypocurate import profiles as P
from hypocurate.reader import ledger as L
from hypocurate.reader import read as RD
from hypocurate.reader import records as R
from hypocurate.reader import values as V
from hypocurate.reader.client import ReaderClient

PROFILE = P.load("spall_strength")


# --- values -----------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("text,want", [
    ("3.2", (3.2, None, None, None, None)),
    ("3.2 ± 0.1", (3.2, 0.1, None, None, None)),
    ("(1.2 ± 0.1) × 10^5", (1.2e5, 1e4, None, None, None)),
    ("1.2×10⁵", (1.2e5, None, None, None, None)),
    ("10⁶", (1e6, None, None, None, None)),
    ("0.8–1.1", (0.95, None, 0.8, 1.1, None)),
    ("8–9×10^4", (85000.0, None, 80000.0, 90000.0, None)),   # the power applies to both ends (Paper 22)
    ("approximately 391", (391.0, None, None, None, None)),  # an approximation is read as the value
    ("∼200", (200.0, None, None, None, None)),
    ("< 0.05", (0.05, None, None, None, "<")),
    ("≥ 2", (2.0, None, None, None, ">=")),
    ("4.3 x 10^-2", (0.043, None, None, None, None)),
])
def test_values_are_parsed_as_written(text, want):
    p = V.parse(text)
    got = (p.value, p.uncertainty, p.low, p.high, p.bound)
    assert got == pytest.approx(want) if all(isinstance(x, float) for x in want if x is not None) else got == want


@pytest.mark.parametrize("text", ["", "not a number", None, "n/a",
                                  "1.2 x 10-3",   # a power whose caret was lost in the PDF text: not guessed
                                  "2×100",        # 2 × 10^0 or 200: not guessed
                                  "s⁻¹",          # a unit alone is not a value
                                  "a few", "ambient"])
def test_no_value_is_guessed(text):
    assert V.parse(text) is None


def test_a_plain_number_is_never_read_as_a_power_of_ten():
    """Found loading the real table: 105000 had been read as 10^5000."""
    assert V.parse("105000").value == 105000.0
    assert V.parse("10⁶").value == 1e6 and V.parse("2 × 10^2").value == 200.0


def test_units_are_converted_by_code_or_not_at_all():
    assert V.convert(V.parse("654"), "°C", "K").value == pytest.approx(927.15)
    assert V.convert(V.parse("2.85"), "km/s", "m/s").value == pytest.approx(2850)
    assert V.convert(V.parse("8.9"), "g cm−3", "g/cm³").value == pytest.approx(8.9)
    assert V.convert(V.parse("17.75"), "Mg/m3", "g/cm³").value == pytest.approx(17.75)   # megagrams per m³ (Paper 16)
    assert V.convert(V.parse("1738"), "kg/m3", "g/cm³").value == pytest.approx(1.738)
    assert V.convert(V.parse("1.2 ± 0.1"), "MPa", "GPa").uncertainty == pytest.approx(1e-4)
    assert V.convert(V.parse("5"), "furlongs per fortnight", "m/s") is None


# --- checks -----------------------------------------------------------------------------------------------------

PAGES = [{"page": 1, "text": "The spall strength of the alloy was 1.84 ± 0.05 GPa at a strain rate of 2.1 × 10^5 s−1."},
         {"page": 2, "text": "Table 1. Shot 7: impact velocity 412 m/s."}]
TEXT = R.PaperText(PAGES)
FIELDS = {f["name"]: f for f in PROFILE["fields"]}


def raw(**kw):
    base = {"field": "spall_strength", "text": "1.84 ± 0.05", "unit": "GPa", "tag": "stated", "page": 1,
            "location": "page 1, results", "quote": "spall strength of the alloy was 1.84 ± 0.05 GPa", "figure": None}
    return {**base, **kw}


def status(**kw):
    return R.check_value(raw(**kw), FIELDS, ("stated", "figure", "figure_by_eye"), TEXT)


def test_a_stated_value_with_its_quote_is_verified_and_converted():
    v = status()
    assert (v.status, v.value, v.uncertainty, v.quote_match) == ("verified", 1.84, 0.05, "exact")
    assert status(text="412", unit="m/s", field="impact_velocity", quote="Shot 7: impact velocity 412 m/s").value == 412


@pytest.mark.parametrize("kw,want", [
    ({"quote": None}, "missing_quote"),
    ({"quote": "  "}, "missing_quote"),
    ({"quote": "the spall strength was 2.5 GPa"}, "quote_not_found"),
    ({"text": "1.95"}, "number_not_in_quote"),
    ({"unit": "furlong"}, "unit_not_convertible"),
    ({"field": "colour"}, "unknown_field"),
    ({"tag": "calculated"}, "tag_not_allowed"),
])
def test_every_check_has_its_own_status(kw, want):
    assert status(**kw).status == want


def test_a_quote_is_found_across_line_breaks_ligatures_and_lost_spaces():
    text = R.PaperText([{"page": 1, "text": "the ﬂyer plate ensures sep-\naration of the target"}])
    assert text.find("flyer plate ensures separation") == "exact"
    assert text.find("theflyer plate") == "spaces_removed"


def test_a_figure_value_needs_its_figure_and_record_but_no_quote():
    """Owner, 2026-11-27: a figure value carries its figure identifier and measurement record instead of a quote, and
    is not rejected for lacking one."""
    ok = status(tag="figure", quote=None, figure="Fig. 2", text="1.80", measurement={"method": "vector", "reads": 3})
    assert ok.status == "verified" and ok.value == 1.80
    assert status(tag="figure", quote=None, figure=None, measurement={"m": 1}).status == "missing_figure"
    assert status(tag="figure", quote=None, figure="Fig. 2", measurement=None).status == "missing_figure"
    assert status(tag="figure_by_eye", quote=None, figure="Fig. 2", text="1.8",
                  measurement={"reader": "by eye"}).status == "verified"


def test_a_text_only_reading_allows_stated_values_only():
    v = R.check_value(raw(tag="figure", figure="Fig. 2", measurement={"m": 1}), FIELDS, RD.TEXT_ONLY_TAGS, TEXT)
    assert v.status == "tag_not_allowed"


def test_nothing_is_dropped():
    recs = R.check([{"label": "S1", "values": [raw(), raw(quote=None), raw(field="colour")],
                     "seen_only_in_figures": ["strain_rate", "colour"]}], PROFILE, ("stated",), TEXT)
    assert [v.status for v in recs[0].values] == ["verified", "missing_quote", "unknown_field"]
    assert recs[0].seen_only_in_figures == ["strain_rate"]


# --- source priority ---------------------------------------------------------------------------------------------

def value(tag, number, field="spall_strength"):
    return R.CheckedValue(field=field, text=str(number), unit="GPa", tag=tag, page=1, location="", quote="q",
                          figure=None, status="verified", value=number)


def test_code_applies_the_source_priority():
    rec = R.CheckedRecord(0, "S1", [value("figure", 1.70), value("stated", 1.84), value("figure_by_eye", 1.5)])
    pick = R.chosen(rec, PROFILE)["spall_strength"]
    assert (pick["status"], pick["value"].tag, pick["candidates"]) == ("used", "stated", 3)


def test_a_reading_by_eye_ranks_below_a_measured_figure_value():
    rec = R.CheckedRecord(0, "S1", [value("figure_by_eye", 1.5), value("figure", 1.70)])
    assert R.chosen(rec, PROFILE)["spall_strength"]["value"].tag == "figure"


def test_disagreeing_candidates_of_the_best_tag_are_a_conflict_and_none_is_used():
    rec = R.CheckedRecord(0, "S1", [value("stated", 1.84), value("stated", 2.10), value("figure", 1.84)])
    assert R.chosen(rec, PROFILE)["spall_strength"] == {"status": "conflict", "value": None, "candidates": 3}
    close = R.CheckedRecord(0, "S1", [value("stated", 1.84), value("stated", 1.85)])  # within the 2% tolerance
    assert R.chosen(close, PROFILE)["spall_strength"]["status"] == "used"


def test_unverified_candidates_are_never_used():
    bad = value("stated", 1.84)
    bad.status = "quote_not_found"
    assert R.chosen(R.CheckedRecord(0, "S1", [bad]), PROFILE) == {}


# --- the output schema --------------------------------------------------------------------------------------------

def test_the_output_schema_is_strict_and_built_from_the_profile():
    s = R.output_schema(PROFILE, ("stated",))

    def walk(node):
        if node.get("type") == "object":
            assert node["additionalProperties"] is False
            assert set(node["required"]) == set(node["properties"])
            for child in node["properties"].values():
                walk(child)
        if node.get("type") == "array":
            walk(node["items"])

    walk(s)
    value_props = s["properties"]["records"]["items"]["properties"]["values"]["items"]["properties"]
    assert value_props["field"]["enum"] == [f["name"] for f in PROFILE["fields"]]
    assert value_props["tag"]["enum"] == ["stated"]


# --- the ledger ---------------------------------------------------------------------------------------------------

USAGE = {"input_tokens": 20_000, "output_tokens": 5_000, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}


def ledger(tmp_path, budget="150"):
    return L.Ledger(tmp_path / "ledger.jsonl", Decimal(budget))


def reserve(led, out=64_000):
    return led.reserve(model="claude-sonnet-5-5", input_tokens=20_000, max_output_tokens=out, purpose="test",
                       paper="P", profile="spall_strength")


def test_the_reservation_is_the_input_plus_the_whole_output_limit():
    # (20000 + 1000 framing) × $2/M + 64000 × $10/M
    assert L.reservation_cost("claude-sonnet-5-5", 20_000, 64_000) == Decimal("0.682")


def test_the_cost_adds_cached_tokens_back_to_the_reported_input():
    """The Messages API reports input_tokens without the cached ones; prices.cost takes the total."""
    usage = {**USAGE, "cache_read_input_tokens": 10_000}
    # 20000 uncached × $2/M + 10000 cached × $0.20/M + 5000 × $10/M
    assert L.request_cost("claude-sonnet-5-5", usage) == Decimal("0.092")


def test_finished_requests_count_their_cost_and_open_ones_their_maximum(tmp_path):
    led = ledger(tmp_path)
    a = reserve(led)
    led.finish(a, usage=USAGE, served_model="claude-sonnet-5-5", stop_reason="end_turn", seconds=1.0)
    b = reserve(led)
    state = led.verify()
    assert state["spent"] == Decimal("0.09") and state["reserved_open"] == b.max_cost
    assert state["total"] == Decimal("0.09") + b.max_cost


def test_an_unknown_outcome_stays_counted_and_an_unsent_one_is_released(tmp_path):
    led = ledger(tmp_path)
    a, b = reserve(led), reserve(led)
    led.unknown(a, "ReadTimeout")
    led.unsent(b, "BadRequestError 400")
    assert led.total() == a.max_cost


def test_a_reservation_past_the_budget_is_refused(tmp_path):
    led = ledger(tmp_path, budget="1.00")
    reserve(led)                    # 0.682
    with pytest.raises(L.BudgetExceeded):
        reserve(led)                # would be 1.364
    assert len(led.entries()) == 1  # the refused reservation left no line


def test_a_broken_chain_or_a_settlement_without_its_reservation_is_refused(tmp_path):
    led = ledger(tmp_path)
    a = reserve(led)
    led.finish(a, usage=USAGE, served_model="m", stop_reason="end_turn", seconds=1.0)
    lines = led.path.read_text().splitlines()
    led.path.write_text(lines[0].replace('"test"', '"read_paper"') + "\n" + lines[1] + "\n")
    with pytest.raises(L.LedgerError, match="chain"):
        led.verify()
    with pytest.raises(L.LedgerError):
        reserve(led)
    led.path.write_text("")
    led._append(open(led.path, "a"), {"kind": "finish", "request_id": "nobody", "cost": "1"})
    with pytest.raises(L.LedgerError, match="without an open reservation"):
        led.verify()


# --- one reading through a fake SDK -----------------------------------------------------------------------------

class FakeMessage:
    def __init__(self, text, stop="end_turn", usage=USAGE, model="claude-sonnet-5-5"):
        self.content = [{"type": "text", "text": text}]
        self.stop_reason, self.model, self.usage = stop, model, dict(usage)


class FakeSDK:
    """Records every request; replays scripted outcomes: a FakeMessage, or an exception raised on opening the stream
    ("open") or while reading it ("read")."""

    def __init__(self, *outcomes):
        self.outcomes, self.sent, self.counted = list(outcomes), [], []
        sdk = self

        class Messages:
            def count_tokens(self, **kw):
                sdk.counted.append(kw)
                return type("C", (), {"input_tokens": 20_000})()

            def stream(self, **kw):
                sdk.sent.append(kw)
                outcome = sdk.outcomes.pop(0)

                class Stream:
                    def __enter__(self):
                        if isinstance(outcome, tuple) and outcome[0] == "open":
                            raise outcome[1]
                        return self

                    def __exit__(self, *a):
                        return False

                    def get_final_message(self):
                        if isinstance(outcome, tuple):
                            raise outcome[1]
                        return outcome
                return Stream()

        self.messages = Messages()


def answer(*values):
    return json.dumps({"paper": {"non_ambient_tests": "no", "quote": None},
                       "records": [{"label": "Shot 7", "values": list(values), "seen_only_in_figures": []}],
                       "notes": ""})


@pytest.fixture
def paper(tmp_path):
    pdf = tmp_path / "PaperX.pdf"
    pdf.write_bytes(b"%PDF-1.4 made-up bytes for a test")
    return RD.Paper("PaperX", pdf)


def run(paper, tmp_path, *outcomes, mode="pdf"):
    sdk = FakeSDK(*outcomes)
    led = ledger(tmp_path)
    result = RD.read(paper, PROFILE, ReaderClient(led, sdk_client=sdk), mode=mode, page_text={"pages": PAGES})
    return result, sdk, led


def test_a_reading_returns_checked_records_and_settles_the_ledger(paper, tmp_path):
    result, sdk, led = run(paper, tmp_path, FakeMessage(answer(raw(), raw(quote=None))))
    assert result.outcome == "read" and result.counts() == {"missing_quote": 1, "verified": 1}
    assert result.model == result.served_model == "claude-sonnet-5-5"
    assert [e["kind"] for e in led.entries()] == ["reserve", "finish"]
    assert led.verify()["spent"] == Decimal(result.cost) == Decimal("0.09")


def test_the_request_holds_the_pdf_the_schema_and_no_tool(paper, tmp_path):
    _, sdk, _ = run(paper, tmp_path, FakeMessage(answer(raw())))
    req = sdk.sent[0]
    doc = req["messages"][0]["content"][0]
    assert doc["type"] == "document" and doc["source"]["media_type"] == "application/pdf"
    assert "tools" not in req and req["model"] == RD.READER_MODEL
    assert req["output_config"]["format"]["schema"] == R.output_schema(PROFILE, RD.TEXT_ONLY_TAGS)


def test_the_reader_is_not_told_the_paper_id_the_claim_or_a_direction(paper, tmp_path):
    from test_profiles import DIRECTION
    _, sdk, _ = run(paper, tmp_path, FakeMessage(answer(raw())))
    req = sdk.sent[0]
    words = req["system"] + " ".join(b.get("text", "") for b in req["messages"][0]["content"])
    assert "PaperX" not in words
    assert DIRECTION.findall(words) == []


def test_the_output_schema_counts_toward_the_reservation(paper, tmp_path):
    _, sdk, led = run(paper, tmp_path, FakeMessage(answer(raw())))
    reserved = led.entries()[0]
    schema_bytes = len(json.dumps(sdk.sent[0]["output_config"]["format"]).encode())
    assert reserved["input_tokens_counted"] == 20_000 + schema_bytes


@pytest.mark.parametrize("stop,outcome", [("refusal", "refused"), ("max_tokens", "truncated")])
def test_a_refusal_or_a_truncated_answer_is_its_own_outcome_and_still_paid_for(paper, tmp_path, stop, outcome):
    result, _, led = run(paper, tmp_path, FakeMessage("{}", stop=stop))
    assert result.outcome == outcome and result.records == []
    assert led.verify()["spent"] == Decimal("0.09")


def test_an_unreadable_answer_is_its_own_outcome(paper, tmp_path):
    assert run(paper, tmp_path, FakeMessage("not json"))[0].outcome == "unreadable_answer"


def _status_error(code):
    request = httpx2.Request("POST", "https://example.invalid/v1/messages")
    return anthropic.APIStatusError("refused", response=httpx2.Response(code, request=request), body=None)


def test_a_provider_refusal_before_the_stream_opens_releases_the_reservation(paper, tmp_path):
    with pytest.raises(anthropic.APIStatusError):
        run(paper, tmp_path, ("open", _status_error(529)))
    led = ledger(tmp_path)
    assert [e["kind"] for e in led.entries()] == ["reserve", "unsent"] and led.total() == 0


def test_any_other_failure_keeps_the_reservation_counted(paper, tmp_path):
    with pytest.raises(TimeoutError):
        run(paper, tmp_path, ("read", TimeoutError("no answer")))
    led = ledger(tmp_path)
    assert [e["kind"] for e in led.entries()] == ["reserve", "unknown"] and led.total() > 0


def test_nothing_is_sent_past_the_budget(paper, tmp_path):
    sdk = FakeSDK(FakeMessage(answer(raw())))
    with pytest.raises(L.BudgetExceeded):
        RD.read(paper, PROFILE, ReaderClient(ledger(tmp_path, budget="0.50"), sdk_client=sdk), mode="pdf",
                page_text={"pages": PAGES})
    assert sdk.sent == []


def test_the_default_ledger_is_outside_the_repository():
    repo = Path(__file__).resolve().parents[1]
    assert not L.DEFAULT_PATH.resolve().is_relative_to(repo)
    assert L.BUDGET_USD == Decimal("150")


def test_a_power_of_ten_in_a_unit_multiplies_the_value_and_a_lost_caret_is_not_read():
    assert V.convert(V.parse("8.8"), "10^5 s^-1", "s⁻¹").value == pytest.approx(8.8e5)
    assert V.convert(V.parse("8.8"), "×10⁴ s⁻¹", "s⁻¹").value == pytest.approx(8.8e4)
    assert V.convert(V.parse("8.8"), "10 5 s-1", "s⁻¹") is None


def test_a_saved_reading_comes_back_as_it_was_checked(paper, tmp_path):
    result, _, _ = run(paper, tmp_path, FakeMessage(answer(raw(), raw(quote=None))))
    back = R.from_saved(json.loads(json.dumps(result.as_dict()))["records"])
    assert [v.status for v in back[0].values] == ["verified", "missing_quote"] and back[0].values[0].value == 1.84


def test_a_quote_is_found_through_a_font_that_replaces_brackets_and_plus_minus():
    """Paper 22's text layer: "(" -> \\x02, ")" -> \\x03, "±" -> \\x04, and a footnote letter glued to the next word."""
    text = R.PaperText([{"page": 4, "text": "aAluminum impactor 2 mm thickness \x02700\x0430 m/s, 5.8 GPa\x03."}])
    assert text.find("Aluminum impactor 2 mm thickness (700±30 m/s, 5.8 GPa)") == "letters_and_digits"
    assert text.find("(700±30)") is None   # too short to compare by letters and digits alone


def test_the_number_is_found_in_a_quote_copied_from_a_damaged_text_layer():
    text = R.PaperText([{"page": 4, "text": "aAluminum impactor 2 mm thickness \x02700\x0430 m/s, 5.8 GPa\x03."}])
    v = R.check_value(raw(field="impact_velocity", text="700±30", unit="m/s",
                          quote="Aluminum impactor 2 mm thickness 70030 m/s, 5.8 GPa."), FIELDS, ("stated",), text)
    assert (v.status, v.value, v.uncertainty) == ("verified", 700.0, 30.0)
