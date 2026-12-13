"""The HMDA, report, lineage, retention and interface operations over HTTP, with no screen."""

import csv
import json
from pathlib import Path

import pytest

import los.services.valuation  # noqa: F401 - registers the loaders before the fixture loads the data
from los.db.connection import connect

CR = "s01-cr-1"
NOW = "2027-03-01T09:00:00-06:00"
OFFICER, COMPLIANCE, ADMIN = "u-officer", "u-comp", "u-admin"
PERIOD = {"period_start": "2027-01-01", "period_end": "2027-03-31"}
REGIMES = Path(__file__).resolve().parents[2] / "data" / "reference" / "regimes.csv"
NO_REPORT = "No filed report. The examiner reads the loan files."
COLUMNS = ("regime_id", "report", "receiver", "when_due", "citation", "built", "where")


def sql(api, statement, params=(), *, fetch=False):
    conn = connect(api.db)
    try:
        cursor = conn.execute(statement, params)
        conn.commit()
        return cursor.fetchall() if fetch else cursor.lastrowid
    finally:
        conn.close()


def determine(api, rule_id, outcome, facts_read=None, **details) -> int:
    return sql(
        api,
        "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, details,"
        " facts_read, evaluated_at) VALUES (?, '1', 'credit_request', ?, ?, ?, ?, ?)",
        (rule_id, CR, outcome, json.dumps(details), json.dumps(facts_read or {}), NOW),
    )


def take_action(api):
    response = api.post("/applications/s01-app-1/withdraw", {}, OFFICER)
    assert response.status_code == 200, response.text


# -- HMDA ---------------------------------------------------------------------------------------


@pytest.mark.operation("hmda.quarter", "hmda.build", "hmda.lock")
@pytest.mark.spec("G-08")
def test_quarter_has_rows_and_a_lock_with_open_problems_is_blocked(api):
    take_action(api)
    determine(api, "AR-08", "reportable", collect_demographics=True)
    quarter = api.get("/reports/hmda/2027Q1", COMPLIANCE)
    assert quarter.status_code == 200, quarter.text
    body = quarter.json()
    assert body["locked"] is False
    assert not sql(api, "SELECT 1 FROM hmda_register_row", fetch=True)
    built = api.post("/reports/hmda/2027Q1/build", {}, COMPLIANCE)
    assert built.json()["row_count"] == 1
    assert len(body["rows"]) == 1
    assert body["problems"]
    assert body["problems"][0]["credit_request_id"] == CR

    locked = api.post("/reports/hmda/2027Q1/lock", {}, COMPLIANCE)
    assert locked.status_code == 409
    error = locked.json()["error"]
    assert error["code"] == "gate_blocked"
    assert any(blocker["spec_id"] == "G-08" for blocker in error["blockers"])
    assert "Application " in locked.text  # the message names the application to correct


@pytest.mark.operation("hmda.quarter")
def test_quarter_refusals(api):
    refused = api.get("/reports/hmda/2027Q1", OFFICER)
    assert refused.status_code == 403
    assert refused.json()["error"]["code"] == "role"
    bad = api.get("/reports/hmda/soon", COMPLIANCE)
    assert bad.status_code == 422
    assert bad.json()["error"]["code"] == "invalid_fact"


@pytest.mark.operation("hmda.document_exclusion", "hmda.lock", "hmda.quarter")
def test_exclusion_then_lock_then_locked_quarter(api):
    take_action(api)
    determine(api, "AR-08", "reportable", collect_demographics=True)
    assert api.get("/reports/hmda/2027Q1", COMPLIANCE).status_code == 200
    excluded = api.post(
        "/reports/hmda/2027Q1/exclusions", {"credit_request_id": CR, "reason": "Not a covered loan."}, COMPLIANCE
    )
    assert excluded.status_code == 200, excluded.text
    assert excluded.json() == {"ok": True, "credit_request_id": CR}

    locked = api.post("/reports/hmda/2027Q1/lock", {}, COMPLIANCE)
    assert locked.status_code == 200, locked.text
    assert locked.json() == {"ok": True, "quarter": "2027Q1", "locked": True}
    again = api.get("/reports/hmda/2027Q1", COMPLIANCE).json()
    assert again["locked"] is True
    assert again["rows"] == []
    second = api.post("/reports/hmda/2027Q1/lock", {}, COMPLIANCE)
    assert second.status_code == 409
    assert second.json()["error"]["code"] == "gate_blocked"


