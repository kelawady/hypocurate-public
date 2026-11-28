"""The offline run under plan v2 (reader version 2; owner, 2026-11-28): values by tag and label, the sensitivity sets
that drop or add labels, the duplicate rule, and the human-curated records giving plan v1's results under plan v2.
Made-up records; no model call."""
import copy
import random

import pytest

from hypocurate import profiles as P
from hypocurate.offline import plan as PL
from hypocurate.offline import run as R1
from hypocurate.offline import run_v2 as R2
from hypocurate.reader import records as R
from hypocurate.reader.v2 import quotes as Q
from hypocurate.reader.v2 import records as V2
from hypocurate.scoring.reference_table import Cell, ReferenceRecord

P1, P2 = P.load("spall_strength"), P.load("spall_strength_v2")
PLAN1, PLAN2 = PL.load("spall_strength_v1", P1), PL.load("spall_strength_v2", P2)
LOC = Q.Located(R.PaperText([{"page": 1, "text": "made-up text: 1.2 1e5 295 M1 copper flyer fired from a gas gun"}]))


def human(n_papers=12, per=4, seed=7):
    rnd = random.Random(seed)
    out = []
    for p in range(n_papers):
        mat = f"M{p % 6}"
        for i in range(per):
            rate = 10 ** rnd.uniform(4, 7)
            spall = 10 ** (0.2 + 0.08 * (len(str(int(rate))) - 5) + rnd.gauss(0, 0.05))
            cells = {"material": Cell(mat), "spall_strength": Cell(f"{spall:.3f}", spall),
                     "strain_rate": Cell(f"{rate:.4g}", rate), "experiment_type": Cell("Planar Impact")}
            if i % 2:
                cells["initial_temperature"] = Cell("295", 295.0)
            out.append(ReferenceRecord(f"Paper{p}", f"S{i}", i, cells))
    return out


def test_human_records_under_plan_v2_give_plan_v1_s_results():
    ref = human()
    v1 = R1.test(R1.reference_records(ref, P1), PLAN1, P1, "human")
    v2 = R2.test(R2.reference_records(ref, P2), PLAN2, P2, "human")
    shared = set(v1["sets"]) & set(v2["sets"])
    assert {"primary", "exclude_assigned_temperature", "drop_explosively_driven", "widen_band_to_600k",
            "without_most_influential_paper"} <= shared
    for name in shared:
        a, b = v1["sets"][name], v2["sets"][name]
        assert (a["eligible"], a["reasons"], a["analysis"]) == (b["eligible"], b["reasons"], b["analysis"]), name
    assert v1["sets"]["primary"]["decision"]["verdict"] == v2["sets"]["primary"]["decision"]["verdict"]
    # every label set leaves the unlabelled human records alone
    for name, s in v2["sets"].items():
        if name.startswith("drop_") and name not in ("drop_explosively_driven",):
            assert s["eligible"] == v2["sets"]["primary"]["eligible"], name


def raw(field, text, unit, labels=(), tag="stated", **kw):
    return {"field": field, "text": text, "unit": unit, "tag": tag, "page": 1, "location": "p. 1",
            "quote": "made-up text", "figure": None, "labels": list(labels), **kw}


def reader_rec(i, spall, rate, labels_spall=(), labels_rate=(), material="M1", extra=()):
    rows = [raw("material", material, ""), raw("spall_strength", spall, "GPa", labels_spall),
            raw("strain_rate", rate, "s⁻¹", labels_rate), raw("initial_temperature", "295", "K"),
            raw("experiment_type", "copper flyer fired from a gas gun", ""), *extra]
    return V2.assemble(i, f"S{i}", rows, P2, LOC)


def specs():
    return R2.sets_of(PLAN2)


