"""The rule engine: order, storage, task handling and re-evaluation on a changed fact (F-4)."""

from datetime import date

import pytest

from los.errors import FactError
from los.rules import determinations
from los.rules.base import RULES, RuleInfo
from los.rules.engine import install_listener, rule_order, run_rules, subjects
from los.workflow.events import events_of
from los.workflow.tasks import tasks_of

pytestmark = pytest.mark.spec("F-4")

APP = "APP1"
CR = "CR1"


def _key(rt, table, row_id, **parents):
    columns = ["id", "created_at", "created_by", *parents]
    values = [row_id, rt.clock.now().isoformat(), "u-test", *parents.values()]
    rt.conn.execute(f"INSERT INTO {table} ({','.join(columns)}) VALUES ({','.join('?' for _ in columns)})", values)


def _set(rt, entity, entity_id, attribute, value, reason=None):
    return rt.store.set(entity, entity_id, attribute, value, source="seed", collected_by="u1", change_reason=reason)


@pytest.fixture
def app_rt(rt):
    _key(rt, "party", "P1")
    _key(rt, "application", APP)
    _key(rt, "application_party", "AP1", application_id=APP, party_id="P1")
    _key(rt, "credit_request", CR, application_id=APP)
    _key(rt, "purpose_allocation", "PA1", credit_request_id=CR)
    _set(rt, "application_party", "AP1", "role", "applicant")
    _set(rt, "party", "P1", "party_kind", "individual")
    _set(rt, "purpose_allocation", "PA1", "purpose_class", "agricultural")
    _set(rt, "purpose_allocation", "PA1", "amount", "100")
    install_listener(rt)
    return rt


def _outcome(rt, rule_id, subject_id=CR):
    found = determinations.current(rt.conn, rule_id, subject_id)
    return found.outcome if found else None


def test_the_order_respects_depends_on():
    order = rule_order()
    assert sorted(order) == sorted(RULES)
    for rule_id, info in RULES.items():
        for dependency in info.depends_on:
            assert order.index(dependency) < order.index(rule_id)


def test_a_cycle_or_an_unknown_dependency_is_a_program_error(monkeypatch):
    def fake(depends_on):
        return RuleInfo("X-1", "application", depends_on, "1", lambda ctx, subject: None)

    monkeypatch.setitem(RULES, "X-1", fake(("X-1",)))
    with pytest.raises(ValueError):
        rule_order()
    monkeypatch.setitem(RULES, "X-1", fake(("NOPE",)))
    with pytest.raises(ValueError):
        rule_order()


def test_subjects_follow_the_application(app_rt):
    _key(app_rt, "credit_request", "CR0", application_id=APP)
    _key(app_rt, "application", "APP2")
    _key(app_rt, "credit_request", "CR9", application_id="APP2")
    _key(app_rt, "collateral", "COL2")
    _key(app_rt, "collateral", "COL1")
    _key(app_rt, "collateral", "COL9")
    _key(app_rt, "collateral_link", "L1", credit_request_id=CR, collateral_id="COL2")
    _key(app_rt, "collateral_link", "L2", credit_request_id="CR0", collateral_id="COL1")
    _key(app_rt, "collateral_link", "L9", credit_request_id="CR9", collateral_id="COL9")
    assert subjects(app_rt, APP, "application") == [APP]
    assert subjects(app_rt, APP, "credit_request") == ["CR0", CR]
    assert subjects(app_rt, APP, "collateral") == ["COL1", "COL2"]
    assert subjects(app_rt, APP, "collateral_link") == ["L1", "L2"]
    assert subjects(app_rt, APP, "party") == []


def test_an_unknown_application_is_refused(app_rt):
    with pytest.raises(FactError):
        run_rules(app_rt, "NOPE")


def test_a_second_run_with_no_change_writes_nothing(app_rt):
    first = run_rules(app_rt, APP)
    assert first
    rows = app_rt.conn.execute("SELECT COUNT(*) FROM determination").fetchone()[0]
    events = len(events_of(app_rt, APP))
    assert run_rules(app_rt, APP) == []
    assert app_rt.conn.execute("SELECT COUNT(*) FROM determination").fetchone()[0] == rows
    assert len(events_of(app_rt, APP)) == events


