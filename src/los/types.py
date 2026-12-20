"""Value types of the specification (Part II section 0.3) and their text form.

The fact table and the CSV files hold the text form. `encode` and `decode` convert between a
Python value and that text. For each type, `decode(encode(x, t), t) == x`.
"""

import contextlib
import hashlib
import itertools
import json
import uuid
from collections.abc import Callable, Iterator
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Any

from los.errors import FactError

YES = "Y"
NO = "N"
UNKNOWN = "Unknown"
TRI_VALUES = (YES, NO, UNKNOWN)

TYPE_NAMES = (
    "Id",
    "Code",
    "Money",
    "Rate",
    "Ratio",
    "Int",
    "Year",
    "Decimal",
    "Date",
    "Timestamp",
    "Tri",
    "Bool",
    "Text",
    "Record",
)


def _to_decimal(value: Any, what: str) -> Decimal:
    """Make a `Decimal` from text, an `int` or a `Decimal`. Refuse `float` and `bool`."""
    if isinstance(value, (bool, float)):
        raise FactError(f"{what}: a {type(value).__name__} is not allowed; give text or a Decimal")
    if isinstance(value, Decimal):
        result = value
    elif isinstance(value, (int, str)):
        try:
            result = Decimal(value.strip() if isinstance(value, str) else value)
        except InvalidOperation:
            raise FactError(f"{what}: '{value}' is not a number") from None
    else:
        raise FactError(f"{what}: a {type(value).__name__} is not allowed")
    if not result.is_finite():
        raise FactError(f"{what}: '{value}' is not a finite number")
    return result


def _pad(value: Decimal, places: int) -> Decimal:
    """Give at least `places` decimal places. Never round."""
    exponent = value.as_tuple().exponent
    if isinstance(exponent, int) and -exponent >= places:
        return value
    return value.quantize(Decimal(1).scaleb(-places))


def money(value: Any) -> Decimal:
    """Make a Money value (Part II section 0.3): exactly 2 places. Refuse more places and `float`."""
    result = _to_decimal(value, "Money")
    exponent = result.as_tuple().exponent
    if isinstance(exponent, int) and -exponent > 2 and result != result.quantize(Decimal("0.01")):
        raise FactError(f"Money: '{value}' has more than 2 decimal places")
    return result.quantize(Decimal("0.01"))


def rate(value: Any) -> Decimal:
    """Make a Rate value in percent (Part II section 0.3): at least 3 places, all digits kept."""
    return _pad(_to_decimal(value, "Rate"), 3)


def ratio(value: Any) -> Decimal:
    """Make a Ratio value (Part II section 0.3): at least 4 places, all digits kept."""
    return _pad(_to_decimal(value, "Ratio"), 4)


# The source of the IDs of a fixed sequence. None: each ID is random.
_fixed_source: Callable[[], str] | None = None


def new_id() -> str:
    """Make a new Id (Part II section 0.3): 32 hexadecimal characters with no meaning."""
    return _fixed_source() if _fixed_source else uuid.uuid4().hex


@contextlib.contextmanager
def fixed_ids(seed: str) -> Iterator[None]:
    """In this block, `new_id` gives the IDs of a fixed sequence: the same seed gives the same IDs.

    Use it only to make data that must be the same in each build, such as the demonstration portfolio.
    An ID of the sequence has no meaning: it is a part of a hash of the seed and of a count.
    """
    global _fixed_source
    if _fixed_source is not None:
        raise RuntimeError("fixed_ids: a fixed sequence of IDs is in use")
    count = itertools.count(1)
    _fixed_source = lambda: hashlib.sha256(f"{seed}:{next(count)}".encode()).hexdigest()[:32]  # noqa: E731
    try:
        yield
    finally:
        _fixed_source = None


def _timestamp(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise FactError("Timestamp: a value with no UTC offset is not allowed")
    return value


def _json_default(value: Any) -> Any:
    if isinstance(value, Decimal):
        return format(value, "f")
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    raise TypeError(f"cannot encode {type(value).__name__} in a Record")


def encode(value: Any, type_name: str) -> str:
    """Write a value in its text form for its type (Part II section 0.3)."""
    if type_name not in TYPE_NAMES:
        raise FactError(f"unknown type '{type_name}'")
    if type_name in ("Id", "Code", "Text"):
        if not isinstance(value, str):
            raise FactError(f"{type_name}: expected text")
        return value
    if type_name == "Money":
        return format(money(value), "f")
    if type_name == "Rate":
        return format(rate(value), "f")
    if type_name == "Ratio":
        return format(ratio(value), "f")
    if type_name == "Decimal":
        return format(_to_decimal(value, "Decimal"), "f")
    if type_name in ("Int", "Year"):
        if isinstance(value, bool) or not isinstance(value, int):
            raise FactError(f"{type_name}: expected an integer")
        return str(value)
    if type_name == "Date":
        if isinstance(value, datetime) or not isinstance(value, date):
            raise FactError("Date: expected a date")
        return value.isoformat()
    if type_name == "Timestamp":
        if not isinstance(value, datetime):
            raise FactError("Timestamp: expected a datetime")
        return _timestamp(value).isoformat()
    if type_name == "Tri":
        if value not in TRI_VALUES:
            raise FactError(f"Tri: '{value}' is not Y, N or Unknown")
        return str(value)
    if type_name == "Bool":
        if not isinstance(value, bool):
            raise FactError("Bool: expected true or false")
        return "true" if value else "false"
    return json.dumps(value, sort_keys=True, default=_json_default, separators=(",", ":"))


def decode(text: str, type_name: str) -> Any:
    """Read the text form of a value for its type (Part II section 0.3)."""
    if type_name not in TYPE_NAMES:
        raise FactError(f"unknown type '{type_name}'")
    if not isinstance(text, str):
        raise FactError(f"{type_name}: expected text")
    try:
        if type_name in ("Id", "Code", "Text"):
            return text
        if type_name == "Money":
            return money(text)
        if type_name == "Rate":
            return rate(text)
        if type_name == "Ratio":
            return ratio(text)
        if type_name == "Decimal":
            return _to_decimal(text, "Decimal")
        if type_name in ("Int", "Year"):
            return int(text.strip())
        if type_name == "Date":
            return date.fromisoformat(text.strip())
        if type_name == "Timestamp":
            return _timestamp(datetime.fromisoformat(text.strip()))
        if type_name == "Tri":
            if text not in TRI_VALUES:
                raise FactError(f"Tri: '{text}' is not Y, N or Unknown")
            return text
        if type_name == "Bool":
            if text not in ("true", "false"):
                raise FactError(f"Bool: '{text}' is not true or false")
            return text == "true"
        return json.loads(text)
    except ValueError as error:
        if isinstance(error, FactError):
            raise
        raise FactError(f"{type_name}: '{text}' is not valid") from None
