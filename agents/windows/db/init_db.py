from agents.windows.shared.configs import QUEUE_DB_PATH
from agents.windows.shared.utils import create_db_connection


def init_db():
    with create_db_connection(QUEUE_DB_PATH) as conn:

        cursor = conn.cursor()
        
        # The table for events will act as a durable storage queue
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS events
            (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_id TEXT UNIQUE,
                title TEXT,
                executable TEXT,
                publisher TEXT,
                event_start_time INT,
                event_end_time INT,
                type TEXT,
                previous_events TEXT,
                acknowledged BOOL,
                browser_events TEXT,
                inserted_at TEXT,
                sent_at TEXT
            )
            """)