from datetime import date

import pytest
from los.services.classification import record_classifications

from los.workflow.gates import check
from tests.workflow.test_gates_g01_g04 import APP, REQUEST, _determine, full, grt  # noqa: F401


def codes(rt, decision="approve"):
    return {item.code for item in check(rt, "G-03", APP, decision=decision).blockers}


@pytest.mark.spec("AT-45")
def test_classification_business_offer_requires_supported_activity(full):  # noqa: F811
    _determine(full, "AR-01", REQUEST, "business_commercial")
    assert "G03_ACTIVITY_CLASS_MISSING" in codes(full)
    assert "G03_ACTIVITY_CLASS_MISSING" not in codes(full, "deny")
    record_classifications(
        full,
        REQUEST,
        by="u-officer",
        classifications={
            "business_activity_class": {"code": "farm_operation", "source": "Farm plan", "effective_date": "2027-03-01"}
        },
    )
    assert "G03_ACTIVITY_CLASS_MISSING" not in codes(full)


def test_classification_consumer_offer_needs_no_activity(full):  # noqa: F811
    _determine(full, "AR-01", REQUEST, "consumer")
    assert "G03_ACTIVITY_CLASS_MISSING" not in codes(full)


def test_classification_rejects_bad_code_or_future_date(full):  # noqa: F811
    from los.errors import FactError

    with pytest.raises(FactError):
        record_classifications(
            full,
            REQUEST,
            by="u-officer",
            classifications={
                "business_activity_class": {
                    "code": "invented",
                    "source": "x",
                    "effective_date": date(2027, 3, 1).isoformat(),
                }
            },
        )


def test_classification_future_source_date_rejected_atomically(full):  # noqa: F811
    from los.errors import FactError

    with pytest.raises(FactError):
        record_classifications(
            full,
            REQUEST,
            by="u-officer",
            classifications={
                "business_activity_class": {"code": "farm_operation", "source": "plan", "effective_date": "2099-01-01"}
            },
        )
    assert full.store.get("credit_request", REQUEST, "business_activity_class") is None


def test_classification_unresolved_purpose_does_not_assume_consumer(full):  # noqa: F811
    from los.rules import determinations

    assert determinations.effective_outcome(full.conn, "AR-01", REQUEST) is None
    assert "G03_ACTIVITY_PURPOSE_UNRESOLVED" not in codes(full)
    assert "G03_ACTIVITY_CLASS_MISSING" not in codes(full)
    assert determinations.effective_outcome(full.conn, "AR-01", REQUEST) is None
    assert full.store.get("credit_request", REQUEST, "business_activity_class") is None


def test_classification_generic_fact_path_rejects_forged_basis(full):  # noqa: F811
    from los.errors import FactError
    from los.services.facts import record_facts

    with pytest.raises(FactError):
        record_facts(
            full,
            "credit_request",
            REQUEST,
            {"business_activity_class": "farm_operation"},
            by="u-officer",
            source="staff_observed",
        )
    with pytest.raises(FactError):
        record_facts(
            full,
            "credit_request",
            REQUEST,
            {"classification_basis": {"business_activity_class": {"source": "x"}}},
            by="u-officer",
            source="staff_observed",
        )


def test_classification_actual_booking_snapshot_retains_original_evidence(full):  # noqa: F811
    from los.reports.classification import classification_report

    from los.workflow.closing import write_snapshot
    from los.workflow.terms import record_terms
    from tests.workflow.test_closing import TERMS
    from tests.workflow.test_gates_g01_g04 import _row

    record_classifications(
        full,
        REQUEST,
        by="u-officer",
        classifications={
            "business_activity_class": {"code": "farm_operation", "source": "farm plan", "effective_date": "2027-03-01"}
        },
    )
    _row(full, "loan", "L1", credit_request_id=REQUEST)
    record_terms(full, REQUEST, "booked", {**TERMS, "amount": "100000"}, by="u-officer")
    write_snapshot(full, "L1", by="u-officer")
    before = classification_report(full)
    record_classifications(
        full,
        REQUEST,
        by="u-uw1",
        change_reason="Revised plan",
        classifications={
            "business_activity_class": {"code": "other_identified", "source": "revised", "effective_date": "2027-03-01"}
        },
    )
    assert classification_report(full) == before
    assert before["classes"]["farm_operation"] == "100000.00"


def test_classification_revision_requires_caller_change_reason(full):  # noqa: F811
    from los.errors import FactError

    one = {"business_activity_class": {"code": "farm_operation", "source": "farm plan", "effective_date": "2027-03-01"}}
    two = {
        "business_activity_class": {
            "code": "other_identified",
            "source": "revised plan",
            "effective_date": "2027-03-01",
        }
    }
    record_classifications(full, REQUEST, by="u-officer", classifications=one)
    with pytest.raises(FactError):
        record_classifications(full, REQUEST, by="u-officer", classifications=two)
    record_classifications(full, REQUEST, by="u-officer", classifications=two, change_reason="New business plan")
    basis = full.store.get("credit_request", REQUEST, "classification_basis").value
    assert basis["business_activity_class"]["code"] == "other_identified"
