"""Tests of the specification marker."""

import pytest

from los.spec import REGISTRY, implements


def test_registry_gets_each_id():
    @implements("ZZ-01", "999")
    def thing():
        return 1

    assert any(name.endswith("thing") for name in REGISTRY["ZZ-01"])
    assert any(name.endswith("thing") for name in REGISTRY["999"])
    assert thing.__spec_ids__ == ("ZZ-01", "999")
    assert thing() == 1


def test_second_mark_of_the_same_function_adds_nothing():
    def other():
        return 2

    implements("ZZ-02")(other)
    implements("ZZ-02")(other)
    assert len(REGISTRY["ZZ-02"]) == 1


def test_implements_with_no_id_raises():
    with pytest.raises(ValueError):
        implements()
