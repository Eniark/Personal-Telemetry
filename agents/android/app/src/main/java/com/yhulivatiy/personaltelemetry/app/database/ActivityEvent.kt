package com.yhulivatiy.personaltelemetry.app.database
import androidx.room.Entity
import androidx.room.Index
import androidx.room.PrimaryKey

@Entity(
    indices = [
        Index(value = ["eventId"], unique = true)
    ]
)
data class ActivityEvent(
    @PrimaryKey(autoGenerate = true)
    val id: Long = 0,
    val eventId: String,
    val packageName: String,
    var appName: String? = null,
    val description: String? = null,
    val developer: String? = null,
    var eventStartTime: Long? = null,
    var eventEndTime: Long? = null,
    val sentToApi: Boolean = false,
    val isVerified: Boolean = false,
    val isSystemEvent: Boolean = false


) {
    override fun toString(): String {
        return "ActivityEvent(id=$id, packageName=$packageName, eventStartTime=$eventStartTime, eventEndTime=$eventEndTime)"
    }

    fun toMetadataStripped(): MetadataStrippedActivityEvent {
        return MetadataStrippedActivityEvent(
            id = eventId,
            packageName = packageName,
            appName = appName,
            description = description,
            developer = developer,
            eventStartTime = eventStartTime,
            eventEndTime = eventEndTime
        )
    }

}


