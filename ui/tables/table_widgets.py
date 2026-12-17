
import datetime
import requests

from PySide6.QtWidgets import (
    QTableWidget,
    QTableWidgetItem,
    QComboBox,
    QPushButton,
    QHeaderView,
    QVBoxLayout
)
from PySide6.QtCore import Qt, Signal
from processing_layer.enums import EventCategory
from processing_layer.event import BrowserEvent
from event_classifier.classifier import Classification
from event_classifier.enums import ClassificationRole
from processing_layer.sql_queries import SELECT_OS_EVENTS_QUERY, SELECT_BROWSER_EVENTS_QUERY
from db.repository import TelemetryRepository
from .column import Column
from dotenv import load_dotenv

load_dotenv()

class TelemetryTable(QTableWidget):
    TABLE_NAME = None
    TABLE_HEIGHT = 300

    def __init__(self, repository: TelemetryRepository):
        super().__init__()
        self.repository = repository
        self.max_rows = 20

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
        for row_idx in range(self.rowCount()):
            for col_idx in range(self.columnCount()):
                column_config = self.get_column(col_idx)
                item = self.item(row_idx, col_idx)


                if item and column_config and column_config.text_alignment == "center":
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
            event_category_dropdown.setCurrentText(row[class_col_idx])
            for col_idx, value in enumerate(row):
                if col_idx != class_col_idx:
                    value = str(value)
                    self.setItem(row_idx, col_idx, QTableWidgetItem(value))
            self.setCellWidget(row_idx, class_col_idx, event_category_dropdown)
            self.setCellWidget(row_idx, action_col_idx, action_button)
            row_id = row[0]
            action_button.clicked.connect(lambda _, row_id=row_id, dropdown=event_category_dropdown: self.update_classification(row_id=row_id, dropdown=dropdown))
            action_button.clicked.connect(self._delete_record)

        self._postconfigure_table()

    def get_column_idx(self, name: str) -> int:
        return list(self.COLUMN_CONFIGS).index(name)
    
    def get_column(self, idx: str) -> Column:
        column_key = list(self.COLUMN_CONFIGS)[idx]
        return self.COLUMN_CONFIGS.get(column_key)
    
    def update_classification(self, event_id: str, dropdown: QComboBox) -> None:
        classification = Classification(
            class_ = dropdown.currentText(),
            classified_at = datetime.datetime.now(),
            classified_by = ClassificationRole.USER,
            confidence = 100
        )

        requests.put(
            url="http://localhost:8000/classify_event",
            json={
                "event_id": event_id,
                "type": self.TABLE_NAME,
                "classification": classification.__dict__
            },
            timeout=5
        )

        # self.repository.update_classification(row_id=event_id, classification=classification, table=self.TABLE_NAME)
    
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
        "confidence": Column(title="Confidence", width=100, text_alignment="left"),
        "class": Column(title="Proposed Class", width=100, text_alignment="center"),
        "action": Column(title="Action", width=75, text_alignment="center"),
    }
    def __init__(self, repository: TelemetryRepository):
        super().__init__(repository)
        self.populate_table(os_event_id=None)

    def populate_table(self, os_event_id: str | None = None) -> None:
        if os_event_id is None or os_event_id == "":
            self.setRowCount(0)
            return

        events = self.repository.get_events(query=SELECT_BROWSER_EVENTS_QUERY, params=(os_event_id,))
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
        "confidence": Column(title="Confidence", width=100, text_alignment="left"),
        "class": Column(title="Proposed Class", width=100, text_alignment="center"),
        "action": Column(title="Action", width=75, text_alignment="center"),
    }
    def __init__(self, repository: TelemetryRepository):
        super().__init__(repository)
        self.populate_table()
    
    
    def show_events_table(self, item: QTableWidgetItem) -> None:
        row_idx = item.row()

        event_id = self.item(row_idx, 1).text()
        event_executable = self.item(row_idx, 3).text()

        if event_executable in BrowserEvent.BROWSER_SOURCES:
            self.os_event_selected.emit(event_id)
        else:
            self.os_event_selected.emit("")
        
    def populate_table(self) -> None:
        events = self.repository.get_events(query=SELECT_OS_EVENTS_QUERY)
        self._populate_table(events)
        self.itemClicked.connect(self.show_events_table)

        

