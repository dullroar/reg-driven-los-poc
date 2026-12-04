"""Underwriting records: standard results and exceptions, and their use by `decide` (CD-1)."""

import pytest

from los.errors import ControlError, FactError
from los.services import decision as service
from los.services import underwriting
from tests.services.test_decision import APP, APPROVER, REQUEST, REVIEWER, drt  # noqa: F401

pytestmark = pytest.mark.spec("CD-1", "039", "046")

MET = {"standard": "std-a", "measured": "1.50", "threshold": "1.25", "met": True}
NOT_MET = {"standard": "std-b", "measured": "0.90", "threshold": "1.00", "met": False}
APPROVE = {"risk_rating": 5, "approved_terms": {REQUEST: {"payment_amount": "2500.00"}}}


def test_get_on_a_new_application_is_empty(drt):  # noqa: F811
    assert underwriting.get(drt, APP) == {"standards": [], "exceptions": []}


def test_record_standards_then_get_lists_the_results(drt):  # noqa: F811
    underwriting.record_standards(drt, APP, [MET, NOT_MET], by=REVIEWER)
    assert underwriting.get(drt, APP)["standards"] == [MET, NOT_MET]


def test_a_second_result_replaces_the_first_and_the_history_stays(drt):  # noqa: F811
    underwriting.record_standards(drt, APP, [NOT_MET], by=REVIEWER)
    again = {**NOT_MET, "measured": "1.10", "met": True}
    underwriting.record_standards(drt, APP, [again], by=REVIEWER)
    assert underwriting.get(drt, APP)["standards"] == [again]
    assert len(drt.store.history("underwriting_standard_result", f"{APP}:std-b", "met")) == 2


def test_a_bad_standard_item_is_refused(drt):  # noqa: F811
    with pytest.raises(FactError):
        underwriting.record_standards(drt, APP, [{**MET, "standard": " "}], by=REVIEWER)
    with pytest.raises(FactError):
        underwriting.record_standards(drt, APP, [{**MET, "met": "yes"}], by=REVIEWER)
    assert underwriting.get(drt, APP)["standards"] == []


def test_an_exception_for_a_standard_not_met_is_listed(drt):  # noqa: F811
    underwriting.record_standards(drt, APP, [MET, NOT_MET], by=REVIEWER)
    underwriting.add_exception(drt, APP, standard="std-b", compensating_factors="Large down payment.", by=REVIEWER)
    assert underwriting.get(drt, APP)["exceptions"] == [
        {"standard": "std-b", "compensating_factors": "Large down payment."}
    ]


def test_bad_exceptions_are_refused(drt):  # noqa: F811
    underwriting.record_standards(drt, APP, [MET, NOT_MET], by=REVIEWER)
    with pytest.raises(FactError):
        underwriting.add_exception(drt, APP, standard="std-x", compensating_factors="Reason.", by=REVIEWER)
    with pytest.raises(FactError):
        underwriting.add_exception(drt, APP, standard="std-a", compensating_factors="Reason.", by=REVIEWER)
    with pytest.raises(FactError):
        underwriting.add_exception(drt, APP, standard="std-b", compensating_factors="  ", by=REVIEWER)
    assert underwriting.get(drt, APP)["exceptions"] == []


def test_decide_uses_the_results_on_file(drt):  # noqa: F811
    underwriting.record_standards(drt, APP, [MET], by=REVIEWER)
    decision_id = service.decide(drt, APP, "approve", by=APPROVER, **APPROVE)
    assert drt.store.get("credit_decision", decision_id, "underwriting_standard_results").value == [MET]


def test_a_standard_not_met_fails_cd1_without_an_exception(drt):  # noqa: F811
    underwriting.record_standards(drt, APP, [NOT_MET], by=REVIEWER)
    with pytest.raises(ControlError, match="std-b"):
        service.decide(drt, APP, "approve", by=APPROVER, **APPROVE)


def test_a_standard_not_met_passes_cd1_with_an_exception_on_file(drt):  # noqa: F811
    underwriting.record_standards(drt, APP, [NOT_MET], by=REVIEWER)
    underwriting.add_exception(drt, APP, standard="std-b", compensating_factors="Large down payment.", by=REVIEWER)
    decision_id = service.decide(drt, APP, "approve", by=APPROVER, **APPROVE)
    exceptions = drt.store.get("credit_decision", decision_id, "exceptions").value
    assert exceptions == [{"standard": "std-b", "compensating_factors": "Large down payment.", "approved_by": APPROVER}]
