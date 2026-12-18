import threading

# Some of phonlab's numba-accelerated measurements (IFC_formants so far) run their
# frames on all cores, and numba's default threading layer may abort if two
# threads enter parallel code at once. Every time-series measurement that runs
# such code (or its warm-up) holds this lock.
TIME_SERIES_LOCK = threading.Lock()
