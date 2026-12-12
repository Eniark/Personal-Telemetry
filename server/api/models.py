from pydantic import BaseModel, Field
from server.shared.enums import EventType


class PhoneEventSchema(BaseModel):
    id: int
    packageName: str
    appName: str | None
    description: str | None
    developer: str | None
    eventStartTime: int
    eventEndTime: int
    sentToApi: bool
    isVerified: bool
    isSystemEvent: bool

class BrowserEventSchema(BaseModel):
    url: str
    title: str
    eventStartTime: int # unix-style timestamp
    eventEndTime: int # unix-style timestamp

class OSEventSchema(BaseModel):
    executable: str
    title: str
    publisher: str | None
    category: EventType
    event_start_time: int
    event_end_time: int
    recent_windows: list
    recent_windows: list["OSEventSchema"] = Field(default_factory=list)
    browser_events: list[BrowserEventSchema] = Field(default_factory=list)


