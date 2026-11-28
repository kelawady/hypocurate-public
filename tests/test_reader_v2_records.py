"""Reader version 2, records (owner, 2026-11-28, fix 4): every value kept with its labels; per field the value used by
the source priority and then profile v2's conflict preferences, the others kept as `alternate`; the plain acoustic
spall strength and the back-calculated pullback derived by code, labelled `derived` with their inputs' labels
(inherited). Made-up text only. No model call."""
import pytest

from hypocurate import profiles as P
from hypocurate.reader import records as R
from hypocurate.reader.v2 import quotes as Q
from hypocurate.reader.v2 import records as V2
from hypocurate.reader.v2 import units as U

PROFILE = P.load("spall_strength_v2")
PAGES = [{"page": 1, "text": "The density is 8.93 g/cm3 and the bulk sound speed 3940 m/s. Table 4: spall strength "
                             "1.20 GPa (acoustic) and 1.45 GPa (corrected). The pullback was 68 m/s. "
                             "The strain rate was 3×10^5 s−1 for all shots. Strain rates of 2-4 µs−1."}]
L = Q.Located(R.PaperText(PAGES))


def raw(field, text, unit, quote, tag="stated", location="text"):
    return {"field": field, "text": text, "unit": unit, "tag": tag, "page": 1, "location": location, "quote": quote}


def test_a_value_whose_quote_is_not_found_is_kept_labelled_unverified():
    v = V2.check(raw("initial_density", "8.93", "g/cm³", "a quote that is nowhere"), PROFILE, L)
    assert v.candidate and v.value == pytest.approx(8.93) and Q.UNVERIFIED in v.labels


def test_a_prefixed_reciprocal_unit_and_a_range_midpoint():
    v = V2.check(raw("strain_rate", "2-4", "µs⁻¹", "Strain rates of 2-4 µs−1"), PROFILE, L)
    assert v.candidate and v.value == pytest.approx(3e6) and (v.low, v.high) == (pytest.approx(2e6), pytest.approx(4e6))
    assert V2.RANGE_MIDPOINT in v.labels and U.UNIT_UNVERIFIED not in v.labels


def test_an_out_of_range_value_with_no_single_reread_is_kept_but_not_a_candidate():
    v = V2.check(raw("spall_strength", "900", "furlongs", "Table 4: spall strength"), PROFILE, L)
    assert v.status == "usable" and not v.candidate
    assert U.OUTSIDE_RANGE in v.labels and U.UNIT_UNVERIFIED in v.labels


def test_an_unknown_field_or_tag_is_not_data():
    assert V2.check(raw("colour", "red", "", "x"), PROFILE, L).status == "unknown_field"
    assert V2.check(raw("initial_density", "8.93", "g/cm³", "x", tag="memory"), PROFILE, L).status == "tag_not_allowed"


def test_decision_2a_the_acoustic_spall_strength_is_used_and_the_corrected_one_kept_as_alternate():
    a = V2.check(raw("spall_strength", "1.20", "GPa", "spall strength 1.20 GPa (acoustic)", location="Table 4"),
                 PROFILE, L)
    c = V2.check(raw("spall_strength", "1.45", "GPa", "1.45 GPa (corrected)", location="Table 4"), PROFILE, L)
    assert V2.METHOD_CORRECTED in c.labels and not any(l.startswith("method: ") for l in a.labels)
    used = V2.choose([c, a], PROFILE)
    assert used["spall_strength"] is a
    assert V2.ALTERNATE in c.labels and V2.CONFLICT not in c.labels and V2.ALTERNATE not in a.labels


def test_decision_2b_a_per_shot_value_over_a_series_value():
    s = V2.check(dict(raw("strain_rate", "3×10^5", "s⁻¹", "The strain rate was 3×10^5 s−1 for all shots"),
                      labels=[V2.SERIES]), PROFILE, L)
    p = V2.check(raw("strain_rate", "2-4", "µs⁻¹", "Strain rates of 2-4 µs−1"), PROFILE, L)
    used = V2.choose([s, p], PROFILE)
    assert used["strain_rate"] is p and V2.ALTERNATE in s.labels and V2.SERIES in s.labels