@pytest.mark.operation("hmda.document_exclusion")
def test_exclusion_refusals(api):
    body = {"credit_request_id": CR, "reason": "x"}
    assert api.post("/reports/hmda/2027Q1/exclusions", body, OFFICER).json()["error"]["code"] == "role"
    unknown = api.post("/reports/hmda/2027Q1/exclusions", {"credit_request_id": "none", "reason": "x"}, COMPLIANCE)
    assert unknown.status_code == 404
    empty = api.post("/reports/hmda/2027Q1/exclusions", {"credit_request_id": CR, "reason": "  "}, COMPLIANCE)
    assert empty.status_code == 403
    assert empty.json()["error"]["code"] == "control"


@pytest.mark.operation("hmda.lock")
def test_lock_refusals(api):
    assert api.post("/reports/hmda/2027Q1/lock", {}, OFFICER).json()["error"]["code"] == "role"
    bad = api.post("/reports/hmda/soon/lock", {}, COMPLIANCE)
    assert bad.status_code == 409
    assert bad.json()["error"]["blockers"][0]["code"] == "G08_QUARTER_INVALID"


# -- reports ------------------------------------------------------------------------------------


@pytest.mark.operation("reports.ybs")
def test_ybs_report(api):
    response = api.get("/reports/ybs", OFFICER, **PERIOD)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["loans"] == 0
    assert body["amount"] == "0"
    assert body["period_start"] == "2027-01-01"


@pytest.mark.operation("reports.ybs")
def test_ybs_report_refuses_a_bad_period(api):
    assert api.get("/reports/ybs", OFFICER).status_code == 400
    backwards = api.get("/reports/ybs", OFFICER, period_start="2027-03-01", period_end="2027-01-01")
    assert backwards.status_code == 400
    assert backwards.json()["error"]["code"] == "bad_request"


@pytest.mark.operation("reports.overrides", "reports.board")
def test_overrides_and_board(api):
    determination_id = determine(api, "AR-05", "applies")
    sql(
        api,
        "INSERT INTO determination_override (determination_id, outcome, reason, requested_by, approved_by, authority,"
        " approved_at) VALUES (?, 'does_not_apply', 'Reviewed by hand.', 'u-uw1', 'u-appr1', 'chief credit', ?)",
        (determination_id, NOW),
    )
    sql(
        api,
        "INSERT INTO compensating_control (control_id, application_id, duty_pair, reason, approved_by, approved_at)"
        " VALUES ('cc-1', 's01-app-1', 'authorize_vs_release', 'Second review.', 'u-appr1', ?)",
        (NOW,),
    )
    overrides = api.get("/reports/overrides-and-exceptions", OFFICER, **PERIOD)
    assert overrides.status_code == 200, overrides.text
    kinds = [item["kind"] for item in overrides.json()["items"]]
    assert kinds == ["determination_override"]
    board = api.get("/reports/board", OFFICER, **PERIOD).json()["items"]
    assert sorted(item["kind"] for item in board) == ["compensating_control", "determination_override"]
    # The date of an override is the date of its request, not the date of the determination or the approval.
    sql(api, "UPDATE determination_override SET requested_at = '2027-02-03T09:00:00-05:00'", ())
    item = api.get("/reports/overrides-and-exceptions", OFFICER, **PERIOD).json()["items"][0]
    assert item["date"] == item["details"]["requested_on"] == "2027-02-03"
    assert item["details"]["approved_on"] == NOW[:10]
    empty = api.get("/reports/board", OFFICER, period_start="2030-01-01", period_end="2030-12-31")
    assert empty.json() == {"items": []}


@pytest.mark.operation("reports.overrides", "reports.board")
def test_board_and_overrides_refuse_a_missing_period(api):
    assert api.get("/reports/board", OFFICER).status_code == 400
    assert api.get("/reports/overrides-and-exceptions", OFFICER, period_start="soon").status_code == 400


