"""Build captures the exact sources without changing the preview API."""

import json
from decimal import Decimal

from los.reports import hmda
from tests.reports.test_reports import COMPLIANCE, CR, QUARTER, hrt  # noqa: F401


def test_hmda_lineage_build_stores_selected_fact_versions(hrt):  # noqa: F811
    row = hmda.build_quarter(hrt, QUARTER, by="u-compliance", user_roles=COMPLIANCE)[0]
    raw = hrt.conn.execute(
        "SELECT sources FROM hmda_register_lineage WHERE credit_request_id = ? AND quarter = ?", (CR, QUARTER)
    ).fetchone()
    sources = json.loads(raw["sources"])
    amount = hrt.store.get("credit_request", CR, "note_amount")
    assert row["loan_amount"] == "250000.00"
    assert any(item["kind"] == "fact" and item["id"] == amount.fact_id for item in sources["loan_amount"])
    hrt.store.set(
        "credit_request",
        CR,
        "note_amount",
        Decimal("260000.00"),
        source="staff_observed",
        collected_by="u-compliance",
        change_reason="Corrected note amount.",
    )
    stored = hrt.conn.execute("SELECT sources FROM hmda_register_lineage WHERE credit_request_id = ?", (CR,)).fetchone()
    assert json.loads(stored["sources"]) == sources