def test_decision_2c_a_table_over_the_text():
    t = V2.check(raw("spall_pullback_velocity", "68", "m/s", "The pullback was 68 m/s", location="text"), PROFILE, L)
    tb = V2.check(raw("spall_pullback_velocity", "70", "m/s", "The pullback was 68 m/s", location="Table 4"), PROFILE, L)
    assert V2.choose([t, tb], PROFILE)["spall_pullback_velocity"] is tb and V2.ALTERNATE in t.labels


def test_decision_2d_stated_over_calculated_by_the_source_priority():
    s = V2.check(raw("spall_strength", "1.20", "GPa", "spall strength 1.20 GPa (acoustic)"), PROFILE, L)
    d = V2.Value2("spall_strength", "1.5", "GPa", "calculated", None, "derived", None, None, value=1.5,
                  labels=[V2.DERIVED])
    used = V2.choose([d, s], PROFILE)
    assert used["spall_strength"] is s and V2.ALTERNATE in d.labels


def test_decision_2f_two_same_kind_values_the_first_used_both_labelled_conflict():
    a = V2.check(raw("initial_density", "8.93", "g/cm³", "The density is 8.93 g/cm3"), PROFILE, L)
    b = V2.check(raw("initial_density", "8.50", "g/cm³", "The density is 8.93 g/cm3"), PROFILE, L)
    used = V2.choose([a, b], PROFILE)
    assert used["initial_density"] is a
    assert V2.CONFLICT in a.labels and {V2.CONFLICT, V2.ALTERNATE} <= set(b.labels) and V2.ALTERNATE not in a.labels


def test_agreeing_candidates_are_not_labelled():
    a = V2.check(raw("initial_density", "8.93", "g/cm³", "The density is 8.93 g/cm3"), PROFILE, L)
    b = V2.check(raw("initial_density", "8.94", "g/cm³", "The density is 8.93 g/cm3"), PROFILE, L)
    V2.choose([a, b], PROFILE)
    assert not ({V2.ALTERNATE, V2.CONFLICT} & (set(a.labels) | set(b.labels)))


def test_the_acoustic_spall_strength_is_derived_with_inherited_labels():
    rho = V2.check(raw("initial_density", "8.93", "g/cm³", "nowhere"), PROFILE, L)          # unverified
    cb = V2.check(raw("bulk_sound_speed", "3940", "m/s", "the bulk sound speed 3940 m/s"), PROFILE, L)
    du = V2.check(dict(raw("spall_pullback_velocity", "68", "m/s", "The pullback was 68 m/s"), labels=["by eye"]),
                  PROFILE, L)
    (d,) = V2.derive({"initial_density": rho, "bulk_sound_speed": cb, "spall_pullback_velocity": du}, PROFILE)
    assert d.field == "spall_strength" and d.tag == "calculated" and d.formula == "spall_acoustic"
    assert d.value == pytest.approx(0.5 * 8930 * 3940 * 68 * 1e-9)
    assert d.inputs == {"initial_density": pytest.approx(8.93), "bulk_sound_speed": 3940, "spall_pullback_velocity": 68}
    assert set(d.labels) == {V2.DERIVED, Q.UNVERIFIED, "by eye"}


def test_the_pullback_is_back_calculated_from_an_acoustic_spall_strength_only():
    rho = V2.check(raw("initial_density", "8.93", "g/cm³", "The density is 8.93 g/cm3"), PROFILE, L)
    cb = V2.check(raw("bulk_sound_speed", "3940", "m/s", "the bulk sound speed 3940 m/s"), PROFILE, L)
    sp = V2.check(raw("spall_strength", "1.20", "GPa", "spall strength 1.20 GPa (acoustic)"), PROFILE, L)
    (d,) = V2.derive({"initial_density": rho, "bulk_sound_speed": cb, "spall_strength": sp}, PROFILE)
    assert d.field == "spall_pullback_velocity" and d.value == pytest.approx(2 * 1.20e9 / (8930 * 3940))
    assert d.labels == [V2.DERIVED]
    corrected = V2.check(raw("spall_strength", "1.45", "GPa", "1.45 GPa (corrected)"), PROFILE, L)
    assert V2.derive({"initial_density": rho, "bulk_sound_speed": cb, "spall_strength": corrected}, PROFILE) == []


