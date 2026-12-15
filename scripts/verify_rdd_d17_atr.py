# Run me when: checking a recorded ATR conclusion against changed proposed terms.
"""Synthetic normal booking, a one-cent stale offer and the native evidence boundary.

A documented underwriter conclusion is not a hard DTI cutoff or proof that all
tradelines were identified. The 1.1 native case carries neither the LOS
underwriting conclusion nor a signed complete-tradeline assessment.
"""

import json
import os
import subprocess
import sys
import tempfile
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "test-cases"))

from harness import APPR1, OFFICER, UW1  # noqa: E402
from verify_rdd_join import _http, _initialize, _reviewer_identity, open_session, snapshot  # noqa: E402
from verify_rdd_march import _book, _stage_synthetic_apor  # noqa: E402
from verify_rdd_portfolio import _mark_fixture  # noqa: E402

from los.review.contract import canonical  # noqa: E402
from los.workflow.events import events_of  # noqa: E402


def observe():
    pin = _reviewer_identity()
    os.environ["RDD_REVIEW_REF_KEY"] = "synthetic-d17-local-reference-key-only"
    with tempfile.TemporaryDirectory(prefix="los-d17-atr-") as folder:
        root = Path(folder)
        database = root / "book.sqlite3"
        _initialize(database, root / "seed")
        _stage_synthetic_apor(database)
        with _http(database) as api:

            def action(fixture, ids, persona):
                app, request = ids["app"], ids["request"]
                result = fixture.ok(fixture.api.get(f"/credit-requests/{request}/atr", UW1), "read ATR")
                if result["conclusion"] != "can_repay" or result["details"].get("general_atr_complete") is not True:
                    raise ValueError("authorized conclusion not recorded")
                with open_session(database) as rt:
                    fact = rt.store.get("credit_request", request, "atr_evidence")
                    events = [
                        e
                        for e in events_of(rt, app, "atr_conclusion_recorded")
                        if e.payload.get("credit_request_id") == request
                        and e.payload.get("evidence_fact_id") == fact.fact_id
                    ]
                    if len(events) != 1 or events[0].recorded_by != UW1 or not events[0].evidence_document_ids:
                        raise ValueError("the underwriter event and linked evidence are not recorded")
                    linked = {
                        e.payload.get("document_id")
                        for e in events_of(rt, app, "application_document_recorded")
                        if e.occurred_at <= events[0].occurred_at and e.recorded_at <= events[0].recorded_at
                    }
                    if (
                        fact.source != "document"
                        or fact.collected_by != UW1
                        or fact.value.get("application_id") != app
                        or fact.value.get("request_id") != request
                        or fact.value.get("calculation_id") != events[0].payload.get("calculation_id")
                        or not set(events[0].evidence_document_ids).issubset(linked)
                        or fact.supporting_document_id not in events[0].evidence_document_ids
                    ):
                        raise ValueError("the recorded conclusion lost its exact linked source")
                original = persona["terms"]
                changed = {**original, "amount": format(Decimal(original["amount"]) + Decimal("0.01"), ".2f")}
                body = {"decision": "approve", "risk_rating": 3, "approved_terms": {request: changed}}
                rejected = fixture.api.post(f"/applications/{app}/decision", body, APPR1)
                codes = {item.get("code") for item in rejected.error.get("blockers", [])}
                if rejected.status != 409 or "G03_ATR_TERMS_REVIEW" not in codes:
                    raise ValueError(f"changed terms did not hold the reviewed conclusion: {rejected.status} {codes}")
                body["approved_terms"] = {request: original}
                approved = fixture.ok(
                    fixture.api.post(f"/applications/{app}/decision", body, APPR1), "approve reviewed terms"
                )
                fixture.ok(
                    fixture.api.post(f"/decisions/{approved['decision_id']}/notice", {"method": "in_person"}, OFFICER),
                    "send decision",
                )
                fixture.ok(fixture.api.post(f"/applications/{app}/commitment/accept", {}, OFFICER), "accept commitment")

            app, request, _ = _book(api, record_credit_action=action)
            _mark_fixture(database, request)

            with open_session(database) as rt:
                scoped = snapshot(rt, app, request, "examiner")
            entry = next(item for item in scoped["cases"] if item["domain"] == "atr")
            if entry["state"] != "ready":
                raise ValueError("native ATR scope changed")
            case = entry["case"]
            if any(key in case for key in ("debts_considered", "debts", "total_monthly_debt_obligations", "dti")):
                raise ValueError("unsupported LOS assessment or tradeline completeness crossed the wire")
            if not all(isinstance(case.get(key), Decimal) for key in ("apr", "apor")):
                raise ValueError("the scoped pricing facts no longer exhibit the fractional wire boundary")
            child = """import json,sys
from compliance_common.review import dispatch
response=dispatch(sys.stdin.buffer.read(), march_fixture=True)
atr=next(item for item in response['domains'] if item['domain']=='atr')
rules={row['rule_id']:row['outcome'] for row in atr.get('decision',{}).get('rule_results',[])}
print(json.dumps({'state':atr['state'],'reason':atr.get('reason'),'debt':rules.get('ATR-CONSIDER-DEBTS')}))
"""
            result = subprocess.run(
                [os.environ["RDD_REVIEW_PYTHON"], "-c", child],
                cwd=os.environ["RDD_REVIEW_ROOT"],
                input=canonical(scoped),
                capture_output=True,
                check=True,
                timeout=30,
            )
            if json.loads(result.stdout) != {
                "state": "unavailable",
                "reason": "fractional_path_unproved",
                "debt": None,
            }:
                raise ValueError(f"native debt limitation changed: {json.loads(result.stdout)}")
    if _reviewer_identity() != pin:
        raise ValueError("reviewer changed")
    return {
        "reviewed_terms": "approved_and_booked",
        "one_cent_change": "atr_gate_held",
        "underwriter_conclusion": "recorded",
        "native_atr": "unavailable",
        "scope": "synthetic_normal_booking",
    }


if __name__ == "__main__":
    print(json.dumps(observe(), sort_keys=True))
