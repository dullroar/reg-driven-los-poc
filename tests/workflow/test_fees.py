"""Imposing a fee (058, G-01)."""

import pytest

from los.errors import ControlError, FactError
from los.workflow.events import record_event
from los.workflow.fees import impose_fee

pytestmark = pytest.mark.spec("058", "G-01")

APP = "APP1"
REQUEST = "CR1"


def _row(rt, table, row_id, **parents):
    names = ["id", *parents, "created_at", "created_by"]
    values = [row_id, *parents.values(), rt.clock.now().isoformat(), "setup"]
    rt.conn.execute(
        f"INSERT INTO {table} ({', '.join(names)}) VALUES ({', '.join('?' * len(names))})",
        values,
    )


def _covered(rt, outcome):
    rt.conn.execute(
        "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, details, missing_facts,"
        " facts_read, params_read, outcomes_read, rationale, cites, evaluated_at)"
        " VALUES ('AR-04', '1', 'credit_request', ?, ?, '{}', '[]', '{}', '{}', '{}', '', '[]', ?)",
        (REQUEST, outcome, rt.clock.now().isoformat()),
    )


@pytest.fixture
def frt(rt):
    _row(rt, "application", APP)
    _row(rt, "credit_request", REQUEST, application_id=APP)
    return rt


def test_fee_on_a_loan_that_is_not_trid(frt):
    _covered(frt, "not_covered")
    fee_id = impose_fee(frt, REQUEST, "appraisal", "600.00", by="u-officer", payee_party_id=None)
    assert frt.store.get("fee", fee_id, "fee_type").value == "appraisal"


def test_the_fee_is_blocked_until_ev05_and_ev06(frt):
    _covered(frt, "covered")
    with pytest.raises(ControlError, match="G-01"):
        impose_fee(frt, REQUEST, "appraisal", "600.00", by="u-officer")
    record_event(frt, APP, "EV-05", by="u", payload={"received_at": "2027-03-01", "receipt_basis": "actual"})
    record_event(frt, APP, "EV-06", by="u")
    assert impose_fee(frt, REQUEST, "appraisal", "600.00", by="u-officer")


def test_bad_input_is_refused(frt):
    with pytest.raises(FactError):
        impose_fee(frt, "NOPE", "appraisal", "1.00", by="u")
    with pytest.raises(FactError):
        impose_fee(frt, REQUEST, "bogus", "1.00", by="u")
    with pytest.raises(FactError):
        impose_fee(frt, REQUEST, "appraisal", "1.00", by="")