def test_nothing_is_derived_without_all_inputs():
    rho = V2.check(raw("initial_density", "8.93", "g/cm³", "The density is 8.93 g/cm3"), PROFILE, L)
    du = V2.check(raw("spall_pullback_velocity", "68", "m/s", "The pullback was 68 m/s"), PROFILE, L)
    assert V2.derive({"initial_density": rho, "spall_pullback_velocity": du}, PROFILE) == []


P27 = Q.Located(R.PaperText([{"page": 1, "text": "Table 4: AF9628 (this work) 2.33 1.37 5.5 6.8 BCT. Table 2: shot "
                                                 "FY16-39 pullback 289 m/s. Density 7.86 g/cm3, bulk sound speed "
                                                 "4560 m/s."}]))


def test_decision_2b_ahead_of_2d_paper_27_the_per_shot_derived_value_over_the_stated_series_value():
    # Paper 27's case (made-up text): Table 4 states one acoustic (5.5) and one corrected (6.8) spall strength for the
    # whole material; the shot's pullback with the printed constants gives its own acoustic value. Owner, 2026-11-28:
    # per shot wins over series, ahead of stated over derived; the stated series values are kept as alternates.
    raws = [dict(raw("spall_strength", "5.5", "GPa", "AF9628 (this work) 2.33 1.37 5.5 6.8", location="Table 4"),
                 labels=[V2.SERIES]),
            dict(raw("spall_strength", "6.8", "GPa", "AF9628 (this work) 2.33 1.37 5.5 6.8",
                     location="Table 4 (R&S corrected)"), labels=[V2.SERIES]),
            raw("spall_pullback_velocity", "289", "m/s", "shot FY16-39 pullback 289 m/s", location="Table 2"),
            raw("initial_density", "7.86", "g/cm³", "Density 7.86 g/cm3"),
            raw("bulk_sound_speed", "4560", "m/s", "bulk sound speed 4560 m/s")]
    rec = V2.assemble(0, "FY16-39", raws, PROFILE, P27)
    used = rec.used["spall_strength"]
    assert used.tag == "calculated" and used.formula == "spall_acoustic" and V2.DERIVED in used.labels
    assert used.value == pytest.approx(0.5 * 7860 * 4560 * 289 * 1e-9)          # 5.18 GPa, per shot
    stated = [v for v in rec.values if v.field == "spall_strength" and v.tag == "stated"]
    assert len(stated) == 2 and all({V2.ALTERNATE, V2.SERIES} <= set(v.labels) for v in stated)
    assert V2.METHOD_CORRECTED in stated[1].labels and V2.ALTERNATE not in used.labels


def test_a_series_value_that_agrees_with_the_per_shot_value_is_used_by_the_source_priority():
    s = V2.check(dict(raw("spall_strength", "1.20", "GPa", "spall strength 1.20 GPa (acoustic)"), labels=[V2.SERIES]),
                 PROFILE, L)
    d = V2.Value2("spall_strength", "1.21", "GPa", "calculated", None, "derived", None, None, value=1.21,
                  labels=[V2.DERIVED])
    assert V2.choose([d, s], PROFILE)["spall_strength"] is s and not ({V2.ALTERNATE} & set(d.labels))


P22 = Q.Located(R.PaperText([{"page": 2, "text": "Metals selected were aluminum AD1 and magnesium Mg95. The aluminum "
                                                 "AD1 contains wt % Al: 99.3; Fe: 0.3. Shot 7: pullback 120 m/s. "
                                                 "The density is 2710 kg/m3."}]))


def test_reference_values_fill_only_empty_fields_and_carry_their_entry_and_mapping():
    # owner, 2026-11-28: a commercially pure grade maps to the element's entry or its commercially pure grade
    # (aluminium: ALUMINUM, 1100); the value carries "reference value" and a note naming the Marsh entry
    raws = [raw("material", "aluminum AD1", "", "aluminum AD1 and magnesium Mg95"),
            raw("synthesis_method", "wt % Al: 99.3", "", "AD1 contains wt % Al: 99.3"),
            raw("spall_pullback_velocity", "120", "m/s", "Shot 7: pullback 120 m/s"),
            raw("initial_density", "2710", "kg/m³", "The density is 2710 kg/m3")]
    rec = V2.assemble(0, "7", raws, PROFILE, P22)
    assert rec.used["initial_density"].tag == "stated"                      # the paper's own value: no reference
    assert not any(v.reference for v in rec.values if v.field == "initial_density")
    cb = rec.used["bulk_sound_speed"]
    assert cb.tag == V2.REFERENCE_TAG and cb.labels == [V2.REFERENCE_VALUE] and cb.value == pytest.approx(5380)
    assert cb.reference["marsh_name"] == "ALUMINUM, 1100" and cb.reference["match"] == "commercially pure grade"
    assert "ALUMINUM, 1100, p. 165" in cb.location and "mapped" in cb.location
    sp = rec.used["spall_strength"]
    assert sp.formula == "spall_acoustic" and set(sp.labels) == {V2.DERIVED, V2.REFERENCE_VALUE}   # inherited
    assert sp.value == pytest.approx(0.5 * 2710 * 5380 * 120 * 1e-9)


