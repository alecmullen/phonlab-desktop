from dataclasses import replace

from PyQt6.QtWidgets import (
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QSpinBox,
    QWidget,
)

from ui.time_series.state.time_series_state import TimeSeriesSourceState


class F0SettingsDialog(QDialog):
    """The settings of phon.get_f0, and whether to keep only voiced frames"""

    def __init__(self, source: TimeSeriesSourceState, parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle(self.tr("phon.get_f0 settings"))
        form = QFormLayout(self)

        self.min_spin = QSpinBox()
        self.min_spin.setRange(20, 1000)
        self.min_spin.setSuffix(self.tr(" Hz"))
        self.min_spin.setValue(source.f0_min)
        form.addRow(self.tr("Lowest f0:"), self.min_spin)

        self.max_spin = QSpinBox()
        self.max_spin.setRange(40, 2000)
        self.max_spin.setSuffix(self.tr(" Hz"))
        self.max_spin.setValue(source.f0_max)
        form.addRow(self.tr("Highest f0:"), self.max_spin)

        self.step_spin = QDoubleSpinBox()
        self.step_spin.setRange(1.0, 50.0)
        self.step_spin.setDecimals(1)
        self.step_spin.setSuffix(self.tr(" ms"))
        self.step_spin.setValue(source.step * 1000)
        form.addRow(self.tr("Step:"), self.step_spin)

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
        """The source with the settings in the dialog; a reversed pitch range is
        put right"""
        low, high = sorted((self.min_spin.value(), self.max_spin.value()))
        return replace(
            self.source,
            f0_min=low,
            f0_max=high,
            step=round(self.step_spin.value() / 1000, 6),
            voiced_only=self.voiced_check.isChecked(),
            voicing_threshold=self.threshold_spin.value(),
        )

    @staticmethod
    def get_settings(
        source: TimeSeriesSourceState, parent: QWidget | None = None
    ) -> TimeSeriesSourceState | None:
        """Ask for settings, starting from `source`'s; None if cancelled"""
        dialog = F0SettingsDialog(source, parent)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return None
        return dialog.chosen()
