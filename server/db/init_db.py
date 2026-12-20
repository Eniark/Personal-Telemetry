from shared.configs import DB_PATH
from telemetry_shared.utils import create_db_connection


def create_os_events_table(cursor):
    # The table for OS processes
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS os_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_id TEXT UNIQUE,
            title TEXT,
            executable TEXT,
            publisher TEXT,
            description TEXT,
            event_start_time TEXT,
            event_end_time TEXT,
            processing_time TEXT,
            previous_events TEXT,
            class TEXT,
            classified_at TEXT,
            classified_by TEXT,
            classification_approved BOOL,
            model_confidence REAL,
            duration_seconds REAL GENERATED ALWAYS AS (
                unixepoch(event_end_time) - unixepoch(event_start_time)
            ) VIRTUAL
        )
        """)

def create_browser_events_table(cursor):
    # The table for browser events
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS browser_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            url TEXT,
            title TEXT,
            event_start_time TEXT,
            event_end_time TEXT,
            processing_time TEXT,
            os_event_id TEXT,
            class TEXT,
            classified_at TEXT,
            classified_by TEXT,
            classification_approved BOOL,
            model_confidence REAL,
            duration_seconds REAL GENERATED ALWAYS AS (
                unixepoch(event_end_time) - unixepoch(event_start_time)
            ) VIRTUAL,
            FOREIGN KEY (os_event_id) REFERENCES os_events(event_id) 
        )
        """)
    cursor.execute(
        """
            CREATE INDEX IF NOT EXISTS idx_browser_events_os_event_id
            ON browser_events(os_event_id);
        """)


def create_distribution_view(cursor, table_name, period="today"):
    cursor.execute(f"DROP VIEW IF EXISTS \"main\".\"{table_name}_class_distribution_{period}\"");
    query_config = {
        "today": "= DATE('now')",
        "current_month": ">= DATE('now', 'start of month')",
        "current_week": ">= DATE('now', 'weekday 0', '-6 days')"
    }
            
    cursor.execute(
       f"""
            CREATE VIEW {table_name}_class_distribution_{period} AS
            SELECT
                class,
                SUM(duration_seconds) AS total_seconds,
                ROUND(SUM(duration_seconds) / 3600.0, 2) AS total_hours,
                ROUND(
                    100.0 * SUM(duration_seconds)
                    / SUM(SUM(duration_seconds)) OVER (),
                    2
                ) AS percentage_distribution
            FROM {table_name}  
            WHERE DATE(event_start_time) {query_config[period]}
            GROUP BY class
        """
    )

def create_trend_view(cursor, table_name, frequency="daily"):
    cursor.execute(f"DROP VIEW IF EXISTS \"main\".\"{table_name}_class_trend_{frequency}\"");
    frequency_config = {
        "daily": "DATE(event_start_time)",
        "weekly": "DATE(event_start_time, '-6 days', 'weekday 1')",
        "monthly": "DATE(event_start_time, 'start of month')",
        "yearly": "DATE(event_start_time, 'start of year')"
    }
            
    cursor.execute(
       f"""
            CREATE VIEW {table_name}_class_trend_{frequency} AS
            SELECT
               {frequency_config[frequency]} AS period_start,
               class,
               SUM(duration_seconds) AS total_seconds,
               ROUND(SUM(duration_seconds) / 3600.0, 2) AS total_hours,
               ROUND(
                   100.0 * SUM(duration_seconds)
                   / NULLIF(
                       SUM(SUM(duration_seconds)) OVER (
                           PARTITION BY {frequency_config[frequency]}
                       ),
                       0
                   ),
                   2
               ) AS percentage_distribution
            FROM {table_name}
            GROUP BY
                period_start,
                class;
        """
    )

def create_quarterly_trend_view(cursor, table_name):
    cursor.execute(f"DROP VIEW IF EXISTS \"main\".\"{table_name}_class_trend_quarterly\"");
            
    cursor.execute(
       f"""
            WITH events AS (
            SELECT
                DATE(
                    event_start_time,
                    'start of year',
                    PRINTF(
                        '+%d months',
                        ((CAST(STRFTIME('%m', event_start_time)
                            AS INTEGER) - 1) / 3) * 3
                    )
                ) AS period_start,
                class,
                duration_seconds
            FROM {table_name}
            )
            SELECT
                period_start,
                class,
                SUM(duration_seconds) AS total_seconds,
                ROUND(SUM(duration_seconds) / 3600.0, 2) AS total_hours,
                ROUND(
                    100.0 * SUM(duration_seconds)
                    / NULLIF(
                        SUM(SUM(duration_seconds)) OVER (
                            PARTITION BY period_start
                        ), 0
                    ), 2
                ) AS percentage_distribution
            FROM events
            GROUP BY period_start, class;
        """
    )




def initialize_db(DB_PATH: str):
    conn = create_db_connection(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;") # enforces foreign key constraints
    cursor = conn.cursor()
    # === Table Initialization ===
    create_os_events_table(cursor)
    create_browser_events_table(cursor)
    # ============================

    # === Views Initialization ===
    create_distribution_view(cursor, "os_events", period="today")
    create_distribution_view(cursor, "browser_events", period="today")
    create_distribution_view(cursor, "os_events", period="current_week")
    create_distribution_view(cursor, "browser_events", period="current_week")
    create_distribution_view(cursor, "os_events", period="current_month")
    create_distribution_view(cursor, "browser_events", period="current_month")

    create_trend_view(cursor, "os_events", frequency='daily')
    create_trend_view(cursor, "browser_events", frequency='daily')
    create_trend_view(cursor, "os_events", frequency='weekly')
    create_trend_view(cursor, "browser_events", frequency='weekly')
    create_trend_view(cursor, "os_events", frequency='monthly')
    create_trend_view(cursor, "browser_events", frequency='monthly')
    create_quarterly_trend_view(cursor, "os_events")
    create_quarterly_trend_view(cursor, "browser_events")
    create_trend_view(cursor, "os_events", frequency='yearly')
    create_trend_view(cursor, "browser_events", frequency='yearly')
    # ============================

    return conn



if __name__=='__main__':
    conn = initialize_db(DB_PATH)
    conn.close()