@pytest.mark.operation("reports.lineage")
def test_lineage_reaches_a_fact_with_its_source(api):
    fact = sql(api, "SELECT fact_id, entity, entity_id, attribute FROM fact LIMIT 1", fetch=True)[0]
    key = f"{fact['entity']}:{fact['entity_id']}:{fact['attribute']}"
    determination_id = determine(api, "AR-05", "applies", facts_read={key: fact["fact_id"]})
    response = api.get(f"/lineage/{determination_id}", OFFICER)
    assert response.status_code == 200, response.text
    facts = response.json()["facts"]
    assert [item["key"] for item in facts] == [key]
    assert facts[0]["source"]


@pytest.mark.operation("reports.lineage")
def test_lineage_of_an_unknown_determination_is_404(api):
    for path in ("/lineage/99999", "/lineage/abc"):
        response = api.get(path, OFFICER)
        assert response.status_code == 404
        assert response.json()["error"]["code"] == "not_found"


@pytest.mark.operation("reports.retention")
def test_retention_report_deletes_nothing(api):
    tables = ("document", "communication", "fact", "determination")
    before = [sql(api, f"SELECT COUNT(*) AS n FROM {t}", fetch=True)[0]["n"] for t in tables]
    response = api.get("/reports/retention", OFFICER)
    assert response.status_code == 200, response.text
    assert isinstance(response.json()["items"], list)
    after = [sql(api, f"SELECT COUNT(*) AS n FROM {t}", fetch=True)[0]["n"] for t in tables]
    assert before == after


@pytest.mark.operation("reports.retention")
def test_retention_report_needs_a_user(api):
    assert api.get("/reports/retention").status_code == 401


# -- the catalog of reports -----------------------------------------------------------------------


@pytest.mark.operation("reports.catalog")
def test_catalog_has_one_row_for_each_regime_and_the_other_reports(api):
    response = api.get("/reports/catalog", "u-exam")
    assert response.status_code == 200, response.text
    items = response.json()["items"]
    with REGIMES.open(encoding="utf-8", newline="") as handle:
        regimes = list(csv.DictReader(handle))
    by_regime = {item["regime_id"]: item for item in items if item["regime_id"]}
    assert [item["regime_id"] for item in items if item["regime_id"]] == [row["regime_id"] for row in regimes]
    for item in items:
        assert all(item[name] for name in COLUMNS if name != "regime_id"), item
        assert item["built"] in ("yes", "in part", "no")
    for regime in regimes:
        row = by_regime[regime["regime_id"]]
        assert row["regime_label"] == regime["label"]
        if regime["regime_id"] in ("hmda", "ybs"):
            assert row["report"] != NO_REPORT
        else:
            assert row["report"] == NO_REPORT
            assert row["receiver"] == regime["regulator"]
            assert row["where"] == f"/compliance/dashboard?show=all&regime={regime['regime_id']}"
    others = [item for item in items if not item["regime_id"]]
    assert [item["where"] for item in others] == ["/reports/board", "/reports/retention"]
    # The HMDA institution assignment is unresolved; YBS data go to the funding bank.
    assert by_regime["hmda"]["receiver"] == "to verify"
    assert by_regime["ybs"]["receiver"] == "Funding Farm Credit Bank or Agricultural Credit Bank"
    assert by_regime["ybs"]["built"] == "in part"


@pytest.mark.operation("reports.catalog")
def test_catalog_refusals(api):
    assert api.get("/reports/catalog").status_code == 401
    refused = api.get("/reports/catalog", "u-appraiser")
    assert refused.status_code == 403
    assert refused.json()["error"]["code"] == "role"


# -- interface batches --------------------------------------------------------------------------


def batch(api, count=2, total="30.50") -> int:
    return sql(
        api,
        "INSERT INTO interface_batch (name, record_count, control_total, status, built_at) VALUES (?,?,?,?,?)",
        ("core_booked_loans", count, total, "built", NOW),
    )


RECORDS = [{"amount": "10.25"}, {"amount": "20.25"}]


@pytest.mark.operation("reports.receive_batch")
def test_receive_batch_accepts_a_matching_batch(api):
    batch_id = batch(api)
    response = api.post(f"/interfaces/batches/{batch_id}", {"records": RECORDS}, ADMIN)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == "accepted"
    assert body["control_total"] == "30.50"
    assert body["record_count"] == 2


