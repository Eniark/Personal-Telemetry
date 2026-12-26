import pyarrow as pa
import pyarrow.parquet as pq

from botocore.exceptions import ClientError
from datetime import datetime, timezone
from uuid import uuid4


class RustFsWriter:
    def __init__(self, rustfs_client, bucket: str) -> str:
        self.rustfs_client = rustfs_client
        self.bucket = bucket

    def write_batch(self, rows: list[dict]):
        table = pa.Table.from_pylist(rows)
        output = pa.BufferOutputStream()

        pq.write_table(
            table,
            output,
            compression='snappy'
        )

        parquet_bytes = output.getvalue().to_pybytes()
        current_date = datetime.now(timezone.utc).date().isoformat()

        key = f"bronze/events/date={current_date}/{uuid4()}.parquet"

        self.rustfs_client.put_object(
            Bucket=self.bucket,
            Key=key,
            Body=parquet_bytes
        )

        return key

    def bucket_exists(self, bucket: str):
        try:
            self.rustfs_client.head_bucket(Bucket=bucket)
            return True

        except ClientError as e:
            return False