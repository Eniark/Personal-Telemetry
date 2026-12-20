INSERT_BROWSER_EVENTS_QUERY = """
    INSERT INTO browser_events
    (
        url,
        title,
        event_start_time,
        event_end_time,
        processing_time,
        os_event_id,
        class,
        classified_at,
        classified_by,
        classification_approved,
        model_confidence
    )
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
"""

INSERT_OS_EVENTS_QUERY = """
    INSERT INTO os_events
    (
        event_id, 
        title,
        executable,
        publisher,
        description,
        event_start_time,
        event_end_time,
        processing_time,
        previous_events,
        class,
        classified_at,
        classified_by,
        classification_approved,
        model_confidence
    )
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ON CONFLICT(event_id)
        DO NOTHING;
"""



SELECT_OS_EVENTS_QUERY = """
    SELECT 
        id,
        event_id,
        title,
        executable,
        event_start_time,
        event_end_time,
        ROUND(model_confidence, 3) AS model_confidence,
        class,
        EXISTS (
            SELECT 1
            FROM browser_events AS be
            WHERE be.os_event_id = oe.event_id
        ) AS has_browser_events
    FROM os_events AS oe
    WHERE classification_approved = FALSE
    ORDER BY event_start_time DESC;
"""

SELECT_BROWSER_EVENTS_QUERY = """
    SELECT 
        id,
        url,
        title,
        event_start_time,
        event_end_time,
        ROUND(model_confidence, 3) AS model_confidence,
        class
    FROM browser_events
    WHERE os_event_id=?
"""


UPDATE_EVENT_CLASS_QUERY = """
    UPDATE {table}
    SET class=?,
        classified_at=?,
        classified_by=?,
        model_confidence=?,
        classification_approved=true
    WHERE id=?
"""

SELECT_EVENTS_DISTRIBUTION_PREVIOUS_PERIOD = """
    SELECT class, total_seconds, total_hours, percentage_distribution FROM {table}_class_distribution_{period}
"""

SELECT_EVENTS_TREND_PREVIOUS_PERIOD = """
    SELECT period_start, class, total_seconds, total_hours, percentage_distribution FROM {table}_class_trend_{frequency}
    WHERE period_start >= :startDate AND period_start < :endDate
"""