@pytest.mark.operation("reports.receive_batch")
def test_receive_batch_refuses_a_wrong_control_total(api):
    batch_id = batch(api)
    wrong = [{"amount": "10.25"}, {"amount": "99.00"}]
    response = api.post(f"/interfaces/batches/{batch_id}", {"records": wrong}, ADMIN)
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "control"
    status = sql(api, "SELECT status FROM interface_batch WHERE batch_id = ?", (batch_id,), fetch=True)[0]["status"]
    assert status == "held"
    again = api.post(f"/interfaces/batches/{batch_id}", {"records": RECORDS}, ADMIN)
    assert again.status_code == 403


@pytest.mark.operation("reports.receive_batch")
def test_receive_batch_refusals(api):
    batch_id = batch(api)
    assert api.post(f"/interfaces/batches/{batch_id}", {"records": RECORDS}, OFFICER).json()["error"]["code"] == "role"
    assert api.post("/interfaces/batches/999", {"records": RECORDS}, ADMIN).status_code == 404
    assert api.post(f"/interfaces/batches/{batch_id}", {}, ADMIN).status_code == 400


@pytest.mark.operation("reports.retention")
@pytest.mark.parametrize(
    "notice_id,stored",
    [("N-05", "fca_disclosure"), ("N-03", "ecoa_notice"), ("N-06", "flood_notice"), ("N-08-LE", "reg_z_disclosure")],
)
def test_retention_report_reads_each_class_of_a_sent_notice(api, notice_id, stored):
    """Walk finding: the report failed for the retention class names of the notices."""
    sql(
        api,
        "INSERT INTO communication (communication_id, application_id, template_id, template_version,"
        " recipient_party_id, is_copy, method, sent_at, content, content_sha256, data_snapshot, retention_class,"
        " created_at, created_by) VALUES ('k01-c', 's01-app-1', ?, '1', 's01-party-1', 0, 'us_mail', ?, 'x',"
        " hex(zeroblob(32)),"
        " '{}', ?, ?, 'u-officer')",
        (notice_id, NOW, stored, NOW),
    )
    response = api.get("/reports/retention", OFFICER)
    assert response.status_code == 200, response.text


@pytest.mark.operation("facts.record", "determinations.run", "hmda.build", "hmda.quarter")
@pytest.mark.spec("AR-08")
def test_hmda_property_use_change_rebuilds_draft(api):
    take_action(api)
    evaluated = api.post("/applications/s01-app-1/determinations/run", {}, OFFICER)
    assert evaluated.status_code == 200, evaluated.text
    first = api.post("/reports/hmda/2027Q1/build", {}, COMPLIANCE)
    assert first.status_code == 200 and first.json()["row_count"] == 1
    changed = api.post(
        "/entities/collateral/s01-col-1/facts",
        {
            "values": {"hmda_primary_agricultural_use": "Y"},
            "source": "applicant_stated",
            "as_of_date": "2027-03-01",
            "change_reason": "The property use review found a working farm.",
        },
        OFFICER,
    )
    assert changed.status_code == 200, changed.text
    evaluated = api.post("/applications/s01-app-1/determinations/run", {}, OFFICER)
    assert evaluated.status_code == 200, evaluated.text
    determinations = api.get("/applications/s01-app-1/determinations", OFFICER).json()["items"]
    assert next(item for item in determinations if item["rule_id"] == "AR-08")["outcome"] == "excluded"
    rebuilt = api.post("/reports/hmda/2027Q1/build", {}, COMPLIANCE)
    assert rebuilt.status_code == 200 and rebuilt.json()["row_count"] == 0
    assert not sql(api, "SELECT 1 FROM hmda_register_row WHERE quarter = '2027Q1'", fetch=True)


@pytest.mark.operation("hmda.exclusions")
def test_exclusions_list_is_available_to_examiner(api):
    excluded = api.post(
        "/reports/hmda/2027Q1/exclusions", {"credit_request_id": CR, "reason": "Example reason"}, COMPLIANCE
    )
    assert excluded.status_code == 200
    listed = api.get("/reports/hmda-exclusions", "u-exam")
    assert listed.status_code == 200
    assert any(item["reason"] == "Example reason" for item in listed.json()["items"])
