from dataclasses import dataclass


@dataclass(frozen=True)
class SeriesSetting:
    """One setting of a measurement over time, as the settings dialog shows it. Its
    kind follows `default`: a bool is a checkbox, an int whole numbers, a float
    `decimals` places. A value is shown times `scale` in `unit` (seconds shown in
    ms: scale 1000, unit "ms"); `minimum` and `maximum` are in the value's own
    units."""

    name: str
    label: str
    default: float
    minimum: float = 0.0
    maximum: float = 0.0
    unit: str = ""
    scale: float = 1.0
    decimals: int = 0
