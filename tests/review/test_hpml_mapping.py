"""Test the independent fixed-product HPML mapping with synthetic loan facts."""

import json
import os
from datetime import date, datetime
from decimal import Decimal
from types import SimpleNamespace

from los.review.contract import _request, _wire
from los.review.hpml import MARCH_FIXTURE_REQUEST, _march_benchmark
from los.review.snapshot import snapshot


def test_escrow_requires_scoped_valid_account_recorded_before_closing(monkeypatch):
    from los.review import hpml

    close = datetime.fromisoformat("2027-03-10T10:00:00-06:00")
    account = SimpleNamespace(
        event_id=10,
        application_id="app",
        payload={"credit_request_id": "request"},
        occurred_at=close.replace(hour=9),
        recorded_at=close.replace(hour=9),
    )
    consummation = SimpleNamespace(occurred_at=close, recorded_at=close)
    events = {"EV-16": [consummation], "escrow_account_established": [account]}
    rt = SimpleNamespace(
        conn=SimpleNamespace(execute=lambda *args: SimpleNamespace(fetchone=lambda: {"application_id": "app"}))
    )
    monkeypatch.setattr(hpml, "events_of", lambda rt, app, kind: events[kind])
    monkeypatch.setattr(hpml, "valid_account", lambda rt, event: True)
    assert hpml._escrow_account(rt, "request", close, close) is account
    account.payload["credit_request_id"] = "other"
    assert hpml._escrow_account(rt, "request", close, close) is None
    account.payload["credit_request_id"] = "request"
    account.recorded_at = close
    assert hpml._escrow_account(rt, "request", close, close) is None
    account.recorded_at = close.replace(hour=9)
    monkeypatch.setattr(hpml, "valid_account", lambda rt, event: False)
    assert hpml._escrow_account(rt, "request", close, close) is None
    monkeypatch.setattr(hpml, "valid_account", lambda rt, event: True)
    events["EV-16"] = []
    assert hpml._escrow_account(rt, "request", close, close) is None


def test_forecast_requires_the_selected_request_and_march_date(seeded_rt):
    request = "s01-cr-1"
    day = date(2027, 3, 3)
    now = datetime.fromisoformat("2027-03-03T09:00:00-06:00")
    assert _march_benchmark(seeded_rt.conn, request, day, now) is None
    seeded_rt.conn.execute("INSERT INTO app_setting (key, value) VALUES (?, ?)", (MARCH_FIXTURE_REQUEST, request))
    assert _march_benchmark(seeded_rt.conn, "s06-cr-1", day, now) is None
    assert _march_benchmark(seeded_rt.conn, request, date(2027, 4, 1), now) is None
    result = _march_benchmark(seeded_rt.conn, request, day, now)
    assert result["apor"] == "7.280"
    assert result["table_date"] == "2027-03-01"
    assert result["response_sha256"] != "fb033ccb6319128e7dbd6c03efa5e8b910f156a1fd1ca1fac9d96191c4734b77"


def test_independent_apor_source_and_native_facts(seeded_rt, monkeypatch, tmp_path):
    rt = seeded_rt
    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    monkeypatch.setattr("los.review.hpml._ROOT", tmp_path)
    source = tmp_path / "data/review/rdd-apor-benchmarks.json"
    source.parent.mkdir(parents=True)
    source.write_text(
        json.dumps(
            {
                "endpoint": "https://ffiec.cfpb.gov/public/rateSpread",
                "observations": [
                    {
                        "rate_set_date": "2026-10-07",
                        "table_date": "2026-10-05",
                        "amortization_type": "fixed",
                        "term_years": 30,
                        "apor": "7.370",
                        "retrieved_at": "2026-12-14T14:49:19+00:00",
                        "request": {
                            "lockInDate": "2026-10-07",
                            "loanTerm": 30,
                            "amortizationType": "FixedRate",
                            "actionTakenType": 1,
                            "reverseMortgage": 2,
                            "apr": 10,
                        },
                        "response_sha256": "3d14a61af24b0e6324ee205c4964c5fe45472e901dd6b2bdb92d9bae620ce94a",
                        "raw_response": '{"rateSpread":"2.630"}',
                    }
                ],
            }
        )
    )
    req, app, now = "s01-cr-1", "s01-app-1", rt.clock.now()
    rt.conn.execute(
        "INSERT INTO pricing_terms (id, credit_request_id, created_at, created_by) VALUES (?, ?, ?, ?)",
        ("synthetic-pricing", req, now.isoformat(), "u-officer"),
    )
    for field, value, source_type in (
        ("rate_type", "fixed", "staff_observed"),
        ("rate_set_date", date(2026, 10, 7), "staff_observed"),
        ("apr", Decimal("9.000"), "system_derived"),
    ):
        rt.store.set("pricing_terms", "synthetic-pricing", field, value, source=source_type, collected_by="u-officer")
    rt.conn.execute(
        "INSERT INTO loan (id, credit_request_id, created_at, created_by) VALUES (?, ?, ?, ?)",
        ("synthetic-loan", req, now.isoformat(), "u-officer"),
    )
    rt.store.set("loan", "synthetic-loan", "consummated_at", now, source="staff_observed", collected_by="u-officer")
    rt.conn.execute(
        "INSERT INTO term_set (credit_request_id, stage, amount, rate, maturity_date, first_payment_date, "
        "accrual_basis, payment_frequency, payment_amount, recorded_by, recorded_at) "
        "VALUES (?, 'executed', '250000', '9', '2057-03-01', '2027-04-01', 'actual_365', "
        "'monthly', '1000', 'u-officer', ?)",
        (req, now.isoformat()),
    )
    selected = snapshot(rt, app, req, "examiner")
    item = next(x for x in selected["cases"] if x["domain"] == "hpml")
    assert item["state"] == "ready"
    assert item["case"]["apor"] == Decimal("7.370")
    assert item["case"]["apor_reference"]["product"] == "ref-apor-fixed-30-year"
    by_field = {e["field"]: e for e in selected["evidence"] if e["domain"] == "hpml"}
    assert by_field["/apor_reference/product"]["source_ref"] == item["case"]["apor_reference"]["source"]
    assert by_field["/apor_reference/product"]["source_ref"] != by_field["/apor_term_years"]["source_ref"]
    lock, docs, _ = _wire()
    _request(
        selected,
        lock,
        docs["contracts/request-1.1.schema.json"],
        docs["contracts/ybs-evidence-1.1.schema.json"],
        docs["contracts/native/ybs.json"],
    )
    if os.environ.get("RDD_REVIEW_PYTHON") and os.environ.get("RDD_REVIEW_ROOT"):
        from los.review.client import review

        answer = review(rt, app, req, "examiner")
        assert answer["availability"] == "available"
        assert next(x for x in answer["review"]["domains"] if x["domain"] == "hpml")["state"] not in {
            "not_run",
            "unavailable",
        }
    source.write_text(source.read_text().replace("2.630", "2.629"))
    held = snapshot(rt, app, req, "examiner")
    assert next(x for x in held["cases"] if x["domain"] == "hpml")["state"] == "not_run"
