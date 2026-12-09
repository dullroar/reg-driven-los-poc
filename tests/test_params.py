"""Tests of the parameters: effective dates, versions, annual tables and dual approval (IC-7)."""

import json
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from los.db.loader import load_seed
from los.errors import ControlError
from los.params import Params, load_parameters
from tests.conftest import REFERENCE_DIR

REPOSITORY_SEED_DIR = Path(__file__).resolve().parents[1] / "data" / "seed"

pytestmark = pytest.mark.spec("IC-7")


@pytest.fixture
def params(conn, clock):
    load_parameters(conn, REFERENCE_DIR)
    return Params(conn, clock)


def test_value_in_effect_on_a_date(params):
    value, version = params.get("prompt_decision_notice_days", date(2027, 3, 1))
    assert value == 30
    assert isinstance(version, int)
    assert params.get("prompt_decision_notice_days", date(2025, 12, 31)) is None
    assert params.get("no_such_parameter", date(2027, 3, 1)) is None


@pytest.mark.spec("N-01")
def test_the_reference_data_has_the_institution_address(params):
    value, _ = params.get("institution_address", date(2027, 3, 1))
    assert value == "1204 S Duff Ave, Ames, IA 50010"


def test_the_repository_seed_has_two_administrators(rt):
    """One administrator can not approve a change of a parameter alone."""
    load_seed(rt.conn, rt.catalog, rt.store, REPOSITORY_SEED_DIR)
    rows = rt.conn.execute("SELECT user_id, roles FROM app_user ORDER BY user_id").fetchall()
    administrators = [row["user_id"] for row in rows if "administrator" in json.loads(row["roles"])]
    assert administrators == ["u-admin", "u-admin2"]


def test_load_twice_adds_nothing(conn):
    first = load_parameters(conn, REFERENCE_DIR)
    second = load_parameters(conn, REFERENCE_DIR)
    assert first["parameters"] > 0
    assert second == {"parameters": 0, "annual_values": 0, "counties": 0}


def test_set_parameter_gives_counties(params):
    value, _ = params.get("chartered_territory", date(2027, 3, 1))
    assert isinstance(value, frozenset)
    assert "19151" in value


def test_change_by_one_user_alone_is_refused(params):
    change_id = params.propose_change(
        "prompt_decision_notice_days", "25", date(2027, 4, 1), "user-a", source="Board decision 7"
    )
    with pytest.raises(ControlError):
        params.approve_change(change_id, "user-a")
    assert params.get("prompt_decision_notice_days", date(2027, 5, 1))[0] == 30


def test_approved_change_keeps_old_version_for_earlier_dates(params, conn):
    old_value, old_version = params.get("prompt_decision_notice_days", date(2027, 3, 1))
    change_id = params.propose_change(
        "prompt_decision_notice_days", "25", date(2027, 4, 1), "user-a", source="Board decision 7"
    )
    new_version = params.approve_change(change_id, "user-b")
    assert params.get("prompt_decision_notice_days", date(2027, 3, 31)) == (old_value, old_version)
    assert params.get("prompt_decision_notice_days", date(2027, 4, 1)) == (25, new_version)
    assert new_version != old_version
    old_row = conn.execute(
        "SELECT effective_to FROM parameter WHERE parameter_version_id = ?", (old_version,)
    ).fetchone()
    assert old_row["effective_to"] == "2027-03-31"
    status = conn.execute(
        "SELECT status, approved_by FROM parameter_change WHERE change_id = ?", (change_id,)
    ).fetchone()
    assert (status["status"], status["approved_by"]) == ("approved", "user-b")


def test_second_approval_is_refused(params):
    change_id = params.propose_change(
        "prompt_decision_notice_days", "25", date(2027, 4, 1), "user-a", source="Board decision 7"
    )
    params.approve_change(change_id, "user-b")
    with pytest.raises(ControlError):
        params.approve_change(change_id, "user-c")


def test_approved_change_does_not_extend_an_expired_version(params, conn):
    parameter = "prompt_decision_notice_days"
    conn.execute("UPDATE parameter SET effective_to = '2027-03-31' WHERE parameter = ?", (parameter,))
    change = params.propose_change(parameter, "25", date(2027, 5, 1), "user-a", source="Board decision 7")
    params.approve_change(change, "user-b")
    assert params.get(parameter, date(2027, 3, 31))[0] == 30
    assert params.get(parameter, date(2027, 4, 1)) is None
    assert params.get(parameter, date(2027, 5, 1))[0] == 25


def test_annual_table_value_is_read_by_name(params):
    value, version = params.get("conforming_limit.2027.baseline_1_unit", date(2027, 3, 1))
    assert value == Decimal("855400.00")
    assert isinstance(version, int)
    assert params.get("conforming_limit.2099.baseline_1_unit", date(2027, 3, 1)) is None
