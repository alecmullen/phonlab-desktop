from collections.abc import Iterable
from dataclasses import dataclass
from enum import Enum

from ui.base.state import State


class PlotType(Enum):
    WAVEFORM = 1
    SPECTROGRAM = 2
    ANNOTATION = 3
    TIME_SERIES = 4


# The order plots are shown in, top to bottom. Time-series panes come between the
# spectrogram and the annotation.
DISPLAY_ORDER = (
    PlotType.WAVEFORM,
    PlotType.SPECTROGRAM,
    PlotType.TIME_SERIES,
    PlotType.ANNOTATION,
)

# The kinds of plot that may be shown more than once
REPEATABLE: frozenset[PlotType] = frozenset({PlotType.TIME_SERIES})


def ordered_plots(plots: Iterable[PlotType]) -> tuple[PlotType, ...]:
    """`plots` in display order, with each kind that is not repeatable at most
    once. A layout always has at least one plot, so an empty result falls back to
    the waveform."""
    plots = list(plots)
    ordered: list[PlotType] = []
    for plot_type in DISPLAY_ORDER:
        count = plots.count(plot_type)
        if plot_type not in REPEATABLE:
            count = min(count, 1)
        ordered.extend([plot_type] * count)
    return tuple(ordered) or (PlotType.WAVEFORM,)


def plot_names(plots: Iterable[PlotType]) -> list[str]:
    """Stable names for storing a layout, in display order"""
    return [plot.name.lower() for plot in ordered_plots(plots)]


def plots_from_names(names: Iterable[str]) -> tuple[PlotType, ...]:
    """The plots for stored names, in display order; unknown names are ignored"""
    return ordered_plots(
        PlotType[name.upper()] for name in names if name.upper() in PlotType.__members__
    )


@dataclass(frozen=True)
class PlotLayoutState(State):
    """The plots a document shows, top to bottom"""

    plots: tuple[PlotType, ...] = (PlotType.WAVEFORM,)

    def __post_init__(self):
        object.__setattr__(self, "plots", ordered_plots(self.plots))

    def has(self, plot_type: PlotType) -> bool:
        return plot_type in self.plots

    def has_waveform(self) -> bool:
        return self.has(PlotType.WAVEFORM)

    def has_spectrogram(self) -> bool:
        return self.has(PlotType.SPECTROGRAM)

    def has_annotation(self) -> bool:
        return self.has(PlotType.ANNOTATION)

    def time_series_count(self) -> int:
        return self.plots.count(PlotType.TIME_SERIES)

    def toggled(self, plot_type: PlotType) -> "PlotLayoutState":
        """This layout with `plot_type` added if it is not shown, else with every
        plot of that kind removed, unless they are the only plots left"""
        if plot_type not in self.plots:
            return PlotLayoutState((*self.plots, plot_type))
        rest = tuple(plot for plot in self.plots if plot != plot_type)
        return PlotLayoutState(rest) if rest else self

    def with_time_series_count(self, count: int) -> "PlotLayoutState":
        """This layout with `count` time-series panes, unless that would leave no
        plot at all"""
        rest = tuple(plot for plot in self.plots if plot != PlotType.TIME_SERIES)
        if not rest and count == 0:
            return self
        return PlotLayoutState((*rest, *[PlotType.TIME_SERIES] * count))
