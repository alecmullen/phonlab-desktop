from dataclasses import dataclass, field


@dataclass
class AppSettings:
    """Process-wide user preferences."""

    cut_and_paste_at_zero_crossings: bool = False

    # Names of the plots every document shows
    display_plan: list[str] = field(default_factory=lambda: ["waveform"])

    # Names of the annotation tiers left out of every document
    hidden_tiers: list[str] = field(default_factory=list)

    # Names of the annotation tiers in the order they are shown, top to bottom.
    # Tiers not named here come after them.
    tier_order: list[str] = field(default_factory=list)

    # The font family of the labels of each annotation tier, by tier name. A tier not
    # named here uses the default font.
    tier_fonts: dict[str, str] = field(default_factory=dict)

    # The folder each kind of time-series data was last exported to (in the open
    # project), by kind: a phonlab function's name
    export_folders: dict[str, str] = field(default_factory=dict)

    enable_annotation = True


settings = AppSettings()