def test_an_exact_name_reference_value_and_no_value_without_a_match():
    rec = V2.assemble(0, "a", [raw("material", "Cu", "", "x")], PROFILE, L)
    assert {f: v.reference["match"] for f, v in rec.used.items() if v.reference} == \
        {"initial_density": "exact name", "bulk_sound_speed": "exact name"}
    assert "mapped" not in rec.used["bulk_sound_speed"].location
    assert not any(v.reference for v in V2.assemble(0, "b", [raw("material", "aluminum AD1", "", "x")], PROFILE,
                                                       L).values)              # purity not stated
    assert not any(v.reference for v in V2.assemble(0, "c", [], PROFILE, L).values)


def test_the_reader_cannot_give_a_reference_value_itself():
    assert V2.check(raw("initial_density", "8.93", "g/cm³", "x", tag="reference"), PROFILE, L).status == \
        "tag_not_allowed"


def test_a_reference_value_never_outranks_a_paper_s_value():
    stated = V2.check(raw("initial_density", "8.93", "g/cm³", "The density is 8.93 g/cm3"), PROFILE, L)
    ref = V2.Value2("initial_density", "8.924", "g/cm³", V2.REFERENCE_TAG, 57, "Marsh", None, None, value=8.924,
                    labels=[V2.REFERENCE_VALUE])
    assert V2.choose([ref, stated], PROFILE)["initial_density"] is stated


P13 = Q.Located(R.PaperText([{"page": 2, "text": "different sample thicknesses were used to evaluate the loading rate, "
                                                 "which varied from about 0.13–1.5×10^6 s−1. The second set corresponds "
                                                 "to target thicknesses of about 1 mm, where the rate is about 10^6/s."}]))


def test_profile_v2_1_a_series_value_for_the_narrower_group_wins_paper_13():
    # owner, 2026-11-28 (decision 3 after round 1): "samples about 1 mm thick" over "all samples"
    import copy as _copy
    v21 = {**PROFILE, "conflict_preferences": [dict(x) for x in PROFILE["conflict_preferences"]]
           + [{"kind": "narrower_series", "prefer": "narrower group"}]}
    general = raw("strain_rate", "0.13–1.5×10^6", "s⁻¹", "the loading rate, which varied from about 0.13–1.5×10^6 s−1")
    thin = raw("strain_rate", "10^6", "s⁻¹", "where the rate is about 10^6/s")
    for r in (general, thin):
        r["labels"] = [V2.SERIES, "not strictly the field"]
    rows = [(i, f"thick {i}", [dict(general)], []) for i in range(5)] + \
           [(5 + i, f"thin {i}", [dict(general), dict(thin)], []) for i in range(4)]
    V2._series_group_sizes(rows)
    assert rows[0][2][0]["series_group_size"] == 9 and rows[5][2][1]["series_group_size"] == 4
    recs = V2.assemble_all(rows, v21, P13)
    thick, thin_rec = recs[0], recs[5]
    assert thick.used["strain_rate"].value == pytest.approx(0.815e6) and V2.RANGE_MIDPOINT in thick.used["strain_rate"].labels
    assert thin_rec.used["strain_rate"].value == pytest.approx(1e6)
    alt = [v for v in thin_rec.values if v.field == "strain_rate" and v is not thin_rec.used["strain_rate"]][0]
    assert V2.ALTERNATE in alt.labels and V2.CONFLICT not in alt.labels
    # profile v2 (locked) has no such preference: the two disagree and the first is used, both labelled conflict
    v2 = V2.assemble_all(rows, PROFILE, P13)[5]
    assert v2.used["strain_rate"].value == pytest.approx(0.815e6) and V2.CONFLICT in v2.used["strain_rate"].labels


