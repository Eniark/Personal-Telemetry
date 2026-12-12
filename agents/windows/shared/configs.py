from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

QUEUE_DB_NAME = "event_queue.db"
QUEUE_DB_PATH = PROJECT_ROOT / "agents" / "windows" / "db" / QUEUE_DB_NAME
