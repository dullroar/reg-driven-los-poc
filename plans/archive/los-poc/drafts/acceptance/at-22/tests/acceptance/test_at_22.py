"""Acceptance test AT-22: monitoring information is restricted (specification Part II section 11, MI-2, 127).

Given: "An underwriter opens the decision screen"
When: "The application has monitoring information"
Then: "None of it is visible or retrievable; the access attempt by a non-compliance role is logged"

The scenario is `s01-rural-home`: a consumer loan to buy a principal dwelling with a first lien. AR-07 and AR-08
request monitoring information for it (MI-1). A compliance user records the information. Then the underwriter
reads the data of the decision screen, tries the fact store and tries the restricted store.

No screen module and no operation for the decision screen are in the code of this step. The helper
`_decision_screen_data` joins the reads that a decision screen shows: the facts of the application, its parties,
credit requests and collaterals, the current determinations and the underwriting records.
"""

import json
from dataclasses import asdict
from typing import Any

import pytest

from los import monitoring
from los.errors import RestrictedError
from los.rules import determinations
from los.rules.base import RULES
from los.rules.engine import run_rules, subjects
from los.runtime import Runtime
from los.services import underwriting
from los.services.facts import fact_history

pytestmark = pytest.mark.spec("AT-22")

APPLICATION_ID = "s01-app-1"
PARTY_ID = "s01-party-1"
COMPLIANCE_USER = "u-comp"
COMPLIANCE_ROLES = ("compliance",)
UNDERWRITER = "u-uw1"
UNDERWRITER_ROLES = ("underwriter",)
OFFICER = "u-officer"
RECORDED_SEX = "female"
MONITORING_ENTITY = "monitoring_information"


def _record_monitoring(rt: Runtime) -> str:
    """Run the rules, record the monitoring information as compliance, and return the ID of its row."""
    run_rules(rt, APPLICATION_ID, by=OFFICER)
    request = monitoring.should_request(rt, APPLICATION_ID)
    assert request.requested, request.basis
    monitoring.record(
        rt, APPLICATION_ID, PARTY_ID, {"sex": RECORDED_SEX}, by=COMPLIANCE_USER, user_roles=COMPLIANCE_ROLES
    )
    # The compliance role can read the data, so the application has monitoring information (the When).
    stored = monitoring.read(rt, APPLICATION_ID, PARTY_ID, by=COMPLIANCE_USER, user_roles=COMPLIANCE_ROLES)
    assert stored["sex"] == RECORDED_SEX
    row = rt.conn.execute(
        f"SELECT id FROM {MONITORING_ENTITY} WHERE application_id = ? AND party_id = ?", (APPLICATION_ID, PARTY_ID)
    ).fetchone()
    assert row is not None
    return str(row["id"])


def _facts(rt: Runtime, entity: str, entity_id: str) -> dict[str, Any]:
    return {name: fact.value for name, fact in rt.store.current(entity, entity_id).items()}


def _decision_screen_data(rt: Runtime, application_id: str) -> dict[str, Any]:
    """The data that a decision screen shows, read through the public read functions of the product."""
    party_ids = [
        row["party_id"]
        for row in rt.conn.execute(
            "SELECT party_id FROM application_party WHERE application_id = ? ORDER BY id", (application_id,)
        ).fetchall()
    ]
    found_determinations = []
    for rule_id, info in RULES.items():
        for subject_id in subjects(rt, application_id, info.subject):
            current = determinations.current(rt.conn, rule_id, subject_id)
            if current is not None:
                found_determinations.append(asdict(current))
    return {
        "application": _facts(rt, "application", application_id),
        "parties": {party_id: _facts(rt, "party", party_id) for party_id in party_ids},
        "credit_requests": {
            request_id: _facts(rt, "credit_request", request_id)
            for request_id in subjects(rt, application_id, "credit_request")
        },
        "collateral": {
            collateral_id: _facts(rt, "collateral", collateral_id)
            for collateral_id in subjects(rt, application_id, "collateral")
        },
        "determinations": found_determinations,
        "underwriting": underwriting.get(rt, application_id),
    }


def test_decision_screen_data_shows_no_monitoring_information(seeded_rt: Runtime) -> None:
    """None of it is visible: the data of the decision screen holds no monitoring value."""
    row_id = _record_monitoring(seeded_rt)

    data = _decision_screen_data(seeded_rt, APPLICATION_ID)
    text = json.dumps(data, sort_keys=True, default=str)

    assert data["determinations"], "the screen data must hold the determinations"
    assert RECORDED_SEX not in text
    assert row_id not in text
    for facts in [data["application"], *data["parties"].values(), *data["credit_requests"].values()]:
        assert "sex" not in facts


def test_monitoring_information_is_not_retrievable_through_the_fact_store(seeded_rt: Runtime) -> None:
    """None of it is retrievable: the fact store and the fact history refuse the restricted entity."""
    row_id = _record_monitoring(seeded_rt)

    with pytest.raises(RestrictedError):
        seeded_rt.store.current(MONITORING_ENTITY, row_id)
    with pytest.raises(RestrictedError):
        seeded_rt.store.get(MONITORING_ENTITY, row_id, "sex")
    with pytest.raises(RestrictedError):
        fact_history(seeded_rt, MONITORING_ENTITY, row_id, "sex")


def test_access_attempt_by_underwriter_is_refused_and_logged(seeded_rt: Runtime) -> None:
    """The access attempt by a non-compliance role is logged, and the read gives no data."""
    _record_monitoring(seeded_rt)
    before = len(monitoring.access_log_of(seeded_rt, APPLICATION_ID))

    with pytest.raises(RestrictedError):
        monitoring.read(seeded_rt, APPLICATION_ID, PARTY_ID, by=UNDERWRITER, user_roles=UNDERWRITER_ROLES)

    log = monitoring.access_log_of(seeded_rt, APPLICATION_ID)
    assert len(log) == before + 1
    row = log[-1]
    assert row.user_id == UNDERWRITER
    assert row.roles == UNDERWRITER_ROLES
    assert row.action == "read"
    assert row.entity == MONITORING_ENTITY
    assert row.application_id == APPLICATION_ID
    assert row.party_id == PARTY_ID
    assert row.allowed is False
