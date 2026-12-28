from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ui.project_layout.project_layout_view_model import ProjectLayoutViewModel
from ui.project_layout.state.series_format_state import SeriesFormatState

MAX_SKIPPED_LINES = 100
# The rows above the data: a name for each column, its median and its range
NAME_ROW, MEDIAN_ROW, RANGE_ROW = 0, 1, 2


class SeriesFormatDialog(QDialog):
    """Lets the user check how a text file of time-series data is read: what
    separates its columns, how many lines come before the data and which column is
    the time; and name its columns, going by the median and range of each. The first
    guess is made from the file, and the audio file it belongs to."""

    @staticmethod
    def edit(
        view_model: ProjectLayoutViewModel, index: int, parent: QWidget | None = None
    ) -> bool:
        """Asks how the files of a kind of extra file are read, and tells the view model
        the answer. Returns False if the user cancelled."""
        dialog = SeriesFormatDialog(view_model, index, parent)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return False
        view_model.set_role_series(
            index,
            dialog.delimiter(),
            dialog.skip_box.value(),
            dialog.names(),
            dialog.time_combo.currentIndex(),
        )
        return True

    def __init__(
        self,
        view_model: ProjectLayoutViewModel,
        index: int,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        self.view_model = view_model
        self.index = index
        self.name_edits: list[QLineEdit] = []

        self.setWindowTitle(self.tr("Time Series File Format"))
        self.resize(760, 460)
        layout = QVBoxLayout(self)

        self.file_label = QLabel()
        layout.addWidget(self.file_label)

        controls = QHBoxLayout()
        controls.addWidget(QLabel(self.tr("Columns are separated by:")))
        self.delimiter_combo = QComboBox()
        for name, value in (
            (self.tr("spaces"), " "),
            (self.tr("tabs"), "\t"),
            (self.tr("commas"), ","),
        ):
            self.delimiter_combo.addItem(name, value)
        controls.addWidget(self.delimiter_combo)
        controls.addWidget(QLabel(self.tr("Lines before the data:")))
        self.skip_box = QSpinBox()
        self.skip_box.setRange(0, MAX_SKIPPED_LINES)
        controls.addWidget(self.skip_box)
        controls.addWidget(QLabel(self.tr("Time (s) is in:")))
        self.time_combo = QComboBox()
        controls.addWidget(self.time_combo)
        controls.addStretch(1)
        layout.addLayout(controls)

        self.table = QTableWidget()
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        layout.addWidget(self.table, 1)
        hint = QLabel(
            self.tr(
                "Name each column: the median and range of its numbers can tell "
                "what it holds."
            )
        )
        hint.setWordWrap(True)
        layout.addWidget(hint)

        self.status_label = QLabel()
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        self.ok_button = buttons.button(QDialogButtonBox.StandardButton.Ok)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        self.load(view_model.series_format(index))
        self.delimiter_combo.activated.connect(self.reload)
        self.skip_box.editingFinished.connect(self.reload)

    def delimiter(self) -> str:
        return self.delimiter_combo.currentData()

    def names(self) -> list[str]:
        return [edit.text() for edit in self.name_edits]

    def reload(self, _index: int = 0):
        """Reads the file again with the delimiter and lines to skip chosen"""
        self.load(
            self.view_model.series_format(
                self.index, self.delimiter(), self.skip_box.value()
            )
        )

    def load(self, state: SeriesFormatState):
        self.file_label.setText(self.tr("How {} is read:").format(state.file_name))
        self.delimiter_combo.setCurrentIndex(
            max(self.delimiter_combo.findData(state.delimiter), 0)
        )
        self.skip_box.setValue(state.skip)

        names = [column.name for column in state.columns]
        self.time_combo.clear()
        self.time_combo.addItems(names)
        self.time_combo.setCurrentIndex(min(state.time_column, len(names) - 1))
        # The time column's entry follows its name as the user changes it
        self.name_edits = [QLineEdit(name) for name in names]
        for column, edit in enumerate(self.name_edits):
            edit.textEdited.connect(
                lambda text, column=column: self.time_combo.setItemText(column, text)
            )
        self._fill_table(state)

        if state.problem:
            self.status_label.setText(state.problem)
        else:
            self.status_label.setText(
                self.tr("{} rows of data; the first {} are shown.").format(
                    state.n_rows, len(state.rows)
                )
            )
        if self.ok_button is not None:
            self.ok_button.setEnabled(not state.problem and bool(names))

    def _fill_table(self, state: SeriesFormatState):
        table = self.table
        table.clear()
        table.setColumnCount(len(state.columns))
        table.setRowCount(len(state.rows) + 3)
        table.setVerticalHeaderLabels(
            [
                self.tr("name"),
                self.tr("median"),
                self.tr("range"),
                *[str(i + 1) for i in range(len(state.rows))],
            ]
        )
        for column, (edit, summary) in enumerate(zip(self.name_edits, state.columns)):
            table.setCellWidget(NAME_ROW, column, edit)
            for row, text in (
                (MEDIAN_ROW, summary.median),
                (RANGE_ROW, summary.value_range),
            ):
                item = QTableWidgetItem(text)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                table.setItem(row, column, item)
        for row, values in enumerate(state.rows, start=3):
            for column, value in enumerate(values[: len(state.columns)]):
                item = QTableWidgetItem(value)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                table.setItem(row, column, item)
        table.resizeColumnsToContents()
