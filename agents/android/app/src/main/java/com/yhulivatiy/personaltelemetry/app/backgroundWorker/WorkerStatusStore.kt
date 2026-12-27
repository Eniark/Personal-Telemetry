package com.yhulivatiy.personaltelemetry.app.backgroundWorker

import android.content.Context
import androidx.datastore.preferences.core.edit
import androidx.datastore.preferences.core.longPreferencesKey
import androidx.datastore.preferences.preferencesDataStore
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.map

private val Context.workerDataStore by preferencesDataStore(
    name = "worker_status"
)

class WorkerStatusStore(context: Context) {

    private val dataStore =
        context.applicationContext.workerDataStore

    companion object {
        private val LAST_WORKER_RUN =
            longPreferencesKey("last_worker_run")

        private val LAST_API_SYNC =
            longPreferencesKey("last_api_sync")
    }

    val lastWorkerRun: Flow<Long?> =
        dataStore.data.map {
            it[LAST_WORKER_RUN]
        }

    val lastApiSync: Flow<Long?> =
        dataStore.data.map {
            it[LAST_API_SYNC]
        }

    suspend fun recordWorkerRun() {
        dataStore.edit {
            it[LAST_WORKER_RUN] = System.currentTimeMillis()
        }
    }

    suspend fun recordApiSync() {
        dataStore.edit {
            it[LAST_API_SYNC] = System.currentTimeMillis()
        }
    }
}