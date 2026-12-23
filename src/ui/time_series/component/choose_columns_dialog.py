from PyQt6.QtWidgets import (
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QLabel,
    QVBoxLayout,
    QWidget,
)


class ChooseColumnsDialog(QDialog):
    """Pick which columns of a time-series source are drawn"""

    def __init__(
        self,
        source_label: str,
        available: list[str],
        shown: list[str],
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        self.setWindowTitle(self.tr("Choose data"))

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(self.tr("Columns of {} to show:").format(source_label)))

        self.checkboxes: list[QCheckBox] = []
        for name in available:
            checkbox = QCheckBox(name)
            checkbox.setChecked(name in shown)
            layout.addWidget(checkbox)
            self.checkboxes.append(checkbox)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def chosen(self) -> list[str]:
        return [box.text() for box in self.checkboxes if box.isChecked()]
