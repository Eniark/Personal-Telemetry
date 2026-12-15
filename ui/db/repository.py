from sqlite3 import Connection
from ui.db.sql_queries import UPDATE_EVENT_CLASS_QUERY
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
    from server.event_classifier.classifier import Classification

class TelemetryRepository:
    def __init__(self, db: Connection):
        self.db = db

    def get_events(self, query: str, params: tuple = ()) -> tuple[list|None, list[Any]]:
        cursor = self.db.execute(query, params)
        data = cursor.fetchall()
        return data
    

    def update_classification(self, row_id: int, classification: "Classification", table: str):
        self.db.execute(UPDATE_EVENT_CLASS_QUERY.format(table=table),
        (
            classification.class_,
            classification.classified_at,
            classification.classified_by.value,
            classification.confidence,
            row_id
        ))
        self.db.commit()

    