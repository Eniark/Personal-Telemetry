import uvicorn
import os

from fastapi import FastAPI
import server.logs.tracing
from server.shared.configs import DB_PATH
from server.shared.utils import create_db_connection
from server.processing_layer.event import PhoneMapper
from server.processing_layer.processor import EventProcessor, TelemetryRepository, OperatingSystemEvent
from server.shared.configs import LISTEN_TO_ALL_DEVICES
from server.api.models import PhoneEventSchema, OSEventSchema
from server.event_classifier.backend.classifier import HardCodedClassifier, MLClassifier, LLMClassifier
from server.event_classifier.backend.pipeline import ClassifierPipeline
from server.event_classifier.backend.event_feature_extractor import EventFeatureExtractor
from server.shared.utils import validate_env_variable
from dotenv import load_dotenv
from server.logs.logger import logger, logging_context
from .middleware import register_middleware
from opentelemetry import trace
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

load_dotenv()

app = FastAPI()
register_middleware(app)

FastAPIInstrumentor().instrument_app(app)
tracer = trace.get_tracer(__name__)

hardcoded_classifier = ClassifierPipeline(preprocessor=EventFeatureExtractor(), classifier=HardCodedClassifier())
ml_classifier = ClassifierPipeline(preprocessor=EventFeatureExtractor(), classifier=MLClassifier())
llm_classifier = ClassifierPipeline(preprocessor=EventFeatureExtractor(), classifier= LLMClassifier())

db = create_db_connection(DB_PATH)
repository = TelemetryRepository(db)
event_processor = EventProcessor(repository, [
    # hardcoded_classifier, 
    ml_classifier, 
    # llm_classifier
])

@app.post("/os_event")
async def os_event_endpoint(payload: list[OSEventSchema]):
    with logging_context("API"):
        for event in payload:
            event = OperatingSystemEvent.from_schema(event)
            logger.info(f"OS Event: {event.process} - {event.id} - Browser Events: {len(event.related_browser_events)}")
            with tracer.start_as_current_span('handle_os_event') and logging_context("Event Processor"):
                event_processor.handle_os_event(event)
        return {"ok": True}

@app.post("/phone_event")
async def phone_event_endpoint(payload: list[PhoneEventSchema]): # the phone sends batches every 15 minutes
    with logging_context("API"):
        for phone_event in payload:
            event = PhoneMapper.to_os_event(phone_event)
            logger.info(f"Phone Event: {event.process} - {event.id}")
            with tracer.start_as_current_span('handle_phone_event') and logging_context("Event Processor"):
                event_processor.handle_os_event(event)
        return {"ok": True}

@app.get("/health")
async def health():
    return {"ok": True}


if __name__ == "__main__":
    validated_env_vars = validate_env_variable(REQUIRED_ENV_VARS=["TELEMETRY_SERVER_PORT"])
    TELEMETRY_SERVER_PORT = validated_env_vars[0]
    TELEMETRY_SERVER_HOST = os.getenv("TELEMETRY_SERVER_HOST")

    if LISTEN_TO_ALL_DEVICES:
        TELEMETRY_SERVER_HOST = '0.0.0.0'

    uvicorn.run(
        "server.api.api:app", host=TELEMETRY_SERVER_HOST, port=TELEMETRY_SERVER_PORT, reload=True
    )
    