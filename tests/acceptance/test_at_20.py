"""Acceptance test AT-20: a changed fact runs the rules again (F-4).

Specification Part II section 11, AT-20:

- Given: A purpose allocation is edited after AR-03 returned "exempt" so that consumer use is now primary
- When: F-4 fires
- Then: AR-03 re-evaluates to "covered"; TRID, HPML and EIR determinations re-run; tasks raised; if EV-03 already
  occurred, DL-01 is computed from the original EV-03 time and shown as at risk or missed

Scenario: `data/seed/s03-farm-real-estate` (an individual farmer buys a farm with a farmhouse; the purpose is
agricultural, so AR-03 is exempt). The seed holds no event, so the test records the six TRID elements first.
EV-03 occurs on Monday 2027-03-01. DL-01 is 3 BD-G after it: Thursday 2027-03-04.
"""

from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from los.clock import INSTITUTION_ZONE
from los.deadlines.engine import Deadline, deadlines_of
from los.rules import determinations
from los.rules.engine import install_listener, run_rules
from los.runtime import Runtime
from los.services.daily import run_daily
from los.services.facts import create_row, record_facts
from los.services.purpose_analysis import record_analysis
from los.workflow.events import TRID_ELEMENTS, Event, events_of, first_event, record_trid_element
from los.workflow.tasks import tasks_of

pytestmark = pytest.mark.spec("AT-20")

ZONE = ZoneInfo(INSTITUTION_ZONE)
APPLICATION = "s03-app"
CREDIT_REQUEST = "s03-cr-farm"
ALLOCATION = "s03-pa-1"
OFFICER = "u-officer"
EXEMPT = "exempt_business_or_agricultural_purpose"
EV03_AT = datetime(2027, 3, 1, 9, 0, tzinfo=ZONE)
DL01_DUE = date(2027, 3, 4)
CHANGE_AFTER_DUE = datetime(2027, 3, 5, 10, 0, tzinfo=ZONE)
CHANGE_BEFORE_DUE = datetime(2027, 3, 3, 10, 0, tzinfo=ZONE)
DUE_DAY_MORNING = datetime(2027, 3, 4, 8, 0, tzinfo=ZONE)
RE_EVALUATED = ("AR-04", "AR-05", "AR-09")
CHANGED_FACT = f"purpose_allocation:{ALLOCATION}:purpose_class"


def _given(rt: Runtime) -> Event:
    """Set up the Given: AR-03 is exempt, and the six TRID elements (so EV-03) are on the log. Return EV-03."""
    # The test runtime does not run the start-up hooks, so add the F-4 listener here (it is idempotent).
    install_listener(rt)
    run_rules(rt, APPLICATION, by=OFFICER)
    assert determinations.effective_outcome(rt.conn, "AR-03", CREDIT_REQUEST) == EXEMPT
    count = len(TRID_ELEMENTS)
    for index, element in enumerate(TRID_ELEMENTS):
        at = EV03_AT - timedelta(minutes=count - 1 - index)
        record_trid_element(rt, APPLICATION, element, by=OFFICER, occurred_at=at)
    event = first_event(rt, APPLICATION, "EV-03")
    assert event is not None
    assert event.occurred_at == EV03_AT
    return event


def _make_consumer_primary(rt: Runtime, at: datetime) -> None:
    """The When: edit the purpose allocation so that the consumer class is primary. F-4 fires on the change."""
    rt.clock.set(at)
    record_facts(
        rt,
        "purpose_allocation",
        ALLOCATION,
        {"purpose_class": "personal_family_household"},
        by=OFFICER,
        source="applicant_stated",
        change_reason="The applicant will use the proceeds mainly for the family home.",
    )


def _dl01(rt: Runtime) -> Deadline:
    rows = [d for d in deadlines_of(rt, APPLICATION) if d.deadline_rule_id == "DL-01" and d.cls == "M"]
    assert len(rows) == 1
    return rows[0]


def test_change_runs_ar03_trid_hpml_and_eir_again_and_raises_tasks(seeded_rt: Runtime) -> None:
    _given(seeded_rt)
    conn = seeded_rt.conn
    before = {rule_id: determinations.current(conn, rule_id, CREDIT_REQUEST) for rule_id in RE_EVALUATED}
    assert all(found is not None for found in before.values())
    assert determinations.effective_outcome(conn, "AR-04", CREDIT_REQUEST) != "covered"
    assert determinations.effective_outcome(conn, "AR-09", CREDIT_REQUEST) == "required"
    tasks_before = {task.task_id for task in tasks_of(seeded_rt, APPLICATION)}

    _make_consumer_primary(seeded_rt, CHANGE_AFTER_DUE)

    changed = [e for e in events_of(seeded_rt, APPLICATION, "EV-19") if e.payload.get("fact") == CHANGED_FACT]
    assert changed
    assert changed[0].occurred_at == CHANGE_AFTER_DUE

    assert determinations.effective_outcome(conn, "AR-01", CREDIT_REQUEST) == "consumer"
    assert determinations.effective_outcome(conn, "AR-03", CREDIT_REQUEST) == "covered"
    assert determinations.effective_outcome(conn, "AR-04", CREDIT_REQUEST) == "covered"
    assert determinations.effective_outcome(conn, "AR-09", CREDIT_REQUEST) == "not_required"
    for rule_id in RE_EVALUATED:
        after = determinations.current(conn, rule_id, CREDIT_REQUEST)
        old = before[rule_id]
        assert after is not None and old is not None
        assert after.determination_id != old.determination_id
        assert datetime.fromisoformat(after.evaluated_at) == CHANGE_AFTER_DUE

    raised = [task for task in tasks_of(seeded_rt, APPLICATION) if task.task_id not in tasks_before]
    assert raised
    assert all(task.created_at == CHANGE_AFTER_DUE for task in raised)


