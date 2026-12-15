"""Conservative period check for a documented active-duty order."""

from datetime import timedelta


def longer_than_thirty_days(start, end, *, minimum_days=30):
    if type(minimum_days) is not int or minimum_days < 0:
        return False
    if not start.tzinfo or start.utcoffset() is None or not end.tzinfo or end.utcoffset() is None:
        return False
    return end - start > timedelta(days=minimum_days) and end.replace(tzinfo=None) - start.replace(
        tzinfo=None
    ) > timedelta(days=minimum_days)
