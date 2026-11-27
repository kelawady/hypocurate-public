"""The trace reader's code (hypocurate/reader/figures/traces.py; Stage A, A9) on made-up images and series: traces of
one colour followed from anchors (solid, dashed, dotted; a trace's start read from the trace it lay under), a
crossing line stepped over, colour groups, shades of one colour counted as one, the spall features, and the reading
by eye kept apart from code's measurement. No model call."""
import numpy as np
import pytest

from hypocurate.reader.figures import pixels as X
from hypocurate.reader.figures import traces as TR

W, H = 760, 560
FRAME = (60, 720, 40, 500)


def canvas():
    img = np.full((H, W, 3), 255, np.uint8)
    x0, x1, y0, y1 = FRAME
    img[y0:y1 + 1, x0] = img[y0:y1 + 1, x1] = 0
    img[y0, x0:x1 + 1] = img[y1, x0:x1 + 1] = 0
    return img


def path(c, drop, k):
    """A level stretch at row 150 to column 250, a smooth fall of `drop` rows to column 350, then a rise of k x drop."""
    if c < 250:
        return 150.0
    if c < 350:
        return 150 + drop * np.sin(np.pi / 2 * (c - 250) / 100) ** 2
    return 150 + drop - k * drop * np.sin(np.pi / 2 * min(1, (c - 350) / 100)) ** 2


def draw(img, f, on=lambda c: True, colour=(0, 0, 0)):
    for c in range(80, 700):
        if on(c):
            r = int(round(f(c)))
            img[r - 1:r + 2, c] = colour
    return img


SOLID = lambda c: path(c, 160, 0.45)   # noqa: E731
DASHED = lambda c: path(c, 90, 0.5)    # noqa: E731
DOTTED = lambda c: path(c, 40, 0.1)    # noqa: E731