def test_values_enter_a_set_by_tag_and_every_label():
    rec = R2.reader_records([("PaperX", [reader_rec(0, "1.2", "1e5", labels_rate=["series value"])], {})], P2)[0]
    s = specs()
    assert R2.values_for(rec, s["primary"], P2)["strain_rate"][0] == pytest.approx(1e5)
    assert "strain_rate" not in R2.values_for(rec, s["drop_series_value"], P2)
    assert "strain_rate" not in R2.values_for(rec, s["stated_only"], P2)            # labelled: not "stated only"
    assert R2.values_for(rec, s["stated_only"], P2)["spall_strength"][0] == pytest.approx(1.2)


def test_dropping_a_label_lets_the_next_candidate_be_used():
    extra = [raw("strain_rate", "3e5", "s⁻¹", ["derived"], tag="calculated")]
    rec = R2.reader_records([("PaperX", [reader_rec(0, "1.2", "1e5", labels_rate=["series value"], extra=extra)],
                              {})], P2)[0]
    s = specs()
    # primary: a per-shot value (here a derived one) over a series value (decision 2b, ahead of the source priority)
    assert R2.values_for(rec, s["primary"], P2)["strain_rate"][0] == pytest.approx(3e5)
    assert R2.values_for(rec, s["drop_derived"], P2)["strain_rate"][0] == pytest.approx(1e5)
    assert "strain_rate" not in R2.values_for(rec, s["stated_only"], P2)


def test_outside_plausible_range_enters_only_the_set_that_adds_it():
    # 100,000 GPa: out of range, and its only reread (MPa: 100 GPa) is out of range too
    rec = R2.reader_records([("PaperX", [reader_rec(0, "100000", "1e5")], {})], P2)[0]
    s = specs()
    assert "spall_strength" not in R2.values_for(rec, s["primary"], P2)
    assert R2.values_for(rec, s["add_outside_plausible_range"], P2)["spall_strength"][0] == pytest.approx(1e5)


def test_a_reference_value_enters_through_its_label():
    rec = V2.assemble(0, "S0", [raw("material", "Cu", ""), raw("spall_strength", "1.2", "GPa"),
                                raw("strain_rate", "1e5", "s⁻¹")], P2, LOC)
    r = R2.reader_records([("PaperX", [rec], {})], P2)[0]
    s = specs()
    assert R2.values_for(r, s["primary"], P2)["bulk_sound_speed"][1] == V2.REFERENCE_TAG
    assert "bulk_sound_speed" not in R2.values_for(r, s["drop_reference_value"], P2)


def dup_rec(i, spall, rate, material="M1"):
    """A new record made from a figure point: every value it comes in with carries 'possible duplicate'."""
    rows = [raw("material", material, "", ["possible duplicate"]),
            raw("spall_strength", spall, "GPa", ["possible duplicate"]),
            raw("strain_rate", rate, "s⁻¹", ["possible duplicate"]),
            raw("initial_temperature", "295", "K", ["possible duplicate"]),
            raw("experiment_type", "copper flyer fired from a gas gun", "", ["possible duplicate"])]
    return V2.assemble(i, f"F{i}", rows, P2, LOC)


def test_the_duplicate_rule():
    a = reader_rec(0, "1.20", "1.0e5")
    dup = dup_rec(1, "1.21", "1.01e5")
    other = dup_rec(2, "1.50", "5e5")
    recs = R2.reader_records([("PaperX", [a, dup, other], {})], P2)
    assert [r.possible_duplicate for r in recs] == [False, True, True]
    s = specs()
    d = R2.decide(recs, s["primary"], P2, PLAN2["duplicate_rule"]["tolerance"])
    assert [d[r.identity][0] for r in recs] == ["eligible", R2.DUPLICATE, "eligible"]
    d = R2.decide(recs, s["keep_possible_duplicates"], P2, 0.02)
    assert [d[r.identity][0] for r in recs] == ["eligible", "eligible", "eligible"]
    d = R2.decide(recs, s["drop_possible_duplicate"], P2, 0.02)
    assert [d[r.identity][0] for r in recs] == ["eligible", "outcome_or_predictor_missing",
                                               "outcome_or_predictor_missing"]


