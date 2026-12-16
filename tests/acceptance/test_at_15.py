"""AT-15: flood insurance for a designated loan (specification Part II section 11).

Given: "Building in an SFHA; community participates; loan $400,000; NFIP maximum for the property type from the
parameter table"

When: "AR-16 runs"

Then: "Designated loan; coverage at least the lesser of $400,000 and the NFIP maximum; G-05 blocked until the
policy and N-06 receipt are on file"

The scenario is `data/seed/s06-flood-home`. The seed holds facts and no events, so the test runs the rules for the
application (the When). The rule run records `determinations_changed`, and the deadline engine then opens the
condition rows DL-27 (notice of special flood hazards) and DL-28 (flood insurance in force). Gate G-05 reads them.
"""

from datetime import date
from decimal import Decimal

import pytest

import los.workflow.gates.g05_g07  # noqa: F401  (registers the gates G-05 to G-07)
from los.db.connection import transaction
from los.deadlines.conditions import condition_state
from los.deadlines.engine import sync
from los.deadlines.flood_sibling_evidence import ready_insurance_duties, record_insurance
from los.rules import determinations
from los.rules.engine import install_listener, run_rules
from los.services.disclosures import record_flood_notice_receipt, send_flood_escrow_notice, send_flood_notice
from los.services.facts import create_row, record_facts
from los.workflow.events import record_event
from los.workflow.gates import check

pytestmark = pytest.mark.spec("AT-15")

APPLICATION_ID = "s06-app-1"
CREDIT_REQUEST_ID = "s06-cr-1"
COLLATERAL_ID = "s06-col-1"
LINK_ID = "s06-cl-1"
FLOOD_DETERMINATION_ID = "s06-fd-1"
LOAN_AMOUNT = Decimal("400000.00")
LOAN_DATE = date(2027, 3, 1)
NFIP_PARAMETER = "nfip_limit.2027.residential_1_4_building"
FLOOD_CONDITIONS = ("DL-27", "DL-28")
POLICY_EVENT = "flood_insurance_in_force"


def _run_ar16(rt) -> None:
    """Do the When: run the rules of the application, as the services do after a change of facts."""
    run_rules(rt, APPLICATION_ID, by="u-officer")


def _nfip_maximum(rt) -> Decimal:
    """The NFIP maximum for a 1 to 4 family residential building, from the annual parameter table."""
    found = rt.params.get(NFIP_PARAMETER, LOAN_DATE)
    assert found is not None, f"the parameter {NFIP_PARAMETER} is not loaded"
    return Decimal(found[0])


def _lesser(rt) -> Decimal:
    return min(LOAN_AMOUNT, _nfip_maximum(rt))


def _record_policy(rt, coverage: Decimal | None = None) -> None:
    """Put the policy on record and record exact duty evidence if the policy qualifies."""
    with transaction(rt.conn):
        policy_id = create_row(rt, "insurance_policy", by="u-closer", parents={"collateral_id": COLLATERAL_ID})
        record_facts(
            rt,
            "insurance_policy",
            policy_id,
            {
                "policy_kind": "nfip",
                "coverage_type": "flood",
                "building_coverage": _lesser(rt) if coverage is None else coverage,
                "building_allocations": {"s06-building-1": str(_lesser(rt) if coverage is None else coverage)},
                "effective_date": LOAN_DATE,
                "expiry_date": date(2028, 3, 1),
            },
            by="u-closer",
            source="document",
        )
    sync(rt, APPLICATION_ID)
    ready = ready_insurance_duties(rt, APPLICATION_ID)
    if ready:
        for duty in ready:
            record_insurance(rt, APPLICATION_ID, duty["deadline_id"], by="u-closer", note="Policy on file")
    else:
        # Keep the earlier generic act to exercise the insufficient-policy path.
        record_event(rt, APPLICATION_ID, POLICY_EVENT, by="u-closer", payload={"insurance_policy_id": policy_id})


def _record_notice_receipt(rt) -> None:
    """Send N-06 by mail and record that the borrower received it two days later (meets DL-27)."""
    send_flood_notice(rt, APPLICATION_ID, by="u-officer", method="us_mail", credit_request_id=CREDIT_REQUEST_ID)
    rt.clock.advance(days=2)
    record_flood_notice_receipt(rt, APPLICATION_ID, rt.clock.now(), by="u-officer")


def _flood_blockers(rt) -> tuple[bool, set[str]]:
    """Run G-05. Return whether it passed and the codes of the flood blockers (DL-27, DL-28)."""
    result = check(rt, "G-05", APPLICATION_ID)
    return result.passed, {b.code for b in result.blockers if b.spec_id in FLOOD_CONDITIONS}


def _escrow_fact(rt):
    found = rt.store.get("flood_determination", FLOOD_DETERMINATION_ID, "escrow_required")
    return None if found is None else found.value


def _dl29(rt) -> str:
    return condition_state(rt, APPLICATION_ID, "DL-29")


