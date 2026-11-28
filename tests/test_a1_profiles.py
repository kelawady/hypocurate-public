"""A1 (owner, 2026-11-27): the statistics and eligibility take the profile; grain size is profile 1 and its results are
unchanged. Software correctness of the log-log form against an independent statsmodels fit (test side only)."""
import math

import numpy as np
import pytest
import statsmodels.api as sm

from hypocurate import profiles as P
from hypocurate.pipeline import profile as gp
from hypocurate.pipeline import statistics as st
from hypocurate.pipeline.plan import default_plan, fingerprint, reference_plan

# The reference plan's and a default plan's fingerprints before A1 (computed on 3498ee0 and after A1: identical).
REFERENCE_PLAN_1 = "830b5343d0bf6db763c6cb2292189a29a0de11170e78d4202cd18669a5aa2c91"
DEFAULT_PLAN_7 = "c7390f240375adbedf9b8b3c9a274264b0ff9925f068e23db67019b24814a8be"


def test_the_plans_are_byte_identical_after_a1():
    assert fingerprint(reference_plan(1)) == REFERENCE_PLAN_1
    assert fingerprint(default_plan(7)) == DEFAULT_PLAN_7


def test_the_grain_size_settings_keep_their_values_and_types():
    """The values pipeline/profile.py held as literals before A1, now read from the grain-size profile."""
    expected = {"PROFILE_NAME": "grain_size_strengthening", "PROFILE_VERSION": 2,
                "OUTCOME": ("yield_strength", "MPa"), "PREDICTOR": ("grain_size", "µm"),
                "TRANSFORMATION": "inverse_square_root", "MODEL": "hall_petch_alloy_intercepts", "ALPHA": 0.05,
                "PERMITTED_TEST_TYPES": ("tension",), "ROOM_TEMPERATURE_C": (20.0, 25.0),
                "GRAIN_SIZE_FLOOR_UM": 0.1, "MIN_GRAIN_SIZES_PER_ALLOY": 2, "DUPLICATE_TOLERANCE": 0.02,
                "SUFFICIENCY_OPTION": "fixed_minimum",
                "FIXED_MINIMUMS": {"min_records": 30, "min_alloys": 5, "min_groups": 10, "min_resid_df": 10},
                "CALIBRATION_METHODS": ("fixed", "estimated"), "CALIBRATION_SIMULATIONS": 2000,
                "CALIBRATION_SCATTER_MPA": 60.0, "CALIBRATION_SHIFT_MPA": 40.0,
                "CALIBRATION_ESTIMATION": "henderson_iii", "SMALLEST_EFFECT": 150.0}
    for name, value in expected.items():
        got = getattr(gp, name)
        assert (dict(got) if name == "FIXED_MINIMUMS" else got) == value, name
        assert type(got if name != "FIXED_MINIMUMS" else dict(got)) is type(value), name


def test_the_grain_profile_is_a_checked_profile():
    g = P.load("grain_size_strengthening")
    assert g["test"]["outcome"]["transformation"] == "identity"
    assert g["test"]["min_distinct_predictor_values"] == st.MIN_DISTINCT_PREDICTOR_VALUES


def _world(seed=7, n_mat=6, per=8, papers=5, k=0.08):
    """Made-up log-log data: per material a baseline, a shared slope k on log10 strain rate, a paper shift."""
    rng = np.random.default_rng(seed)
    obs, rows = [], []
    for m in range(n_mat):
        base = rng.uniform(-0.3, 0.6)
        for i in range(per):
            rate = 10 ** rng.uniform(4, 7)
            paper = f"p{(m + i) % papers}"
            shift = {f"p{j}": s for j, s in enumerate(np.linspace(-0.03, 0.03, papers))}[paper]
            spall = 10 ** (base + k * math.log10(rate) + shift + rng.normal(0, 0.04))
            obs.append(st.Observation(f"m{m}r{i}", f"M{m}", paper, rate, spall))
            rows.append((f"M{m}", paper, math.log10(rate), math.log10(spall)))
    return obs, rows


