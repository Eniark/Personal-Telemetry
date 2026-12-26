from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter
from pydantic.alias_generators import to_camel


class TelemetrySchema(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        validate_by_name=True,
        validate_by_alias=True,
        serialize_by_alias=False
    )


class BaseEvent(TelemetrySchema):
    id: str
    event_start_time: int
    event_end_time: int


class PhoneEvent(BaseEvent):
    package_name: str
    app_name: str | None = None
    description: str | None = None
    developer: str | None = None
    sent_to_api: bool
    is_verified: bool
    is_system_event: bool


class BrowserEvent(BaseEvent):
    url: str
    title: str


class OSEvent(BaseEvent):
    executable: str
    title: str
    description: str | None = None
    publisher: str | None = None

    recent_windows: list["OSEvent"] = Field(default_factory=list)
    browser_events: list[BrowserEvent] = Field(default_factory=list)
    sent_at: int | None = None


class PhoneMapper:
    @staticmethod
    def to_os_event(payload: PhoneEvent) -> OSEvent:
        return OSEvent(
            id=payload.id,
            title=payload.app_name or payload.package_name,
            description=payload.description,
            event_start_time=payload.event_start_time,
            event_end_time=payload.event_end_time,
            publisher=payload.developer,
            executable=payload.package_name
        )


class UnfinishedOSEvent(OSEvent):
    event_end_time: int | None = None


BROWSER_EVENTS_ADAPTER = TypeAdapter(list[BrowserEvent])
OS_EVENTS_ADAPTER = TypeAdapter(list[OSEvent])
OS_EVENT_ADAPTER = TypeAdapter(OSEvent)