def test_the_profile_loader_accepts_the_optional_narrower_series_preference_once():
    import json
    raw_p = json.loads((P.HERE / "spall_strength_v2.json").read_text(encoding="utf-8"))
    by_name = {f["name"]: f for f in raw_p["fields"]}
    ok = {**raw_p, "conflict_preferences": raw_p["conflict_preferences"] + [{"kind": "narrower_series",
                                                                             "prefer": "narrower group"}]}
    P._check_v2(ok, by_name)
    twice = {**raw_p, "conflict_preferences": ok["conflict_preferences"] + [{"kind": "narrower_series", "prefer": "x"}]}
    with pytest.raises(P.ProfileError, match="at most one"):
        P._check_v2(twice, by_name)


@pytest.mark.parametrize("text, unit", [("10^4 s^-1", ""), ("10^4 s-1", ""), ("10^{6} s^{-1}", ""), ("10^5/s", ""),
                                        ("10^4 s^-1", "s^-1")])
def test_a_bare_power_of_ten_followed_by_a_unit_is_read_as_the_power(text, unit):
    # owner, 2026-11-28 (decision 6 after round 1): Stage A's frozen parser reads these as 10; version 2 does not
    expected = {"10^4 s^-1": 1e4, "10^4 s-1": 1e4, "10^{6} s^{-1}": 1e6, "10^5/s": 1e5}[text]
    v = V2.check(raw("strain_rate", text, unit, "x"), PROFILE, L)
    assert v.candidate and v.value == pytest.approx(expected) and U.OUTSIDE_RANGE not in v.labels
    from hypocurate.reader import values as RV
    assert RV.parse("10^4 s^-1").value == 10.0          # Stage A's parser, frozen, unchanged


def _v21():
    return {**PROFILE, "conflict_preferences": [dict(x) for x in PROFILE["conflict_preferences"]]
            + [{"kind": "narrower_series", "prefer": "narrower group"},
               {"kind": "not_strictly_last", "prefer": "any other allowed candidate"}]}


def test_profile_v2_1_a_not_strictly_value_yields_to_any_other_candidate_paper_10():
    # owner, 2026-11-28 (decision 6 after round 1): Paper 10's model-imposed rate against the steepest-slope rate
    # derived from the shot's trace. Without the rule the stated value wins by its tag.
    model = raw("strain_rate", "10^4 s^-1", "", "Imposed strain rate in the model")
    model["labels"] = ["not strictly the field"]
    trace = V2.Value2("strain_rate", "1.7e5", "s⁻¹", "figure", 2, "derived: unloading of the trace", None, None,
                      value=1.7e5, labels=[V2.DERIVED, "from figure"], formula="strain_rate_from_unloading")
    m = V2.check(model, _v21(), L)
    used = V2.choose([m, trace], _v21())["strain_rate"]
    assert used is trace and V2.ALTERNATE in m.labels and m.value == pytest.approx(1e4)
    m2 = V2.check(model, PROFILE, L)
    assert V2.choose([m2, trace], PROFILE)["strain_rate"] is m2        # profile v2 (locked): no such preference


def test_profile_v2_1_a_not_strictly_value_is_used_when_it_is_the_only_candidate_paper_13():
    general = raw("strain_rate", "0.13–1.5×10^6", "s⁻¹", "the loading rate, which varied from about 0.13–1.5×10^6 s−1")
    general["labels"] = [V2.SERIES, "not strictly the field"]
    rec = V2.assemble(0, "thick 1", [general], _v21(), P13)
    sr = rec.used["strain_rate"]
    assert sr.value == pytest.approx(0.815e6) and "not strictly the field" in sr.labels


@pytest.mark.parametrize("text, low, high", [("(0.13–1.5)×10^6 s^-1", 0.13e6, 1.5e6), ("(0.13-1.5)x10^6 s^-1", 0.13e6, 1.5e6),
                                             ("( 2 – 5 ) × 10^{5} s^{-1}", 2e5, 5e5), ("(1-3)×10^4/s", 1e4, 3e4)])
