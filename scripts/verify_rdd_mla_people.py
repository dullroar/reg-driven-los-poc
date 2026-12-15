# Run me when: you need to verify that the joined MLA input limits simulated checks to borrower references.
"""Verify person-scoped simulated MLA events without exporting status or source data.

The released MLA schema has no simulated-check method. The wire therefore
carries only complete opaque borrower references, never a simulated result,
source method, identity number, birth date, report, or a safe-harbor claim.
The in-LOS event remains labeled simulation. See 32 CFR 232.5:
https://www.govinfo.gov/content/pkg/CFR-2025-title32-vol2/pdf/CFR-2025-title32-vol2-part232.pdf
"""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

from verify_rdd_join import _http, _initialize, _native_witness, _reviewer_identity, open_session, snapshot
from verify_rdd_march import _book, _stage_synthetic_apor
from verify_rdd_portfolio import _mark_fixture, _views


def observe():
    _reviewer_identity()
    os.environ["RDD_REVIEW_REF_KEY"] = "suite-review-portfolio-test-only-2027"
    observed = []
    with tempfile.TemporaryDirectory(prefix="los-mla-people-") as folder:
        root = Path(folder)
        for name, count in (("all_person_checks", 2), ("one_person_missing", 1)):
            db = root / f"{name}.sqlite3"
            _initialize(db, root / f"seed-{name}")
            _stage_synthetic_apor(db)
            with _http(db) as api:
                selected = {}

                def record_checks(case, ids, _persona, *, limit=count, captured=selected):
                    captured["parties"] = ids["parties"]
                    app, request = ids["app"], ids["request"]
                    doc = case.ok(
                        case.api.post(
                            "/documents",
                            {
                                "application_id": app,
                                "document_type": "other",
                                "source": "Synthetic simulated military source",
                            },
                            "u-officer",
                        ),
                        "record simulation source",
                    )["document_id"]
                    endpoint = f"/applications/{app}/credit-requests/{request}/mla/checks"
                    for party in ids["parties"][:limit]:
                        body = {
                            "party_id": party,
                            "method": "simulation",
                            "result": "covered",
                            "checked_at": "2027-03-01T09:00:00-06:00",
                            "source_document_id": doc,
                            "source_reference": "Synthetic MLA check; not a real source",
                        }
                        if case.api.post(endpoint, body, "u-exam").status != 403:
                            raise ValueError("an examiner recorded a simulation check")
                        case.ok(case.api.post(endpoint, body, "u-officer"), "record simulated person check")
                    assessment = case.ok(
                        case.api.get(f"/applications/{app}/credit-requests/{request}/mla", "u-exam"),
                        "inspect scoped checks",
                    )
                    if len(assessment["checks"]) != limit or any(
                        item["method"] != "simulation" or item["safe_harbor"] != "not_established"
                        for item in assessment["checks"]
                    ):
                        raise ValueError("simulation label or safe-harbor hold changed")

                app, request, _ = _book(api, before_cd=record_checks)
                _mark_fixture(db, request)

                def verify(database, application, credit_request, examiner, *, expected=count, captured=selected):
                    with open_session(database) as rt:
                        scoped = snapshot(rt, application, credit_request, "examiner")
                    entry = next(item for item in scoped["cases"] if item["domain"] == "mla")
                    if entry["state"] != "ready" or scoped["input_digest"] != examiner["input_digest"]:
                        raise ValueError("the native MLA scope changed")
                    case = entry["case"]
                    borrowers = case.get("borrowers")
                    if expected == 2:
                        if (
                            not isinstance(borrowers, list)
                            or len(borrowers) != 2
                            or any(set(item) != {"id"} or not item["id"].startswith("ref-") for item in borrowers)
                        ):
                            raise ValueError("the complete opaque borrower binding changed")
                    elif borrowers is not None:
                        raise ValueError("an incomplete borrower list was projected")
                    if any(party in str(scoped) for party in captured["parties"]) or "Synthetic MLA check" in str(
                        scoped
                    ):
                        raise ValueError("a raw person or source escaped into the review input")
                    _native_witness(
                        scoped, examiner, {"mla": {"MLA-COVERAGE-EXCEPTION": "does_not_apply"}}, march_fixture=True
                    )

                rows, _ = _views(api, db, app, request, name, verify_native=verify)
                observed.append(
                    {
                        "scenario": name,
                        "opaque_borrowers": count if count == 2 else 0,
                        "status_transmitted": False,
                        "mla": next(item["state"] for item in rows if item["domain"] == "mla"),
                    }
                )
    return observed


if __name__ == "__main__":
    print(json.dumps(observe(), sort_keys=True))
