import numpy as np
import pytest
from pytestqt.qtbot import QtBot

from res.constants import GOLDEN_RATIO, SPECTRUM_COLOR
from ui.spectral_slice.spectral_slice_plot import SpectralSlicePlot
from ui.spectral_slice.state.spectral_slice_state import SpectralSliceState


def make_slice(**overrides: object) -> SpectralSliceState:
    defaults = {
        "f": np.array([0.0, 4000.0, 8000.0]),
        "level": np.array([-20.0, -40.0, -60.0]),
        "t": 1.0,
        "level_min": -80.0,
        "level_max": -10.0,
        "is_showing": True,
    }
    defaults.update(overrides)
    return SpectralSliceState(**defaults)


def test_starts_with_the_message_and_no_curve(qtbot: QtBot):
    plot = SpectralSlicePlot()
    qtbot.addWidget(plot)

    assert plot.message.isVisible() is True
    for curve in [plot.curve]:
        x, _ = curve.getData()
        assert x is None or len(x) == 0


def test_axes_are_labeled_with_frequency_and_amplitude(qtbot: QtBot):
    plot = SpectralSlicePlot()
    qtbot.addWidget(plot)

    assert plot.plot_item.getAxis("bottom").labelText == "Frequency"
    assert plot.plot_item.getAxis("bottom").labelUnits == "Hz"
    assert plot.plot_item.getAxis("left").labelText == "Amplitude"
    assert plot.plot_item.getAxis("left").labelUnits == "dB"


def test_show_slice_fits_the_axes_to_the_frequencies_and_levels(qtbot: QtBot):
    plot = SpectralSlicePlot()
    qtbot.addWidget(plot)

    plot.show_slice(make_slice())

    x_range, y_range = plot.plot_item.getViewBox().viewRange()
    assert x_range == pytest.approx([0.0, 8000.0])
    assert y_range == pytest.approx([-80.0, -10.0])


def test_empty_slice_clears_the_curve_and_shows_the_message(qtbot: QtBot):
    plot = SpectralSlicePlot()
    qtbot.addWidget(plot)
    plot.show()
    plot.show_slice(make_slice())

    plot.show_slice(SpectralSliceState())

    for curve in [plot.curve]:
        x, _ = curve.getData()
        assert x is None or len(x) == 0
    assert plot.message.isVisible() is True


@pytest.mark.parametrize("size", [(480, 400), (800, 300), (300, 800), (500, 500)])
def test_axes_box_is_golden_ratio_wide(qtbot: QtBot, size: tuple[int, int]):
    plot = SpectralSlicePlot()
    qtbot.addWidget(plot)
    plot.resize(*size)
    plot.show()
    qtbot.waitExposed(plot)

    width, height = plot.axes_box_size()

    assert width / height == pytest.approx(GOLDEN_RATIO, rel=0.01)


def test_axes_box_fits_inside_the_widget(qtbot: QtBot):
    plot = SpectralSlicePlot()
    qtbot.addWidget(plot)
    plot.resize(300, 800)
    plot.show()
    qtbot.waitExposed(plot)

    width, height = plot.axes_box_size()

    assert width < plot.width()
    assert height < plot.height()


def test_tiny_widget_leaves_the_margins_alone(qtbot: QtBot):
    plot = SpectralSlicePlot()
    qtbot.addWidget(plot)

    plot.resize(40, 40)
    plot.show()

    assert plot.axes_box_size()[0] >= 0


def test_the_cursor_line_starts_hidden(qtbot: QtBot):
    plot = SpectralSlicePlot()
    qtbot.addWidget(plot)

    assert plot.cursor_line.isVisible() is False


def test_the_cursor_line_is_at_the_cursor_frequency(qtbot: QtBot):
    plot = SpectralSlicePlot()
    qtbot.addWidget(plot)

    plot.show_slice(make_slice(cursor_frequency=3000.0))

    assert plot.cursor_line.isVisible() is True
    assert plot.cursor_line.value() == pytest.approx(3000.0)


def test_the_cursor_line_follows_the_cursor(qtbot: QtBot):
    plot = SpectralSlicePlot()
    qtbot.addWidget(plot)
    plot.show_slice(make_slice(cursor_frequency=3000.0))

    plot.show_slice(make_slice(cursor_frequency=1200.0))

    assert plot.cursor_line.value() == pytest.approx(1200.0)


def test_the_cursor_line_is_hidden_without_a_frequency(qtbot: QtBot):
    plot = SpectralSlicePlot()
    qtbot.addWidget(plot)
    plot.show_slice(make_slice(cursor_frequency=3000.0))

    plot.show_slice(make_slice(cursor_frequency=None))

    assert plot.cursor_line.isVisible() is False


def test_the_cursor_line_is_hidden_beyond_the_spectrum(qtbot: QtBot):
    plot = SpectralSlicePlot()
    qtbot.addWidget(plot)

    plot.show_slice(make_slice(cursor_frequency=9000.0))

    assert plot.cursor_line.isVisible() is False


def test_the_cursor_line_is_hidden_when_no_spectrum_shows(qtbot: QtBot):
    plot = SpectralSlicePlot()
    qtbot.addWidget(plot)
    plot.show_slice(make_slice(cursor_frequency=3000.0))

    plot.show_slice(SpectralSliceState(cursor_frequency=3000.0))

    assert plot.cursor_line.isVisible() is False


def test_the_spectrum_is_drawn_in_its_color(qtbot: QtBot):
    plot = SpectralSlicePlot()
    qtbot.addWidget(plot)

    assert plot.curve.opts["pen"].color().name().lower() == SPECTRUM_COLOR.lower()