def _record_analysis(rt: Runtime, conclusion: str, reasons: str) -> None:
    record_analysis(rt, CREDIT_REQUEST, by=OFFICER, conclusion=conclusion, reasons=reasons)


def _set_amount(rt: Runtime, allocation_id: str, amount: str) -> None:
    record_facts(
        rt,
        "purpose_allocation",
        allocation_id,
        {"amount": amount},
        by=OFFICER,
        source="applicant_stated",
        change_reason="The applicant changed the use of the funds.",
    )


def _outcomes(rt: Runtime) -> tuple[str | None, str | None]:
    return tuple(determinations.effective_outcome(rt.conn, rule_id, CREDIT_REQUEST) for rule_id in ("AR-01", "AR-03"))


def test_a_stale_purpose_analysis_requires_review_even_for_a_single_consumer_purpose(seeded_rt: Runtime) -> None:
    _given(seeded_rt)
    _record_analysis(seeded_rt, "agricultural", "The proceeds buy a farm.")

    _make_consumer_primary(seeded_rt, CHANGE_AFTER_DUE)

    assert _outcomes(seeded_rt) == ("indeterminate", "indeterminate")
    _record_analysis(seeded_rt, "consumer", "The changed use is to meet the household's needs, not fund the farm.")
    assert _outcomes(seeded_rt) == ("consumer", "covered")


@pytest.mark.spec("AT-28")
def test_an_analysis_on_file_goes_stale_when_the_mixed_allocation_changes(seeded_rt: Runtime) -> None:
    """The sequence of system test case EC-15 (finding SYS-D04)."""
    ev03 = _given(seeded_rt)
    family = create_row(seeded_rt, "purpose_allocation", by=OFFICER, parents={"credit_request_id": CREDIT_REQUEST})
    record_facts(
        seeded_rt,
        "purpose_allocation",
        family,
        {"use_of_proceeds": "family_living", "purpose_class": "personal_family_household", "amount": "50000.00"},
        by=OFFICER,
        source="applicant_stated",
    )
    _set_amount(seeded_rt, ALLOCATION, "70000.00")
    run_rules(seeded_rt, APPLICATION, by=OFFICER)
    assert _outcomes(seeded_rt)[0] == "indeterminate"
    _record_analysis(seeded_rt, "agricultural", "Most of the proceeds are for the farm.")
    assert _outcomes(seeded_rt) == ("agricultural", EXEMPT)
    tasks_before = {task.task_id for task in tasks_of(seeded_rt, APPLICATION)}

    _set_amount(seeded_rt, ALLOCATION, "30000.00")
    _set_amount(seeded_rt, family, "90000.00")

    determination = determinations.current(seeded_rt.conn, "AR-01", CREDIT_REQUEST)
    assert determination is not None
    assert determination.outcome == "indeterminate"
    assert determination.missing_facts == (f"credit_request:{CREDIT_REQUEST}:primary_purpose_analysis",)
    assert _outcomes(seeded_rt) == ("indeterminate", "indeterminate")
    raised = [task for task in tasks_of(seeded_rt, APPLICATION) if task.task_id not in tasks_before]
    (review,) = [task for task in raised if task.ref == f"AR-01:{CREDIT_REQUEST}"]
    assert review.kind == "review_purpose_analysis"

    _record_analysis(seeded_rt, "personal_family_household", "Most of the proceeds now pay family living costs.")

    assert _outcomes(seeded_rt) == ("consumer", "covered")
    assert _dl01(seeded_rt).trigger_event_id == ev03.event_id
    assert all(task.task_id != review.task_id for task in tasks_of(seeded_rt, APPLICATION))


def test_dl01_from_original_ev03_is_missed(seeded_rt: Runtime) -> None:
    ev03 = _given(seeded_rt)

    _make_consumer_primary(seeded_rt, CHANGE_AFTER_DUE)

    row = _dl01(seeded_rt)
    assert row.trigger_event_id == ev03.event_id
    assert row.due_at == DL01_DUE
    assert row.status == "open"

    summary = run_daily(seeded_rt)

    assert summary.today == date(2027, 3, 5)
    assert summary.missed >= 1
    row = _dl01(seeded_rt)
    assert row.due_at == DL01_DUE
    assert row.status == "missed"


def test_dl01_from_original_ev03_is_at_risk(seeded_rt: Runtime) -> None:
    ev03 = _given(seeded_rt)

    _make_consumer_primary(seeded_rt, CHANGE_BEFORE_DUE)

    row = _dl01(seeded_rt)
    assert row.trigger_event_id == ev03.event_id
    assert row.due_at == DL01_DUE
    assert row.status == "open"

    # On the due day the Loan Estimate is not sent: the daily job escalates the open deadline.
    seeded_rt.clock.set(DUE_DAY_MORNING)
    run_daily(seeded_rt)

    row = _dl01(seeded_rt)
    assert row.status == "open"
    escalations = [
        task
        for task in tasks_of(seeded_rt, APPLICATION)
        if task.kind == "deadline_escalation" and task.spec_id == "DL-01" and task.ref == str(row.deadline_id)
    ]
    assert len(escalations) == 1
