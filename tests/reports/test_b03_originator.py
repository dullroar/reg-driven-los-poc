"""Controlled field 95 projection cases, separate from the typed API tests.

Use the catalog table directly to exercise corrupt and ambiguous stored evidence.
The numeric identifiers are fictional and do not attest to registry assignment.
"""

import json

import pytest

from los.reports import hmda
from los.workflow.gates.g08 import lock_quarter
from tests.reports.test_reports import APP, COMPLIANCE, CR, QUARTER, _fact, _row, hrt  # noqa: F401


@pytest.fixture
def originator_evidence(hrt):  # noqa: F811
    def add(key, *, person, identifier=None, start="2027-01-01", end=None, primary=True, no_id_required=None):
        _row(hrt, "mortgage_originator_involvement", key, credit_request_id=CR)
        _fact(hrt, "mortgage_originator_involvement", key, "originator_user_id", person)
        if identifier is not None:
            _fact(hrt, "mortgage_originator_involvement", key, "nmlsr_identifier", identifier)
        basis = {
            "source": "fictional documented origination record",
            "effective_from": start,
            "effective_to": end,
            "primary_responsibility": primary,
            "primary_selection_source": "Fictional written selection",
            "written_policy_source": "Fictional policy",
            "identifier_source": "Fictional identifier assignment document",
            "acted_as_mlo": True,
            "assessed_on": "2027-02-15",
            "identifier_not_assigned": no_id_required,
            "identifier_not_required": no_id_required,
        }
        _fact(hrt, "mortgage_originator_involvement", key, "reporting_basis", basis)

    return add


def build(runtime):
    return hmda.build_quarter(runtime, QUARTER, by="u-compliance", user_roles=COMPLIANCE)[0]


def test_originator_fig95_uses_documented_person_not_current_assignment(hrt, originator_evidence):  # noqa: F811
    originator_evidence("INV1", person="u-officer", identifier="123456")
    _fact(hrt, "application", APP, "assigned_officer_user_id", "u-officer2")
    row = build(hrt)
    assert row["fig_values"]["95"] == ["123456", ""]
    lineage = json.loads(
        hrt.conn.execute(
            "SELECT sources FROM hmda_register_lineage WHERE credit_request_id=? AND quarter=?", (CR, QUARTER)
        ).fetchone()[0]
    )
    assert any(ref.get("name") == "nmlsr_identifier" and ref.get("kind") == "fact" for ref in lineage["fig:95"])


def test_originator_primary_on_action_date_not_later_primary(hrt, originator_evidence):  # noqa: F811
    originator_evidence("INV1", person="u-officer", identifier="123456", end="2027-02-15")
    originator_evidence("INV2", person="u-officer2", identifier="234567", start="2027-02-16")
    assert build(hrt)["fig_values"]["95"] == ["123456", ""]


def test_originator_ambiguous_primary_requires_review(hrt, originator_evidence):  # noqa: F811
    originator_evidence("INV1", person="u-officer", identifier="123456")
    originator_evidence("INV2", person="u-officer2", identifier="234567")
    value, reason = build(hrt)["fig_values"].get("95", ["", "Evidence not recorded"])
    assert value == "" and reason


@pytest.mark.parametrize("proof,expected", [(None, ""), (False, ""), (True, "NA")])
def test_originator_na_needs_both_absence_and_no_requirement(hrt, originator_evidence, proof, expected):  # noqa: F811
    originator_evidence("INV1", person="u-officer", no_id_required=proof)
    value, reason = build(hrt)["fig_values"].get("95", ["", "Evidence not recorded"])
    assert value == expected
    assert bool(reason) is (expected == "")


