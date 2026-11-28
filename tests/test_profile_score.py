"""Scoring against the human-curated reference (hypocurate/scoring; final phase, Stage A): the reference table's
loader, record matching, the five outcomes per field, the tolerance, metrics, and the development/test split. Made-up
tables and records only; the split is checked against the per-paper record counts, an aggregate."""
from pathlib import Path

import openpyxl
import pytest

from hypocurate import profiles as P
from hypocurate.reader import records as R
from hypocurate.scoring import profile_score as S
from hypocurate.scoring import reference_table as T
from hypocurate.scoring import split

PROFILE = P.load("spall_strength")
COLUMNS = list(PROFILE["scoring"]["reference_columns"])


def table(tmp_path, rows, header=None):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["A title row"])
    ws.append(header or ["sheet"] + COLUMNS)
    for r in rows:
        ws.append([r.get(c) for c in ["sheet"] + COLUMNS])
    path = tmp_path / "reference.xlsx"
    wb.save(path)
    return path


ROWS = [
    {"sheet": "PaperA", "Sample ID": "S-1", "Metal Symbol": "Cu", "Spall Strength (GPa)": "1.20±0.05",
     "Strain Rate (s⁻¹)": 2.0e5, "Impact Velocity (m/s)": 300, "Initial Temperature (K)": 298},
    {"sheet": "PaperA", "Sample ID": "S-2", "Metal Symbol": "Cu", "Spall Strength (GPa)": 1.40,
     "Strain Rate (s⁻¹)": "-", "Impact Velocity (m/s)": 450, "Initial Temperature (K)": 298},
    {"sheet": "PaperB", "Sample ID": "B1", "Metal Symbol": "Ta", "Spall Strength (GPa)": "5.1-5.5",
     "Grain Size (µm)": "27 (Austenite); 65 (Ferrite)"},
]


def test_the_reference_table_is_read_as_the_profile_says(tmp_path):
    t = T.load(table(tmp_path, ROWS), PROFILE)
    assert len(t.records) == 3 and t.papers() == ["PaperA", "PaperB"] and len(t.sha256) == 64
    a1, a2, b1 = t.records
    assert (a1.cells["spall_strength"].value, a1.cells["material"].text) == (1.20, "Cu")
    assert "strain_rate" not in a2.cells  # "-" is not reported
    assert (b1.cells["spall_strength"].low, b1.cells["spall_strength"].high) == (5.1, 5.5)
    assert b1.cells["grain_size"].value is None and t.unreadable_numbers == 1  # kept as text, not guessed


def test_a_table_with_other_columns_is_refused(tmp_path):
    with pytest.raises(T.ReferenceTableError):
        T.load(table(tmp_path, ROWS, header=["sheet"] + COLUMNS[:-1] + ["Colour"]), PROFILE)


def given(tag="stated", **values):
    out = {}
    for k, v in values.items():
        if isinstance(v, tuple):
            out[k] = S.Given(f"{v[0]}-{v[1]}", (v[0] + v[1]) / 2, v[0], v[1], tag)
        elif isinstance(v, (int, float)):
            out[k] = S.Given(str(v), float(v), tag=tag)
        else:
            out[k] = S.Given(v, tag=tag)
    return out


def reader(paper, label, unverified=(), **values):
    return S.ReaderRecord(paper, label, given(**values), set(unverified))


@pytest.fixture
def reference(tmp_path):
    return T.load(table(tmp_path, ROWS), PROFILE).records


def outcomes_of(result, paper=None, label=None):
    return {o.field: o.outcome for o in result if (paper is None or o.paper == paper)
            and (label is None or o.reader_label == label)}


def test_records_match_by_label_first_then_by_anchors(reference):
    reads = [reader("PaperA", "s 1", material="Cu", spall_strength=1.2, impact_velocity=300),   # label "S-1"
             reader("PaperA", "Shot two", material="Cu", spall_strength=1.41, impact_velocity=450)]
    pairs = S.match([r for r in reference if r.paper == "PaperA"], reads, PROFILE)
    assert [(p[0].label, p[1].label, p[2]) for p in pairs] == [("S-1", "s 1", "label"), ("S-2", "Shot two", "anchors")]


def test_leftover_records_are_reference_only_or_reader_only(reference):
    reads = [reader("PaperA", "X", material="Al", spall_strength=9.0, impact_velocity=10)]
    hows = sorted(p[2] for p in S.match([r for r in reference if r.paper == "PaperA"], reads, PROFILE))
    assert hows == ["reader_only", "reference_only", "reference_only"]


def test_every_field_gets_one_of_five_outcomes(reference):
    reads = {"PaperA": [reader("PaperA", "S-1", material="cu", spall_strength=1.30, impact_velocity=300,
                               peak_stress=4.0)]}
    out = outcomes_of(S.score(reference, reads, PROFILE, ["PaperA"]), label="S-1")
    assert out["material"] == "correct_value"            # text equal after text_key
    assert out["impact_velocity"] == "correct_value"
    assert out["spall_strength"] == "wrong_value"        # 1.30 against 1.20: beyond 2%
    assert out["strain_rate"] == "missing"
    assert out["peak_stress"] == "extra"
    assert out["flyer_thickness"] == "both_empty"
    assert "sample_label" not in out                     # matching only


