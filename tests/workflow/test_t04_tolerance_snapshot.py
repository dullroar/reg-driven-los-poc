"""Disclosure snapshots identify the request and the fees actually disclosed."""

import json
from decimal import Decimal

from los.services import disclosures
from tests.services.test_disclosures import APP, CR, METHOD, USER, app_rt, key, put  # noqa: F401


def test_tolerance_loan_estimate_snapshot_is_request_scoped(app_rt):
    key(app_rt, "fee", "fee1", credit_request_id=CR)
    put(app_rt, "fee", "fee1", "fee_type", "credit_report")
    put(app_rt, "fee", "fee1", "amount", Decimal("100.00"))
    app_rt.store.set("fee", "fee1", "tolerance_bucket", "zero", source="system_derived", collected_by=USER)
    ids = disclosures.send_loan_estimate(app_rt, APP, by=USER, method=METHOD)
    row = app_rt.conn.execute(
        "SELECT data_snapshot FROM communication WHERE communication_id = ?", (ids[0],)
    ).fetchone()
    snapshot = json.loads(row["data_snapshot"])
    assert snapshot["credit_request_id"] == CR
    assert snapshot["tolerance_charges"] == [{"fee_id": "fee1", "amount": "100.00", "bucket": "zero"}]
