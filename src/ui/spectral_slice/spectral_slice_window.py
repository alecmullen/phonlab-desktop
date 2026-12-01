from PyQt6.QtCore import Qt, pyqtSlot
from PyQt6.QtGui import QCloseEvent
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ui.base.state import State
from ui.spectral_slice.spectral_slice_plot import SpectralSlicePlot
from ui.spectral_slice.spectral_slice_view_model import SpectralSliceViewModel
from ui.spectral_slice.state.spectral_slice_state import SpectralSliceState
from ui.spectrogram.component.spectrogram_settings_form import SpectrogramSettingsForm
from ui.spectrogram.state.spectrogram_settings import SpectrogramSettingsState


class SpectralSliceWindow(QWidget):
    """A floating window showing the spectrum at the mouse's time (or the
    mark's) in the document, with the analysis settings below the figure."""

    def __init__(
        self, view_model: SpectralSliceViewModel, parent: QWidget | None = None
    ):
        super().__init__(parent, Qt.WindowType.Tool)
        self.setWindowTitle(self.tr("Spectral Slice"))

        self.view_model = view_model
        self.view_model.subscribe(self.on_state_change)

        layout = QVBoxLayout(self)

        self.plot = SpectralSlicePlot()
        layout.addWidget(self.plot, stretch=1)

        self.time_label = QLabel()
        self.time_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.time_label)

        self.settings_form = SpectrogramSettingsForm(view_model.spectrogram_settings)
        layout.addWidget(self.settings_form)

        buttons = QHBoxLayout()
        buttons.addStretch(1)
        self.apply_button = QPushButton(self.tr("Apply"))
        self.apply_button.clicked.connect(self.apply_settings)
        buttons.addWidget(self.apply_button)
        layout.addLayout(buttons)

        self.show_time(None)

    @pyqtSlot(object)
    def on_state_change(self, model: State):
        if isinstance(model, SpectralSliceState):
            self.plot.show_slice(model)
            self.show_time(
                model.t if model.is_showing else None,
                model.is_at_mark,
                model.cursor_frequency if model.is_showing else None,
            )
        elif isinstance(model, SpectrogramSettingsState):
            self.settings_form.set_settings(model)

    def show_time(
        self,
        t: float | None,
        is_at_mark: bool = False,
        frequency: float | None = None,
    ):
        if t is None:
            self.time_label.setText("")
            return
        if is_at_mark:
            text = self.tr("Mark: {:.3f} s").format(t)
        else:
            text = self.tr("Time: {:.3f} s").format(t)
        if frequency is not None:
            text += self.tr(", frequency: {:.0f} Hz").format(frequency)
        self.time_label.setText(text)

    @pyqtSlot()
    def apply_settings(self):
        self.view_model.update_settings(self.settings_form.settings())

    def place_beside(self, widget: QWidget):
        """Put the window to the right of `widget`, or as near as the screen allows"""
        self.adjustSize()
        frame = widget.frameGeometry()
        screen = widget.screen()
        if screen is None:
            self.move(frame.right() + 1, frame.top())
            return
        available = screen.availableGeometry()
        x = min(frame.right() + 1, available.right() - self.frameGeometry().width())
        self.move(max(x, available.left()), max(frame.top(), available.top()))

    def closeEvent(self, a0: QCloseEvent | None):
        # A closed window stops following the document
        self.view_model.detach()
        super().closeEvent(a0)