def test_originator_locked_value_and_lineage_survive_new_evidence(hrt, originator_evidence):  # noqa: F811
    originator_evidence("INV1", person="u-officer", identifier="123456")
    assert build(hrt)["fig_values"]["95"] == ["123456", ""]
    lock_quarter(hrt, QUARTER, by="u-compliance")
    before = hrt.conn.execute(
        'SELECT r."row", l.sources FROM hmda_register_row r JOIN hmda_register_lineage l '
        "ON r.credit_request_id=l.credit_request_id AND r.quarter=l.quarter "
        "WHERE r.credit_request_id=? AND r.quarter=?",
        (CR, QUARTER),
    ).fetchone()
    before = tuple(before)
    _fact(hrt, "mortgage_originator_involvement", "INV1", "nmlsr_identifier", "234567")
    _fact(hrt, "application", APP, "assigned_officer_user_id", "u-officer2")
    after = hrt.conn.execute(
        'SELECT r."row", l.sources FROM hmda_register_row r JOIN hmda_register_lineage l '
        "ON r.credit_request_id=l.credit_request_id AND r.quarter=l.quarter "
        "WHERE r.credit_request_id=? AND r.quarter=?",
        (CR, QUARTER),
    ).fetchone()
    assert tuple(after) == before
    assert json.loads(after[0])["fig_values"]["95"] == ["123456", ""]


def test_originator_assigned_identifier_wins_even_if_not_required(hrt, originator_evidence):  # noqa: F811
    originator_evidence("INV1", person="u-officer", identifier="123456")
    basis = hrt.store.get("mortgage_originator_involvement", "INV1", "reporting_basis").value
    _fact(hrt, "mortgage_originator_involvement", "INV1", "reporting_basis", {**basis, "identifier_not_required": True})
    assert build(hrt)["fig_values"]["95"] == ["123456", ""]


@pytest.mark.parametrize(
    "key,value",
    [
        ("source", " "),
        ("acted_as_mlo", False),
        ("assessed_on", "bad-date"),
        ("effective_from", "bad-date"),
        ("identifier_not_assigned", False),
        ("identifier_not_required", False),
    ],
)
def test_originator_incomplete_or_late_basis_cannot_prove_na(hrt, originator_evidence, key, value):  # noqa: F811
    originator_evidence("INV1", person="u-officer", no_id_required=True)
    old = hrt.store.get("mortgage_originator_involvement", "INV1", "reporting_basis").value
    _fact(hrt, "mortgage_originator_involvement", "INV1", "reporting_basis", {**old, key: value})
    cell = build(hrt)["fig_values"].get("95", ["", "Missing evidence"])
    assert cell[0] == "" and cell[1]


def test_originator_two_active_one_primary_requires_documented_selection(hrt, originator_evidence):  # noqa: F811
    originator_evidence("INV1", person="u-officer", identifier="123456")
    originator_evidence("INV2", person="u-officer2", identifier="234567", primary=False)
    assert build(hrt)["fig_values"]["95"] == ["123456", ""]
    old = hrt.store.get("mortgage_originator_involvement", "INV1", "reporting_basis").value
    _fact(hrt, "mortgage_originator_involvement", "INV1", "reporting_basis", {**old, "primary_selection_source": ""})
    cell = build(hrt)["fig_values"]["95"]
    assert cell[0] == "" and cell[1]


def test_originator_historical_review_can_follow_action_date(hrt, originator_evidence):  # noqa: F811
    originator_evidence("INV1", person="u-officer", identifier="123456")
    old = hrt.store.get("mortgage_originator_involvement", "INV1", "reporting_basis").value
    _fact(hrt, "mortgage_originator_involvement", "INV1", "reporting_basis", {**old, "assessed_on": "2027-03-01"})
    assert build(hrt)["fig_values"]["95"] == ["123456", ""]


@pytest.mark.parametrize("identifier", ["NA", "Exempt", "0", "00123", " 123", "123 ", "+123", "１２３", "1234567890"])
def test_originator_report_rejects_invalid_stored_identifier(hrt, originator_evidence, identifier):  # noqa: F811
    originator_evidence("INV1", person="u-officer", identifier=identifier)
    cell = build(hrt)["fig_values"]["95"]
    assert cell[0] == "" and cell[1]


def test_originator_report_rejects_identifier_that_is_claimed_unassigned(hrt, originator_evidence):  # noqa: F811
    originator_evidence("INV1", person="u-officer", identifier="123456", no_id_required=True)
    cell = build(hrt)["fig_values"]["95"]
    assert cell[0] == "" and cell[1]