@pytest.mark.spec("AR-16", "160")
def test_first_observed_flood_principal_recomputes_all_request_links(app_rt):
    _set(app_rt, "credit_request", CR, "note_amount", "300000.00")
    _set(app_rt, "credit_request", CR, "term_months", 60)
    for index in (1, 2):
        collateral, structure, form = f"COL{index}", f"B{index}", f"FD{index}"
        _key(app_rt, "collateral", collateral)
        _key(app_rt, "collateral_link", f"L{index}", credit_request_id=CR, collateral_id=collateral)
        _key(app_rt, "structure", structure, collateral_id=collateral)
        _key(app_rt, "flood_determination", form, collateral_id=collateral)
        _set(app_rt, "collateral", collateral, "collateral_type", "farm_real_estate")
        _set(app_rt, "collateral", collateral, "has_structure", "Y")
        _set(app_rt, "collateral", collateral, "residential_units", 0)
        _set(app_rt, "structure", structure, "residential_use", "N")
        _set(app_rt, "structure", structure, "detached_from_primary_residence", "Y" if index == 1 else "N")
        _set(app_rt, "structure", structure, "insurable_value", "100000.00")
        _set(app_rt, "flood_determination", form, "in_sfha", "Y")
        _set(app_rt, "flood_determination", form, "community_participates", "Y")
    run_rules(app_rt, APP)

    def coverage_of_both():
        return [determinations.current(app_rt.conn, "AR-16", link).details for link in ("L1", "L2")]

    assert {row["required_coverage"] for row in coverage_of_both()} == {"200000.00"}
    fact = _set(app_rt, "credit_request", CR, "outstanding_principal_balance", "150000.00")
    assert {row["required_coverage"] for row in coverage_of_both()} == {"150000.00"}
    assert {row["balance_basis"] for row in coverage_of_both()} == {"outstanding_principal_balance"}
    for link in ("L1", "L2"):
        current = determinations.current(app_rt.conn, "AR-16", link)
        assert current.facts_read[f"credit_request:{CR}:outstanding_principal_balance"] == str(fact.fact_id)

    _set(app_rt, "structure", "B1", "flood_detached_personal_use", "Y")
    assert _outcome(app_rt, "AR-16", "L1") == "exempt"
    assert determinations.current(app_rt.conn, "AR-16", "L2").details["required_coverage"] == "100000.00"


def test_the_first_run_records_one_event_with_the_changes(app_rt):
    changes = run_rules(app_rt, APP)
    (event,) = events_of(app_rt, APP, "determinations_changed")
    assert len(event.payload["changes"]) == len(changes)
    assert {"rule_id": "AR-01", "subject_id": CR, "old": None, "new": "agricultural"} in event.payload["changes"]


def test_at_20_in_small_a_changed_allocation_runs_the_rules_again(app_rt):
    run_rules(app_rt, APP)
    assert _outcome(app_rt, "AR-01") == "agricultural"
    assert _outcome(app_rt, "AR-03") == "exempt_business_or_agricultural_purpose"
    before = len(events_of(app_rt, APP, "determinations_changed"))

    _set(app_rt, "purpose_allocation", "PA1", "purpose_class", "personal_family_household", reason="corrected")

    assert _outcome(app_rt, "AR-01") == "consumer"
    assert _outcome(app_rt, "AR-03") == "covered"
    (ev19,) = events_of(app_rt, APP, "EV-19")
    assert ev19.payload["fact"] == "purpose_allocation:PA1:purpose_class"
    assert {d["rule_id"] for d in ev19.payload["determinations"]} >= {"AR-01"}
    assert len(events_of(app_rt, APP, "determinations_changed")) == before + 1
    for rule_id in ("AR-01", "AR-03"):
        rows = app_rt.conn.execute(
            "SELECT superseded_at FROM determination WHERE rule_id = ? AND subject_id = ? ORDER BY determination_id",
            (rule_id, CR),
        ).fetchall()
        assert len(rows) == 2
        assert rows[0]["superseded_at"] is not None and rows[1]["superseded_at"] is None


