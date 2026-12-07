"""Tests of the loader and of `los load`."""

import json
import shutil
from pathlib import Path

import pytest

import los.services.intake  # noqa: F401 - registers the step that numbers the applications of the seed
from los.cli import main
from los.db import loader
from los.db.connection import connect
from los.db.loader import LoadError, after_seed, load_reference, load_seed, reference_loader
from los.facts import FactStore

REFERENCE = Path(__file__).resolve().parents[2] / "data" / "reference"
SEED = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "seed"


@pytest.fixture
def store(conn, catalog, clock):
    return FactStore(conn, catalog, clock)


def test_load_reference_fills_code_sets(conn, catalog):
    counts = load_reference(conn, REFERENCE)
    rows = conn.execute("SELECT count(*) FROM code_set").fetchone()[0]
    assert rows == counts["code_values"] > 0
    load_reference(conn, REFERENCE)
    assert conn.execute("SELECT count(*) FROM code_set").fetchone()[0] == rows


def test_registered_loader_is_called_when_its_file_exists(conn):
    calls = []

    @reference_loader("holidays.csv")
    def hook(connection, path):
        calls.append(path.name)

    try:
        load_reference(conn, REFERENCE)
    finally:
        loader._REFERENCE_LOADERS["holidays.csv"].remove(hook)
    assert calls == ["holidays.csv"]


def test_a_step_after_the_seed_runs_in_the_transaction_of_the_load(conn, catalog, store):
    seen = []

    def step(connection, facts):
        seen.append((connection.in_transaction, facts))
        raise LoadError("the step stops the load")

    load_reference(conn, REFERENCE)
    after_seed(step)
    try:
        with pytest.raises(LoadError, match="the step stops the load"):
            load_seed(conn, catalog, store, SEED)
    finally:
        loader._SEED_STEPS.remove(step)
    assert seen == [(True, store)]
    assert conn.execute("SELECT count(*) FROM application").fetchone()[0] == 0


@pytest.mark.spec("001")
def test_the_load_of_the_seed_numbers_the_applications_in_the_order_of_the_ids(conn, catalog, store):
    load_reference(conn, REFERENCE)
    load_seed(conn, catalog, store, SEED)
    ids = [r["id"] for r in conn.execute("SELECT id FROM application ORDER BY id")]
    numbers = [store.get("application", app, "application_number").value for app in ids]
    assert numbers
    assert numbers == sorted(set(numbers))


def test_roles_come_from_the_reference_file(conn):
    load_reference(conn, REFERENCE)
    rows = {r["role"]: r for r in conn.execute("SELECT * FROM app_role")}
    assert len(rows) == 11
    assert {"customer_service_rep", "appraiser", "examiner"} <= set(rows)
    assert [role for role, r in rows.items() if r["read_only"]] == ["examiner"]


def test_a_role_that_the_file_does_not_hold_is_refused(conn, catalog, store, tmp_path):
    load_reference(conn, REFERENCE)
    folder = tmp_path / "s99"
    folder.mkdir()
    (folder / "users.csv").write_text("user_id,display_name,roles,party_id\nu1,A,teller,\n")
    with pytest.raises(LoadError, match=r"users\.csv:2: unknown role teller"):
        load_seed(conn, catalog, store, tmp_path)


def test_a_user_with_an_unknown_party_is_refused(conn, catalog, store, tmp_path):
    load_reference(conn, REFERENCE)
    folder = tmp_path / "s99"
    folder.mkdir()
    (folder / "users.csv").write_text("user_id,display_name,roles,party_id\nu1,A,appraiser,nobody\n")
    with pytest.raises(LoadError, match=r"users\.csv:2: .*nobody"):
        load_seed(conn, catalog, store, tmp_path)
    assert conn.execute("SELECT count(*) FROM app_user").fetchone()[0] == 0


def test_the_demonstration_seed_has_the_users_of_the_job_roles(conn, catalog, store):
    load_reference(conn, REFERENCE)
    assert load_seed(conn, catalog, store, REFERENCE.parent / "seed")["users"] == 15
    row = conn.execute(
        "SELECT p.legal_name FROM app_user u JOIN party_current p ON p.id = u.party_id WHERE u.user_id = 'u-appraiser'"
    ).fetchone()
    assert row["legal_name"] == "Prairie Benchmark Appraisal LLC"


def test_load_seed_users_and_party_view(conn, catalog, store):
    load_reference(conn, REFERENCE)
    counts = load_seed(conn, catalog, store, SEED)
    assert counts["users"] >= 10
    roles = {json.loads(r["roles"])[0] for r in conn.execute("SELECT roles FROM app_user")}
    assert {"loan_officer", "underwriter", "approver", "closer", "funding_authorizer", "funding_releaser"} <= roles
    row = conn.execute("SELECT * FROM party_current WHERE id = 's01-party-1'").fetchone()
    assert row["legal_name"] == "Rowan Meadowbrook"
    fact = store.get("party", "s01-party-1", "legal_name")
    assert fact.source == "seed" and fact.collected_by == "seed"


