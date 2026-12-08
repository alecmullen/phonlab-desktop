from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QLabel, QListWidget, QListWidgetItem, QVBoxLayout, QWidget

RECORDING_LIST_MIN_WIDTH = 140
RECORDING_LIST_DEFAULT_WIDTH = 220


class RecordingList(QWidget):
    """The recordings of the open project, by name. Clicking one asks for it to be
    opened: `recording_requested` is emitted with its file stem"""

    recording_requested = pyqtSignal(str)

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setMinimumWidth(RECORDING_LIST_MIN_WIDTH)

        self.title = QLabel(self.tr("Recordings"))
        self.title.setContentsMargins(8, 10, 8, 6)
        self.title.setStyleSheet("font-weight: 600;")

        self.list_widget = QListWidget()
        self.list_widget.setFrameShape(QListWidget.Shape.NoFrame)
        self.list_widget.itemClicked.connect(self._on_item_clicked)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.title)
        layout.addWidget(self.list_widget)

    def set_recordings(self, file_stems: list[str]):
        """Replace the list, keeping the selection if its recording is still there"""
        selected = self.selected_recording()
        self.list_widget.clear()
        self.list_widget.addItems(file_stems)
        self.select(selected)

    def recordings(self) -> list[str]:
        return [
            item.text()
            for index in range(self.list_widget.count())
            if (item := self.list_widget.item(index)) is not None
        ]

    def selected_recording(self) -> str | None:
        item = self.list_widget.currentItem()
        return item.text() if item is not None else None

    def select(self, file_stem: str | None):
        """Mark the recording that is on screen, without asking to open it. No
        recording, or one that is not listed, leaves nothing marked"""
        self.list_widget.blockSignals(True)
        self.list_widget.clearSelection()
        self.list_widget.setCurrentItem(None)
        if file_stem is not None:
            for item in self.list_widget.findItems(
                file_stem, Qt.MatchFlag.MatchExactly
            ):
                self.list_widget.setCurrentItem(item)
                break
        self.list_widget.blockSignals(False)

    def _on_item_clicked(self, item: QListWidgetItem):
        self.recording_requested.emit(item.text())
