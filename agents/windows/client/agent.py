import ctypes
import time
import win32con
import pythoncom
import requests
import win32process
import psutil
import win32api
import threading
import os

from client.api import WindowsAgentServer
from telemetry_shared.models import OSEvent, OS_EVENT_ADAPTER
from telemetry_shared.utils import create_db_connection, validate_env_variable
from db.repository import EventRepository
from db.init_db import init_db
from dotenv import load_dotenv
from queue import Queue, Empty
from collections import deque
from shared.configs import QUEUE_DB_PATH
from confluent_kafka import Producer
load_dotenv()

KAFKA_SERVER = os.getenv("KAFKA_BOOTSTRAP_SERVERS")
KAFKA_TOPIC = os.getenv("KAFKA_TOPIC")

class WindowsEventListener:
    def __init__(self, event_queue: Queue, browser_event_queue: Queue, queue_repository: EventRepository, producer: Producer):
        self.repository = queue_repository
        self.producer = producer
        self.event_queue = event_queue
        self.event = None
        self.recent_windows = deque(maxlen=5)
        self.user32 = ctypes.windll.user32
        self.browser_event_queue = browser_event_queue

        # API-related properties
        self.retry_delay = 5
        self.max_retry_delay = 120
        self.next_retry_at = 0
        # =============

        self.hook_cb = ctypes.WINFUNCTYPE(
            None,
            ctypes.c_void_p,
            ctypes.c_uint,
            ctypes.c_void_p,
            ctypes.c_long,
            ctypes.c_long,
            ctypes.c_uint,
            ctypes.c_uint
        )(self._callback)

        self.user32.SetWinEventHook(
            win32con.EVENT_SYSTEM_FOREGROUND, # Starting range of event types to track
            win32con.EVENT_SYSTEM_FOREGROUND, # Ending range of event types to track
            0,
            self.hook_cb,
            0,
            0,
            win32con.WINEVENT_OUTOFCONTEXT
        )

    @staticmethod
    def get_process_info(window_id: str):
        _, pid = win32process.GetWindowThreadProcessId(window_id)
        try:
            process = psutil.Process(pid)
            return process.name(), process.exe()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            return "Unknown", None

    @staticmethod
    def get_publisher_name(exe_path):
        try:
            lang, codepage = win32api.GetFileVersionInfo(
                exe_path,
                r"\VarFileInfo\Translation"
            )[0]

            info = win32api.GetFileVersionInfo(
                exe_path,
                fr"\StringFileInfo\{lang:04x}{codepage:04x}\CompanyName"
            )

            return info
        except Exception:
            return None

    def monitor_queue(self):
        monitor_thread = threading.Thread(target=self._monitor_queue, daemon=True) # thread for monitor_queue process
        monitor_thread.start()

    def _store_pending_events(self, data):
        for event in data:
            event.sent_at = None
        self.repository.upsert_events(events=data, are_acknowledged=False)

    def send(self, event: OSEvent):
        try:
            event.sent_at = time.time_ns() // 1_000_000
            self.producer.produce(
                topic=KAFKA_TOPIC,
                key=event.id,
                value=OS_EVENT_ADAPTER.dump_json(event)
            )
            self.repository.upsert_events(events=[event], are_acknowledged=True)
            self.retry_delay = 60
            self.next_retry_at = 0
            print(f'Sent an event: {event.executable} - {event.id}')
        except Exception as e:
            print(f"Failed to send event: {e}")

            self._store_pending_events([event])
            self.next_retry_at = time.monotonic() + self.retry_delay
            print(f"Next retry in {self.retry_delay} seconds.")

    def _monitor_queue(self):

        while True:
            data = [self.event_queue.get()]
            pending_events = self.repository.get_pending_events()
            data.extend(pending_events)
            
            try:
                if time.monotonic() < self.next_retry_at:
                    self._store_pending_events(data)
                    continue

                for event in data:
                    self.send(event)

            finally:
                self.event_queue.task_done()


    def collect_browser_events(self):
        events = []

        while True:
            try:
                events.append(self.browser_event_queue.get_nowait())

            except Empty:
                break

        return events

    def _callback(self, hook, event, hwnd, idObject, idChild, thread, _time):
        if hwnd: # the window ID
            length = self.user32.GetWindowTextLengthW(hwnd) # needed for C-language as C requires a fixed size memory buffer
            buffer = ctypes.create_unicode_buffer(length + 1)
            self.user32.GetWindowTextW(hwnd, buffer, length + 1)
            
            if buffer.value:
                executable, absolute_path = self.get_process_info(hwnd)
                publisher_name = self.get_publisher_name(absolute_path)
                if self.event:
                    self.event.browser_events.extend(self.collect_browser_events())
                    self.event.event_end_time = time.time_ns() // 1_000_000
                    self.event.recent_windows = list(self.recent_windows)

                    recent_events = self.event.model_copy(
                        update={"recent_windows": []}
                    )

                    self.recent_windows.appendleft(recent_events)
                    self.event_queue.put(self.event)


                self.event = OSEvent(
                    executable=executable,
                    title=buffer.value,
                    publisher=publisher_name,
                    event_start_time=time.time_ns() // 1_000_000,
                )


if __name__=='__main__':
    if not QUEUE_DB_PATH.is_file():
        init_db()
    validated_env_vars = validate_env_variable(REQUIRED_ENV_VARS=["WINDOWS_AGENT_SERVER_PORT", "TELEMETRY_SERVER_PORT"])
    WINDOWS_AGENT_SERVER_HOST = validated_env_vars[0]
    TELEMETRY_SERVER_PORT = validated_env_vars[1]
    TELEMETRY_SERVER_HOST = os.getenv("WINDOWS_AGENT_SERVER_HOST")

    event_queue = Queue()
    db = create_db_connection(QUEUE_DB_PATH, mode="row_factory")
    repository = EventRepository(db)
    producer = Producer({'bootstrap.servers': KAFKA_SERVER})
    server = WindowsAgentServer(host=TELEMETRY_SERVER_HOST, port=WINDOWS_AGENT_SERVER_HOST)
    listener = WindowsEventListener(event_queue, browser_event_queue=server.event_queue, queue_repository=repository, producer=producer)

    server.start()
    listener.monitor_queue()
    
    pythoncom.PumpMessages()
    