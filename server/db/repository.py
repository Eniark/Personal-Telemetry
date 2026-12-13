from sqlite3 import Connection
from server.processing_layer.event import OperatingSystemEvent, OS_EVENTS_ADAPTER, BrowserEvent, Event
from server.processing_layer.sql_queries import INSERT_OS_EVENTS_QUERY, INSERT_BROWSER_EVENTS_QUERY, UPDATE_EVENT_CLASS_QUERY
from server.event_classifier.backend.classifier import Classification
from server.logs.logger import logger
from typing import Any

import sqlite3

class TelemetryRepository:
    def __init__(self, db: Connection):
        self.db = db

    def insert_events(self, events: dict[Event, list[OperatingSystemEvent]]) -> bool:
        # in SQLite executemany does not return the list of last inserted IDs.
        self.db.executemany(INSERT_OS_EVENTS_QUERY, (
            (
                event.id,
                event.title,
                event.process,
                event.publisher,
                event.description,
                event.event_start_time,
                event.event_end_time,
                event.processing_time,
                OS_EVENTS_ADAPTER.dump_json(
                    event.previous_events,
                    warnings=False
                ).decode("utf-8"),
                event.class_.class_,
                event.class_.classified_at,
                event.class_.classified_by.value,
                bool(event.class_.classification_approved), # sqlite does not recognize numpy's bool type
                event.class_.confidence,
            )
            for event in events[OperatingSystemEvent]
        ))

        self.db.executemany(INSERT_BROWSER_EVENTS_QUERY, (
            (
                event.url,
                event.title,
                event.event_start_time,
                event.event_end_time,
                event.processing_time,
                event.os_event_id,
                event.class_.class_,
                event.class_.classified_at,
                event.class_.classified_by.value,
                bool(event.class_.classification_approved),
                event.class_.confidence,
            )
            for event in events[BrowserEvent]
        ))

        try:
            self.db.commit()
            logger.info(f"[DB] Inserted {len(events[OperatingSystemEvent])} OS events and {len(events[BrowserEvent])} Browser events into the database.")
            return True
        except sqlite3.Error as e:
            logger.error(F"[DB] Failed to insert {len(events[OperatingSystemEvent])} OS events and {len(events[BrowserEvent])} Browser events into the database.")
            print(e)

    def get_events(self, query: str, params: tuple = ()) -> tuple[list|None, list[Any]]:
        cursor = self.db.execute(query, params)
        data = cursor.fetchall()
        return data
    

    def update_classification(self, row_id: int, classification: Classification, table: str):
        self.db.execute(UPDATE_EVENT_CLASS_QUERY.format(table=table),
        (
            classification.class_,
            classification.classified_at,
            classification.classified_by.value,
            classification.confidence,
            row_id
        ))
        self.db.commit()

    