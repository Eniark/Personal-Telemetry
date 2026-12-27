package com.yhulivatiy.personaltelemetry.app.database

object ActivityEventQueries {

    const val GET_UNVERIFIED_EVENTS = """
        SELECT
            id,
            eventId,
            packageName,
            appName,
            description,
            developer,
            eventStartTime,
            eventEndTime,
            sentToApi,
            isVerified,
            isSystemEvent
        FROM ActivityEvent
        WHERE isVerified = 0
    """

    const val GET_UNSENT_EVENTS = """
        SELECT 
            id,
            eventId,
            packageName,
            appName,
            description,
            developer,
            eventStartTime,
            eventEndTime,
            sentToApi,
            isVerified,
            isSystemEvent
        FROM ActivityEvent
        WHERE sentToApi = 0
    """

    const val MARK_AS_SENT = """
        UPDATE ActivityEvent
        SET sentToApi = 1
        WHERE eventId IN (:ids)
    """

    const val CLEAR_TABLE = """
        DELETE FROM ActivityEvent
    """

    const val REMOVE_SYSTEM_EVENTS = """
        DELETE FROM ActivityEvent
        WHERE isSystemEvent = 1
    """

    const val GET_STORED_EVENTS_COUNT = """
        SELECT COUNT(*)
        FROM ActivityEvent
        WHERE isSystemEvent = 0
    """

    const val GET_SENT_EVENTS_COUNT = """
        SELECT COUNT(*)
        FROM ActivityEvent
        WHERE sentToApi = 1
    """
}