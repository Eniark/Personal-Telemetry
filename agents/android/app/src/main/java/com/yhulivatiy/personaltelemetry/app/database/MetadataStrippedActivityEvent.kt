package com.yhulivatiy.personaltelemetry.app.database


data class MetadataStrippedActivityEvent (
    val id: String,
    val packageName: String,
    var appName: String? = null,
    val description: String? = null,
    val developer: String? = null,
    var eventStartTime: Long? = null,
    var eventEndTime: Long? = null
) {

}