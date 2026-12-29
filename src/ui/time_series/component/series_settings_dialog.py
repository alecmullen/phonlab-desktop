from dataclasses import replace

from PyQt6.QtCore import QCoreApplication
from PyQt6.QtWidgets import (
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QSpinBox,
    QWidget,
)

from ui.time_series.state.time_series_state import (
    SeriesSettingState,
    TimeSeriesSourceState,
)

SettingWidget = QCheckBox | QSpinBox | QDoubleSpinBox


class SeriesSettingsDialog(QDialog):
    """The settings of a phonlab function, built from what it says it can be asked,
    and whether to keep only voiced frames"""

    def __init__(
        self,
        source: TimeSeriesSourceState,
        settings: tuple[SeriesSettingState, ...],
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        self.setWindowTitle(self.tr("{} settings").format(source.label))
        form = QFormLayout(self)

        self.settings = settings
        self.widgets: dict[str, SettingWidget] = {}
        for setting in settings:
            value = source.settings.get(setting.name, setting.default)
            # Labels and units come from core, which cannot translate them
            label = QCoreApplication.translate("SeriesSetting", setting.label)
            widget = _widget_for(setting, value, label)
            self.widgets[setting.name] = widget
            if isinstance(widget, QCheckBox):
                form.addRow(widget)
            else:
                form.addRow(self.tr("{}:").format(label), widget)

        self.voiced_check = QCheckBox(self.tr("Voiced frames only"))
        self.voiced_check.setToolTip(
            self.tr("Blank the frames that phon.VAD() finds voiceless")
        )
        self.voiced_check.setChecked(source.voiced_only)
        form.addRow(self.voiced_check)

        self.threshold_spin = QDoubleSpinBox()
        self.threshold_spin.setRange(0.0, 1.0)
        self.threshold_spin.setSingleStep(0.05)
        self.threshold_spin.setDecimals(2)
        self.threshold_spin.setValue(source.voicing_threshold)
        self.threshold_spin.setToolTip(
            self.tr("A frame is voiced if its probability of voicing is above this")
        )
        self.threshold_spin.setEnabled(source.voiced_only)
        self.voiced_check.toggled.connect(self.threshold_spin.setEnabled)
        form.addRow(self.tr("Voicing threshold:"), self.threshold_spin)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

        self.source = source

    def chosen(self) -> TimeSeriesSourceState:
        """The source with the settings in the dialog"""
        values: dict[str, float] = {}
        for setting in self.settings:
            widget = self.widgets[setting.name]
            if isinstance(widget, QCheckBox):
                values[setting.name] = widget.isChecked()
            elif isinstance(widget, QSpinBox) and setting.scale == 1:
                values[setting.name] = widget.value()
            else:
                values[setting.name] = round(widget.value() / setting.scale, 9)
        return replace(
            self.source,
            settings=values,
            voiced_only=self.voiced_check.isChecked(),
            voicing_threshold=self.threshold_spin.value(),
        )

    @staticmethod
    def get_settings(
        source: TimeSeriesSourceState,
        settings: tuple[SeriesSettingState, ...],
        parent: QWidget | None = None,
    ) -> TimeSeriesSourceState | None:
        """Ask for settings, starting from `source`'s; None if cancelled"""
        dialog = SeriesSettingsDialog(source, settings, parent)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return None
        return dialog.chosen()


def _widget_for(setting: SeriesSettingState, value: float, label: str) -> SettingWidget:
    """A checkbox for a yes-or-no setting, else a spin box in the setting's units"""
    if isinstance(setting.default, bool):
        check = QCheckBox(label)
        check.setChecked(bool(value))
        return check
    unit = QCoreApplication.translate("SeriesSetting", setting.unit)
    suffix = f" {unit}" if unit else ""
    if isinstance(setting.default, int) and setting.scale == 1:
        spin = QSpinBox()
        if setting.minimum < setting.maximum:
            spin.setRange(int(setting.minimum), int(setting.maximum))
        spin.setSuffix(suffix)
        spin.setValue(int(value))
        return spin
    double = QDoubleSpinBox()
    double.setDecimals(setting.decimals)
    if setting.minimum < setting.maximum:
        double.setRange(
            setting.minimum * setting.scale, setting.maximum * setting.scale
        )
    double.setSuffix(suffix)
    double.setValue(value * setting.scale)
    return double
