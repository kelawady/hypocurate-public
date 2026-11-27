"""The figure tool's measuring code (hypocurate/reader/figures/pixels.py; Stage A, A9) on made-up images: the frame,
tick marks attached to it, the consensus axis fit, the Figure Reader's pairs applied, the tint model, tracks, a hidden
stretch read from the covering curve, and refusals. No model call."""
import numpy as np
import pytest

from hypocurate.reader.figures import pixels as X
from hypocurate.reader.figures import reader_model as M

W, H = 400, 300
FRAME = (50, 350, 30, 250)   # x0, x1, y0, y1


def canvas():
    img = np.full((H, W, 3), 255, np.uint8)
    x0, x1, y0, y1 = FRAME
    img[y0:y1 + 1, x0] = img[y0:y1 + 1, x1] = 0
    img[y0, x0:x1 + 1] = img[y1, x0:x1 + 1] = 0
    for c in (100, 200, 300):           # x ticks pointing out, 6 px
        img[y1 + 1:y1 + 7, c] = 0
    for r in (80, 130, 180, 230):       # y ticks pointing out
        img[r, x0 - 6:x0] = 0
    img[y1 + 12:y1 + 20, 95:106] = 0    # a label's ink below the tick: not attached, not a tick
    return img


def line(img, colour, f, width=2):
    x0, x1 = FRAME[0] + 6, FRAME[1] - 6
    for c in range(x0, x1):
        r = int(round(f(c)))
        img[r - width // 2:r + width // 2 + 1, c] = colour
    return img


def gray(img):
    return img.astype(float).mean(axis=2)


def test_the_frame_and_the_tick_marks_attached_to_it():
    img = canvas()
    frame = X.find_frames(gray(img))[0]
    assert frame == FRAME
    ticks = X.tick_marks(gray(img), frame)
    assert ticks["x"] == [100.0, 200.0, 300.0] and ticks["y"] == [80.0, 130.0, 180.0, 230.0]


def test_the_axis_fit_outvotes_one_misread_label():
    a, b, n = X.fit_axis([100, 200, 300, 400], [1.0, 2.0, 30.0, 4.0])
    assert n == 3 and a + b * 250 == pytest.approx(2.5)
    a, b, _ = X.fit_axis([100, 200, 300], [1e3, 1e4, 1e5], log=True)
    assert X.to_value((a, b, True), 250) == pytest.approx(10 ** 4.5)


def test_pairs_are_applied_and_marks_that_are_not_candidates_are_dropped():
    answer = {"x": [{"mark": 2, "value": 1.0}, {"mark": 9, "value": 5.0}], "y": [{"mark": 101, "value": 4.0}],
              "x_multiplier": 1, "y_multiplier": 100}
    xs, xv, ys, yv = M.apply_ticks(answer, {"x": [10.0, 20.0], "y": [30.0]})
    assert (xs, xv, ys, yv) == ([20.0], [1.0], [30.0], [400.0])


def test_unpaired_counts_refuse_the_calibration():
    with pytest.raises(X.FigureError):
        X.calibrate({"x": [1, 2, 3], "y": [1, 2]}, [1, 2], [1, 2])


def test_two_coloured_curves_are_measured_and_a_faded_edge_is_not_mistaken():
    img = line(canvas(), (40, 40, 220), lambda c: 200 - 0.3 * (c - 56))
    img = line(img, (150, 130, 230), lambda c: 120 + 0.1 * (c - 56))
    tracks, matched = X.coloured_curves(img, FRAME, {"blue": (30, 50, 210), "lavender": (160, 140, 220)})
    assert len(tracks["blue"]) == 1 and len(tracks["lavender"]) == 1
    cal = {"x": (0.0, 0.01, False), "y": (300.0, -1.0, False)}  # value = col / 100; value = 300 - row
    out = X.read_curves(tracks, cal, {"blue": [2.0], "lavender": [2.0]})
    assert out["blue"][0][1] == pytest.approx(300 - (200 - 0.3 * 144), abs=0.6)
    assert out["lavender"][0][1] == pytest.approx(300 - (120 + 0.1 * 144), abs=0.6)


def test_a_curve_hidden_under_another_is_read_from_the_covering_curve():
    f = lambda c: 150 - 0.2 * (c - 56)  # noqa: E731
    img = canvas()
    for c in range(FRAME[0] + 6, FRAME[1] - 6):              # red: its own pixels only before column 150 ...
        if c < 150:
            r = int(round(f(c)))
            img[r - 1:r + 2, c] = (220, 30, 30)
    for c in range(100, FRAME[1] - 6):                       # ... blue from column 100 on, 3 px from red's path:
        r = int(round(f(c))) + 3                             # both visible on 100-149, then only blue
        img[r - 1:r + 2, c] = (20, 40, 220)
    tracks, _ = X.coloured_curves(img, FRAME, {"red": (220, 30, 30), "blue": (20, 40, 220)})
    cal = {"x": (0.0, 0.01, False), "y": (300.0, -1.0, False)}
    out = X.read_curves(tracks, cal, {"red": [1.0, 3.0], "blue": [2.0, 3.0]})
    assert out["red"][0][2] == "track"
    assert out["red"][1][2] == "hidden under blue"
    assert out["red"][1][1] == pytest.approx(300 - f(300) - 3, abs=0.6)   # read from blue, 3 px away


def test_no_frame_is_refused():
    with pytest.raises(X.FigureError):
        X.find_frames(np.full((50, 50), 255.0))
