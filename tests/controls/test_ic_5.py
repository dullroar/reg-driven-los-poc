"""IC-5: interfaces carry record counts and control totals.

Requirement: "Interfaces carry record counts and control totals; mismatches hold the batch."
Test: "Drop one record in transit: batch held."
"""

from decimal import Decimal

import pytest

from los.reports import interfaces
from los.workflow.closing import book
from tests.controls.conftest import (
    CLASSIFICATION,
    EQUIPMENT_APP,
    EQUIPMENT_REQUEST,
    EQUIPMENT_TERMS,
    OPERATING_APP,
    OPERATING_REQUEST,
    OPERATING_TERMS,
    fund_loan,
)

pytestmark = pytest.mark.spec("IC-5")


@pytest.fixture
def booked(crt):
    """The two loans of the seed that the scenario books: the operating loan and the equipment loan."""
    for application_id, request_id, terms in (
        (OPERATING_APP, OPERATING_REQUEST, OPERATING_TERMS),
        (EQUIPMENT_APP, EQUIPMENT_REQUEST, EQUIPMENT_TERMS),
    ):
        book(crt, fund_loan(crt, application_id, request_id, terms), terms, CLASSIFICATION, by="u-closer")
    return crt


def test_a_batch_that_lost_one_record_in_transit_is_held(booked):
    batch, text = interfaces.export_booked_loans(booked)
    assert batch.record_count == 2
    assert batch.control_total == Decimal("270000.00")
    interfaces.mark_sent(booked, batch.batch_id)
    records = interfaces.from_csv(text)
    received = interfaces.receive_batch(booked, batch.batch_id, records[:1])
    assert received.status == "held"


def test_a_batch_that_arrives_whole_is_accepted(booked):
    batch, text = interfaces.export_booked_loans(booked)
    interfaces.mark_sent(booked, batch.batch_id)
    assert interfaces.receive_batch(booked, batch.batch_id, interfaces.from_csv(text)).status == "accepted"


def test_a_batch_with_a_changed_amount_is_held(booked):
    batch, text = interfaces.export_booked_loans(booked)
    records = interfaces.from_csv(text)
    records[0]["amount"] = format(Decimal(records[0]["amount"]) + Decimal("0.01"), "f")
    assert interfaces.receive_batch(booked, batch.batch_id, records).status == "held"
