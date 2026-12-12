from pathlib import Path
from datetime import datetime

SERVER_ROOT = Path(__file__).resolve().parent.parent

# Date Format configsfalse
TIMESTAMP_FORMAT = "%Y-%m-%d %H:%M:%S"
LOGS_FILENAME_FORMAT = TIMESTAMP_FORMAT.split(" ")[0]

# Logs configs
LOGS_FOLDER = SERVER_ROOT / "logs"
EVENTS_FOLDER = LOGS_FOLDER / "events"
TRACES_FOLDER = LOGS_FOLDER / "traces" 
LOGS_FILE_NAME = datetime.now().strftime(LOGS_FILENAME_FORMAT)

# UI Settings
MEDIA_FOLDER = SERVER_ROOT / 'event_classifier' / 'frontend' / 'media'

# Database configs
DB_NAME = "telemetry.db"
DB_PATH = SERVER_ROOT / "db" / DB_NAME

# Classifier configs
MODEL_PATH = SERVER_ROOT / 'event_classifier'/ 'backend'/ 'event_classifier.joblib'

# Connection settings
LISTEN_TO_ALL_DEVICES = True

# Dashboard configuration
DASHBOARD_REFRESH_INTERVAL_MS = 1 * 60 * 1000  # 1 minute