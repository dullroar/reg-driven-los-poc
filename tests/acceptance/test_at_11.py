"""Acceptance test AT-11 of specification Part II section 11 (rule AR-14, YBS small flag).

Given: "Two primary obligors with gross cash farm income of $200,000 and $160,000; guarantor with $900,000"
When: "AR-14 runs"
Then: "Small = false ($360,000). Guarantor ignored"

Scenario `s04-ybs-family`: the primary obligors are `s04-p-young` (200000.00) and `s04-p-parent` (160000.00).
The guarantor `s04-p-guarantor` has 900000.00. The seed load does not run the rules, so each test runs them
with `run_rules`, which is the function that the services call after they change facts.
"""

import contextlib
from collections.abc import Iterator
from decimal import Decimal, InvalidOperation
from typing import Any

import pytest

from los.rules import determinations
from los.rules.engine import run_rules
from los.services.facts import record_facts

pytestmark = pytest.mark.spec("AT-11")

APPLICATION = "s04-app"
CREDIT_REQUEST = "s04-cr-equipment"
PARENT_STATEMENT = "s04-fs-parent"
UNDERWRITER = "u-uw1"


def _flag(value: Any) -> bool:
    """Read a details flag. The stored form can be a JSON bool or its text."""
    return value in (True, "true", "True")


def _amounts(value: Any) -> Iterator[Decimal]:
    """Give each value of the details that reads as a number, at each depth."""
    if isinstance(value, bool):
        return
    if isinstance(value, dict):
        for item in value.values():
            yield from _amounts(item)
        return
    if isinstance(value, (list, tuple)):
        for item in value:
            yield from _amounts(item)
        return
    if isinstance(value, (int, Decimal, str)):
        with contextlib.suppress(InvalidOperation, ValueError):
            yield Decimal(str(value).replace(",", ""))


def _ar14(rt: Any) -> determinations.Determination:
    found = determinations.current(rt.conn, "AR-14", CREDIT_REQUEST)
    assert found is not None
    return found


def test_small_is_false_with_two_primary_obligors(seeded_rt):
    """200000.00 + 160000.00 = 360000.00 is not under 350000.00, so small is false."""
    run_rules(seeded_rt, APPLICATION, by=UNDERWRITER)

    found = _ar14(seeded_rt)
    assert determinations.effective_outcome(seeded_rt.conn, "AR-14", CREDIT_REQUEST) == "ybs"
    assert _flag(found.details.get("small")) is False
    # The total of the two primary obligors is in the details or in the rationale. The guarantor is not in it.
    amounts = set(_amounts(found.details))
    assert Decimal("360000") in amounts or "360000" in found.rationale.replace(",", "")
    assert Decimal("1260000") not in amounts
    assert "1260000" not in found.rationale.replace(",", "")


def test_guarantor_is_ignored(seeded_rt):
    """With the primary obligors under the limit, small is true although the guarantor has 900000.00."""
    run_rules(seeded_rt, APPLICATION, by=UNDERWRITER)
    assert _flag(_ar14(seeded_rt).details.get("small")) is False

    # 200000.00 + 140000.00 = 340000.00 is under 350000.00. With the guarantor the total is 1240000.00.
    record_facts(
        seeded_rt,
        "financial_statement",
        PARENT_STATEMENT,
        {"gross_cash_farm_income": Decimal("140000.00")},
        by=UNDERWRITER,
        source="system_derived",
        change_reason="Test of AT-11: the guarantor income must not count.",
    )
    run_rules(seeded_rt, APPLICATION, by=UNDERWRITER)

    found = _ar14(seeded_rt)
    assert _flag(found.details.get("small")) is True
    amounts = set(_amounts(found.details))
    assert Decimal("1240000") not in amounts
