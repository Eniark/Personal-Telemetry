from enum import Enum

class EventType(Enum):
    BROWSER = 'browser'
    OS = 'os'
    PHONE_OS = 'phone_os' # ToDo: add device type instead of phone_os, and add a new enum for device type