import uvicorn
import os
import logs.tracing

from fastapi import FastAPI, Query
from shared.configs import DB_PATH
from telemetry_shared.utils import create_db_connection, validate_env_variable
from event_processor.event import PhoneMapper
from event_processor.processor import EventProcessor, TelemetryRepository, OperatingSystemEvent
from shared.configs import LISTEN_TO_ALL_DEVICES
from api.models import PhoneEventSchema, OSEventSchema
from event_classifier.classifier import HardCodedClassifier, MLClassifier, LLMClassifier
from event_classifier.pipeline import ClassifierPipeline
from event_classifier.event_feature_extractor import EventFeatureExtractor
from dotenv import load_dotenv
from logs.logger import logger, logging_context
# from .middleware import register_middleware
from opentelemetry import trace
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from confluent_kafka import Consumer

load_dotenv()
tracer = trace.get_tracer(__name__)


def process_os_events(payload: OSEventSchema):
    with logging_context("API"):
        for event in payload:
            event = OperatingSystemEvent.from_schema(event)
            logger.info(f"OS Event: {event.process} - {event.id} - Browser Events: {len(event.related_browser_events)}")
            with tracer.start_as_current_span('handle_os_event') and logging_context("Event Processor"):
                event_processor.handle_os_event(event)
        return {"ok": True}

def process_phone_events(payload: PhoneEventSchema): # the phone sends batches every 15 minutes
    with logging_context("API"):
        for phone_event in payload:
            event = PhoneMapper.to_os_event(phone_event)
            logger.info(f"Phone Event: {event.process} - {event.id}")
            with tracer.start_as_current_span('handle_phone_event') and logging_context("Event Processor"):
                event_processor.handle_os_event(event)
        return {"ok": True}

def consume_messages(consumer: Consumer, event_processor: EventProcessor):
    while True:
        msg = consumer.poll(1.0)  # Poll for messages with a timeout of 1 second
        if msg is None:
            continue 
        if msg.error():
            logger.error(f"Consumer error: {msg.error()}")
            continue
        
        print(f'Consumed message:')
        print("Key:", msg.key())
        print("Value:", msg.value())
        print("Timestamp:", msg.timestamp())
        print("Topic:", msg.topic())
        print("Partition:", msg.partition())
        print("Offset:", msg.offset())
        print("Headers:", msg.headers())

        try:
            # payload = msg.value().decode('utf-8')
            # os_event = OperatingSystemEvent.from_json(payload)
            # logger.info(f"Consumed OS Event: {os_event.process} - {os_event.id} - Browser Events: {len(os_event.related_browser_events)}")
            # with tracer.start_as_current_span('handle_os_event') and logging_context("Event Processor"):
            #     event_processor.handle_os_event(os_event)
            consumer.commit(asynchronous=False)  # Commit the offset after processing
        except Exception as e:
            logger.error(f"Error processing message: {e}")
            
if __name__ == "__main__":
    validated_env_vars = validate_env_variable(REQUIRED_ENV_VARS=["TELEMETRY_SERVER_PORT"])
    
    TELEMETRY_SERVER_PORT = validated_env_vars[0]
    TELEMETRY_SERVER_HOST = os.getenv("TELEMETRY_SERVER_HOST")
    KAFKA_BOOTSTRAP_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS")
    KAFKA_TOPIC = os.getenv("KAFKA_TOPIC")

    consumer = Consumer({
        'bootstrap.servers': KAFKA_BOOTSTRAP_SERVERS,
        'group.id': 'telemetry-consumer-group',
        'auto.offset.reset': 'earliest',
        'enable.auto.commit': False
    })
    consumer.subscribe([KAFKA_TOPIC])

    hardcoded_classifier = ClassifierPipeline(preprocessor=EventFeatureExtractor(), classifier=HardCodedClassifier())
    ml_classifier = ClassifierPipeline(preprocessor=EventFeatureExtractor(), classifier=MLClassifier())
    llm_classifier = ClassifierPipeline(preprocessor=EventFeatureExtractor(), classifier= LLMClassifier())

    db = create_db_connection(DB_PATH, mode="row_factory")
    repository = TelemetryRepository(db)
    event_processor = EventProcessor(repository, [
        # hardcoded_classifier, 
        ml_classifier, 
        # llm_classifier
    ])

    try:
        consume_messages(consumer, event_processor)
    except KeyboardInterrupt:
        logger.info("Interrupted by user")
    finally:
        consumer.close()

