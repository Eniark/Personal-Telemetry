# from event_processor.processor import EventProcessor
# from event_processor.event import OperatingSystemEvent
# from telemetry_shared.models import OSEvent
# from sqlite3 import Connection
# from datetime import datetime
# from shared.configs import TIMESTAMP_FORMAT

# def test_event_datetime_format(
#     event_processor: EventProcessor, os_event: OSEvent, db_connection: Connection
# ):
#     event = OperatingSystemEvent.from_schema(os_event)
#     event_processor.handle_os_event(event)

#     row = db_connection.execute(
#         """
#             SELECT event_start_time, event_end_time FROM os_events
#             WHERE event_id = ?
#         """,
#         (event.id,)
#     ).fetchone()

#     assert row is not None

#     assert type(row[0]) == str
#     assert type(row[1]) == str
    
#     datetime.strptime(row[0], TIMESTAMP_FORMAT)
#     datetime.strptime(row[1], TIMESTAMP_FORMAT)


# def test_browser_events_have_os_event_id_attached(
#     event_processor: EventProcessor, os_event: OSEvent, db_connection: Connection
# ):
#     event = OperatingSystemEvent.from_schema(os_event)
#     for browser_event in event.browser_events:
#         assert browser_event.os_event_id == event.id
        
#     event_processor.handle_os_event(event)

#     row = db_connection.execute(
#         """
#             SELECT COUNT(1) FROM browser_events
#             WHERE os_event_id = ?
#         """,
#         (event.id,)
#     ).fetchone()

#     assert row is not None
#     assert int(row[0]) > 0 
