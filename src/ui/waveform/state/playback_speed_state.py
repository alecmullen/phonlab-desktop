from dataclasses import dataclass

from res.constants import DEFAULT_PLAYBACK_SPEED
from ui.base.state import State


@dataclass(frozen=True)
class PlaybackSpeedState(State):
    speed: float = DEFAULT_PLAYBACK_SPEED