def test_every_sensitivity_kind_of_plan_v2_is_known_and_the_sets_never_change_the_verdict():
    s = specs()
    assert set(s) == {"primary"} | {x["name"] for x in PLAN2["sensitivity"]}
    ref = human()
    out = R2.test(R2.reference_records(ref, P2), PLAN2, P2, "human")
    assert "decision" in out["sets"]["primary"] and all("decision" not in v for k, v in out["sets"].items()
                                                         if k != "primary")
    bad = copy.deepcopy(PLAN2)
    bad["sensitivity"].append({"name": "x", "kind": "nonsense"})
    with pytest.raises(PL.PlanError):
        R2.sets_of(bad)


def test_a_possible_duplicate_needs_both_values_close_to_be_left_out():
    a = reader_rec(0, "1.20", "1.0e5")
    same_spall = dup_rec(1, "1.20", "3.0e5")
    recs = R2.reader_records([("PaperX", [a, same_spall], {})], P2)
    d = R2.decide(recs, specs()["primary"], P2, 0.02)
    assert [d[r.identity][0] for r in recs] == ["eligible", "eligible"]


def test_a_new_figure_record_with_a_reference_value_is_still_a_possible_duplicate():
    # round 1, finding 3: Marsh's values (here copper's) are added by code without the label; the record is still one
    # made from a figure point, and the duplicate rule must see it
    a = reader_rec(0, "1.20", "1.0e5", material="Cu")
    dup = dup_rec(1, "1.21", "1.01e5", material="Cu")
    assert any(v.reference for v in dup.values) and dup.possible_duplicate
    assert not a.possible_duplicate
    recs = R2.reader_records([("PaperX", [a, dup], {})], P2)
    d = R2.decide(recs, specs()["primary"], P2, 0.02)
    assert [d[r.identity][0] for r in recs] == ["eligible", R2.DUPLICATE]


def test_plan_v2_1_s_duplicate_kind_leaves_out_figure_records_of_a_material_the_paper_has_own_records_of():
    # owner, 2026-11-28 (decision 1 after round 1): left out when the paper has any record of the same material that
    # did not come from a figure point; kept, labelled, when a material's only records are figure-point records
    plan = copy.deepcopy(PLAN2)
    plan["duplicate_rule"]["kind"] = "material_has_record_not_from_figure"
    own = reader_rec(0, "1.20", "1.0e5", material="M1")
    far = dup_rec(1, "1.90", "7.0e6", material="M1")       # not within 2%: plan v2 keeps it, v2.1 leaves it out
    alone = dup_rec(2, "1.50", "5e5", material="M2")       # M2 has only figure-point records
    recs = R2.reader_records([("PaperX", [own, far, alone], {})], P2)
    s1 = R2.sets_of(plan)
    d = R2.decide(recs, s1["primary"], P2, 0.02)
    assert [d[r.identity][0] for r in recs] == ["eligible", R2.DUPLICATE_OWN, "eligible"]
    d = R2.decide(recs, s1["keep_possible_duplicates"], P2, 0.02)
    assert [d[r.identity][0] for r in recs] == ["eligible", "eligible", "eligible"]
    d = R2.decide(recs, specs()["primary"], P2, 0.02)                 # plan v2, unchanged
    assert [d[r.identity][0] for r in recs] == ["eligible", "eligible", "eligible"]
    bad = copy.deepcopy(plan)
    bad["duplicate_rule"]["kind"] = "nonsense"
    with pytest.raises(PL.PlanError):
        R2.sets_of(bad)


