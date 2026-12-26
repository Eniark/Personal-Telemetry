# import datetime

# from db.repository import TelemetryRepository
# from api.models import BrowserEvent, OSEvent, Event
# from event_classifier.classifier import Classification
# from telemetry_shared.enums import ClassificationRole
# from event_classifier.pipeline import ClassifierPipeline
# from shared.configs import TIMESTAMP_FORMAT
# from logs.logger import logging_context, logger
# from event_processor.event_filter import EventFilter
from opentelemetry import trace
# from collections import defaultdict

# tracer = trace.get_tracer(__name__)


# class EventProcessor:
    # def __init__(self, repository: TelemetryRepository, classifiers: list[ClassifierPipeline], batch_size: int = 1) -> None:
    #     self.repository = repository
    #     self.batch_size = batch_size
    #     self.event_filter = EventFilter()
    #     self.events: dict[Event, list[Event]] = defaultdict(list)
    #     self.classifiers = classifiers

    # def _flush_if_needed(self) -> None:  
    #     if len(self.events[OSEvent]) >= self.batch_size:    
    #         with tracer.start_as_current_span('insert_os_events_into_db') and logging_context("DB"):
    #             successful_transaction = self.repository.insert_events(self.events)
    #             if successful_transaction:
    #                 self.events.clear()
        
    # @EventFilter.validate
    # def handle_browser_event(self, event: BrowserEvent) -> None:
    #     self._track_event(event)

    # @EventFilter.validate
    # def handle_os_event(self, event: OSEvent) -> None:
    #     for browser_event in event.browser_events:
    #         self.handle_browser_event(browser_event)

    #     self._track_event(event)
    #     self._flush_if_needed()
    
    # def add_class(self, event: Event) -> None:
        
    #     for classifier in self.classifiers:
    #         confidence, class_ = classifier.enrich_and_predict(event)
    #         if class_:
    #             break

    #     class_ = Classification(
    #         class_=class_,
    #         classified_by=ClassificationRole.AI,
    #         classified_at=datetime.datetime.now().strftime(TIMESTAMP_FORMAT),
    #         confidence=confidence,
    #     )

    #     event.class_ = class_
        
    # def _track_event(self, event: Event) -> None:
    #     self.add_class(event)
    #     self.events[type(event)].append(event)

    #     logger.info(f"Added {event} to tracker: {event.get_log_message()}")
