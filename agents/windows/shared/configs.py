from pathlib import Path

AGENT_ROOT = Path(__file__).resolve().parent.parent

QUEUE_DB_NAME = "event_queue.db"
QUEUE_DB_PATH = AGENT_ROOT / "db" / QUEUE_DB_NAME
