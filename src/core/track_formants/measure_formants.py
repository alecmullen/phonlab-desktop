from dataclasses import replace

import numpy as np
import pandas as pd
import phonlab as phon

from core.time_series.time_series_lock import TIME_SERIES_LOCK
from core.track_formants.entity.formant_method import FormantMethod
from core.track_formants.entity.formant_options import FormantOptions
from core.voicing.voiceless_frames import without_voiceless_frames
from res.constants import FORMANT_LPC_SAMPLE_RATE

FORMANT_COLUMNS = ["F1", "F2", "F3", "F4"]
ORDER_METHODS = (FormantMethod.LPC, FormantMethod.RLPC, FormantMethod.TVLP)


def measure_formants(x: np.ndarray, fs: int, options: FormantOptions) -> pd.DataFrame:
    """Track the formants of audio `x`, part of a recording scaled as a whole
    (SeriesMeasure.prep_audio), with the chosen method.
    The result has a `sec` column (the time of each frame, from the start of `x`)
    and the columns F1-F4 in Hz. Every method does its own resampling and
    preemphasis."""
    # A method that finds fewer than four formants returns fewer columns: the
    # missing formants are NaN
    df = _track(x, fs, options).reindex(columns=["sec", *FORMANT_COLUMNS])
    if options.voiced_only:
        df = without_voiceless_frames(
            df, x, fs, options.voicing_threshold, FORMANT_COLUMNS, scale=None
        )
    return df[["sec", *FORMANT_COLUMNS]]


def _track(x: np.ndarray, fs: int, options: FormantOptions) -> pd.DataFrame:
    preemph = options.preemphasis
    step, length = options.step, options.length
    with TIME_SERIES_LOCK:
        match options.method:
            case FormantMethod.IFC:
                return phon.IFC_formants(
                    x, fs, preemph=preemph, speaker=options.speaker.value
                )
            case FormantMethod.LPC:
                return phon.LPC_formants(
                    x,
                    fs,
                    preemph=preemph,
                    order=options.order,
                    step=step,
                    length=length,
                    scale=None,
                )
            case FormantMethod.RLPC:
                df, _ = phon.RLPC_formants(
                    x,
                    fs,
                    tf=options.top_frequency,
                    preemph=preemph,
                    order=options.order,
                    step=step,
                    length=length,
                    scale=None,
                    fix_polarity=False,
                )
                return df
            case FormantMethod.TVLP:
                return phon.TVLP_formants(
                    x,
                    fs,
                    tf=options.top_frequency,
                    order=options.order,
                    preemph=preemph,
                    f0median=options.median_f0,
                    step=step,
                    length=length,
                    scale=None,
                    fix_polarity=False,
                )
            case FormantMethod.DPPT:
                return phon.DPPT_formants(
                    x,
                    fs,
                    preemph=preemph,
                    deltaF=options.delta_f,
                    step=step,
                    length=length,
                )


def with_chosen_order(
    x: np.ndarray, fs: int, options: FormantOptions
) -> FormantOptions:
    """The options with the LPC order fixed, for consistency across chunks"""
    if options.method not in ORDER_METHODS or options.order > 0:
        return options

    # the audio as the method would prepare it
    if options.method == FormantMethod.LPC:
        target_fs = FORMANT_LPC_SAMPLE_RATE
    else:
        target_fs = options.top_frequency * 2
    # LPC_formants and RLPC_formants choose with their frame length; TVLP's
    # frames are longer than choose_order() is meant for, so it uses the default
    frame_args = () if options.method == FormantMethod.TVLP else (options.length,)
    with TIME_SERIES_LOCK:
        prepped, prepped_fs = phon.prep_audio(
            x,
            fs,
            target_fs=target_fs,
            preemph=options.preemphasis,
            scale=None,
        )
        order = phon.choose_order(prepped, prepped_fs, *frame_args)
    return replace(options, order=int(order))
