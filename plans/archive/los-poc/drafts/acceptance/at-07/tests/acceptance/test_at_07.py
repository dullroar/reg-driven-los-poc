"""AT-07: appraisal copies and monitoring information on an agricultural real estate loan (scenario s03).

Specification Part II section 11, AT-07:

- Given: "Agricultural real estate loan with a first lien that includes the farmhouse"
- When: "AR-07 runs"
- Then: "Appraisal-copy rule applies; N-03 due on the third business day; monitoring information is not
  requested unless the credit is primarily to purchase or refinance that dwelling as a principal residence"

The seed holds the facts of s03 but no event and no determination. Each test runs the rules for the
application. A test that needs the clock of DL-13 records EV-01 at the time of the fact `received_at`
(Wednesday 2027-02-24), because the seed has no event and no service records EV-01 for an existing application.
"""

from datetime import date, datetime
from zoneinfo import ZoneInfo

import pytest

from los import monitoring
from los.clock import INSTITUTION_ZONE
from los.deadlines.engine import deadlines_of
from los.errors import ControlError
from los.rules import determinations
from los.rules.engine import run_rules
from los.services.disclosures import request_monitoring_information, send_appraisal_rights_notice
from los.services.facts import record_facts
from los.workflow.events import record_event

pytestmark = pytest.mark.spec("AT-07")

APPLICATION = "s03-app"
CREDIT_REQUEST = "s03-cr-farm"
COLLATERAL = "s03-col-farm"
LINK = "s03-cl-1"
ALLOCATION = "s03-pa-1"
OFFICER = "u-officer"


def _run_rules(rt) -> None:
    run_rules(rt, APPLICATION, by=OFFICER)


def _record_application_received(rt) -> None:
    """Record EV-01 at the time that the seed gives in `application.received_at`."""
    received_at = rt.store.get("application", APPLICATION, "received_at").value
    record_event(rt, APPLICATION, "EV-01", by=OFFICER, occurred_at=received_at, payload={"channel": "in_person"})


def _dl13_rows(rt):
    return [row for row in deadlines_of(rt, APPLICATION) if row.deadline_rule_id == "DL-13" and row.cls == "M"]


def test_appraisal_copy_rule_applies(seeded_rt):
    _run_rules(seeded_rt)

    # The Given: a first lien on collateral that holds a dwelling (the farmhouse).
    assert seeded_rt.store.get("collateral_link", LINK, "lien_position").value == 1
    assert determinations.effective_outcome(seeded_rt.conn, "AR-02", COLLATERAL) == "dwelling"
    assert determinations.effective_outcome(seeded_rt.conn, "AR-01", CREDIT_REQUEST) == "agricultural"

    # The Then: the appraisal-copy rule applies, whatever the loan purpose.
    assert determinations.effective_outcome(seeded_rt.conn, "AR-07", CREDIT_REQUEST) == "applies"
    ar07 = determinations.current(seeded_rt.conn, "AR-07", CREDIT_REQUEST)
    assert ar07 is not None
    assert ar07.details.get("appraisal_copies_required") is True


def test_n03_due_on_the_third_business_day(seeded_rt):
    _run_rules(seeded_rt)
    _record_application_received(seeded_rt)

    rows = _dl13_rows(seeded_rt)
    assert len(rows) == 1
    # EV-01 is on Wednesday 2027-02-24. The calendar of DL-13 is REG-B (CAL-3): the stricter of BD-G
    # (Thu 25, Fri 26, Mon 1) and BD-P (Thu 25, Fri 26, Sat 27). The stricter date is Saturday 2027-02-27.
    assert rows[0].due_at == date(2027, 2, 27)
    assert rows[0].status == "open"


def test_n03_sent_meets_dl13(seeded_rt):
    _run_rules(seeded_rt)
    _record_application_received(seeded_rt)

    sent_at = datetime(2027, 2, 25, 10, 0, tzinfo=ZoneInfo(INSTITUTION_ZONE))
    ids = send_appraisal_rights_notice(seeded_rt, APPLICATION, by=OFFICER, method="in_person", sent_at=sent_at)

    assert len(ids) == 1
    rows = _dl13_rows(seeded_rt)
    assert len(rows) == 1
    assert rows[0].status == "met"


def test_monitoring_information_is_not_requested(seeded_rt):
    _run_rules(seeded_rt)

    ar07 = determinations.current(seeded_rt.conn, "AR-07", CREDIT_REQUEST)
    assert ar07 is not None
    assert ar07.details.get("monitoring_information_required", False) is False
    assert monitoring.should_request(seeded_rt, APPLICATION).requested is False
    with pytest.raises(ControlError):
        request_monitoring_information(seeded_rt, APPLICATION, by=OFFICER, method="in_person")


def test_monitoring_information_is_requested_when_the_credit_buys_the_dwelling(seeded_rt):
    # The "unless" case: the proceeds now buy the farmhouse, which the applicant occupies as a principal residence.
    record_facts(
        seeded_rt,
        "purpose_allocation",
        ALLOCATION,
        {"use_of_proceeds": "purchase_dwelling", "purpose_class": "personal_family_household"},
        by=OFFICER,
        source="staff_observed",
        change_reason="AT-07: the credit is primarily to purchase the dwelling",
    )
    _run_rules(seeded_rt)

    ar07 = determinations.current(seeded_rt.conn, "AR-07", CREDIT_REQUEST)
    assert ar07 is not None
    assert ar07.details.get("appraisal_copies_required") is True
    assert ar07.details.get("monitoring_information_required") is True
    assert monitoring.should_request(seeded_rt, APPLICATION).requested is True