def three_black():
    img = draw(canvas(), SOLID)
    img = draw(img, DASHED, on=lambda c: c >= 250 and (c // 22) % 2 == 0)   # appears from under the solid at 250
    img = draw(img, DOTTED, on=lambda c: c >= 250 and c % 9 < 3)
    return img


def errors(points, f):
    return [abs(r - f(c)) for c, r in points]


def test_three_black_traces_are_followed_from_their_anchors():
    img = three_black()
    ink = TR.dark_ink(img, img.astype(float).mean(axis=2), FRAME, [])
    got = TR.anchored_tracks(ink, FRAME, {"solid": ("solid", (500, SOLID(500))),
                                          "dashed": ("dashed", (520, DASHED(520))),
                                          "dotted": ("dotted", (560, DOTTED(560)))})
    solid, _, hid_s = got["solid"]
    assert hid_s == 0 and max(errors(solid[0], SOLID)) < 1 and solid[0][0][0] <= 90 and solid[0][-1][0] >= 690
    for name, f in (("dashed", DASHED), ("dotted", DOTTED)):
        (pts,), how, hidden = got[name]
        assert how == f"anchor, {name} followed"
        assert hidden > 100                                   # its level start was under the solid: read from it
        own = pts[hidden:]
        assert own[0][0] <= 300 and own[-1][0] >= 670
        join = own[0][0] + 10                                 # where it leaves the solid, the two lines' ink merges
        assert max(errors([p for p in own if p[0] >= join], f)) < 1.5     # its own ink: on its path
        assert max(errors([p for p in own if p[0] < join], f)) < 3
        assert max(errors(pts[:hidden], f)) < 5               # read from the covering trace, near the join


def test_without_an_anchor_near_ink_nothing_is_read():
    img = three_black()
    ink = TR.dark_ink(img, img.astype(float).mean(axis=2), FRAME, [])
    got = TR.anchored_tracks(ink, FRAME, {"solid": ("solid", (500, 470.0))})   # far from every trace
    assert got["solid"][0] == []


def test_a_line_crossing_the_trace_is_stepped_over():
    img = draw(canvas(), lambda c: 300.0)
    img[120:480, 400:403] = 0                                 # a vertical line through the trace
    ink = TR.dark_ink(img, img.astype(float).mean(axis=2), FRAME, [])
    (pts,), _, _ = TR.anchored_tracks(ink, FRAME, {"flat": ("solid", (200, 300.0))})["flat"]
    cols = [c for c, _ in pts]
    assert min(cols) <= 90 and max(cols) >= 690              # followed on both sides of the crossing
    assert not any(400 <= c <= 402 for c in cols)            # no point recorded on the crossing
    assert max(errors(pts, lambda c: 300.0)) < 1


def test_two_traces_sharing_a_colour_are_told_apart_by_their_anchors():
    blue = (20, 40, 200)
    img = draw(canvas(), SOLID, colour=blue)
    img = draw(img, DASHED, on=lambda c: c >= 250 and (c // 22) % 2 == 0, colour=blue)
    gray = img.astype(float).mean(axis=2)
    described = {"a": {"rgb": [25, 45, 210], "style": "solid", "anchor": {"x": 500 / W, "y": SOLID(500) / H}},
                 "b": {"rgb": [30, 50, 220], "style": "dashed", "anchor": {"x": 520 / W, "y": DASHED(520) / H}}}
    tracks, method, hidden = TR.track_traces(img, gray, FRAME, described)
    assert method == {"a": "anchor, solid followed", "b": "anchor, dashed followed"}
    assert max(errors(tracks["a"][0], SOLID)) < 1
    assert max(errors(tracks["b"][0][hidden["b"]:], DASHED)) < 1.5


def test_colour_groups_follow_the_colours_present():
    present = np.array([[0, 0, 0], [0, 0, 204], [255, 0, 0], [13, 169, 82], [131, 131, 131]], float)
    g, colours = TR.colour_groups({"k": [0, 0, 0], "grey": [120, 120, 125], "b1": [20, 30, 200],
                                   "b2": [60, 90, 250], "r": [240, 20, 20], "g": [30, 170, 80]}, present)
    # the two blues are 61 apart as estimated, but both nearest the one blue drawn: one group
    assert g == {"grey": ["k", "grey"], "colour 0": ["b1", "b2"], "colour 1": ["r"], "colour 2": ["g"]}
    assert colours == {"colour 0": (0, 0, 204), "colour 1": (255, 0, 0), "colour 2": (13, 169, 82)}


def test_a_line_drawn_in_varying_shades_is_one_present_colour():
    img = canvas()
    rng = np.random.default_rng(0)
    for c in range(80, 700):                                 # green in shades a few units apart, as rendered
        img[300:303, c] = (int(rng.integers(0, 8)), int(rng.integers(166, 173)), int(rng.integers(60, 76)))
    img[200:203, 80:200] = (255, 0, 0)                       # a short red line: fewer pixels than the green ...
    present = X.present_colours(img, FRAME, 2)
    assert any(abs(p[1] - 170) < 8 and p[0] < 10 for p in present)   # ... but the green, split into shades, still ranks
    masks, _ = X.colour_masks(img, FRAME, {"green": (10, 170, 70), "red": (250, 10, 10)}, TR.TRACE_TINT_RESIDUAL)
    assert masks["green"][300:303, 80:700].mean() > 0.95


def series(peak=700.0, minimum=560.0, recover_to=640.0):
    """A rise at 0.2 µs, a plateau, a fall from 0.5 µs to a rounded minimum at 0.8 µs, a rise to `recover_to`."""
    t = np.linspace(0, 1.5, 600)
    v = np.where(t < 0.2, 0.0, peak)
    fall = (t >= 0.5) & (t < 0.8)
    v = np.where(fall, peak - (peak - minimum) * np.sin(np.pi / 2 * (t - 0.5) / 0.3), v)
    rise = t >= 0.8
    v = np.where(rise, minimum + (recover_to - minimum) * np.sin(np.pi / 2 * np.minimum(1, (t - 0.8) / 0.3)) ** 2, v)
    return t, v


def test_features_of_a_trace_that_recovers():
    f = TR.features(*series())
    assert f["peak"] == pytest.approx(700, abs=1) and f["minimum"] == pytest.approx(560, abs=1)
    assert f["pullback"] == pytest.approx(140, abs=2) and f["recovery"] == pytest.approx(80, abs=2)
    assert f["recovers_after_minimum"] is True
    # the slope fitted over the middle of the fall (between 20% and 80% of the drop) of 140 sin(pi/2 (t-0.5)/0.3):
    # the sine's mean slope there, 140 x (0.8 - 0.2) / (0.3 x (asin(0.8) - asin(0.2)) x 2/pi), m/s per µs, positive
    middle = 140 * 0.6 / (0.3 * (np.arcsin(0.8) - np.arcsin(0.2)) * 2 / np.pi)
    assert f["unloading_slope"] == pytest.approx(middle, rel=0.05)


def test_a_trace_that_does_not_rise_again_does_not_recover():
    f = TR.features(*series(minimum=680.0, recover_to=681.0))
    assert f["recovers_after_minimum"] is False


def test_the_peak_is_the_plateau_not_its_noisiest_point():
    t, v = series()
    v = v.copy()
    v[200] = 760.0                                           # one spike on the plateau
    assert TR.features(t, v)["peak"] == pytest.approx(700, abs=1)


def test_the_reading_by_eye_is_scaled_and_kept_apart():
    eye = TR.by_eye({"peak": 0.7, "t_peak": 0.4, "minimum": 0.56, "t_minimum": 0.8},
                    {"y_multiplier": 1000, "x_multiplier": 1e-6}, "Time (s)")
    assert eye == pytest.approx({"peak": 700, "t_peak": 0.4, "minimum": 560, "t_minimum": 0.8, "pullback": 140})
    feats = {"peak": 702.0, "minimum": 610.0}
    cc = TR.cross_check(feats, eye, 800.0)
    assert cc["flagged"] is True and cc["minimum_gap"] == pytest.approx(50)      # 50 > 5% of 800
    assert TR.cross_check({"peak": 702.0, "minimum": 565.0}, eye, 800.0)["flagged"] is False
    assert TR.by_eye(None, {}, "") is None


@pytest.mark.parametrize("features, inspection, eye, expected", [
    ({"recovers_after_minimum": True}, {"follows": True}, None, "measured"),
    ({"recovers_after_minimum": False}, {"follows": True}, {"pullback": 1.0}, "no_recovery"),
    ({"recovers_after_minimum": True}, {"follows": False}, {"pullback": 1.0}, "by_eye"),
    ({"recovers_after_minimum": True}, {"follows": False}, None, "none"),
    (None, None, {"pullback": 1.0}, "by_eye"),
])
def test_which_reading_is_used(features, inspection, eye, expected):
    trace = {"features": features, "by_eye": eye, **({"inspection": inspection} if inspection else {})}
    assert TR.use(trace) == expected


def test_a_flagged_measurement_is_withheld_and_the_reading_by_eye_not_used_either():
    # owner, 2026-11-27: a value the cross-check flags is withheld; like the veto, it only removes a value
    trace = {"features": {"recovers_after_minimum": True}, "by_eye": {"pullback": 300.0},
             "inspection": {"follows": True}, "cross_check": {"flagged": True}}
    assert TR.use(trace) == "flagged_not_used"
    trace["cross_check"] = {"flagged": False}
    assert TR.use(trace) == "measured"
    trace.update(inspection={"follows": False}, cross_check={"flagged": True})   # vetoed: the fallback as before
    assert TR.use(trace) == "by_eye"
