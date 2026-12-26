import json
import os
import logs.tracing

from shared.configs import DB_PATH
from telemetry_shared.utils import create_db_connection, validate_env_variable
# from event_processor.processor import EventProcessor, TelemetryRepository, OperatingSystemEvent
from telemetry_shared.models import PhoneEvent, OSEvent
# from event_classifier.classifier import HardCodedClassifier, MLClassifier, LLMClassifier
# from event_classifier.pipeline import ClassifierPipeline
# from event_classifier.event_feature_extractor import EventFeatureExtractor
from dotenv import load_dotenv
from logs.logger import logger, logging_context
from opentelemetry import trace
from confluent_kafka import Consumer as KafkaConsumer

load_dotenv()
tracer = trace.get_tracer(__name__)

class TelemetryConsumer(KafkaConsumer):
    def __init__(self, config: dict):
        super().__init__(config)
        self.poll_timeout = 1.0 # seconds
        self.consumed_messages = []

    def process_events(self, event: OSEvent):
        with tracer.start_as_current_span('handle_os_event'), logging_context("Consumer"):
            logger.info(f"OS Event: {event.executable} - {event.id} - Browser Events: {len(event.browser_events)}")


    def consume_messages(self):
        while True:
            msg = self.poll(self.poll_timeout)  # Polls for messages with a timeout of 1 second
            if msg is None:
                continue 
            if msg.error():
                logger.error(f"Consumer error: {msg.error()}")
                continue

            try:
                event = OSEvent.model_validate_json(msg.value())
                self.process_events(event)
                self.consumed_messages.append(event)
                self.commit(asynchronous=False)
            except Exception as e:
                logger.error(f"Error processing message: {e}")
            
if __name__ == "__main__":
    validated_env_vars = validate_env_variable(REQUIRED_ENV_VARS=["TELEMETRY_SERVER_PORT"])
    
    TELEMETRY_SERVER_PORT = validated_env_vars[0]
    TELEMETRY_SERVER_HOST = os.getenv("TELEMETRY_SERVER_HOST")
    KAFKA_BOOTSTRAP_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS")
    KAFKA_TOPIC = os.getenv("KAFKA_TOPIC")

    consumer = TelemetryConsumer({
        'bootstrap.servers': KAFKA_BOOTSTRAP_SERVERS,
        'group.id': 'telemetry-consumer-group',
        'auto.offset.reset': 'earliest',
        'enable.auto.commit': False
    })
    consumer.subscribe([KAFKA_TOPIC])

    # hardcoded_classifier = ClassifierPipeline(preprocessor=EventFeatureExtractor(), classifier=HardCodedClassifier())
    # ml_classifier = ClassifierPipeline(preprocessor=EventFeatureExtractor(), classifier=MLClassifier())
    # llm_classifier = ClassifierPipeline(preprocessor=EventFeatureExtractor(), classifier= LLMClassifier())

    # db = create_db_connection(DB_PATH, mode="row_factory")
    # repository = TelemetryRepository(db)
    # event_processor = EventProcessor(repository, [
    #     # hardcoded_classifier, 
    #     ml_classifier, 
    #     # llm_classifier
    # ])

    try:
        consumer.consume_messages()
    except KeyboardInterrupt:
        logger.info("Interrupted by user")
    finally:
        consumer.close()

