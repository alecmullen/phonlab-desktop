from dataclasses import dataclass

from ui.base.state import State


class AudioScaleAction(State):
    pass


class AudioFilterAction(State):
    pass


class AudioResampleAction(State):
    pass


class AudioInfoAction(State):
    pass


class AudioReverseAction(State):
    pass


class AudioRevertToOriginalAction(State):
    pass


@dataclass(frozen=True)
class PlaybackSpeedAction(State):
    speed: float
