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

db = create_db_connection(DB_PATH, mode="row_factory")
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

@app.put("/update_classification")
async def update_classification_endpoint(payload: dict):
    event_id = payload.get("event_id")
    classification = payload.get("classification")
    with tracer.start_as_current_span('handle_update_classification_event') and logging_context("Repository"):
        repository.update_classification(event_id=event_id, classification=classification, table=repository.TABLE_NAME)

    return {"ok": True}

@app.get("/health")
async def health():
    return {"ok": True}

@app.get("/trend")
async def get_trend(payload: dict, table: str = Query(..., description="The table name to query events from")):
    with tracer.start_as_current_span('handle_get_events') and logging_context("Repository"):
        frequency = payload.get("frequency", "previous_30_days")
        start_date = payload.get("start_date")
        end_date = payload.get("end_date")
        events = repository.get_trend(table=table, frequency=frequency, start_date=start_date, end_date=end_date)
    return events

@app.get("/distribution")
async def get_distribution(payload: dict, table: str = Query(..., description="The table name to query events from")):
    with tracer.start_as_current_span('handle_get_events') and logging_context("Repository"):
        period = payload.get("period", "previous_30_days")
        events = repository.get_distribution(table=table, period=period)
    return events

@app.get("/events")
async def get_events(payload: dict, table: str = Query(..., description="The table name to query events from")):
    with tracer.start_as_current_span('handle_get_events') and logging_context("Repository"):
        params = payload.get("params", ())
        events = repository.get_events(table=table, params=params)
    return events


if __name__ == "__main__":
    validated_env_vars = validate_env_variable(REQUIRED_ENV_VARS=["TELEMETRY_SERVER_PORT"])
    TELEMETRY_SERVER_PORT = validated_env_vars[0]
    TELEMETRY_SERVER_HOST = os.getenv("TELEMETRY_SERVER_HOST")

    if LISTEN_TO_ALL_DEVICES:
        TELEMETRY_SERVER_HOST = '0.0.0.0'

    uvicorn.run(
        "api.api:app", host=TELEMETRY_SERVER_HOST, port=TELEMETRY_SERVER_PORT, reload=True
    )
    