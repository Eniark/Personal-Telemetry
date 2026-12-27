package com.yhulivatiy.personaltelemetry.app.backgroundWorker

import android.app.usage.UsageEvents
import android.content.Context
import android.util.Log
import androidx.work.CoroutineWorker
import androidx.work.WorkerParameters
import android.app.usage.UsageStatsManager
import android.content.pm.ApplicationInfo
import com.yhulivatiy.personaltelemetry.app.database.ActivityEvent
import com.yhulivatiy.personaltelemetry.app.database.AndroidApps
import com.yhulivatiy.personaltelemetry.app.database.AppDatabase.Companion.getDatabase
import com.yhulivatiy.personaltelemetry.app.database.MetadataStrippedActivityEvent
import com.yhulivatiy.personaltelemetry.app.repository.ApiClient
import com.yhulivatiy.personaltelemetry.app.repository.GooglePlayScraper
import com.yhulivatiy.personaltelemetry.app.repository.TelemetryRepository
import com.yhulivatiy.personaltelemetry.app.system.ConnectivityService
import java.util.UUID

class CustomWorker(appContext: Context, params: WorkerParameters) : CoroutineWorker(appContext, params) { // Android can run this piece of code in the background asynchronously

    private val workerStatusStore =
        WorkerStatusStore(applicationContext)

    override suspend fun doWork(): Result {
        return try {

            Log.d("APP-LOGS:WORKER", "===WORKER STARTING===")
            workerStatusStore.recordWorkerRun()

            val db = getDatabase(applicationContext)
            val repository = TelemetryRepository(
                db.activityEventDao(),
                db.androidAppsDao(),
                ApiClient.api,
                GooglePlayScraper()
            )

            val connectivityService = ConnectivityService(applicationContext)
            var collectedEvents = getMostRecentActivities()

            var allApps = repository.getAndroidApps()
            // fetch events which were not enriched yet
            val unverifiedEvents = repository.getUnverifiedEvents()

            val verifiedSystemPackages = allApps
                .filter { it.isVerified && it.isSystem }
                .map { it.packageName }
                .toSet()
            val nonSystemEvents = collectedEvents.filter { it.packageName !in verifiedSystemPackages }
            // Load known apps from local DB
            val knownAppsMap = allApps.associateBy { it.packageName }

            val (knownEvents, newEvents) = splitIntoKnownAndUnknown(knownAppsMap, nonSystemEvents)
            val newApps = newEvents.map {
                AndroidApps(
                    packageName = it.packageName,
                    appName = it.appName,
                    developer = it.developer,
                    description = it.description,
                    isSystem = false,
                    isVerified = false
                )
            }.distinct()
            val unverifiedApps = allApps.filter { !it.isVerified }
            val verifiedApps = allApps.filter { it.isVerified }
            val appsThatRequireEnrichment = (newApps + unverifiedApps).distinct() // add apps from the database
            val eventsThatRequireEnrichment = newEvents + unverifiedEvents
            var enrichedEvents = listOf<ActivityEvent>();
            var enrichedApps = listOf<AndroidApps>();

            // Scrape metadata for unknown apps
            if (connectivityService.isConnectedToNetwork()) {
                enrichedApps = enrichApps(
                    appsThatRequireEnrichment,
                    repository
                )
            }
            else {
                enrichedApps = appsThatRequireEnrichment
            }
            allApps = verifiedApps + enrichedApps // reassemble all apps collection
            collectedEvents = knownEvents + eventsThatRequireEnrichment // reassemble all collected events collection
            enrichedEvents = enrichEvents(collectedEvents, allApps) // pass all collected events to enrich them
            repository.saveAndroidAppsToLocalDb(enrichedApps)

            // send events to the DB
            // =============================
            Log.d("APP-LOGS:All Apps", "# of Apps = ${allApps.filter { !it.isSystem }.size} | Apps = ${allApps}")
            Log.d("APP-LOGS:Enriched Events", "# of Enriched Events = ${enrichedEvents.size} | Enriched Event = ${enrichedEvents}")

            repository.saveEventsToLocalDb(enrichedEvents)
            repository.removeSystemEvents() // Clean up system events
            // =============================

            // send events to the API
            // =============================
            val apiHealthy = repository.getAPIHealth()
            // fetch events which were not sent yet
            val pendingEvents = repository.getUnsentEvents()
            enrichedEvents += pendingEvents;
            val metadataStrippedEnrichedEvents = enrichedEvents.map { it.toMetadataStripped() }

            Log.d("APP-LOGS:SentToAPI", "API is available? $apiHealthy | Number of events > 5? ${enrichedEvents.size > 5}")
            if (apiHealthy && metadataStrippedEnrichedEvents.size > 5) {
                val sent = repository.sendEventsToAPI(metadataStrippedEnrichedEvents)

                if (sent)
                    workerStatusStore.recordApiSync()

                Log.d("APP-LOGS:SentToAPI", "${metadataStrippedEnrichedEvents.size}, $metadataStrippedEnrichedEvents")
            }
            // =============================



            Log.d("APP-LOGS:WORKER", "===WORKER SUCCESSFULLY FINISHED===")
            Result.success()
        } catch (e: Exception) {
            Log.e("APP-LOGS:WORKER", "Failed", e)
            Result.retry()
        }
    }

