from ui.document.state.plot_layout_state import (
    PlotLayoutState,
    PlotType,
    plot_names,
    plots_from_names,
)


def test_default_state_has_only_waveform():
    state = PlotLayoutState()

    assert state.has_waveform() is True
    assert state.has_spectrogram() is False
    assert state.has_annotation() is False


def test_has_waveform_reflects_plot_membership():
    assert PlotLayoutState(plots=(PlotType.WAVEFORM,)).has_waveform() is True
    assert PlotLayoutState(plots=(PlotType.SPECTROGRAM,)).has_waveform() is False


def test_has_spectrogram_reflects_plot_membership():
    assert PlotLayoutState(plots=(PlotType.SPECTROGRAM,)).has_spectrogram() is True
    assert PlotLayoutState(plots=(PlotType.WAVEFORM,)).has_spectrogram() is False


def test_has_annotation_reflects_plot_membership():
    assert PlotLayoutState(plots=(PlotType.ANNOTATION,)).has_annotation() is True
    assert PlotLayoutState(plots=(PlotType.WAVEFORM,)).has_annotation() is False


def test_all_plot_types_can_be_combined():
    state = PlotLayoutState(
        plots=(PlotType.WAVEFORM, PlotType.SPECTROGRAM, PlotType.ANNOTATION)
    )

    assert state.has_waveform() is True
    assert state.has_spectrogram() is True
    assert state.has_annotation() is True


def test_plots_are_kept_in_display_order():
    state = PlotLayoutState((PlotType.ANNOTATION, PlotType.WAVEFORM))

    assert state.plots == (PlotType.WAVEFORM, PlotType.ANNOTATION)


def test_a_kind_that_is_not_repeatable_shows_once():
    state = PlotLayoutState((PlotType.SPECTROGRAM, PlotType.SPECTROGRAM))

    assert state.plots == (PlotType.SPECTROGRAM,)


def test_an_empty_layout_falls_back_to_the_waveform():
    assert PlotLayoutState(()).plots == (PlotType.WAVEFORM,)


def test_toggled_adds_a_hidden_plot_in_its_place():
    state = PlotLayoutState((PlotType.WAVEFORM, PlotType.ANNOTATION))

    toggled = state.toggled(PlotType.SPECTROGRAM)

    assert toggled.plots == (
        PlotType.WAVEFORM,
        PlotType.SPECTROGRAM,
        PlotType.ANNOTATION,
    )


def test_toggled_removes_a_shown_plot_but_never_the_last():
    state = PlotLayoutState((PlotType.WAVEFORM, PlotType.SPECTROGRAM))

    assert state.toggled(PlotType.WAVEFORM).plots == (PlotType.SPECTROGRAM,)
    assert PlotLayoutState().toggled(PlotType.WAVEFORM) == PlotLayoutState()


def test_names_round_trip_in_display_order():
    plots = (PlotType.ANNOTATION, PlotType.WAVEFORM)

    names = plot_names(plots)

    assert names == ["waveform", "annotation"]
    assert plots_from_names(names) == (PlotType.WAVEFORM, PlotType.ANNOTATION)


def test_names_saved_in_any_order_or_unknown_still_load():
    names = ["annotation", "spectrogram", "time_machine"]

    assert plots_from_names(names) == (PlotType.SPECTROGRAM, PlotType.ANNOTATION)


def test_time_series_panes_may_repeat_between_spectrogram_and_annotation():
    state = PlotLayoutState(
        (
            PlotType.ANNOTATION,
            PlotType.TIME_SERIES,
            PlotType.WAVEFORM,
            PlotType.TIME_SERIES,
        )
    )

    assert state.plots == (
        PlotType.WAVEFORM,
        PlotType.TIME_SERIES,
        PlotType.TIME_SERIES,
        PlotType.ANNOTATION,
    )
    assert state.time_series_count() == 2


def test_toggling_time_series_off_removes_every_pane():
    state = PlotLayoutState(
        (PlotType.WAVEFORM, PlotType.TIME_SERIES, PlotType.TIME_SERIES)
    )

    assert state.toggled(PlotType.TIME_SERIES).plots == (PlotType.WAVEFORM,)


def test_names_keep_repeated_panes():
    names = ["waveform", "time_series", "time_series"]

    assert plot_names(plots_from_names(names)) == names


def test_with_time_series_count_sets_the_number_of_panes():
    state = PlotLayoutState((PlotType.WAVEFORM, PlotType.ANNOTATION))

    three = state.with_time_series_count(3)

    assert three.plots == (
        PlotType.WAVEFORM,
        PlotType.TIME_SERIES,
        PlotType.TIME_SERIES,
        PlotType.TIME_SERIES,
        PlotType.ANNOTATION,
    )
    assert three.with_time_series_count(0) == state


def test_with_time_series_count_never_leaves_no_plot():
    only_panes = PlotLayoutState((PlotType.TIME_SERIES,))

    assert only_panes.with_time_series_count(0) == only_panes
