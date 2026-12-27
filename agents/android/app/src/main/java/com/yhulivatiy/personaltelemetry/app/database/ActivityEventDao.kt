package com.yhulivatiy.personaltelemetry.app.database

import androidx.room.Dao
import androidx.room.Query
import androidx.room.Upsert
import kotlinx.coroutines.flow.Flow

@Dao
interface ActivityEventDao {

    @Upsert
    suspend fun upsert(events: List<ActivityEvent>)

    @Query(ActivityEventQueries.GET_UNVERIFIED_EVENTS)
    suspend fun getUnverifiedEvents(): List<ActivityEvent>

    @Query(ActivityEventQueries.GET_UNSENT_EVENTS)
    suspend fun getUnsentEvents(): List<ActivityEvent>


    @Query(ActivityEventQueries.MARK_AS_SENT)
    suspend fun markAsSent(ids: List<String>)

    @Query(ActivityEventQueries.CLEAR_TABLE)
    suspend fun clearTable();

    @Query(ActivityEventQueries.REMOVE_SYSTEM_EVENTS)
    suspend fun removeSystemEvents();

    @Query(ActivityEventQueries.GET_STORED_EVENTS_COUNT)
    fun getStoredEventsCount(): Flow<Int>

    @Query(ActivityEventQueries.GET_SENT_EVENTS_COUNT)
    fun getSentEventsCount(): Flow<Int>

}