def test_the_log_log_fit_matches_an_independent_statsmodels_fit():
    obs, rows = _world()
    d = st.design(obs, "log10", "log10")
    f = st.fit(d)
    mats = sorted({r[0] for r in rows})
    X = np.column_stack([[r[2] for r in rows]] + [[1.0 if r[0] == m else 0.0 for r in rows] for m in mats])
    y = np.array([r[3] for r in rows])
    groups = np.array([int(r[1][1:]) for r in rows])
    ref = sm.OLS(y, X).fit(cov_type="cluster", cov_kwds={"groups": groups})
    assert f.estimate == pytest.approx(ref.params[0], rel=1e-9)
    assert f.std_error == pytest.approx(ref.bse[0], rel=1e-9)  # every paper informative here: statsmodels' factor
    assert f.df == d.n_groups_informative - 1 == 4


def test_the_outcome_is_untransformed_unless_named():
    obs, _ = _world()
    a, b = st.design(obs, "log10"), st.design(obs, "log10", "identity")
    assert np.array_equal(a.y, b.y) and a.y[0] == sorted(obs, key=lambda o: o.identity)[0].outcome


def test_a_log_outcome_needs_a_positive_value():
    bad = [st.Observation("a", "M", "p1", 1e5, 0.0), st.Observation("b", "M", "p2", 1e6, 1.0)]
    with pytest.raises(st.StatisticsError):
        st.design(bad, "log10", "log10")


def test_the_descriptive_fit_is_the_same_fit_and_gives_no_verdict():
    obs, _ = _world()
    out = st.descriptive_fit(obs, "log10", "log10")
    f = st.fit(st.design(obs, "log10", "log10"))
    assert out["estimate"] == f.estimate and out["std_error"] == f.std_error
    assert out["label"] == "descriptive; not the plan's test"
    for forbidden in ("p_value", "verdict", "evidence_level", "minimums_met", "outcome"):
        assert forbidden not in out


def test_the_descriptive_fit_states_why_there_is_no_uncertainty():
    obs = [st.Observation("a", "M", "p1", 1e5, 1.0), st.Observation("b", "M", "p1", 1e6, 1.2)]
    out = st.descriptive_fit(obs, "log10", "log10")
    assert out["std_error"] is None and out["no_uncertainty_because"] == "insufficient_groups"


def test_analysis_reads_the_predictor_the_plan_names():
    """A1: analysis takes the predictor's field from the locked plan, not from a literal 'grain_size'."""
    import copy

    import generator as g
    from hypocurate.pipeline import analysis
    from test_statistics_boundaries import frozen

    rows = [(1, 1, 4.0, 100.0), (1, 2, 9.0, 90.0), (2, 1, 4.0, 80.0), (2, 3, 16.0, 70.0)]
    records = frozen(rows, "r")["records"]
    plan = copy.deepcopy(g.plan())
    plan["variables"]["predictor"]["field"] = "other_predictor"
    renamed = [{**{k: v for k, v in r.items() if k != "grain_size"}, "other_predictor": r["grain_size"]}
               for r in records]
    got = sorted(o.predictor for o in analysis.observations(renamed, plan, "primary"))
    assert got == sorted(r["grain_size"] for r in records)


def test_the_duplicate_tolerance_has_its_own_key_not_the_scorer_s(monkeypatch):
    """Owner, 2026-11-27 (merge packet review): DUPLICATE_TOLERANCE is read from the grain-size profile's
    duplicates.tolerance, never from scoring.tolerance_relative. Re-imported with the scorer's tolerance changed, it
    keeps its own value."""
    import importlib
    import json

    from hypocurate import profiles as P
    from hypocurate.pipeline import profile as prof

    assert prof.DUPLICATE_TOLERANCE == prof.GRAIN["duplicates"]["tolerance"] == 0.02
    real = P.load

    def load(name):
        if name != "grain_size_strengthening":
            return real(name)
        raw = json.loads((P.HERE / f"{name}.json").read_text(encoding="utf-8"))
        raw["scoring"]["tolerance_relative"] = 0.07      # the scorer's tolerance changed; duplicates.tolerance not
        return raw

    monkeypatch.setattr(P, "load", load)
    try:
        assert importlib.reload(prof).DUPLICATE_TOLERANCE == 0.02
    finally:
        monkeypatch.setattr(P, "load", real)
        importlib.reload(prof)


def test_a_malformed_duplicates_section_is_refused():
    import json

    from hypocurate import profiles as P

    for bad in ({"tolerance": 2.0}, {"tolerance": 0.02, "other": 1}, {"tol": 0.02}):
        p = json.loads((P.HERE / "grain_size_strengthening.json").read_text(encoding="utf-8"))
        p["duplicates"] = bad
        with pytest.raises(P.ProfileError):
            P.check(p)
