from datetime import datetime, timezone


def utcnow():
    """Current UTC time as timezone-naive datetime, compatible with stored naive datetimes."""
    return datetime.now(timezone.utc).replace(tzinfo=None)
