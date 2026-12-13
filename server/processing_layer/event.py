import datetime

from abc import ABC, abstractmethod
from server.api.models import BrowserEventSchema, OSEventSchema, PhoneEventSchema
from server.shared.configs import TIMESTAMP_FORMAT
from server.shared.utils import convert_date_to_readable_format
from server.event_classifier.classifier import Classification
from server.logs.logger import logger
from dataclasses import dataclass, field
from uuid import uuid4
from pydantic import TypeAdapter
from typing import ClassVar

@dataclass(slots=True)
class Event(ABC):
    event_start_time: int
    event_end_time: int
    process: str | None = field(default=None, kw_only=True)
    publisher: str | None = field(default=None, kw_only=True)
    title: str | None = field(default=None, kw_only=True)
    processing_time: str | None = field(default=None, kw_only=True)
    class_: Classification | None = field(default=None, kw_only=True)

    @abstractmethod
    def get_log_message(self) -> str:
        pass

@dataclass(slots=True)
class BrowserEvent(Event):
    BROWSER_SOURCES: ClassVar[list[str]] = [
        "chrome.exe",
        "msedge.exe",
        "firefox.exe",
        "opera.exe",
        "brave.exe",
        "vivaldi.exe"
    ]
    url: str 
    os_event_id: int | None = None

    @classmethod
    def from_schema(cls, event: BrowserEventSchema, os_event_id: int) -> "BrowserEvent":
        processing_time = datetime.datetime.now().strftime(TIMESTAMP_FORMAT)
        event_start_time = convert_date_to_readable_format(event.eventStartTime / 1000)
        event_end_time = convert_date_to_readable_format(event.eventEndTime / 1000)

        logger.info(f"Browser Event: {event.title} - {event.url}")
        return cls(
            event_start_time=event_start_time,
            event_end_time=event_end_time,
            processing_time=processing_time,
            url=event.url,
            title=event.title,
            os_event_id=os_event_id
        )

    def __str__(self):
        return "Browser Event"
    
    def __repr__(self):
        return f"<Browser Event: {self.url=}, {self.os_event_id=}>"

    def get_log_message(self):
        return f"{self.title} - {self.url}"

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
        identifier = str(uuid4())
        return cls(
            process=event.executable,
            title=event.title,
            description=None,
            event_start_time=event_start_time,
            event_end_time=event_end_time,
            processing_time=processing_time,
            publisher=event.publisher,
            id=identifier,
            previous_events=[cls.from_schema(recent_event) for recent_event in event.recent_windows],
            related_browser_events=[BrowserEvent.from_schema(browser_events, os_event_id=identifier) for browser_events in event.browser_events],
        )

    def __str__(self):
        return "OS Event"
    
    def __repr__(self):
        return f"<OS Event: {self.process=}, {self.class_}>"

    def get_log_message(self):
        return f"{self.process} - {self.id}"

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
            id=str(uuid4())
        )

# TypeAdapters are used for recursive serialization of objects
OS_EVENTS_ADAPTER = TypeAdapter(list[OperatingSystemEvent])