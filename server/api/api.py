import uvicorn
import os
import logs.tracing

from fastapi import FastAPI, Query
from shared.configs import DB_PATH
from telemetry_shared.utils import create_db_connection, validate_env_variable
# from db.repository import TelemetryRepository
from telemetry_shared.models import PhoneEvent, OSEvent, PhoneMapper, OS_EVENT_ADAPTER
from api.middleware import register_middleware
from dotenv import load_dotenv
from logs.logger import logger, logging_context
from opentelemetry import trace
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from confluent_kafka import Producer
from contextlib import asynccontextmanager

load_dotenv()


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.producer = Producer({
        "bootstrap.servers": os.getenv("KAFKA_BOOTSTRAP_SERVERS")
    })

    db = create_db_connection(DB_PATH, mode="row_factory")
    # app.state.repository = TelemetryRepository(db)

    try:
        yield
    finally:
        app.state.producer.flush()
        db.close()

app = FastAPI(lifespan=lifespan)

register_middleware(app)
FastAPIInstrumentor().instrument_app(app)
validated_env_vars = validate_env_variable(REQUIRED_ENV_VARS=["TELEMETRY_SERVER_PORT"])
tracer = trace.get_tracer(__name__)
TELEMETRY_SERVER_PORT = validated_env_vars[0]
TELEMETRY_SERVER_HOST = os.getenv("TELEMETRY_SERVER_HOST")
KAFKA_BOOTSTRAP_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS")
KAFKA_TOPIC = os.getenv("KAFKA_TOPIC")

@app.post("/os_event")
async def os_event_endpoint(payload: list[OSEvent]):
    for event in payload:
        logger.info(f"OS Event: {event.executable} - {event.id} - Browser Events: {len(event.browser_events)}")
        with tracer.start_as_current_span('handle_os_event'), logging_context("Event Processor"):
            send_to_kafka(event)
    return {"ok": True}

@app.post("/phone_event")
async def phone_event_endpoint(payload: list[PhoneEvent]): # the phone sends batches every 15 minutes
    for phone_event in payload:
        logger.info(f"Phone Event: {phone_event.package_name} - {phone_event.id}")
        with tracer.start_as_current_span('handle_phone_event'), logging_context("Event Processor"):
            os_event = PhoneMapper.to_os_event(phone_event)
            send_to_kafka(os_event)
    return {"ok": True}


def send_to_kafka(event: OSEvent):
    app.state.producer.produce(
        topic=KAFKA_TOPIC,
        key=event.id,
        value=OS_EVENT_ADAPTER.dump_json(event)
    )

# @app.put("/update_classification")
# async def update_classification_endpoint(payload: dict):
#     event_id = payload.get("event_id")
#     classification = payload.get("classification")
#     with tracer.start_as_current_span('handle_update_classification_event'), logging_context("Repository"):
#         app.state.repository.update_classification(event_id=event_id, classification=classification, table=app.state.repository.TABLE_NAME)

#     return {"ok": True}

@app.get("/health")
async def health():
    return {"ok": True}

# @app.get("/trend")
# async def get_trend(payload: dict, table: str = Query(..., description="The table name to query events from")):
#     with tracer.start_as_current_span('handle_get_events'), logging_context("Repository"):
#         frequency = payload.get("frequency", "previous_30_days")
#         start_date = payload.get("start_date")
#         end_date = payload.get("end_date")
#         events = app.state.repository.get_trend(table=table, frequency=frequency, start_date=start_date, end_date=end_date)
#     return events

# @app.get("/distribution")
# async def get_distribution(payload: dict, table: str = Query(..., description="The table name to query events from")):
#     with tracer.start_as_current_span('handle_get_events'), logging_context("Repository"):
#         period = payload.get("period", "previous_30_days")
#         events = app.state.repository.get_distribution(table=table, period=period)
#     return events

# @app.get("/events")
# async def get_events(payload: dict, table: str = Query(..., description="The table name to query events from")):
#     with tracer.start_as_current_span('handle_get_events'), logging_context("Repository"):
#         params = payload.get("params", ())
#         events = app.state.repository.get_events(table=table, params=params)
#     return events


if __name__ == "__main__":
    uvicorn.run(
        "api.api:app", host='0.0.0.0', port=TELEMETRY_SERVER_PORT, reload=True
    )
    