def test_plan_v2_1_label_sets_act_on_the_outcome_and_predictor_only():
    # owner, 2026-11-28 (decision 5 after round 1)
    S_ = ["series value"]
    rows = [raw("material", "M1", "", S_), raw("spall_strength", "1.2", "GPa"),
            raw("initial_temperature", "295", "K", S_), raw("experiment_type", "copper flyer fired from a gas gun", "", S_)]
    shot_rate = V2.assemble(0, "S0", rows + [raw("strain_rate", "1e5", "s⁻¹")], P2, LOC)
    series_rate = V2.assemble(1, "S1", rows + [raw("strain_rate", "1e5", "s⁻¹", S_)], P2, LOC)
    recs = R2.reader_records([("PaperX", [shot_rate, series_rate], {})], P2)
    v21 = copy.deepcopy(PLAN2)
    v21["label_sets_scope"] = "outcome_and_predictor"
    for name in ("drop_series_value", "stated_only"):
        # plan v2: the series-labelled experiment type is dropped too, so the record cannot be placed (degenerate)
        d = R2.decide(recs, R2.sets_of(PLAN2)[name], P2, 0.02)
        assert [d[r.identity][0] for r in recs] == ["scope_not_confirmed", "outcome_or_predictor_missing"]
        # plan v2.1: only the outcome and predictor are judged by the set; the context keeps the primary set's rules
        d = R2.decide(recs, R2.sets_of(v21)[name], P2, 0.02)
        assert [d[r.identity][0] for r in recs] == ["eligible", "outcome_or_predictor_missing"]
    d = R2.decide(recs, R2.sets_of(v21)["stated_only"], P2, 0.02)
    assert [d[r.identity][0] for r in recs] == ["eligible", "outcome_or_predictor_missing"]
    # rule sets are untouched
    assert R2.sets_of(v21)["exclude_assigned_temperature"].primary_view is None
    bad = copy.deepcopy(PLAN2)
    bad["label_sets_scope"] = "nonsense"
    with pytest.raises(PL.PlanError):
        R2.sets_of(bad)


P21 = P.load("spall_strength_v2_1")


def _paper27_rows(temperature_on_first=True):
    rows = []
    for i in range(4):
        r = [raw("material", "AF9628", ""), raw("spall_strength", "1.2", "GPa"), raw("strain_rate", "1e5", "s⁻¹"),
             raw("experiment_type", "copper flyer fired from a gas gun", "")]
        if i == 0 and temperature_on_first:
            r.append(raw("initial_temperature", "73", "°C"))
        rows.append((i, f"FY18-{30 + i}", r, []))
    return rows


def test_profile_v2_1_assumed_room_temperature_paper_27():
    # owner, 2026-11-28 (at the plan v2.1 lock): Paper 27 states 73 °C for FY18-30 only (a footnote) and reports a
    # non-ambient test; its other shots get 295 K, labelled 'assumed room temperature'
    rows = _paper27_rows()
    assert V2.assume_room_temperature(rows, {"non_ambient_tests": "yes"}, P21) == 3
    recs = V2.assemble_all(rows, P21, LOC)
    t = recs[1].used["initial_temperature"]
    assert t.tag == V2.ASSUMED_TAG and t.value == pytest.approx(295) and t.labels == [V2.ASSUMED_ROOM]
    assert recs[0].used["initial_temperature"].value == pytest.approx(346.15)
    plan = PL.load("spall_strength_v2_1", P21)
    r2 = R2.reader_records([("Paper27", recs, {"non_ambient_tests": "yes"})], P21)
    sets = R2.sets_of(plan)
    d = R2.decide(r2, sets["primary"], P21, 0.02)
    assert [d[r.identity][0] for r in r2] == ["outside_band", "eligible", "eligible", "eligible"]
    d = R2.decide(r2, sets["exclude_assigned_temperature"], P21, 0.02)
    assert [d[r.identity][0] for r in r2] == ["outside_band", "scope_not_confirmed", "scope_not_confirmed",
                                             "scope_not_confirmed"]


def test_assumed_room_temperature_does_not_apply_to_an_unassigned_heated_series_or_under_profile_v2():
    # a paper that reports a non-ambient test but ties no temperature outside the band to a shot
    rows = _paper27_rows()
    rows[0][2][-1] = raw("initial_temperature", "295", "K")
    assert V2.assume_room_temperature(rows, {"non_ambient_tests": "yes"}, P21) == 0
    assert V2.assume_room_temperature(_paper27_rows(), {"non_ambient_tests": "yes"}, P2) == 0       # profile v2
    assert V2.assume_room_temperature(_paper27_rows(False), {"non_ambient_tests": "no"}, P21) == 0  # nothing stated
