from dataclasses import asdict, dataclass, fields, replace
from enum import StrEnum
from typing import Any

from core.track_formants.entity.formant_method import FormantMethod
from core.track_formants.entity.formant_options import (
    FormantOptions,
    FormantSpeakerType,
)
from res.constants import (
    FORMANT_AUTO_ORDER,
    FORMANT_DELTA_F,
    FORMANT_LENGTH_SEC,
    FORMANT_MEDIAN_F0,
    FORMANT_PREEMPHASIS,
    FORMANT_STEP_SEC,
    FORMANT_TOP_FREQUENCY,
    FORMANT_VOICING_THRESHOLD,
)
from ui.base.state import State


class FormantMethodState(StrEnum):
    """Mirrors core's FormantMethod"""

    IFC = "ifc"
    LPC = "lpc"
    RLPC = "rlpc"
    TVLP = "tvlp"
    DPPT = "dppt"


@dataclass(frozen=True)
class FormantSettingsState(State):
    """Formant tracking settings. Which of them the dialog offers, and which
    the tracker reads, depends on the method (see core's FormantOptions)."""

    method: FormantMethodState = FormantMethodState.IFC
    preemphasis: float = FORMANT_PREEMPHASIS["ifc"]
    speaker: FormantSpeakerType = FormantSpeakerType.MEDIUM
    order: int = FORMANT_AUTO_ORDER
    top_frequency: int = FORMANT_TOP_FREQUENCY
    median_f0: int = FORMANT_MEDIAN_F0
    delta_f: int = FORMANT_DELTA_F
    step: float = FORMANT_STEP_SEC
    length: float = FORMANT_LENGTH_SEC["ifc"]
    voiced_only: bool = False
    voicing_threshold: float = FORMANT_VOICING_THRESHOLD

    def with_method(self, method: FormantMethodState) -> "FormantSettingsState":
        """These settings for another method, with its usual preemphasis and
        analysis window length"""
        return replace(
            self,
            method=method,
            preemphasis=FORMANT_PREEMPHASIS[method.value],
            length=FORMANT_LENGTH_SEC[method.value],
        )


def to_formant_dict(settings: FormantSettingsState) -> dict[str, Any]:
    """The settings as a project's file keeps them"""
    return asdict(settings) | {
        "method": settings.method.value,
        "speaker": settings.speaker.name.lower(),
    }


def from_formant_dict(data: dict[str, Any]) -> FormantSettingsState:
    """Settings as a project's file keeps them; a setting missing, or that cannot
    be read, is the default for the method"""
    try:
        method = FormantMethodState(data.get("method"))
    except ValueError:
        method = FormantMethodState.IFC
    settings = FormantSettingsState().with_method(method)
    defaults = asdict(settings)
    values: dict[str, Any] = {}
    for field in fields(FormantSettingsState):
        value = data.get(field.name)
        if field.name == "method" or value is None:
            continue
        if field.name == "speaker":
            if (
                isinstance(value, str)
                and value.upper() in FormantSpeakerType.__members__
            ):
                values["speaker"] = FormantSpeakerType[value.upper()]
        elif type(value) is type(defaults[field.name]) or (
            isinstance(value, int) and isinstance(defaults[field.name], float)
        ):
            values[field.name] = value
    return replace(settings, **values)


def to_formant_options(settings: FormantSettingsState) -> FormantOptions:
    return FormantOptions(
        method=FormantMethod(settings.method.value),
        preemphasis=settings.preemphasis,
        speaker=settings.speaker,
        order=settings.order,
        top_frequency=settings.top_frequency,
        median_f0=settings.median_f0,
        delta_f=settings.delta_f,
        step=settings.step,
        length=settings.length,
        voiced_only=settings.voiced_only,
        voicing_threshold=settings.voicing_threshold,
    )