def test_the_first_value_of_a_fact_that_was_missing_runs_the_rules_without_ev19(app_rt):
    _set(app_rt, "purpose_allocation", "PA1", "purpose_class", "personal_family_household", reason="split")
    _key(app_rt, "purpose_allocation", "PA2", credit_request_id=CR)
    _set(app_rt, "purpose_allocation", "PA2", "purpose_class", "agricultural")
    _set(app_rt, "purpose_allocation", "PA2", "amount", "100")
    run_rules(app_rt, APP)
    assert _outcome(app_rt, "AR-01") == "indeterminate"
    (task,) = [t for t in tasks_of(app_rt, APP) if t.ref == f"AR-01:{CR}"]
    assert task.kind == "resolve_determination" and task.ref == f"AR-01:{CR}"
    label = app_rt.catalog.attribute("credit_request", "primary_purpose_analysis").label
    assert label in task.title
    assert "credit_request:" not in task.title and CR not in task.title
    assert f"credit_request:{CR}:primary_purpose_analysis" in task.fact_paths
    # A second run opens no second task.
    run_rules(app_rt, APP)
    assert len([t for t in tasks_of(app_rt, APP) if t.ref == f"AR-01:{CR}"]) == 1

    versions = {}
    for allocation_id in ("PA1", "PA2"):
        current = app_rt.store.current("purpose_allocation", allocation_id)
        versions[allocation_id] = {
            field: str(current[field].fact_id) if field in current else None
            for field in ("amount", "purpose_class", "use_of_proceeds")
        }
    _set(
        app_rt,
        "credit_request",
        CR,
        "primary_purpose_analysis",
        {"conclusion": "agricultural", "reasons": "r", "analyst_user_id": "u1", "allocation_versions": versions},
    )
    assert _outcome(app_rt, "AR-01") == "agricultural"
    assert all(t.ref != f"AR-01:{CR}" for t in tasks_of(app_rt, APP))
    (done,) = [t for t in tasks_of(app_rt, APP, None) if t.ref == f"AR-01:{CR}"]
    assert done.status == "done"
    assert "Closed: AR-01 has the outcome agricultural." in done.title
    assert f"credit_request:{CR}:primary_purpose_analysis" in done.fact_paths
    assert events_of(app_rt, APP, "EV-19") == []


def _prepare_ybs_scope(rt):
    _set(rt, "application_party", "AP1", "signs_note", True)
    _set(rt, "application_party", "AP1", "liability", "primary")
    _set(rt, "party", "P1", "owns_agricultural_land", "N")
    _set(rt, "party", "P1", "produces_agricultural_products", "Y")
    _set(rt, "credit_request", CR, "fca_lending_authority", "producer")
    _set(
        rt,
        "credit_request",
        CR,
        "ybs_reporting_basis",
        {
            "filing_year": 2027,
            "lending_title": "title_i",
            "loan_type": "real_estate_mortgage",
            "record_type": "loan",
            "filing_treatment": "included",
            "supporting_document": "DEMO-YBS-2027",
        },
    )


@pytest.mark.spec("AR-14", "DT-1")
def test_the_task_names_the_party_and_closes_for_documented_nonfarmer_rural_home(app_rt):
    _set(app_rt, "party", "P1", "legal_name", "Pat Example")
    _prepare_ybs_scope(app_rt)
    run_rules(app_rt, APP)
    (task,) = [t for t in tasks_of(app_rt, APP) if t.ref == f"AR-14:{CR}"]
    label = app_rt.catalog.attribute("party", "date_of_birth").label
    assert f"{label} of Pat Example" in task.title
    assert "party:P1" not in task.title
    assert task.fact_paths == ("party:P1:date_of_birth",)

    _set(app_rt, "purpose_allocation", "PA1", "purpose_class", "personal_family_household", reason="corrected")
    assert _outcome(app_rt, "AR-14") == "indeterminate"
    assert [t.task_id for t in tasks_of(app_rt, APP) if t.ref == f"AR-14:{CR}"] == [task.task_id]
    _set(app_rt, "party", "P1", "produces_agricultural_products", "N", reason="Corrected borrower evidence.")
    _set(app_rt, "credit_request", CR, "fca_lending_authority", "rural_home_613_3030", reason="Corrected authority.")
    _set(
        app_rt,
        "credit_request",
        CR,
        "ybs_reporting_basis",
        {
            "filing_year": 2027,
            "lending_title": "title_i",
            "loan_type": "rural_home",
            "record_type": "loan",
            "filing_treatment": "excluded",
            "supporting_document": "DEMO-RURAL-2027",
        },
        reason="Corrected filing scope.",
    )
    assert _outcome(app_rt, "AR-14") == "not_applicable"
    assert all(t.ref != f"AR-14:{CR}" for t in tasks_of(app_rt, APP))
    (done,) = [t for t in tasks_of(app_rt, APP, None) if t.task_id == task.task_id]
    assert done.status == "done"


