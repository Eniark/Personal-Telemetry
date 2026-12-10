import pytest
from server.processing_layer.processor import EventProcessor
from server.processing_layer.event import OperatingSystemEvent
from sqlite3 import Connection
import datetime
from shared.configs import TIMESTAMP_FORMAT

def test_event_datetime_format(
    event_processor: EventProcessor, os_event: OperatingSystemEvent, db_connection: Connection
):
    event_processor.handle_os_event(os_event)

    row = db_connection.execute(
        """
            SELECT event_start_time, event_end_time FROM os_events
            WHERE event_id = ?
        """,
        (os_event.id,)
    )

    assert row is not None

    assert row[0] == str
    assert row[1] == str
    
    datetime.datetime.strptime(row[0], TIMESTAMP_FORMAT)
    datetime.datetime.strptime(row[1], TIMESTAMP_FORMAT)