    fun splitIntoKnownAndUnknown(knownAppsMap: Map<String, AndroidApps>, nonSystemEvents: List<ActivityEvent>): Pair<List<ActivityEvent>, List<ActivityEvent>> {
        return nonSystemEvents.partition {
            it.packageName in knownAppsMap
        }
    }

    suspend fun enrichApps(apps: List<AndroidApps>, repository: TelemetryRepository): List<AndroidApps> {
        val enrichedApps = apps.map {
            val appInfo = repository.getAppInformation(it.packageName)

            it.copy(
                appName = appInfo.appName,
                description = appInfo.description,
                isVerified = true,
                developer = appInfo.developer,
                isSystem = appInfo.isSystem
            )

        }
        return enrichedApps

    }
    suspend fun enrichEvents(events: List<ActivityEvent>, enrichedApps: List<AndroidApps>): List<ActivityEvent> {
        val appsThatRequireEnrichmentMap = enrichedApps.associateBy { it.packageName }

        val enrichedEvents = events
            .map { event ->
                val enrichedApp = appsThatRequireEnrichmentMap[event.packageName]
                if (enrichedApp != null) {
                    event.copy(
                        appName = enrichedApp.appName,
                        description = enrichedApp.description,
                        developer = enrichedApp.developer,
                        isVerified = enrichedApp.isVerified,
                        isSystemEvent = enrichedApp.isSystem
                    )
                }
                else {
                    event
                }
            }

        return enrichedEvents
    }
    fun getMostRecentActivities(): List<ActivityEvent> {
        val usageStatsManager =
            applicationContext.getSystemService(Context.USAGE_STATS_SERVICE) as UsageStatsManager

        val endTime = System.currentTimeMillis()
        val startTime = endTime - 1000 * 60 * TRACKING_WINDOW_MINUTES

        val events = usageStatsManager.queryEvents(startTime, endTime)

        val pm = applicationContext.packageManager
        val event = UsageEvents.Event() // Gives a generator of Events that have duplicate entries.
        val activityEvents = mutableListOf<ActivityEvent>()
        val sessions = mutableMapOf<String, ActivityEvent>()
        val completedSessions = mutableListOf<ActivityEvent>()

        // create a map with paired start and end time to combat the duplicate entries from above.
        // =================================================
        while (events.hasNextEvent()) {
            events.getNextEvent(event)

            val key = event.packageName

            when (event.eventType) {
                UsageEvents.Event.ACTIVITY_RESUMED -> {
                    sessions.getOrPut(key) {
                        ActivityEvent(
                            eventId = UUID.randomUUID().toString(),
                            packageName = event.packageName,
                            eventStartTime = event.timeStamp
                        )
                    }
                }

                UsageEvents.Event.ACTIVITY_PAUSED, UsageEvents.Event.ACTIVITY_STOPPED -> {
                    val session = sessions.remove(key) ?: continue

                    session.eventEndTime = event.timeStamp
                    completedSessions.add(session)
                }
            }
        }
        // =================================================

        // Get the appName. Filter out events without a eventEndTime
        // =================================================
        for (event in completedSessions) {

            val isSystem = try {
                val appInfo = pm.getApplicationInfo(event.packageName, 0)
                (appInfo.flags and ApplicationInfo.FLAG_SYSTEM) != 0 ||
                        (appInfo.flags and ApplicationInfo.FLAG_UPDATED_SYSTEM_APP) != 0
            } catch (e: Exception) {
                false
            }

            if (isSystem || event.eventEndTime == null) continue

            val appName = try {
                val appInfo = pm.getApplicationInfo(event.packageName, 0)
                pm.getApplicationLabel(appInfo).toString()
            } catch (e: Exception) {
                null
            }

            activityEvents.add(
                event.copy(
                    appName = appName
                )
            )
        }
        // =================================================

        return activityEvents
    }



    companion object {
        const val TRACKING_WINDOW_MINUTES: Long = 15; // Check every 15 minutes the past 15 minutes. Rolling window.
    }
}


