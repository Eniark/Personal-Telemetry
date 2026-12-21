
from PySide6.QtWidgets import (
    QTableWidget,
    QTableWidgetItem,
    QComboBox,
    QPushButton,
    QHeaderView
)
from PySide6.QtCore import Qt, Signal
<<<<<<< HEAD
from telemetry_shared.enums import EventCategory
=======
from server.processing_layer.enums import EventCategory
from server.processing_layer.event import BrowserEvent
from server.event_classifier.classifier import Classification
from server.event_classifier.enums import ClassificationRole
from server.processing_layer.sql_queries import SELECT_OS_EVENTS_QUERY, SELECT_BROWSER_EVENTS_QUERY
from server.db.repository import TelemetryRepository
>>>>>>> main
from .column import Column
from dotenv import load_dotenv
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ui.api_client import TelemetryAPIClient
load_dotenv()

class TelemetryTable(QTableWidget):
    TABLE_NAME = None
    TABLE_HEIGHT = 300

    def __init__(self, api_client: "TelemetryAPIClient"):
        super().__init__()
        self.api_client = api_client
        self.max_rows = 20

        self.column_indices = {
            name: idx
            for idx, name in enumerate(self.COLUMN_CONFIGS)
        }


    def _preconfigure_table(self, n_rows: int):
        self.n_cols = len(self.COLUMN_CONFIGS)
        self.n_rows = n_rows

        self.setFixedHeight(self.TABLE_HEIGHT)
        widget_header = self.horizontalHeader()

        self.setRowCount(self.n_rows)
        self.setColumnCount(self.n_cols)
        user_friendly_column_names = [column_config.title or key for key, column_config in self.COLUMN_CONFIGS.items()]
        self.setHorizontalHeaderLabels(user_friendly_column_names)

        for idx, name in enumerate(self.COLUMN_CONFIGS):
            column_config = self.COLUMN_CONFIGS.get(name)
            if column_config:
                if column_config.width is not None:
                    widget_header.setSectionResizeMode(idx, QHeaderView.Interactive)
                    self.setColumnWidth(idx, column_config.width)
                else:
                    widget_header.setSectionResizeMode(idx, QHeaderView.Stretch)
                    

                if column_config.hidden:
                    self.setColumnHidden(idx, True)

    def _postconfigure_table(self):
        for name, config in self.COLUMN_CONFIGS.items():
            if config.text_alignment != "center":
                continue
            col_idx = self.get_column_idx(name)

            for row_idx in range(self.rowCount()):
                item = self.item(row_idx, col_idx)

                if item:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
    
    def _populate_table(self, data):
        data = data[:self.max_rows]

        self._preconfigure_table(n_rows=len(data))
        
        class_col_idx = self.get_column_idx('class')
        action_col_idx = self.get_column_idx('action')
        for row_idx, row in enumerate(data):
            action_button = QPushButton("Apply")
            event_category_dropdown = QComboBox()
            event_category_dropdown.addItems([category.value for category in EventCategory])
            event_category_dropdown.setCurrentText(row['class'])
            for name, col_idx in self.column_indices.items():
                if name in ("class", "action"):
                    continue
                value = row.get(name)
                self.setItem(row_idx,col_idx, QTableWidgetItem(str(value) if value is not None else ""))
            self.setCellWidget(row_idx, class_col_idx, event_category_dropdown)
            self.setCellWidget(row_idx, action_col_idx, action_button)
            row_id = row['id']
            action_button.clicked.connect(lambda _, row_id=row_id, dropdown=event_category_dropdown: self.api_client.update_classification(row_id=row_id, classification=dropdown.currentText()))
            action_button.clicked.connect(self._delete_record)

        self._postconfigure_table()

    def get_column_idx(self, name: str) -> int:
        return self.column_indices[name]

    def _delete_record(self) -> None:
        button = self.sender()

        for row in range(self.rowCount()):
            if self.cellWidget(row, self.get_column_idx('action')) is button:
                self.removeRow(row)
                break

class BrowserEventsTable(TelemetryTable):
    TABLE_NAME = 'browser_events'
    COLUMN_CONFIGS = {
        "id": Column(title="id", width=75),
        "url": Column(title="url", width=450),
        "title": Column(title="title", width=300),
        "event_start_time": Column(title="Event Start Time", text_alignment="center"),
        "event_end_time": Column(title="Event End Time", text_alignment="center"),
        "model_confidence": Column(title="Confidence", width=100, text_alignment="left"),
        "class": Column(title="Proposed Class", width=100, text_alignment="center"),
        "action": Column(title="Action", width=75, text_alignment="center"),
    }
    def __init__(self, api_client: "TelemetryAPIClient"):
        super().__init__(api_client)
        self.populate_table(os_event_id=None)

    def populate_table(self, os_event_id: str | None = None) -> None:
        if os_event_id is None or os_event_id == "":
            self.setRowCount(0)
            return

        events = self.api_client.get_events(table=self.TABLE_NAME, params=(os_event_id,))
        self._populate_table(events)

class OsEventsTable(TelemetryTable):
    os_event_selected = Signal(str)
    TABLE_NAME = 'os_events'
    COLUMN_CONFIGS = {
        "id": Column(title="id", width=75),
        "event_id": Column(title="Event Id", hidden=True),
        "title": Column(title="title", width=400),
        "executable": Column(title="Executable", width=200),
        "event_start_time": Column(title="Event Start Time", text_alignment="center"),
        "event_end_time": Column(title="Event End Time", text_alignment="center"),
        "model_confidence": Column(title="Confidence", width=100, text_alignment="left"),
        "class": Column(title="Proposed Class", width=100, text_alignment="center"),
        "action": Column(title="Action", width=75, text_alignment="center"),
        "has_browser_events": Column(title="Has Browser Events", width=150, text_alignment="center", hidden=True),
    }
    def __init__(self, api_client: "TelemetryAPIClient"):
        super().__init__(api_client)

        self.populate_table()
        self.itemClicked.connect(self.show_events_table) # so that the signal gets created only once
    
    def get_cell_value(self, row_idx: int, column_name: str) -> str | None:
        item = self.item(row_idx, self.get_column_idx(column_name))
        return item.text() if item else None

    def show_events_table(self, item: QTableWidgetItem) -> None:
        row_idx = item.row()

<<<<<<< HEAD
        event_id = self.get_cell_value(row_idx, "event_id")
        event_executable = self.get_cell_value(row_idx, "executable")
        has_browser_events = self.get_cell_value(row_idx, "has_browser_events")

        if has_browser_events == '1':
=======
        event_id = self.item(row_idx, 1).text()
        event_executable = self.item(row_idx, 3).text()

        if event_executable in BrowserEvent.BROWSER_SOURCES:
>>>>>>> main
            self.os_event_selected.emit(event_id)
        else:
            self.os_event_selected.emit("")
        
    def populate_table(self) -> None:
        events = self.api_client.get_events(table=self.TABLE_NAME)
        self._populate_table(events)

        

