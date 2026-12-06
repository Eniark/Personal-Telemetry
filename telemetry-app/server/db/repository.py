from sqlite3 import Connection
from shared.enums import EventType
from server.processing_layer.event import OperatingSystemEvent, OS_EVENTS_ADAPTER
from server.processing_layer.sql_queries import INSERT_OS_EVENTS_QUERY, INSERT_BROWSER_EVENTS_QUERY, UPDATE_EVENT_CLASS_QUERY
from server.event_classifier.backend.classifier import Classification
from server.logs.logger import logger
from typing import Any

import json, sqlite3
import server.db.init_db
from dataclasses import asdict

class TelemetryRepository:
    def __init__(self, db: Connection):
        self.db = db
        self.batch_size = 1

    def insert_events(self, events: dict[EventType, list[OperatingSystemEvent]]) -> bool:
        # in SQLite executemany does not return the list of last inserted IDs.
        print('EEEE', type(events[EventType.OS][0].previous_events))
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
                event.category.value,
                OS_EVENTS_ADAPTER.dump_json(
                    event.previous_events
                ).decode("utf-8"),
                event.class_.class_,
                event.class_.classified_at,
                event.class_.classified_by.value,
                bool(event.class_.classification_approved), # sqlite does not recognize numpy's bool type
                event.class_.confidence,
            )
            for event in events[EventType.OS]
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
            for event in events[EventType.BROWSER]
        ))

        try:
            self.db.commit()
            logger.info(f"[DB] Inserted {len(events[EventType.OS])} OS events and {len(events[EventType.BROWSER])} Browser events into the database.")
            return True
        except sqlite3.Error as e:
            logger.error(F"[DB] Failed to insert {len(events[EventType.OS])} OS events and {len(events[EventType.BROWSER])} Browser events into the database.")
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

    