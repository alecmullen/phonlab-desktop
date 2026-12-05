import numpy as np


class FakeAudioPlayer:
    """Stands in for `AudioPlayer` so no audio device is touched"""

    def __init__(self):
        self.stopped = False
        self.played: list[tuple[np.ndarray, int, float]] = []
        self.speeds: list[float] = []

    def stop(self):
        self.stopped = True

    def play(self, x: np.ndarray, fs: int, start: float, speed: float = 1.0):
        self.played.append((x, fs, start))
        self.speeds.append(speed)

    class playback_poll:
        @staticmethod
        def connect(slot: object):
            pass
