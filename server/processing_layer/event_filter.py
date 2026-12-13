from server.processing_layer.event import OperatingSystemEvent, BrowserEvent
from server.logs.logger import logger
from server.processing_layer.event import Event


class EventFilter:
    IGNORED_PROCESSES = [
        "explorer.exe",

    ]
    IGNORED_URLS = [
        "newtab",
        "chrome://newtab",
        "",
    ]

    @staticmethod
    def validate(func):
        def wrapper(self, event: Event):
            if not self.event_filter.is_valid_event(event):
                logger.warning(f"[Event Processor] Filtered out {event} Event: {event.get_log_message()}")
                return

            return func(self, event)
        return wrapper
    
    def is_valid_event(self, event):
        if isinstance(event, OperatingSystemEvent):
            return event.process not in EventFilter.IGNORED_PROCESSES
        elif isinstance(event, BrowserEvent):
            return event.url.strip() not in EventFilter.IGNORED_URLS