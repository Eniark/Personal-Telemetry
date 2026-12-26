import os
import logs.tracing
import time
import boto3
import os

from botocore.config import Config
from telemetry_shared.utils import validate_env_variable
from telemetry_shared.models import OSEvent
from shared.configs import S3_BUCKET_NAME
from logs.logger import logger, logging_context
from opentelemetry import trace
from confluent_kafka import Consumer as KafkaConsumer, TopicPartition
from bronze_layer.rustfs_writer import RustFsWriter

tracer = trace.get_tracer(__name__)

class TelemetryConsumer(KafkaConsumer):
    def __init__(self, config: dict, rustfs_writer: RustFsWriter, batch_size: int, flush_interval: int):
        super().__init__(config)
        self.poll_timeout: float = 1.0 # seconds
        self.consumed_messages = []
        self.batch_size: int = batch_size
        self.flush_interval: int = flush_interval
        self.rustfs_writer = rustfs_writer
        self.last_flush_time = time.monotonic()

    def buffer_message(self, message: dict):
        event = OSEvent.model_validate_json(message.value())

        self.consumed_messages.append({
            "id": event.id,
            "executable": event.executable,
            "title": event.title,
            "event_start_time": event.event_start_time,
            "event_end_time": event.event_end_time,
            "payload_json": message.value().decode("utf-8"),
            "kafka_topic": message.topic(),
            "kafka_partition": message.partition(),
            "kafka_offset": message.offset()
        })

    def should_flush(self) -> bool:
        if not self.consumed_messages:
            return False

        elapsed = time.monotonic() - self.last_flush_time

        return (
            len(self.consumed_messages) >= self.batch_size
            or elapsed >= self.flush_interval
        )

    def flush(self):
        if not self.consumed_messages:
            return
        
        key = self.rustfs_writer.write_batch(self.consumed_messages)
        offsets = {}

        for row in self.consumed_messages:
            partition_key = (
                row["kafka_topic"],
                row["kafka_partition"]
            )

            offsets[partition_key] = max(
                offsets.get(partition_key, -1),
                row["kafka_offset"]
            )

        commit_offsets = [
            TopicPartition(topic, partition, offset + 1)
            for (topic, partition), offset in offsets.items()
        ]

        results = self.commit(
            offsets=commit_offsets,
            asynchronous=False
        )

        for result in results:
            if result.error:
                raise RuntimeError(str(result.error))

        logger.info(
             f"Persisted {len(self.consumed_messages)} events to {key}"
        )
        self.last_flush_time = time.monotonic()
        self.consumed_messages.clear()

    def consume_messages(self):
        while True:
            msg = self.poll(self.poll_timeout)  # Polls for messages with a timeout of 1 second. 
            if msg is not None:
                if msg.error():
                    logger.error(msg.error())
                else:
                    self.buffer_message(message=msg)

            # self.process_events(event)
            if self.should_flush():
                self.flush()
                
            
if __name__ == "__main__":
    validated_env_vars = validate_env_variable(REQUIRED_ENV_VARS=["TELEMETRY_SERVER_PORT"])
    
    TELEMETRY_SERVER_PORT = validated_env_vars[0]
    TELEMETRY_SERVER_HOST = os.getenv("TELEMETRY_SERVER_HOST")
    KAFKA_BOOTSTRAP_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS")
    KAFKA_TOPIC = os.getenv("KAFKA_TOPIC")

    s3 = boto3.client(
        "s3",
        endpoint_url="http://rustfs:9000",
        aws_access_key_id=os.getenv("RUSTFS_ACCESS_KEY"),
        aws_secret_access_key=os.getenv("RUSTFS_SECRET_KEY"),
        region_name="eu-east-1",
        config=Config(s3={"addressing_style": "path"})
    )

    
    writer = RustFsWriter(rustfs_client=s3, bucket=S3_BUCKET_NAME)
    if not writer.bucket_exists(S3_BUCKET_NAME):
        s3.create_bucket(S3_BUCKET_NAME)

    consumer = TelemetryConsumer(
        {
            'bootstrap.servers': KAFKA_BOOTSTRAP_SERVERS,
            'group.id': 'telemetry-consumer-group',
            'auto.offset.reset': 'earliest',
            'enable.auto.commit': False
        }, 
        rustfs_writer=writer,
        batch_size=1000,
        flush_interval=60
    )
    consumer.subscribe([KAFKA_TOPIC])

    try:
        consumer.consume_messages()
    finally:
        consumer.close()

