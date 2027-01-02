import numpy as np
import pandas as pd
import phonlab as phon


def without_voiceless_frames(
    df: pd.DataFrame,
    x: np.ndarray,
    fs: int,
    threshold: float,
    columns: list[str],
    f0_range: tuple[float, float] | None = None,
    scale: bool | None = True,
) -> pd.DataFrame:
    """`df` with `columns` set to NaN in the frames that phon.VAD() does not find
    voiced in audio `x` (a probability of voicing at or below `threshold`). `df` is
    timed by its `sec` column, in seconds from the start of `x`. VAD looks for
    voicing in `f0_range` (Hz) if given, else in its own default range. Give
    `scale` None if `x` is part of a recording already scaled as a whole."""
    if f0_range is None:
        vad = phon.VAD(x, fs, threshold=threshold, scale=scale)
    else:
        vad = phon.VAD(x, fs, f0_range=list(f0_range), threshold=threshold, scale=scale)
    voiced = phon.align_timeseries(df, vad, ts="sec", other_columns=["voiced"])
    df = df.copy()
    df.loc[~voiced["voiced"].astype(bool).to_numpy(), columns] = np.nan
    return df
