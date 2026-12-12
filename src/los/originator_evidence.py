"""NMLSR evidence syntax shared by authoring and reporting."""

import re
from datetime import date

_IDENTIFIER = re.compile(r"[1-9][0-9]{0,8}\Z", re.ASCII)
_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}\Z", re.ASCII)


def valid_identifier(value):
    return isinstance(value, str) and _IDENTIFIER.fullmatch(value) is not None


def strict_date(value):
    if not isinstance(value, str) or not _DATE.fullmatch(value):
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None