def test_a_range_in_brackets_sharing_one_power_of_ten_is_read_as_a_range_paper_13(text, low, high):
    # a bug found in development round 2 (2026-11-28): the second reading of Paper 13 wrote its loading rate as
    # "(0.13–1.5)×10^6 s^-1", which neither parser read, so 25 thick samples had no strain rate. Version 2 only.
    v = V2.check(raw("strain_rate", text, "", "x"), PROFILE, L)
    assert v.candidate and v.low == pytest.approx(low) and v.high == pytest.approx(high)
    assert v.value == pytest.approx((low + high) / 2) and V2.RANGE_MIDPOINT in v.labels
    from hypocurate.reader import values as RV
    assert RV.parse("(0.13–1.5)×10^6 s^-1") is None                    # Stage A's parser, frozen, unchanged


def test_brackets_are_removed_only_around_a_range_followed_by_a_power_of_ten():
    assert V2.parse_value("(0.13–1.5)×10^6")[0].low == pytest.approx(0.13e6)
    for text in ("(1.5)×10^6", "(0.13–1.5)", "2.3 (0.4)", "(a–b)×10^6"):
        from hypocurate.reader import values as RV
        assert V2.parse_value(text) == (RV.parse(text), None)


# --- scope decided by a value's quote on several records; a value derived from a per-shot input is per shot ---------
# (owner, 2026-11-28, before the freeze, a bug: Paper 27's re-read gave the abstract's 6.8 GPa to all 15 shots and it
# was used over each shot's own acoustic value, which inherited 'series value' from the series density and sound speed)

P27B = Q.Located(R.PaperText([{"page": 1, "text": "In the abstract, a spall strength of 6.8 GPa are reported. The density "
                                                  "of the steel was 7.77 g/cm3 and its bulk sound speed 4605 m/s. "
                                                  "Table 2: FY16-39 pullback 303 m/s; FY16-40 pullback 307 m/s; "
                                                  "FY16-47 pullback 299 m/s; FY16-48 spall strength 5.2 GPa; "
                                                  "FY16-49 spall strength 5.2 GPa."}]))


def _p27_rows():
    abstract = raw("spall_strength", "6.8", "GPa", "a spall strength of 6.8 GPa are reported", location="Abstract")
    rho = dict(raw("initial_density", "7.77", "g/cm³", "The density of the steel was 7.77 g/cm3"), labels=[V2.SERIES])
    cb = dict(raw("bulk_sound_speed", "4605", "m/s", "its bulk sound speed 4605 m/s"), labels=[V2.SERIES])
    rows = []
    for i, (shot, du) in enumerate((("FY16-39", "303"), ("FY16-40", "307"), ("FY16-47", "299"))):
        own = raw("spall_pullback_velocity", du, "m/s", f"{shot} pullback {du} m/s", location="Table 2")
        # the reading gave the abstract's value as this shot's own (scope "shot", no label) on two of the three
        a = dict(abstract, labels=[V2.SERIES] if i == 0 else [])
        rows.append((i, shot, [a, dict(rho), dict(cb), own], []))
    return rows


def test_paper_27_the_abstract_s_value_on_several_records_is_a_series_value_and_each_shot_s_own_value_is_used():
    rows = _p27_rows()
    V2._series_by_repetition(rows)
    V2._series_group_sizes(rows)
    for _, _, raws, _ in rows:
        assert V2.SERIES in raws[0]["labels"] and raws[0]["series_group_size"] == 3
    v21 = P.load("spall_strength_v2_1")
    for rec, du in zip(V2.assemble_all(rows, v21, P27B), (303, 307, 299)):
        used = rec.used["spall_strength"]
        assert used.formula == "spall_acoustic" and used.value == pytest.approx(0.5 * 7770 * 4605 * du * 1e-9)
        assert V2.SERIES in used.labels                     # the inherited label stays (the label sets use it)
        abstract = [v for v in rec.values if v.field == "spall_strength" and v.tag == "stated"][0]
        assert {V2.SERIES, V2.ALTERNATE} <= set(abstract.labels) and abstract.value == pytest.approx(6.8)