@pytest.mark.spec("AR-16", "164")
def test_the_rule_run_records_the_escrow_result_once(seeded_rt) -> None:
    _run_ar16(seeded_rt)
    _run_ar16(seeded_rt)
    history = seeded_rt.store.history("flood_determination", FLOOD_DETERMINATION_ID, "escrow_required")
    assert [(f.value, f.source, f.verification_status) for f in history] == [(True, "system_derived", "derived")]


@pytest.mark.spec("N-07", "DL-29")
def test_n07_goes_out_and_meets_dl29(seeded_rt) -> None:
    _run_ar16(seeded_rt)
    assert _dl29(seeded_rt) != "met"
    # The seed has no address and the notice prints the property from the state and county.
    send_flood_escrow_notice(
        seeded_rt, APPLICATION_ID, by="u-officer", method="us_mail", credit_request_id=CREDIT_REQUEST_ID
    )
    assert _dl29(seeded_rt) == "met"
    assert "DL-29_NOT_MET" not in {b.code for b in check(seeded_rt, "G-05", APPLICATION_ID).blockers}


@pytest.mark.spec("AR-16", "164")
def test_an_escrow_exception_records_false(seeded_rt) -> None:
    _run_ar16(seeded_rt)
    install_listener(seeded_rt)
    seeded_rt.store.set(
        "purpose_allocation",
        "s06-pa-1",
        "purpose_class",
        "agricultural",
        source="document",
        collected_by="u-officer",
        change_reason="corrected",
    )
    _run_ar16(seeded_rt)
    assert determinations.effective_outcome(seeded_rt.conn, "AR-16", LINK_ID) == "designated_loan"
    assert _escrow_fact(seeded_rt) is False


@pytest.mark.parametrize(("in_sfha", "expected"), [("N", False), ("Unknown", "Unknown")])
@pytest.mark.spec("AR-16", "DT-1")
def test_the_fact_follows_a_changed_result(seeded_rt, in_sfha: str, expected) -> None:
    _run_ar16(seeded_rt)
    seeded_rt.store.set(
        "flood_determination",
        FLOOD_DETERMINATION_ID,
        "in_sfha",
        in_sfha,
        source="document",
        collected_by="u-officer",
        change_reason="new map",
    )
    _run_ar16(seeded_rt)
    assert _escrow_fact(seeded_rt) == expected


def test_given_facts_are_on_file(seeded_rt) -> None:
    store = seeded_rt.store
    assert store.get("credit_request", CREDIT_REQUEST_ID, "requested_amount").value == LOAN_AMOUNT
    assert store.get("collateral", COLLATERAL_ID, "has_structure").value == "Y"
    assert store.get("flood_determination", FLOOD_DETERMINATION_ID, "in_sfha").value == "Y"
    assert store.get("flood_determination", FLOOD_DETERMINATION_ID, "community_participates").value == "Y"
    assert _nfip_maximum(seeded_rt) > Decimal("0.00")


def test_ar16_gives_designated_loan(seeded_rt) -> None:
    _run_ar16(seeded_rt)
    assert determinations.effective_outcome(seeded_rt.conn, "AR-16", LINK_ID) == "designated_loan"


def test_required_coverage_is_the_lesser_of_loan_and_nfip_maximum(seeded_rt) -> None:
    _run_ar16(seeded_rt)
    current = determinations.current(seeded_rt.conn, "AR-16", LINK_ID)
    assert current is not None
    required = Decimal(str(current.details["required_coverage"]))
    assert required == min(LOAN_AMOUNT, _nfip_maximum(seeded_rt))
    assert required <= LOAN_AMOUNT


@pytest.mark.parametrize(
    ("policy", "receipt", "expected"),
    [
        (False, False, {"DL-27_NOT_MET", "DL-28_NOT_MET"}),
        (True, False, {"DL-27_NOT_MET"}),
        (False, True, {"DL-28_NOT_MET"}),
        (True, True, set()),
    ],
    ids=["nothing_on_file", "policy_only", "receipt_only", "policy_and_receipt"],
)
def test_g05_blocked_until_policy_and_n06_receipt(seeded_rt, policy: bool, receipt: bool, expected: set[str]) -> None:
    _run_ar16(seeded_rt)
    if policy:
        _record_policy(seeded_rt)
    if receipt:
        _record_notice_receipt(seeded_rt)
    passed, codes = _flood_blockers(seeded_rt)
    assert codes == expected
    if expected:
        assert passed is False


@pytest.mark.parametrize(
    ("coverage", "short"),
    [(Decimal("150000.00"), True), (None, False)],
    ids=["under_insured", "required_amount"],
)
@pytest.mark.spec("AT-15", "AR-16", "G-05")
def test_g05_compares_the_policy_amount_with_the_required_coverage(seeded_rt, coverage, short: bool) -> None:
    _run_ar16(seeded_rt)
    _record_policy(seeded_rt, coverage)
    assert condition_state(seeded_rt, APPLICATION_ID, "DL-28") == ("open" if short else "met")
    codes = {b.code for b in check(seeded_rt, "G-05", APPLICATION_ID).blockers}
    assert ("G05_FLOOD_COVERAGE_SHORT" in codes) is short
