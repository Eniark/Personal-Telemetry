import datetime

from server.api.models import BrowserEventSchema, OSEventSchema, PhoneEventSchema
from shared.enums import EventType
from shared.configs import TIMESTAMP_FORMAT
from shared.utils import convert_date_to_readable_format
from server.event_classifier.backend.classifier import Classification
from dataclasses import dataclass, field
from uuid import uuid4
from pydantic import TypeAdapter

@dataclass(slots=True)
class Event:
    event_start_time: int
    event_end_time: int
    category: EventType
    process: str | None = field(default=None, kw_only=True)
    publisher: str | None = field(default=None, kw_only=True)
    title: str | None = field(default=None, kw_only=True)
    processing_time: str | None = field(default=None, kw_only=True)
    class_: Classification | None = field(default=None, kw_only=True)


@dataclass(slots=True)
class BrowserEvent(Event):
    url: str 
    os_event_id: int | None = None

    @classmethod
    def from_schema(cls, event: BrowserEventSchema) -> "BrowserEvent":
        processing_time = datetime.datetime.now().strftime(TIMESTAMP_FORMAT)
        event_start_time = convert_date_to_readable_format(event.eventStartTime / 1000)
        event_end_time = convert_date_to_readable_format(event.eventEndTime / 1000)

        return cls(
            event_start_time=event_start_time,
            event_end_time=event_end_time,
            processing_time=processing_time,
            url=event.url,
            title=event.title,
            category=EventType.BROWSER,
        )

    def __repr__(self):
        return f"<Browser Activity: {self.url=}, {self.os_event_id=}>"
    

@dataclass(slots=True)
class OperatingSystemEvent(Event):
    id: str
    description: str | None = None
    previous_events: list["OperatingSystemEvent"] = field(default_factory=list, kw_only=True)
    related_browser_events: list[BrowserEvent] = field(default_factory=list, kw_only=True)

    @classmethod
    def from_schema(cls, event: OSEventSchema) -> "OperatingSystemEvent":
        processing_time = datetime.datetime.now().strftime(TIMESTAMP_FORMAT)
        event_start_time = convert_date_to_readable_format(event.event_start_time / 1000)
        event_end_time = convert_date_to_readable_format(event.event_end_time / 1000)
        return cls(
            process=event.executable,
            title=event.title,
            description=None,
            event_start_time=event_start_time,
            event_end_time=event_end_time,
            processing_time=processing_time,
            category=EventType(event.category),
            publisher=event.publisher,
            id=str(uuid4()),
            previous_events=[cls.from_schema(OSEventSchema.model_validate(recent_event)) for recent_event in event.recent_windows],
            related_browser_events=event.browser_events
        )
    
    def __repr__(self):
        return f"<OS Activity: {self.process=}, {self.category=}, {self.class_}>"
    

class PhoneMapper:
    @staticmethod
    def to_os_event(payload: PhoneEventSchema):
        processing_time = datetime.datetime.now().strftime(TIMESTAMP_FORMAT)
        event_start_time = convert_date_to_readable_format(payload.eventStartTime / 1000)
        event_end_time = convert_date_to_readable_format(payload.eventEndTime / 1000)

        return OperatingSystemEvent(
            title=payload.appName,
            description=payload.description,
            event_start_time=event_start_time,
            event_end_time=event_end_time,
            processing_time=processing_time,
            publisher=payload.developer,
            process=payload.packageName,
            category=EventType.PHONE_OS,
            id=str(uuid4())
        )

# TypeAdapters are used for recursive serialization of objects
OS_EVENTS_ADAPTER = TypeAdapter(list[OperatingSystemEvent])