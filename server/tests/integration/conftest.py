import pytest
from server.db.repository import TelemetryRepository
from server.processing_layer.processor import EventProcessor
from server.shared.utils import create_db_connection
from server.event_classifier.backend.pipeline import ClassifierPipeline, EventFeatureExtractor
from server.event_classifier.backend.classifier import MLClassifier
from server.db.init_db import initialize_db
from server.api.models import EventType, OSEventSchema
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
        category=EventType.OS
    )