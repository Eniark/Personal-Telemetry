package com.yhulivatiy.personaltelemetry.app.backgroundWorker

import android.content.Context
import android.util.Log
import androidx.work.ExistingPeriodicWorkPolicy
import androidx.work.ExistingWorkPolicy
import androidx.work.OneTimeWorkRequestBuilder
import androidx.work.PeriodicWorkRequestBuilder
import androidx.work.WorkManager
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.coroutineScope
import kotlinx.coroutines.withContext
import java.util.concurrent.TimeUnit

class WorkerManager (
    private val context: Context
) {
    val UNIQUE_WORKER_NAME = "Personal Telemetry Worker"

    suspend fun isWorkerActive(): Boolean =
        withContext(Dispatchers.IO) {
            val workInfos = WorkManager.getInstance(context)
                .getWorkInfosForUniqueWork(UNIQUE_WORKER_NAME)
                .get()
            Log.d("APP-Logs:Worker", "${workInfos.size}, ${workInfos.toString()}")

            workInfos.any { !it.state.isFinished }
        }


    fun startTracking() {
        val request = PeriodicWorkRequestBuilder<CustomWorker>(
            CustomWorker.TRACKING_WINDOW_MINUTES,
            TimeUnit.MINUTES
        )
            .setInitialDelay(
                getInitialDelay(),
                TimeUnit.MILLISECONDS
            )
            .build()

        WorkManager.getInstance(context)
            .enqueueUniquePeriodicWork(
                UNIQUE_WORKER_NAME,
                ExistingPeriodicWorkPolicy.REPLACE,
                request
            )

//        val request = OneTimeWorkRequestBuilder<CustomWorker>(
//        )
//            .build()
//        WorkManager.getInstance(context).enqueueUniqueWork(UNIQUE_WORKER_NAME, ExistingWorkPolicy.REPLACE, request)
        Log.d("APP-Logs:Worker", "Started the worker")
    }

    fun stopTracking() {
        WorkManager
            .getInstance(context)
            .cancelUniqueWork(UNIQUE_WORKER_NAME)
        Log.d("APP-Logs:Worker", "Stopped the worker")

    }

    private fun getInitialDelay(): Long {
        val interval = TimeUnit.MINUTES.toMillis(15)
        val now = System.currentTimeMillis()

        return (interval - now % interval) % interval
    }
}