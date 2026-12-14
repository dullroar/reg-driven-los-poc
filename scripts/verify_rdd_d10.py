# Run me when: you need to verify scoped HPML resale dates and exact price boundaries.
"""Run me for the offline booked HPML resale witness on private loopback."""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from los.review.contract import canonical

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "test-cases"))

from flows import record  # noqa: E402
from verify_rdd_join import _http, _initialize, _reviewer_identity, open_session, snapshot  # noqa: E402
from verify_rdd_march import _book, _stage_synthetic_apor  # noqa: E402
from verify_rdd_portfolio import _mark_fixture  # noqa: E402


def main():
    revision, lock_digest = _reviewer_identity()
    reviewer = os.environ["RDD_REVIEW_ROOT"]
    python = os.environ["RDD_REVIEW_PYTHON"]
    os.environ.setdefault("RDD_REVIEW_REF_KEY", "synthetic-d10-local-reference-key-only")
    with tempfile.TemporaryDirectory(prefix="d10-offline-") as temporary:
        root = Path(temporary)
        database = root / "booked.sqlite3"
        _initialize(database, root / "seed")
        _stage_synthetic_apor(database)

        def evidence(c, ids, _persona):
            application, request, collateral = ids["app"], ids["request"], ids["collateral"]
            with open_session(database) as rt:
                row = rt.conn.execute(
                    "SELECT id FROM purpose_allocation WHERE credit_request_id=?", (request,)
                ).fetchone()
                allocation = row["id"]
            record(
                c,
                "purpose_allocation",
                allocation,
                {"use_of_proceeds": "purchase_dwelling", "property_improved_or_acquired": collateral},
                source="document",
            )
            record(
                c,
                "collateral",
                collateral,
                {
                    "seller_acquisition_date": "2026-09-01",
                    "contract_date": "2026-10-07",
                    "seller_acquisition_price": "355000.00",
                    "contract_price": "355000.00",
                },
                source="document",
            )
            documents = [
                c.ok(
                    c.api.post(
                        "/documents",
                        {"document_type": "other", "source": "Synthetic written source", "application_id": application},
                        "u-officer",
                    ),
                    "record synthetic sale source",
                )["document_id"]
                for _ in range(2)
            ]
            values = {
                "collateral_id": collateral,
                "sale_document_id": documents[0],
                "contract_document_id": documents[1],
                "rationale": "Synthetic written-source review",
                "written_sources_reviewed": True,
                "conflicting_information": False,
                "sale_price_is_actual": True,
            }
            c.ok(
                c.api.post(f"/credit-requests/{request}/hpml-prior-sale-review", {"evidence": values}, "u-uw1"),
                "review synthetic sale sources",
            )

        with _http(database) as api:
            application, request, checks = _book(api, before_cd=evidence)
            _mark_fixture(database, request)
            with open_session(database) as rt:
                scoped = snapshot(rt, application, request, "examiner")
        slot = next(entry for entry in scoped["cases"] if entry["domain"] == "hpml")
        resale = slot.get("case", {}).get("second_appraisal", {})
        if slot["state"] != "ready" or resale.get("consumer_agreement_date") != "2026-10-07":
            raise ValueError("reviewed resale evidence was not scoped to the booked request")
        if resale.get("seller_acquisition_price") != 355000 or resale.get("consumer_agreement_price") != 355000:
            raise ValueError("the selected purchase price changed")
        child = """import json,sys
from compliance_common.review import dispatch
result=dispatch(sys.stdin.buffer.read(),march_fixture=True)
item=next(x for x in result['domains'] if x['domain']=='hpml')
rules={r['rule_id']:r['outcome'] for r in item.get('decision',{}).get('rule_results',[])}
print(json.dumps({'state':item['state'],'rules':rules}))
"""
        completed = subprocess.run(
            [python, "-c", child], cwd=reviewer, input=canonical(scoped), capture_output=True, check=True, timeout=30
        )
        answer = json.loads(completed.stdout)
        if (
            answer["state"] != "evaluated"
            or answer["rules"].get("HPML-SCOPE") != "applies"
            or answer["rules"].get("HPML-SPREAD") != "does_not_apply"
        ):
            raise ValueError("native HPML disposition did not match the recorded booking")
        print(
            json.dumps(
                {
                    "mode": "explicit synthetic March APOR",
                    "booked_checks": checks,
                    "reviewer_revision": revision,
                    "lock_sha256": lock_digest,
                    "rules": {
                        key: answer["rules"].get(key) for key in ("HPML-SCOPE", "HPML-SPREAD", "HPML-APPRAISAL-SECOND")
                    },
                },
                sort_keys=True,
            )
        )


if __name__ == "__main__":
    main()
