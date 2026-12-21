import datetime

from shared.configs import TIMESTAMP_FORMAT


def convert_date_to_readable_format(unix_time: int) -> str:
    event_time = (
        datetime.datetime
            .fromtimestamp(unix_time, tz=datetime.timezone.utc)
            .strftime(TIMESTAMP_FORMAT) # Converts Unix-style timetamp to human-readable format 
    )
    return event_time
