"""Reader version 2, the Stage A figure bugs (owner, 2026-11-28, fix 7): an axis whose labels sit at one position is
refused as "no calibration", not a crash; a right-axis series without a calibrated right axis is not read on the left
axis. No model call."""
import inspect

import pytest

from hypocurate.reader.figures import pixels as X
from hypocurate.reader.figures import plots as L
from hypocurate.reader.v2 import figures as F


def test_labels_at_one_position_are_refused_not_crashed():
    with pytest.raises(TypeError):                       # Stage A's fit, as the five test figures met it
        X.fit_axis([412.0, 412.0, 412.0], [0.0, 1.0, 2.0])
    with pytest.raises(X.FigureError, match="two or more different positions"):
        F.fit_axis([412.0, 412.0, 412.0], [0.0, 1.0, 2.0])
    a, b, n = F.fit_axis([100, 200, 300], [1.0, 2.0, 3.0])
    assert n == 3 and a + b * 250 == pytest.approx(2.5)


def test_a_right_axis_series_is_read_only_on_a_calibrated_right_axis():
    assert F.series_axis("left", {"x": 1, "y": 1}) == "y"
    assert F.series_axis("right", {"x": 1, "y": 1, "y2": 1}) == "y2"
    assert F.series_axis("right", {"x": 1, "y": 1}) is None      # Stage A read it on "y" (Paper 25 Fig. 8)


def test_version_2_read_plot_is_stage_a_s_with_only_the_two_changes():
    v1, v2 = inspect.getsource(L.read_plot), inspect.getsource(F.read_plot)
    assert 'axis = "y2" if s["axis"] == "right" and "y2" in fitsl else "y"' in v1
    assert "series_axis(" in v2 and "uncalibrated" in v2 and "X.fit_axis(" not in v2
    assert "calibrate_crop(crop, png, gray, client, paper, profile)" in v2
