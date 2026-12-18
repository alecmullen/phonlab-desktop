from dataclasses import replace

import pytest

from core.track_formants.entity.formant_method import FormantMethod
from core.track_formants.entity.formant_options import (
    FormantOptions,
    FormantSpeakerType,
)
from ui.spectrogram.state.formant_settings import (
    FormantMethodState,
    FormantSettingsState,
    from_formant_dict,
    to_formant_dict,
    to_formant_options,
)


def test_defaults_are_ifc_with_a_medium_vocal_tract():
    settings = FormantSettingsState()

    assert settings.method == FormantMethodState.IFC
    assert (settings.preemphasis, settings.speaker) == (0.94, FormantSpeakerType.MEDIUM)
    assert settings.order == -1


def test_method_states_mirror_core_methods():
    assert [m.value for m in FormantMethodState] == [m.value for m in FormantMethod]


def test_to_formant_options_maps_every_field():
    settings = FormantSettingsState(
        FormantMethodState.RLPC, 0.9, 2, 12, 7000, 150, 1000, 0.005, 0.04, True, 0.6
    )

    assert to_formant_options(settings) == FormantOptions(
        FormantMethod.RLPC, 0.9, 2, 12, 7000, 150, 1000, 0.005, 0.04, True, 0.6
    )


@pytest.mark.parametrize(
    "method, preemphasis, length",
    [
        ("ifc", 0.94, 0.03),
        ("lpc", 0.94, 0.03),
        ("rlpc", 0.94, 0.03),
        ("tvlp", 0.95, 0.1),
        ("dppt", 0.0, 0.03),
    ],
)
def test_with_method_uses_that_methods_preemphasis_and_window_length(
    method: str, preemphasis: float, length: float
):
    settings = FormantSettingsState(
        preemphasis=0.5, speaker=2, step=0.005, length=0.05, voiced_only=True
    )

    changed = settings.with_method(FormantMethodState(method))

    assert changed.method == method
    assert (changed.preemphasis, changed.length) == (preemphasis, length)
    assert (changed.speaker, changed.step, changed.voiced_only) == (
        2,
        0.005,
        True,
    )  # kept


def test_settings_survive_a_round_trip_through_what_is_saved():
    settings = FormantSettingsState(
        FormantMethodState.TVLP,
        0.9,
        FormantSpeakerType.SHORT,
        order=12,
        voiced_only=True,
    )

    saved = to_formant_dict(settings)

    assert saved["method"] == "tvlp" and saved["speaker"] == "short"
    assert from_formant_dict(saved) == settings


def test_what_cannot_be_read_is_the_methods_default():
    lpc = FormantSettingsState().with_method(FormantMethodState.LPC)

    assert from_formant_dict(
        {"method": "lpc", "speaker": "huge", "order": "twelve", "step": 1}
    ) == replace(lpc, step=1)
    assert from_formant_dict({"method": "nonesuch"}) == FormantSettingsState()