def test_the_tolerance_decides_and_the_side_tolerances_change_only_the_threshold(reference):
    reads = {"PaperA": [reader("PaperA", "S-1", spall_strength=1.23)]}   # 2.5% from 1.20
    at = lambda tol: outcomes_of(S.score(reference, reads, PROFILE, ["PaperA"], tol), label="S-1")["spall_strength"]
    assert (at(0.005), at(0.02), at(0.05)) == ("wrong_value", "wrong_value", "correct_value")


def test_ranges_must_agree_at_both_ends(reference):
    ok = {"PaperB": [reader("PaperB", "B1", spall_strength=(5.1, 5.5))]}
    off = {"PaperB": [reader("PaperB", "B1", spall_strength=(5.1, 6.0))]}
    same_middle = {"PaperB": [reader("PaperB", "B1", spall_strength=(4.9, 5.7))]}  # midpoint 5.3, as the reference
    assert outcomes_of(S.score(reference, ok, PROFILE, ["PaperB"]), "PaperB")["spall_strength"] == "correct_value"
    assert outcomes_of(S.score(reference, off, PROFILE, ["PaperB"]), "PaperB")["spall_strength"] == "wrong_value"
    assert outcomes_of(S.score(reference, same_middle, PROFILE, ["PaperB"]), "PaperB")["spall_strength"] == "wrong_value"


def test_an_unverified_value_counts_as_not_given_and_is_reported_apart(reference):
    checked = R.CheckedRecord(0, "S-1", [R.CheckedValue("spall_strength", "1.20", "GPa", "stated", 1, "", None, None,
                                                       "missing_quote", None)])
    reads = {"PaperA": S.reader_records("PaperA", [checked], PROFILE)}
    result = S.score(reference, reads, PROFILE, ["PaperA"])
    spall = [o for o in result if o.field == "spall_strength" and o.reader_label == "S-1"][0]
    assert (spall.outcome, spall.unverified_given) == ("missing", True)


def test_metrics_follow_the_stated_formulas():
    o = lambda outcome: S.FieldOutcome("P", 1, "x", "label", "f", outcome, None, False)  # noqa: E731
    m = S.metrics([o("correct_value")] * 6 + [o("wrong_value")] * 2 + [o("missing")] * 2 + [o("extra")] * 1
                  + [o("both_empty")] * 9)
    assert m["precision"] == pytest.approx(6 / 9) and m["recall"] == pytest.approx(6 / 10)
    assert m["f1"] == pytest.approx(2 * (6 / 9) * (6 / 10) / ((6 / 9) + (6 / 10)))


def test_the_summary_groups_by_field_group_paper_and_tag(reference):
    reads = {"PaperA": [reader("PaperA", "S-1", material="Cu", spall_strength=1.2)]}
    summary = S.summarize(S.score(reference, reads, PROFILE, ["PaperA", "PaperB"]), PROFILE)
    assert set(summary["by_group"]) == {"core", "external_reference", "other"}
    assert summary["by_tag"]["stated"]["correct_value"] == 2
    assert summary["records"] == {"label": 1, "reference_only": 2}


# The reference table's records per paper (an aggregate; owner's table of 2026-11-26, 411 records).
COUNTS = {"Paper1": 27, "Paper2": 19, "Paper3": 11, "Paper4": 18, "Paper5": 8, "Paper6": 7, "Paper7": 7, "Paper8": 3,
          "Paper9": 5, "Paper10": 8, "Paper11": 4, "Paper12": 9, "Paper13": 29, "Paper14": 12, "Paper15": 13,
          "Paper16": 13, "Paper17": 13, "Paper18": 3, "Paper19": 6, "Paper20": 4, "Paper21": 10, "Paper22": 37,
          "Paper23": 13, "Paper24": 16, "Paper25": 12, "Paper26": 60, "Paper27": 18, "Paper28": 7, "Paper29": 5,
          "Paper30": 14}
DEVELOPMENT = ["Paper3", "Paper7", "Paper15", "Paper16", "Paper18", "Paper22", "Paper27", "Paper28"]


def test_the_split_is_the_recorded_draw():
    d = split.draw(COUNTS)
    assert d["development"] == DEVELOPMENT
    assert len(d["test"]) == 22 and not set(d["test"]) & set(DEVELOPMENT)
    assert d["development_records"] == 109 and d["total_records"] == 411


def test_the_split_keeps_its_rules():
    d = split.draw(COUNTS)
    assert set(split.FIXED_DEVELOPMENT) <= set(d["development"])
    assert sum(p in split.VECTOR_PAPERS for p in d["development"]) == 2       # Paper27 and one drawn
    assert 0.22 * 411 <= d["development_records"] <= 0.28 * 411


def test_a_different_seed_gives_a_different_draw(monkeypatch):
    monkeypatch.setattr(split, "SEED", "another phrase")
    assert split.draw(COUNTS)["development"] != DEVELOPMENT


def test_an_element_name_and_its_symbol_are_the_same_word_in_a_material_name():
    assert S.material_key("aluminum AD1") == S.material_key("Al-AD1")
    assert S.material_key("Magnesium Mg95") == S.material_key("Mg-Mg95")
    assert S.material_key("leaded brass") != S.material_key("Pb brass")   # whole words only
    assert S.material_key("Al 6061") != S.material_key("Al 5083")
    assert S.material_key("1100-O aluminum") == S.material_key("Al-1100-O")   # word order does not count
