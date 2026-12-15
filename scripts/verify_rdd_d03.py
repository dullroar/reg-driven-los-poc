# Run me when: you need to verify joined counteroffer, withdrawal, and combined notice evidence.
"""Run me for the offline D03 paired counteroffer witness (private loopback only)."""

import contextlib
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

from flows import record_atr_review  # noqa: E402
from harness import APPR1, OFFICER, UW2  # noqa: E402
from verify_rdd_join import _http, _initialize, _reviewer_identity, open_session, snapshot  # noqa: E402
from verify_rdd_march import _book, _stage_synthetic_apor  # noqa: E402
from verify_rdd_portfolio import _counteroffer  # noqa: E402


class Captured(Exception):
    pass


def main():
    reviewer = Path(os.environ["RDD_REVIEW_ROOT"]).resolve()
    python = Path(os.environ["RDD_REVIEW_PYTHON"])
    if not reviewer.is_dir() or not python.is_file():
        raise ValueError("reviewer root and interpreter are required")
    revision, lock_digest = _reviewer_identity()
    os.environ.setdefault("RDD_REVIEW_REF_KEY", "synthetic-d03-local-reference-key-only")
    snapshots = {}
    with tempfile.TemporaryDirectory(prefix="d03-offline-") as temporary:
        root = Path(temporary)
        database = root / "variants.sqlite3"
        _initialize(database, root / "seed")
        _stage_synthetic_apor(database)

        def collect(label, app, request):
            with open_session(database) as rt:
                snapshots[label] = snapshot(rt, app, request, "examiner")

        def variants(fixture, ids, persona):
            app, request = ids["app"], ids["request"]
            terms = {**persona["terms"], "amount": "284000.00"}
            record_atr_review(fixture, app, request, ids["parties"], terms, persona["request"]["term_months"])
            result = fixture.ok(
                fixture.api.post(
                    f"/applications/{app}/decision",
                    {
                        "decision": "counteroffer",
                        "risk_rating": 3,
                        "reasons": ["repayment_capacity"],
                        "counteroffer_terms": {request: terms},
                        "counteroffer_expires_at": "2027-03-31",
                    },
                    APPR1,
                ),
                "record reduced counteroffer",
            )
            base = f"/decisions/{result['decision_id']}"
            fixture.ok(fixture.api.post(base + "/confirm-reasons", {}, UW2), "confirm reasons")
            collect("missing", app, request)
            fixture.ok(fixture.api.post(base + "/notice", {"method": "in_person"}, OFFICER), "send combined notice")
            collect("open", app, request)
            fixture.ok(fixture.api.post(f"/applications/{app}/counteroffer/reject", {}, OFFICER), "record refusal")
            collect("declined", app, request)
            raise Captured

        with _http(database) as api, contextlib.suppress(Captured):
            _book(api, record_credit_action=variants)
        booked = root / "accepted.sqlite3"
        _initialize(booked, root / "seed-accepted")
        _stage_synthetic_apor(booked)
        with _http(booked) as api:
            app, request, _ = _book(api, record_credit_action=_counteroffer)
            with open_session(booked) as rt:
                snapshots["accepted"] = snapshot(rt, app, request, "examiner")
        if set(snapshots) != {"missing", "open", "declined", "accepted"}:
            raise ValueError("counteroffer variants incomplete")
        child = """import json, sys
from compliance_common.review import dispatch
result = dispatch(sys.stdin.buffer.read(), march_fixture=True)
ecoa = next(x for x in result['domains'] if x['domain'] == 'ecoa')
rules = {r['rule_id']:r['outcome'] for r in ecoa.get('decision', {}).get('rule_results', [])}
print(json.dumps({'state': ecoa['state'], 'rules': rules}))
"""
        expected = {
            "missing": "unable_to_determine",
            "open": "unable_to_determine",
            "declined": "applies",
            "accepted": "does_not_apply",
        }
        result = {}
        for label, scoped in snapshots.items():
            slot = next(entry for entry in scoped["cases"] if entry["domain"] == "ecoa")
            case = slot["case"]
            if label == "missing" and ("notice" in case or "counteroffer" in case):
                raise ValueError("missing notice became an asserted fact")
            if label in {"open", "declined", "accepted"}:
                notice = case.get("notice", {})
                if (
                    notice.get("written") is not True
                    or notice.get("reasons_basis") != "statement_of_reasons"
                    or not all(
                        notice.get("contents", {}).get(k) is True
                        for k in (
                            "action_statement",
                            "creditor_name_address",
                            "ecoa_notice",
                            "agency_name_address",
                            "reasons_or_right_disclosure",
                        )
                    )
                    or "specific_reasons" in notice
                ):
                    raise ValueError(
                        f"message content proof is incomplete or infers specific reasons: {label} {notice}"
                    )
                evidence = {item["field"]: item for item in scoped["evidence"] if item["domain"] == "ecoa"}
                if evidence["/notice/date"]["source_ref"] != evidence["/counteroffer/notice_date"]["source_ref"]:
                    raise ValueError("the combined dates do not share actual source evidence")
            output = subprocess.run(
                [str(python), "-c", child],
                cwd=reviewer,
                input=canonical(scoped),
                capture_output=True,
                check=True,
                timeout=30,
            )
            evaluated = json.loads(output.stdout)
            rules = evaluated["rules"]
            if evaluated["state"] != "evaluated" or rules.get("ECOA-ADVERSE-ACTION") != expected[label]:
                raise ValueError(f"unexpected native disposition: {label}")
            if rules.get("ECOA-NOTICE-TIMING") != "unable_to_determine":
                raise ValueError("unproved completion date changed timing")
            if label == "declined" and (
                rules.get("ECOA-NOTICE-CONTENT") != "satisfied"
                or rules.get("ECOA-REASONS-SPECIFIC") != "unable_to_determine"
            ):
                raise ValueError("native notice content or unproved reason specificity changed")
            if label == "declined" and rules.get("ECOA-NOTICE-TIMING-COUNTEROFFER") != "satisfied":
                raise ValueError("combined notice timing was not confirmed")
            result[label] = {
                "adverse": rules["ECOA-ADVERSE-ACTION"],
                "notice_timing": rules["ECOA-NOTICE-TIMING"],
                "notice_content": rules.get("ECOA-NOTICE-CONTENT"),
                "reasons_specific": rules.get("ECOA-REASONS-SPECIFIC"),
                "counteroffer_timing": rules.get("ECOA-NOTICE-TIMING-COUNTEROFFER"),
            }
        print(
            json.dumps(
                {
                    "mode": "explicit synthetic March",
                    "reviewer_revision": revision,
                    "lock_sha256": lock_digest,
                    "cases": result,
                },
                sort_keys=True,
            )
        )


if __name__ == "__main__":
    main()
