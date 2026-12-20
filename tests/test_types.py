"""Tests of the value types and their text form (Part II section 0.3)."""

from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

import pytest

from los.errors import FactError
from los.types import NO, TYPE_NAMES, UNKNOWN, YES, decode, encode, fixed_ids, money, new_id, rate, ratio

CENTRAL = timezone(timedelta(hours=-6))

ROUND_TRIPS = [
    ("Id", "abc123"),
    ("Code", "residence"),
    ("Money", Decimal("1234.50")),
    ("Money", Decimal("0.00")),
    ("Rate", Decimal("8.050")),
    ("Rate", Decimal("8.0505")),
    ("Ratio", Decimal("0.8000")),
    ("Ratio", Decimal("0.80001")),
    ("Int", 12),
    ("Year", 2027),
    ("Decimal", Decimal("160.5")),
    ("Date", date(2027, 3, 1)),
    ("Timestamp", datetime(2027, 3, 1, 9, 30, tzinfo=CENTRAL)),
    ("Tri", YES),
    ("Tri", NO),
    ("Tri", UNKNOWN),
    ("Bool", True),
    ("Bool", False),
    ("Text", "free text, with 'quotes'"),
    ("Record", {"b": 1, "a": ["x", {"c": None}]}),
]


@pytest.mark.parametrize(("type_name", "value"), ROUND_TRIPS)
def test_decode_of_encode_gives_the_value(type_name, value):
    assert decode(encode(value, type_name), type_name) == value


def test_every_type_name_is_in_the_table():
    assert {name for name, _ in ROUND_TRIPS} == set(TYPE_NAMES)


@pytest.mark.parametrize(
    ("type_name", "value", "text"),
    [
        ("Money", Decimal("1234.5"), "1234.50"),
        ("Rate", Decimal("8.05"), "8.050"),
        ("Ratio", Decimal("0.8"), "0.8000"),
        ("Tri", UNKNOWN, "Unknown"),
        ("Bool", True, "true"),
        ("Date", date(2027, 3, 1), "2027-03-01"),
        ("Timestamp", datetime(2027, 3, 1, 9, 30, tzinfo=CENTRAL), "2027-03-01T09:30:00-06:00"),
    ],
)
def test_text_form(type_name, value, text):
    assert encode(value, type_name) == text


def test_money_accepts_text_and_int():
    assert money("10") == Decimal("10.00")
    assert money(5) == Decimal("5.00")
    assert money("10.500") == Decimal("10.50")


@pytest.mark.parametrize("bad", ["1.234", "abc", 1.5, True, None, "NaN"])
def test_money_rejects_bad_values(bad):
    with pytest.raises(FactError):
        money(bad)


def test_rate_and_ratio_keep_all_digits():
    assert str(rate("8.12345")) == "8.12345"
    assert str(ratio("0.123456")) == "0.123456"
    assert str(rate(8)) == "8.000"
    with pytest.raises(FactError):
        rate(8.05)
    with pytest.raises(FactError):
        ratio(0.8)


def test_timestamp_with_no_offset_is_an_error():
    with pytest.raises(FactError):
        encode(datetime(2027, 3, 1, 9, 30), "Timestamp")
    with pytest.raises(FactError):
        decode("2027-03-01T09:30:00", "Timestamp")


def test_tri_unknown_is_a_value_and_other_text_is_refused():
    assert decode("Unknown", "Tri") == UNKNOWN
    with pytest.raises(FactError):
        decode("Maybe", "Tri")
    with pytest.raises(FactError):
        encode("y", "Tri")


def test_record_has_sorted_keys_and_decimal_as_text():
    text = encode({"z": Decimal("1.50"), "a": 1}, "Record")
    assert text == '{"a":1,"z":"1.50"}'


@pytest.mark.parametrize(
    ("type_name", "text"),
    [("Int", "x"), ("Date", "2027-13-01"), ("Bool", "yes"), ("Record", "{"), ("Money", "1.001")],
)
def test_decode_refuses_bad_text(type_name, text):
    with pytest.raises(FactError):
        decode(text, type_name)


def test_unknown_type_name_is_refused():
    with pytest.raises(FactError):
        encode("x", "Nope")
    with pytest.raises(FactError):
        decode("x", "Nope")


def test_int_refuses_bool_and_float():
    with pytest.raises(FactError):
        encode(True, "Int")
    with pytest.raises(FactError):
        encode(1.0, "Int")


def test_new_id_is_32_hex_characters_and_unique():
    first, second = new_id(), new_id()
    assert len(first) == 32
    int(first, 16)
    assert first != second


def test_fixed_ids_gives_the_same_ids_for_the_same_seed():
    with fixed_ids("a seed"):
        first = [new_id() for _ in range(5)]
    with fixed_ids("a seed"):
        second = [new_id() for _ in range(5)]
    with fixed_ids("another seed"):
        other = [new_id() for _ in range(5)]
    assert first == second
    assert len(set(first)) == 5 and not set(first) & set(other)
    for value in first:
        assert len(value) == 32
        int(value, 16)


def test_the_ids_are_random_again_after_a_fixed_sequence():
    with fixed_ids("a seed"):
        fixed = new_id()
    with pytest.raises(ZeroDivisionError), fixed_ids("a seed"):
        raise ZeroDivisionError
    assert new_id() not in (fixed, new_id())


def test_a_second_fixed_sequence_in_the_first_is_refused():
    with fixed_ids("a seed"):
        with pytest.raises(RuntimeError), fixed_ids("another seed"):
            pass
        inside = new_id()
    with fixed_ids("a seed"):
        assert new_id() == inside