def test_scenario_has_no_property_address(conn, catalog, store):
    load_reference(conn, REFERENCE)
    load_seed(conn, catalog, store, SEED)
    assert store.get("collateral", "s01-col-1", "address") is None
    assert store.get("credit_request", "s01-cr-1", "requested_amount").value is not None


def test_bad_code_stops_with_file_and_line(conn, catalog, store, tmp_path):
    folder = tmp_path / "s99"
    folder.mkdir()
    (folder / "party.csv").write_text("id,party_kind,legal_name\np1,individual,A\np2,not_a_kind,B\n")
    with pytest.raises(LoadError, match=r"party\.csv:3: .*not_a_kind"):
        load_seed(conn, catalog, store, tmp_path)
    assert conn.execute("SELECT count(*) FROM party").fetchone()[0] == 0


def test_options_replace_the_defaults(conn, catalog, store, tmp_path):
    folder = tmp_path / "s99"
    folder.mkdir()
    (folder / "party.csv").write_text(
        "id,legal_name,_source,_as_of_date,_verification_status\np1,A,document,2027-03-01,documented\n"
    )
    load_seed(conn, catalog, store, tmp_path)
    fact = store.get("party", "p1", "legal_name")
    assert (fact.source, fact.as_of_date, fact.verification_status) == ("document", "2027-03-01", "documented")


def test_parents_load_before_children(conn, catalog, store, tmp_path):
    folder = tmp_path / "s99"
    folder.mkdir()
    (folder / "address.csv").write_text("id,party_id,city\na1,p1,Exampleton\n")
    (folder / "party.csv").write_text("id,legal_name\np1,A\n")
    load_seed(conn, catalog, store, tmp_path)
    assert conn.execute("SELECT city FROM address_current").fetchone()[0] == "Exampleton"


def test_unknown_column_is_refused(conn, catalog, store, tmp_path):
    folder = tmp_path / "s99"
    folder.mkdir()
    (folder / "party.csv").write_text("id,no_such_attribute\np1,x\n")
    with pytest.raises(LoadError, match=r"party\.csv:1"):
        load_seed(conn, catalog, store, tmp_path)


def test_expected_file_is_skipped(conn, catalog, store, tmp_path):
    folder = tmp_path / "s99"
    folder.mkdir()
    (folder / "party.csv").write_text("id,legal_name\np1,A\n")
    (folder / "expected.csv").write_text("rule_id,subject_id,outcome\nR-01,p1,pass\n")
    load_seed(conn, catalog, store, tmp_path)
    assert conn.execute("SELECT count(*) FROM party").fetchone()[0] == 1
    assert store.get("party", "p1", "legal_name").value == "A"


def test_other_csv_file_is_still_refused(conn, catalog, store, tmp_path):
    folder = tmp_path / "s99"
    folder.mkdir()
    (folder / "party.csv").write_text("id,legal_name\np1,A\n")
    (folder / "expected.csv").write_text("rule_id,subject_id,outcome\nR-01,p1,pass\n")
    (folder / "other.csv").write_text("a,b\n1,2\n")
    with pytest.raises(LoadError, match=r"other\.csv"):
        load_seed(conn, catalog, store, tmp_path)


def test_command_reset_and_refusal(tmp_path, capsys):
    db = tmp_path / "test.sqlite3"
    seed = ["--seed", str(SEED)]
    assert main(["load", "--db", str(db), *seed]) == 0
    conn = connect(db)
    assert conn.execute("SELECT count(*) FROM party").fetchone()[0] == 2  # the scenario and the evaluator
    conn.close()
    assert main(["load", "--db", str(db), *seed]) == 1
    assert "--reset" in capsys.readouterr().out
    assert main(["load", "--db", str(db), *seed, "--reset"]) == 0
    conn = connect(db)
    assert conn.execute("SELECT count(*) FROM party").fetchone()[0] == 2
    conn.close()


def test_command_loads_the_demonstration_seed(tmp_path):
    assert main(["load", "--db", str(tmp_path / "demo.sqlite3")]) == 0


def test_command_reports_a_bad_seed(tmp_path, capsys):
    seed = tmp_path / "seed"
    shutil.copytree(SEED, seed)
    path = seed / "s01-rural-home" / "party.csv"
    path.write_text(path.read_text().replace("individual", "bogus"))
    assert main(["load", "--db", str(tmp_path / "x.sqlite3"), "--seed", str(seed)]) == 1
    assert "party.csv:2" in capsys.readouterr().out