@pytest.mark.spec("DT-1")
def test_an_open_task_names_the_fact_that_is_missing_now(app_rt):
    _set(app_rt, "party", "P1", "legal_name", "Pat Example")
    _prepare_ybs_scope(app_rt)
    run_rules(app_rt, APP)
    (first,) = [t for t in tasks_of(app_rt, APP) if t.ref == f"AR-14:{CR}"]
    label = app_rt.catalog.attribute("party", "date_of_birth").label
    assert f"{label} of Pat Example" in first.title

    _set(app_rt, "party", "P1", "date_of_birth", date(1980, 1, 1))
    run_rules(app_rt, APP)

    (found,) = [t for t in tasks_of(app_rt, APP) if t.ref == f"AR-14:{CR}"]
    assert found.task_id == first.task_id
    assert f"{label} of Pat Example" not in found.title
    assert found.fact_paths == ("party:P1:year_began_farming",)
    began_label = app_rt.catalog.attribute("party", "year_began_farming").label
    assert f"{began_label} of Pat Example" in found.title


def _flood_link(rt, link_id, request_id):
    _key(rt, "collateral_link", link_id, credit_request_id=request_id, collateral_id="COL1")
    _set(rt, "collateral_link", link_id, "lien_position", 1)
    _set(rt, "credit_request", request_id, "requested_amount", "400000.00")
    _set(rt, "credit_request", request_id, "term_months", 240)


def _escrow(rt, form):
    found = rt.store.get("flood_determination", form, "escrow_required")
    return None if found is None else found.value


@pytest.mark.spec("AR-16", "DT-1")
def test_an_indeterminate_flood_result_records_unknown_on_each_decided_form(app_rt):
    _key(app_rt, "collateral", "COL1")
    _key(app_rt, "structure", "B1", collateral_id="COL1")
    _set(app_rt, "collateral", "COL1", "has_structure", "Y")
    _flood_link(app_rt, "L1", CR)
    _key(app_rt, "flood_determination", "FD1", collateral_id="COL1")
    _set(app_rt, "flood_determination", "FD1", "determination_date", date(2027, 1, 5))
    _set(app_rt, "flood_determination", "FD1", "in_sfha", "N")
    run_rules(app_rt, APP)
    assert _escrow(app_rt, "FD1") is False

    # A second form with no date: the rule can not say which form is the latest.
    _key(app_rt, "flood_determination", "FD2", collateral_id="COL1")
    run_rules(app_rt, APP)
    assert _outcome(app_rt, "AR-16", "L1") == "indeterminate"
    assert _escrow(app_rt, "FD1") == "Unknown"
    assert _escrow(app_rt, "FD2") is None  # FD1 is the latest dated form


def test_a_run_does_not_start_inside_a_run(app_rt, monkeypatch):
    run_rules(app_rt, APP)
    calls = []
    import los.rules.engine as engine

    real = engine.run_rules

    def counting(rt, application_id, **kwargs):
        calls.append(application_id)
        # A fact change inside the run would call the listener again: the guard must stop it.
        rt.store.set(
            "purpose_allocation", "PA1", "amount", "90", source="seed", collected_by="u1", change_reason="inner"
        )
        return real(rt, application_id, **kwargs)

    monkeypatch.setattr(engine, "run_rules", counting)
    _set(app_rt, "purpose_allocation", "PA1", "amount", "80", reason="outer")
    assert calls == [APP]
