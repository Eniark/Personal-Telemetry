import pytest

<<<<<<< HEAD
from db.repository import TelemetryRepository
from event_processor.processor import EventProcessor
from event_classifier.pipeline import ClassifierPipeline, EventFeatureExtractor
from event_classifier.classifier import MLClassifier
from db.init_db import initialize_db
from api.models import OSEventSchema, BrowserEventSchema
=======
from server.db.repository import TelemetryRepository
from server.processing_layer.processor import EventProcessor
from server.event_classifier.pipeline import ClassifierPipeline, EventFeatureExtractor
from server.event_classifier.classifier import MLClassifier
from server.db.init_db import initialize_db
from server.api.models import OSEventSchema, BrowserEventSchema
>>>>>>> main
from sqlite3 import Connection

@pytest.fixture
def db_connection():
    connection = initialize_db(DB_PATH=":memory:")
    yield connection
    connection.close()

@pytest.fixture
def repository(db_connection: Connection):
    return TelemetryRepository(db_connection)

@pytest.fixture
def event_processor(repository):
    ml_classifier = ClassifierPipeline(preprocessor=EventFeatureExtractor(), classifier=MLClassifier())
    return EventProcessor(
        repository=repository,
        classifiers=[ml_classifier],
        batch_size=1
    )


@pytest.fixture
def os_event():
    return OSEventSchema(
        title='Mock Object',
        publisher='Micorosoft',
        executable="chrome.exe",
        event_start_time=1700000000000,
        event_end_time=1700000060000,
        browser_events=[
            BrowserEventSchema(
                title='Mock Browser Object',
                url='Mock URL',
                eventStartTime=1700000010000,
                eventEndTime=1700000020000,
            ),
            BrowserEventSchema(
                title='Mock Browser Object 2',
                url='Mock URL 2',
                eventStartTime=1700000020000,
                eventEndTime=1700000060000,
            )
        ]
    )