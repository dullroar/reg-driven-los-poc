"""Conservative period check for a documented active-duty order."""

from datetime import timedelta


def longer_than_thirty_days(start, end):
    if not start.tzinfo or start.utcoffset() is None or not end.tzinfo or end.utcoffset() is None:
        return False
    return end - start > timedelta(days=30) and end.replace(tzinfo=None) - start.replace(tzinfo=None) > timedelta(
        days=30
    )
