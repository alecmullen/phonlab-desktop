from dataclasses import dataclass

from ui.base.state import State


@dataclass(frozen=True)
class TimeSeriesState(State):
    """What a time-series pane shows. With no `source` (its name, for people to
    read) the pane is empty and offers to choose one."""

    source: str = ""
