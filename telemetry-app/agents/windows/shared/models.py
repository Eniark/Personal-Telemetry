from pydantic import BaseModel, Field, TypeAdapter
from uuid import uuid4

class BrowserEvent(BaseModel):
    url: str
    title: str
    eventStartTime: int
    eventEndTime: int | None = None

class OSEvent(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    executable: str
    title: str
    publisher: str | None = None
    category: str
    event_start_time: str
    event_end_time: str | None = None
    recent_windows: list["OSEvent"] = Field(default_factory=list)
    browser_events: list[BrowserEvent] = Field(default_factory=list)
    sent_at: str | None = None

BROWSER_EVENTS_ADAPTER = TypeAdapter(list[BrowserEvent])
OS_EVENTS_ADAPTER = TypeAdapter(list[OSEvent])