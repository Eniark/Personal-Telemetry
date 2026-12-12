import datetime

from server.db.repository import TelemetryRepository
from server.processing_layer.event import BrowserEvent, OperatingSystemEvent, Event
from server.event_classifier.backend.classifier import Classification
from server.event_classifier.backend.enums import ClassificationRole
from server.event_classifier.backend.pipeline import ClassifierPipeline
from server.shared.enums import EventType
from server.shared.configs import TIMESTAMP_FORMAT
from server.logs.logger import logger
from server.processing_layer.event_filter import EventFilter
from opentelemetry import trace


tracer = trace.get_tracer(__name__)


class EventProcessor:
    def __init__(self, repository: TelemetryRepository, classifiers: list[ClassifierPipeline], batch_size: int = 1) -> None:
        self.repository = repository
        self.batch_size = batch_size
        self.event_filter = EventFilter()
        self.events: list[Event] = {
            category: [] 
            for category in EventType
        }
        self.classifiers = classifiers

    def _flush_if_needed(self) -> None:  
        if len(self.events[EventType.OS]) >= self.batch_size:    
            with tracer.start_as_current_span('insert_os_events_into_db'):
                successful_transaction = self.repository.insert_events(self.events)
                if successful_transaction:
                    for category in EventType:
                        self.events[category].clear()
        
        
    def handle_browser_event(self, event: BrowserEvent):
        if not self.event_filter.is_valid_event(event):
            logger.warning(f"[Event Processor] Filtered out Browser Event: {event.title} - {event.url}")
            return

        self.add_class(event)
        self.events[EventType.BROWSER].append(event)
        logger.info(f"[Event Processor] Added Browser Event to tracker: {event.title} - {event.url}")


    def handle_os_event(self, event: OperatingSystemEvent):
        if not self.event_filter.is_valid_event(event):
            logger.warning(f"[Event Processor] Filtered out OS Event: {event.process} - {event.id}")
            return
        
        for browser_event in event.related_browser_events:
            browser_event = BrowserEvent.from_schema(browser_event) # ToDo: to be moved to API layer? data mapping, not processing
            browser_event.os_event_id = event.id
            
            logger.info(f"[API] Browser Event: {browser_event.title} - {browser_event.url}")
            self.handle_browser_event(browser_event)

        self.add_class(event)
        self.events[EventType.OS].append(event)
        logger.info(f"[Event Processor] Added OS Event to tracker: {event.process} - {event.id}")
        self._flush_if_needed()
    
    def add_class(self, event: Event) -> None:
        
        for classifier in self.classifiers:
            confidence, class_ = classifier.enrich_and_predict(event)
            if class_:
                break

        class_ = Classification(
            class_=class_,
            classified_by=ClassificationRole.AI,
            classified_at=datetime.datetime.now().strftime(TIMESTAMP_FORMAT),
            confidence=confidence,
            classification_approved=confidence > 0.9
        )

        event.class_ = class_
        
