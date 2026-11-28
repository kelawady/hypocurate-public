"""Reader version 2, the quote check (owner, 2026-11-28, fix 3): the quote located with its position (exactly, with
spaces removed, by letters and digits, or by a near match), the number looked for in it and around it (every place the
quote occurs), and anything unconfirmed kept with the label "unverified". Made-up text only. No model call."""
from hypocurate.reader import records as R
from hypocurate.reader.v2 import quotes as Q

PAGES = [{"page": 1, "text": "Shots at 700 m/s gave a peak pressure of 5.8 GPa and a strain rate on unloading of "
                             "approxi-\nmately 4104 s1. The density is 2.71 g/cm3."},
         {"page": 2, "text": "The second set had a peak of 3.7 GPa and a strain rate on unloading of approxi-\n"
                             "mately 8–9104 s1 at all temperatures. Table 2: B1153 4.3 0.55 106 1.14"}]
L = Q.Located(R.PaperText(PAGES))


def test_a_quote_and_its_number_are_confirmed_as_in_stage_a():
    c = Q.check(L, "The density is 2.71 g/cm3", "2.71")
    assert (c.found, c.number, c.labels) == ("exact", "in_quote", [])


def test_a_number_just_after_a_cut_quote_is_found_at_the_right_occurrence():
    # the quote occurs twice; the first place holds 4×10^4, the second 8–9×10^4 (the text layer lost "×" and "^")
    for written in ("approximately 8–9×10^4", "approximately 4×10^4"):
        c = Q.check(L, "a strain rate on unloading of approxi", written)
        assert (c.found, c.number, c.labels) == ("exact", "near_quote", []), written


def test_a_number_that_is_nowhere_near_the_quote_is_kept_unverified():
    c = Q.check(L, "a strain rate on unloading of approxi", "approximately 5×10^4")
    assert c.found == "exact" and c.number is None and c.labels == [Q.UNVERIFIED]
    assert "not in or around" in c.reason


def test_a_quote_with_a_slip_is_found_by_a_near_match():
    c = Q.check(L, "The densty is 2.71 g/cm3", "2.71")                 # a letter missing: too short for near
    assert c.found is None and c.labels == [Q.UNVERIFIED]
    c = Q.check(L, "the second set had a peek of 3.7 GPa and a strain", "3.7")   # long enough: near
    assert c.found == "near" and c.ratio >= Q.NEAR_RATIO and c.number == "in_quote" and c.labels == []


def test_a_quote_not_in_the_paper_is_kept_unverified():
    c = Q.check(L, "this sentence is not anywhere in the made-up paper text", "5")
    assert c.found is None and c.labels == [Q.UNVERIFIED] and "not found" in c.reason


def test_two_digits_alone_are_never_matched_around_a_quote():
    # "10" would be among the digits of "8–9104"; fewer than DIGITS_MIN digits are never compared that way
    c = Q.check(L, "a strain rate on unloading of approxi", "10")
    assert c.number is None
