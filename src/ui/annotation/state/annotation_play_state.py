from dataclasses import dataclass

from ui.base.state import State


@dataclass(frozen=True)
class AnnotationPlayState(State):
    start: float
    end: float