def test_a_table_row_quoted_for_one_record_keeps_its_per_shot_scope():
    rows = [(0, "FY16-48", [raw("spall_strength", "5.2", "GPa", "FY16-48 spall strength 5.2 GPa")], []),
            (1, "FY16-49", [raw("spall_strength", "5.2", "GPa", "FY16-49 spall strength 5.2 GPa")], [])]
    V2._series_by_repetition(rows)
    assert all(V2.SERIES not in r[2][0].get("labels", []) for r in rows)        # same value, each its own row
    rec = V2.assemble_all(rows, P.load("spall_strength_v2_1"), P27B)[0]
    assert V2.SERIES not in rec.used["spall_strength"].labels


def test_a_value_derived_only_from_series_values_is_a_series_value_for_the_preferences():
    # every input stated once for the series: the derived value is the same on every shot, so it is a series value
    rho = dict(raw("initial_density", "7.77", "g/cm³", "The density of the steel was 7.77 g/cm3"), labels=[V2.SERIES])
    cb = dict(raw("bulk_sound_speed", "4605", "m/s", "its bulk sound speed 4605 m/s"), labels=[V2.SERIES])
    du = dict(raw("spall_pullback_velocity", "303", "m/s", "FY16-39 pullback 303 m/s"), labels=[V2.SERIES])
    shot_value = raw("spall_strength", "5.2", "GPa", "FY16-48 spall strength 5.2 GPa")
    rec = V2.assemble(0, "x", [rho, cb, du, shot_value], P.load("spall_strength_v2_1"), P27B)
    assert rec.used["spall_strength"].tag == "stated" and rec.used["spall_strength"].value == pytest.approx(5.2)
    derived = [v for v in rec.values if v.formula == "spall_acoustic"][0]
    assert derived.series_inputs_only is True and V2.ALTERNATE in derived.labels
    # against a stated series value it does not count as per shot: the source priority decides (stated over calculated)
    abstract = dict(raw("spall_strength", "6.8", "GPa", "a spall strength of 6.8 GPa are reported"), labels=[V2.SERIES])
    rec = V2.assemble(0, "x", [dict(rho), dict(cb), dict(du), abstract], P.load("spall_strength_v2_1"), P27B)
    assert rec.used["spall_strength"].tag == "stated" and rec.used["spall_strength"].value == pytest.approx(6.8)


# owner, 2026-11-28, before the freeze: a derived value counts as the shot's own only when its per-shot inputs are
# values the paper prints for that shot; a value derived from a figure reading does not outrank a printed series value

def _trace_rate(value):
    cb = dict(raw("bulk_sound_speed", "4605", "m/s", "its bulk sound speed 4605 m/s"), labels=[V2.SERIES])
    cbv = V2.check(cb, P.load("spall_strength_v2_1"), P27B)
    trace = V2.Value2("spall_pullback_velocity", "305", "m/s", "figure", None, "fig. 4, trace FY16-39", None, "fig4",
                      value=305.0, labels=["from figure"])
    return V2._derived("strain_rate", value, "s⁻¹", "strain_rate_from_unloading",
                       {"bulk_sound_speed": cbv, "spall_pullback_velocity": trace},
                       V2._inherit(cbv, trace), "derived: unloading of the trace")


def test_paper_27_a_trace_derived_strain_rate_does_not_beat_the_printed_series_rate():
    v21 = P.load("spall_strength_v2_1")
    printed = V2.check(dict(raw("strain_rate", "approximately 1.1×10^5", "s⁻¹", "its bulk sound speed 4605 m/s"),
                            labels=[V2.SERIES]), v21, P27B)
    derived = _trace_rate(8.1e4)
    assert derived.series_inputs_only is True and V2.is_series(derived)        # from a figure reading: not per shot
    assert V2.choose([printed, derived], v21)["strain_rate"] is printed and V2.ALTERNATE in derived.labels


def test_a_figure_derived_value_still_beats_not_strictly_and_is_used_where_the_paper_prints_nothing():
    v21 = P.load("spall_strength_v2_1")
    model = V2.check(dict(raw("strain_rate", "10^4 s^-1", "", "its bulk sound speed 4605 m/s"),
                          labels=[V2.SERIES, "not strictly the field"]), v21, P27B)
    derived = _trace_rate(1.7e5)
    assert V2.choose([model, derived], v21)["strain_rate"] is derived            # not strictly the field: used last
    assert V2.choose([_trace_rate(1.7e5)], v21)["strain_rate"].value == pytest.approx(1.7e5)   # nothing printed
