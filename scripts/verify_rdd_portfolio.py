"""Run me when: I verify native booked and adverse-action evidence through both suite consumers."""

from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta
from decimal import Decimal
from functools import partial
from pathlib import Path
from urllib.parse import urlsplit

from los.review.contract import DOMAINS, _wire
from los.review.hpml import MARCH_FIXTURE_REQUEST

ROOT = Path(__file__).resolve().parents[1]
DECISIONS = tuple(f"D{number:02d}" for number in range(1, 26))
OBSERVED = {"satisfied", "not_satisfied", "not_applicable", "review_required", "unable_to_determine"}


def validate_fixture_inventory(directory, native, decisions):
    """Require independent positive, changed and missing examples for the released directory."""
    if [row["key"] for row in directory["domains"]] != list(DOMAINS) or directory["auditor"]["key"] != "auditor":
        raise ValueError("the fixture directory must list the 18 domains and separate auditor")
    if [row["domain"] for row in native] != list(DOMAINS):
        raise ValueError("native fixtures omit or duplicate a domain")
    for entry, domain in zip(native, directory["domains"], strict=True):
        authority = urlsplit(domain["authority_url"])
        if authority.scheme != "https" or not authority.hostname or not entry["citation"]:
            raise ValueError(f"fixture authority is missing for {entry['domain']}")
        complete, changed, missing = (entry[name] for name in ("complete", "changed", "insufficient"))
        if not complete["case"] or not changed["case"] or complete["case"] == changed["case"]:
            raise ValueError(f"native fixture lacks a changed input for {entry['domain']}")
        if not complete["target"] or not changed["target"] or complete["expected"] == changed["expected"]:
            raise ValueError(f"native fixture lacks a changed outcome for {entry['domain']}")
        if missing["state"] != "missing" or missing["expected"] != "not_run" or not missing["reason"]:
            raise ValueError(f"native fixture hides a missing disposition for {entry['domain']}")
    if [row["decision"] for row in decisions] != list(DECISIONS):
        raise ValueError("the lender vectors must account for D01 through D25")
    if any(not all(row.get(key) for key in ("key", "row_id", "expected", "selector", "as_of")) for row in decisions):
        raise ValueError("a lender vector lacks its source and expected outcome")


def _released_document(lock, relative):
    payload = ROOT / "suite_data"
    manifest = (payload / "manifest.json").read_bytes()
    if hashlib.sha256(manifest).hexdigest() != lock["manifest_sha256"]:
        raise ValueError("the installed manifest changed")
    rows = [row for row in json.loads(manifest)["core"]["files"] if row["path"] == relative]
    path = payload / relative
    if len(rows) != 1 or path.is_symlink():
        raise ValueError(f"unsealed fixture path {relative}")
    raw = path.read_bytes()
    if len(raw) != rows[0]["bytes"] or hashlib.sha256(raw).hexdigest() != rows[0]["sha256"]:
        raise ValueError(f"fixture bytes changed for {relative}")
    return json.loads(raw)


def fixture_inventory():
    """Read the fixture inputs from the authenticated installed bundle."""
    lock, contracts, _ = _wire()
    directory = contracts["contracts/directory.json"]
    native = _released_document(lock, "vectors/domain-cases.json")["domains"]
    decisions = _released_document(lock, "vectors/lender-mutations.json")["vectors"]
    validate_fixture_inventory(directory, native, decisions)
    return lock


def _case_state(review, case):
    rows = review["domains"]
    if [row["domain"] for row in rows] != list(DOMAINS):
        raise ValueError(f"{case} has an incomplete domain list")
    proofs = review["view"]["comparisons"]
    matched = {"match", "conflict", "different_scope"}
    expected = {row["domain"]: row["comparison"] for row in rows if row["comparison"] in matched}
    seen = {entry["domain"]: entry["proof"]["status"] for entry in proofs}
    if len(seen) != len(proofs) or seen != expected:
        raise ValueError(f"{case} claims a comparison without matching proof")
    for row in rows:
        if row["state"] in {"not_run", "unavailable", "missing_proof", "unable_to_determine"} and not row.get("reason"):
            raise ValueError(f"{case} omits the reason for {row['domain']}")
    return [{"case": case, **row} for row in rows]


def _views(api, database, application, request, label, *, verify_native=None):
    from verify_rdd_join import _checked, _database_digest

    path = f"/applications/{application}/credit-requests/{request}/compliance-review"
    before = _database_digest(database)
    answers = []
    for actor, role in (("u-officer", "loan_officer"), ("u-exam", "examiner")):
        response = _checked(api.get(path, actor))
        answer = response.json()
        if response.headers.get("cache-control") != "no-store" or answer["availability"] != "available":
            raise ValueError(f"{label} did not return the private review")
        review = answer["review"]
        if (review["role"], review["view"]["kind"]) != (role, role):
            raise ValueError(f"{label} gave a role the wrong view")
        answers.append(review)
    officer, examiner = answers
    for key in ("input_digest", "decision_digest", "comparison_digest", "domains", "auditor"):
        if officer[key] != examiner[key]:
            raise ValueError(f"{label} disagrees between the two views for {key}")
    if set(officer["view"]) != {"kind", "summary", "actions"}:
        raise ValueError(f"{label} exposed examiner fields to the officer")
    if verify_native is not None:
        verify_native(database, application, request, examiner)
    if api.get(path, "u-officer2").status_code != 403 or _database_digest(database) != before:
        raise ValueError(f"{label} allowed an unassigned actor or changed the database")
    return _case_state(examiner, label), examiner["auditor"]["state"]


def _unavailable_helper(api, database, application, request):
    from verify_rdd_join import _checked, _database_digest

    before = _database_digest(database)
    path = f"/applications/{application}/credit-requests/{request}/compliance-review"
    reviewer = os.environ.pop("RDD_REVIEW_ROOT")
    try:
        response = _checked(api.get(path, "u-exam"))
    finally:
        os.environ["RDD_REVIEW_ROOT"] = reviewer
    if response.json().get("availability") != "unavailable" or "review" in response.json():
        raise ValueError("the reviewer returned a result after the helper was disabled")
    if response.headers.get("cache-control") != "no-store" or _database_digest(database) != before:
        raise ValueError("helper failure changed the database or returned a cacheable response")


def _mark_fixture(database, request):
    from los.operations.registry import open_session

    with open_session(database) as runtime:
        runtime.conn.execute("INSERT INTO app_setting (key, value) VALUES (?, ?)", (MARCH_FIXTURE_REQUEST, request))
        runtime.conn.commit()


def _denial(api, database):
    from cases import d, deny, outcomes, to_underwriting
    from flows import build_business, set_clock
    from harness import OFFICER, UW2, Api, Case, CaseResult

    fixture = Case(Api(str(api.client.base_url)), CaseResult("MARCH-DENIAL", "Scoped denial and written notice"))
    set_clock(fixture, "2027-03-22")
    ids = build_business(fixture, d.REINHOLT)
    app, request = ids["app"], ids["request"]
    fixture.ok(
        fixture.api.post(f"/applications/{app}/assignment", {"assigned_officer_user_id": OFFICER}, OFFICER),
        "assign the review to the acting officer",
    )
    outcomes(fixture, app)
    to_underwriting(fixture, app)
    set_clock(fixture, "2027-03-23")
    decided = deny(fixture, app)
    _mark_fixture(database, request)
    waiting = _views(api, database, app, request, "denial_before_notice")
    base = f"/decisions/{decided['decision_id']}"
    fixture.ok(fixture.api.post(base + "/confirm-reasons", {}, UW2), "the second reviewer confirms the reasons")
    fixture.ok(fixture.api.post(base + "/notice", {"method": "us_mail"}, OFFICER), "record the written denial notice")
    sent = _views(api, database, app, request, "denial_after_notice")
    for rows, _ in (waiting, sent):
        for key in ("brr", "ecoa"):
            if next(row for row in rows if row["domain"] == key)["state"] not in OBSERVED:
                raise ValueError(f"{key} did not evaluate the recorded denial")
    return (waiting, sent)


def _book_farm(api):
    """Run the existing HP-02 booking and retain only the review scope."""
    from cases import hp02
    from flows import child
    from harness import OFFICER, Api, Case, CaseResult, CheckFailed

    fixture = Case(Api(str(api.client.base_url)), CaseResult("HP-02", "Booked agricultural LLC"))
    selected = {}

    def assign(case, ids, persona):
        selected.update(application=ids["app"], request=ids["request"])
        # Explicit synthetic fixture act: the operations use the listed county.
        address = {**persona["entity"]["address"], "address_type": "operations"}
        child(case, "party", ids["primary"], "address", address, source="applicant_stated")
        case.ok(
            case.api.post(f"/applications/{ids['app']}/assignment", {"assigned_officer_user_id": OFFICER}, OFFICER),
            "assign the review officer",
        )

    try:
        hp02(fixture, checkpoint=assign)
    except CheckFailed as error:
        raise ValueError(f"booked farm workflow failed at {error}") from None
    if not fixture.result.passed or not selected:
        raise ValueError("the booked farm workflow did not pass")
    return selected["application"], selected["request"]


def _record_ybs_experience(fixture, ids, earliest, latest):
    from flows import record
    from harness import OFFICER, UW1

    app, request, subject = ids["app"], ids["request"], ids["primary"]
    link = next(row["application_party_id"] for row in ids["overview"]["parties"] if row["party_id"] == subject)
    observed = fixture.ok(fixture.api.get("/about", OFFICER), "read the observation clock")["now"]
    day = observed[:10]
    doc = fixture.ok(
        fixture.api.post(
            "/documents",
            {"application_id": app, "document_type": "other", "source": "Synthetic signed farming attestation"},
            OFFICER,
        ),
        "record the synthetic farming document",
    )["document_id"]
    statement = f"Fictional March farm attestation: commenced farming between {earliest} and {latest}."
    record(
        fixture,
        "document",
        doc,
        {"effective_date": day, "hash": hashlib.sha256(statement.encode()).hexdigest()},
        source="document",
    )

    def versions(entity, identity):
        response = fixture.ok(
            fixture.api.get(f"/entities/{entity}/{identity}/facts", UW1), f"read {entity} evidence versions"
        )
        return {name: fact["fact_id"] for name, fact in response["facts"].items()}

    membership = versions("application_party", link)
    party = versions("party", subject)
    credit = versions("credit_request", request)
    observation = {
        "application_id": app,
        "request_id": request,
        "application_party_id": link,
        "subject_id": subject,
        "earliest_start": earliest,
        "latest_start": latest,
        "planned_origination_date": day,
        "observed_at": observed,
        "document_id": doc,
        "role_fact_id": membership["role"],
        "liability_fact_id": membership["liability"],
        "signs_note_fact_id": membership["signs_note"],
        "party_kind_fact_id": party["party_kind"],
        "planned_date_fact_id": credit["expected_closing_date"],
        "previous_fact_id": None,
    }
    fixture.ok(
        fixture.api.post(
            f"/entities/credit_request/{request}/facts",
            {
                "values": {"ybs_experience_evidence": json.dumps(observation)},
                "source": "document",
                "as_of_date": day,
                "supporting_document_id": doc,
            },
            UW1,
        ),
        "record the farming experience date range",
    )


def _book_farm_person(api, experience):
    from cases import book_agricultural_offer, d, record_activity_for_offer, record_ybs_scope
    from flows import assign_originating_office, build_business, set_clock
    from harness import OFFICER, Api, Case, CaseResult, CheckFailed

    fixture = Case(Api(str(api.client.base_url)), CaseResult("MARCH-YBS", "Booked sole primary natural person"))
    person = d.BRANDT["entity"]
    persona = {
        **d.HARTWIG,
        "entity": {
            **person,
            "facts": {
                **person["facts"],
                "year_began_farming": "2017",
                "gross_revenue_prior_fy": "480000.00",
            },
        },
        "owners": [],
        "expected_closing_date": "2027-03-04",
        "settlement_agent": "Synthetic sole-producer operating account",
    }
    try:
        set_clock(fixture, "2027-03-01")
        ids = build_business(fixture, persona)
        app, request = ids["app"], ids["request"]
        fixture.ok(
            fixture.api.post(f"/applications/{app}/assignment", {"assigned_officer_user_id": OFFICER}, OFFICER),
            "assign the review officer",
        )
        assign_originating_office(fixture, app)
        record_activity_for_offer(fixture, request, "Synthetic sole producer's farm operating plan")
        record_ybs_scope(
            fixture, request, "producer", "production_intermediate_term", "included", "Synthetic sole producer record"
        )
        set_clock(fixture, persona["expected_closing_date"])
        if experience is not None:
            _record_ybs_experience(fixture, ids, *experience)
        book_agricultural_offer(fixture, ids, persona)
    except CheckFailed as error:
        detail = fixture.result.checks[-1].detail
        raise ValueError(f"booked single-borrower farm workflow failed at {error}: {detail}") from None
    if not fixture.result.passed:
        failed = next(check for check in fixture.result.checks if not check.passed)
        raise ValueError(f"booked single-borrower farm workflow failed: {failed}")
    return app, request


def _verify_ybs_experience(database, application, request, examiner, *, expected):
    from verify_rdd_join import _native_witness, open_session, snapshot

    with open_session(database) as runtime:
        scoped = snapshot(runtime, application, request, "examiner")
    if scoped["input_digest"] != examiner["input_digest"]:
        raise ValueError("the farm experience review no longer matches the scoped snapshot")
    entry = next(item for item in scoped["cases"] if item["domain"] == "ybs")
    if expected is None:
        if entry["state"] != "not_run" or "supplement" in entry:
            raise ValueError("an undocumented start year reached the native experience assessment")
        _native_witness(scoped, examiner, {})
        return
    case = entry.get("case", {})
    subjects = case.get("subjects", [])
    if (
        entry["state"] != "ready"
        or case["loan_origination_date"] != "2027-03-04"
        or len(subjects) != 1
        or set(subjects[0]) != {"id", "type", "is_agricultural_producer"}
        or subjects[0]["type"] != "person"
        or case["primary_obligor_ids"] != [subjects[0]["id"]]
    ):
        raise ValueError("the native experience assessment lacks documented single-borrower origination evidence")
    _native_witness(scoped, examiner, {"ybs": {"YBS-PERSON-BEGINNING-EXPERIENCE": expected}})


def _verify_farm_eligibility(database, application, request, examiner):
    from verify_rdd_join import _native_witness, open_session, snapshot

    with open_session(database) as runtime:
        scoped = snapshot(runtime, application, request, "examiner")
    if scoped["input_digest"] != examiner["input_digest"]:
        raise ValueError("the farm review no longer matches the scoped snapshot")
    entry = next(item for item in scoped["cases"] if item["domain"] == "elig")
    if (
        entry["state"] != "ready"
        or entry["case"].get("borrower_type") != "legal_entity"
        or entry["case"].get("produces_agricultural_products") is not True
    ):
        raise ValueError("the farm borrower did not yield its recorded eligibility facts")
    if "eligibility_basis" in entry["case"] or "lender_kind" in entry["case"]:
        raise ValueError("the farm review inferred an undocumented lender or relied-on path")
    territory = next(item for item in scoped["cases"] if item["domain"] == "terr")
    if (
        territory["state"] != "ready"
        or territory["case"].get("operations_location") != "wholly_within"
        or "similar_credit_institutions" in territory["case"]
    ):
        raise ValueError("the explicitly modeled farm charter or peer-roster hold changed")
    hvcre = next(item for item in scoped["cases"] if item["domain"] == "hvcre")
    if (
        hvcre["state"] != "ready"
        or hvcre["case"].get("credit_facility_amount") != 425000
        or "secured_by_land_or_improved_real_property" in hvcre["case"]
        or "primarily_finances_adc" in hvcre["case"]
    ):
        raise ValueError("the recorded crop collateral or HVCRE scope changed")
    _native_witness(scoped, examiner, {"hvcre": {"HVCRE-EXCL-SMALL-LOAN": "applies"}}, march_fixture=True)


def _counteroffer(fixture, ids, persona):
    from flows import record_atr_review
    from harness import APPR1, OFFICER, UW2

    app, request = ids["app"], ids["request"]
    reduced = {**persona["terms"], "amount": "284000.00"}
    record_atr_review(fixture, app, request, ids["parties"], reduced, persona["request"]["term_months"])
    response = fixture.api.post(
        f"/applications/{app}/decision",
        {
            "decision": "counteroffer",
            "risk_rating": 3,
            "reasons": ["repayment_capacity"],
            "counteroffer_terms": {request: reduced},
            "counteroffer_expires_at": "2027-03-31",
        },
        APPR1,
    )
    if response.status != 200:
        codes = [row.get("code") for row in response.error.get("blockers", [])]
        raise ValueError(f"counteroffer refused: HTTP {response.status} {response.error.get('code')} {codes}")
    result = fixture.ok(response, "record a counteroffer for a lower mortgage amount")
    base = f"/decisions/{result['decision_id']}"
    fixture.ok(fixture.api.post(base + "/confirm-reasons", {}, UW2), "confirm the counteroffer reasons")
    fixture.ok(fixture.api.post(base + "/notice", {"method": "in_person"}, OFFICER), "give the counteroffer notice")
    fixture.ok(fixture.api.post(f"/applications/{app}/counteroffer/accept", {}, OFFICER), "record acceptance")
    fixture.ok(fixture.api.post(f"/applications/{app}/commitment/accept", {}, OFFICER), "accept the closing commitment")
    persona["terms"] = reduced


def _electronic_estimate(fixture, ids):
    from flows import set_clock
    from harness import OFFICER

    sent = datetime.fromisoformat("2027-03-01T11:00:00-06:00")
    set_clock(fixture, sent.isoformat())
    base = f"/applications/{ids['app']}"

    def evidence(party, kind, minutes_before, details):
        recorded_at = sent - timedelta(minutes=minutes_before)
        fixture.ok(
            fixture.api.post(
                base + "/electronic-delivery-evidence",
                {
                    "kind": kind,
                    "party_id": party,
                    "occurred_at": recorded_at.isoformat(),
                    "evidence": {"reference": f"March electronic estimate {kind}", **details},
                },
                OFFICER,
            ),
            f"record the sourced electronic {kind}",
        )

    for party in ids["parties"]:
        evidence(party, "agreement", 80, {})
        evidence(party, "delivery", 60, {"notice_id": "N-08-LE", "retainable": True, "form": "pdf"})
        evidence(
            party,
            "consumer_consent",
            20,
            {
                "disclosures_at": (sent - timedelta(minutes=55)).isoformat(),
                "hardware_statement_at": (sent - timedelta(minutes=40)).isoformat(),
                "confirmation_at": (sent - timedelta(minutes=10)).isoformat(),
                "affirmative": True,
                "electronic_confirmation": True,
                "access_demonstrated": True,
                "required_statement_complete": True,
                "hardware_statement_complete": True,
                "notice_ids": ["N-08-LE"],
                "form": "pdf",
            },
        )
    return fixture.ok(
        fixture.api.post(
            base + "/notices/N-08-LE/send",
            {"method": "electronic", "credit_request_id": ids["request"], "recipient_party_id": ids["primary"]},
            OFFICER,
        ),
        "send the scoped electronic Loan Estimate",
    )


def _withdrawal_before_cd(fixture, ids, _persona):
    """Record a scoped receipt and show a later electronic send is refused."""
    from flows import set_clock
    from harness import OFFICER

    set_clock(fixture, "2027-03-01T11:10:00-06:00")
    base = f"/applications/{ids['app']}"
    for kind, occurred, detail in (
        ("delivery", "2027-03-01T11:04:00-06:00", {"notice_id": "N-08-CD", "retainable": True, "form": "pdf"}),
        (
            "withdrawal",
            "2027-03-01T11:05:00-06:00",
            {
                "notice_ids": ["N-08-LE", "N-08-CD"],
                "received_at": "2027-03-01T11:05:00-06:00",
                "effective_at": "2027-03-01T11:07:00-06:00",
            },
        ),
    ):
        fixture.ok(
            fixture.api.post(
                base + "/electronic-delivery-evidence",
                {
                    "party_id": ids["primary"],
                    "kind": kind,
                    "occurred_at": occurred,
                    "evidence": {"reference": "Synthetic D04 evidence", **detail},
                },
                OFFICER,
            ),
            "record the scoped electronic evidence",
        )
    refused = fixture.api.post(
        base + "/notices/N-08-CD/send",
        {"method": "electronic", "recipient_party_id": ids["primary"]},
        OFFICER,
    )
    if refused.status == 200 or "withdraw" not in str(refused.error).lower():
        raise ValueError(f"withdrawal refusal unexpected: HTTP {refused.status} {refused.error.get('code')}")


def _verify_withdrawal(database, application, request, examiner):
    from verify_rdd_join import _native_witness, open_session, snapshot

    with open_session(database) as runtime:
        scoped = snapshot(runtime, application, request, "examiner")
    entry = next(item for item in scoped["cases"] if item["domain"] == "esign")
    if scoped["input_digest"] != examiner["input_digest"] or entry["state"] != "ready":
        raise ValueError("withdrawal review scope changed")
    if entry["case"].get("withdrawal") != {
        "withdrew": True,
        "received_date": "2027-03-01",
        "effective_date": "2027-03-01",
    }:
        raise ValueError("the scoped recorded withdrawal was not preserved")
    if "electronic_records" in entry["case"]:
        raise ValueError("the fixture inferred a complete electronic record inventory")
    _native_witness(
        scoped, examiner, {"esign": {"ESIGN-CONSENT-NOT-WITHDRAWN": "unable_to_determine"}}, march_fixture=True
    )


def _verify_booked_home(database, application, request, examiner):
    """Verify the same booked pricing scope reaches HPML and HMDA."""
    from verify_rdd_join import _native_witness, open_session, snapshot
    from verify_rdd_march import _compare_native_hpml

    _compare_native_hpml(database, application, request, examiner)
    with open_session(database) as runtime:
        scoped = snapshot(runtime, application, request, "examiner")
    entries = {entry["domain"]: entry for entry in scoped["cases"]}
    hmda, hpml = entries["hmda"], entries["hpml"]
    if hmda["state"] != "ready" or hpml["state"] != "ready":
        raise ValueError("the booked loan did not supply HMDA and HPML cases")
    values = hmda["case"]
    if (
        values["action_taken"] != "originated"
        or values["amount"] != 285000
        or values["apr"] != hpml["case"]["apr"]
        or values["apor"] != hpml["case"]["apor"]
        or "reported_rate_spread" in values
        or "lar" in values
    ):
        raise ValueError("the booked HMDA scope or unfiled register limitation changed")
    proofs = {(item["domain"], item["field"]): item for item in scoped["evidence"]}
    for field in ("/apr", "/apor"):
        if proofs["hmda", field]["source_ref"] != proofs["hpml", field]["source_ref"]:
            raise ValueError("the HMDA and HPML pricing sources differ")
    if scoped["version"] == "1.2":
        vmi = entries["vmi"]
        case = vmi.get("case", {})
        receipt = proofs["vmi", "/supplement/application_date"]
        intake = proofs["brr", "/application_date"]
        if (
            vmi["state"] != "ready"
            or vmi["supplement"]["application_date"] != "2027-03-01"
            or case.get("primarily_purchase_or_refinance") is not True
            or case.get("applicant_natural_person") is not True
            or case.get("co_applicant_present") is not True
            or "monitoring" in case
            or any(
                receipt[key] != intake[key] for key in ("source_ref", "source_version", "effective_at", "recorded_at")
            )
        ):
            raise ValueError("the booked VMI case lacks its same-source intake and coverage facts")
        _native_witness(
            scoped,
            examiner,
            {"vmi": {"VMI-COVERAGE": "applies", "VMI-REQUEST": "unable_to_determine"}},
            march_fixture=True,
        )


def _verify_reduced_amounts(database, application, request, examiner):
    from verify_rdd_join import open_session, snapshot

    with open_session(database) as runtime:
        scoped = snapshot(runtime, application, request, "examiner")
        terms = runtime.conn.execute(
            "SELECT stage, amount FROM term_set WHERE credit_request_id=? ORDER BY term_set_id", (request,)
        ).fetchall()
    cases = {entry["domain"]: entry.get("case", {}) for entry in scoped["cases"]}
    if scoped["input_digest"] != examiner["input_digest"]:
        raise ValueError("the booked counteroffer no longer matches the reviewed snapshot")
    brr, ecoa = cases["brr"], cases["ecoa"]
    action = ecoa.get("counteroffer", {})
    if (
        brr.get("requested_amount") != Decimal("285000.00")
        or brr.get("approved_amount") != Decimal("284000.00")
        or [(row["stage"], Decimal(row["amount"])) for row in terms]
        != [(stage, Decimal("284000.00")) for stage in ("approved", "executed", "booked")]
        or ecoa.get("decision_type") != "counteroffer"
        or action.get("accepted") is not True
        or action.get("notice_sent") is not True
    ):
        raise ValueError("the accepted counteroffer no longer preserves requested, offered and booked facts")


def _ledgers(reviewer):
    from check_rdd_issues import check_document, check_native_snapshot

    original, seeds = check_document(ROOT)
    check_native_snapshot(ROOT, original, seeds)
    helper = Path(os.environ["RDD_REVIEW_PYTHON"])
    check = subprocess.run(
        [str(helper), "scripts/check_rdd_issues.py"],
        cwd=reviewer,
        capture_output=True,
        check=True,
        timeout=30,
        env={"PYTHONDONTWRITEBYTECODE": "1", "PYTHONNOUSERSITE": "1", "PYTHONUTF8": "1"},
    )
    if b"323 frozen issue IDs accounted for" not in check.stdout or len(original) != 63:
        raise ValueError("the joined issue receipt must cover 63 LOS and 323 Compliance entries")
    return 386


def _decision_results(witnessed):
    """Convert runner results into stable, ordered acceptance evidence."""
    from verify_rdd_decisions import SCOPES

    return sorted(
        (
            {
                "decision": row["decision"],
                "status": "verified" if row["state"] == "partial" else "failed",
                "witness": row["witness"],
                "evidence_scope": SCOPES.get(row["decision"], "paired_applicable_readers"),
                "hold": row["hold"],
                **({"reason": row["reason"]} if "reason" in row else {}),
            }
            for row in witnessed
        ),
        key=lambda row: row["decision"],
    )


def observe(*, full_decisions=False):
    """Run real March workflows and capture stable domain states by scenario."""
    sys.path.insert(0, str(ROOT / "test-cases"))
    from verify_rdd_decisions import WITNESSES, _git, run_witnesses
    from verify_rdd_join import _http, _initialize, _reviewer_identity
    from verify_rdd_march import _book, _source_hash, _stage_synthetic_apor

    lock = fixture_inventory()
    identity, digest = _reviewer_identity()
    revision = _git("rev-parse", "HEAD")
    if full_decisions and (len(revision) != 40 or _git("status", "--porcelain", "--untracked-files=all")):
        raise ValueError("LOS checkout must be clean for the joined witness run")

    def input_hash():
        digest = hashlib.sha256(_source_hash().encode())
        digest.update(Path(__file__).read_bytes())
        digest.update((ROOT / "scripts/verify_rdd_decisions.py").read_bytes())
        for _, witness, _, _ in WITNESSES:
            for name in witness.split(","):
                path = ROOT / name if name.startswith("tests/") else ROOT / "scripts" / name
                digest.update(path.read_bytes())
        # Explicit transitive helpers imported by the witness test shards.
        for name in (
            "scripts/check_rdd_issues.py",
            "docs/rdd-issues.csv",
            "docs/rdd-issues.json",
            "docs/rdd-mapping.csv",
            "tests/deadlines/test_score_duty_regression.py",
            "tests/notices/test_n04_n11.py",
            "tests/reports/test_reports.py",
            "tests/review/test_fcra_mapping.py",
            "tests/services/test_a13_shared_eir.py",
            "tests/services/test_disclosures.py",
            "tests/services/test_pricing.py",
            "tests/test_rdd_retention_committee.py",
        ):
            digest.update(name.encode())
            digest.update((ROOT / name).read_bytes())
        return digest.hexdigest()

    source = input_hash()
    issues = _ledgers(Path(os.environ["RDD_REVIEW_ROOT"]))
    saved = os.environ.get("RDD_REVIEW_REF_KEY")
    os.environ["RDD_REVIEW_REF_KEY"] = "suite-review-portfolio-test-only-2027"
    try:
        with tempfile.TemporaryDirectory(prefix="los-rdd-portfolio-") as folder:
            root = Path(folder)
            booking, denial, counteroffer, farm, withdrawal = (
                root / f"{name}.sqlite3" for name in ("booking", "denial", "counteroffer", "farm", "withdrawal")
            )
            _initialize(booking, root / "book-seed")
            _stage_synthetic_apor(booking)
            _initialize(denial, root / "denial-seed")
            _initialize(counteroffer, root / "counteroffer-seed")
            _stage_synthetic_apor(counteroffer)
            _initialize(farm, root / "farm-seed")
            _initialize(withdrawal, root / "withdrawal-seed")
            _stage_synthetic_apor(withdrawal)
            with _http(booking) as api:
                app, request, _ = _book(api, send_estimate=_electronic_estimate)
                _mark_fixture(booking, request)
                booked = _views(api, booking, app, request, "booked_home", verify_native=_verify_booked_home)
                states = {row["domain"]: row["state"] for row in booked[0]}
                if states["esign"] not in OBSERVED:
                    raise ValueError("the electronic estimate did not reach the native consent review")
                if states["hmda"] != "unable_to_determine":
                    raise ValueError("the booked HMDA native limitation changed")
                if states["mla"] != "not_applicable":
                    raise ValueError("the evidenced residential mortgage did not reproduce the native MLA exception")
                _unavailable_helper(api, booking, app, request)
            with _http(denial) as api:
                scenarios = [booked, *_denial(api, denial)]
            with _http(counteroffer) as api:
                app, request, _ = _book(api, record_credit_action=_counteroffer)
                _mark_fixture(counteroffer, request)
                accepted = _views(
                    api, counteroffer, app, request, "booked_counteroffer", verify_native=_verify_reduced_amounts
                )
                compared = {row["domain"] for row in accepted[0] if row["comparison"] == "different_scope"}
                if compared != {"trid", "ecoa"}:
                    raise ValueError("booked counteroffer did not distinguish the two observed receipt events")
                scenarios.append(accepted)
            with _http(farm) as api:
                app, request = _book_farm(api)
                _mark_fixture(farm, request)
                farm_review = _views(api, farm, app, request, "booked_farm", verify_native=_verify_farm_eligibility)
                if next(row for row in farm_review[0] if row["domain"] == "hvcre")["state"] != "satisfied":
                    raise ValueError("the farm crop-collateral HVCRE result changed")
                if next(row for row in farm_review[0] if row["domain"] == "terr")["state"] not in OBSERVED:
                    raise ValueError("the farm did not reach the modeled territory review")
                if next(row for row in farm_review[0] if row["domain"] == "elig")["state"] != "unable_to_determine":
                    raise ValueError("the booked farm eligibility limitation changed")
                scenarios.append(farm_review)
            experience_cases = (
                ("booked_farm_experience", ("2017-03-05", "2017-03-25"), "eligible"),
                ("booked_farm_crossing", ("2017-03-02", "2017-03-05"), "review_required"),
                ("booked_farm_without_attestation", None, None),
            )
            for label, dates, expected in experience_cases:
                database = root / f"{label}.sqlite3"
                _initialize(database, root / f"{label}-seed")
                with _http(database) as api:
                    app, request = _book_farm_person(api, dates)
                    observed = _views(
                        api,
                        database,
                        app,
                        request,
                        label,
                        verify_native=partial(_verify_ybs_experience, expected=expected),
                    )
                    state = next(row["state"] for row in observed[0] if row["domain"] == "ybs")
                    if (expected is None and state != "not_run") or (expected is not None and state not in OBSERVED):
                        raise ValueError(f"{label} did not yield the expected YBS evidence disposition")
                    scenarios.append(observed)
            with _http(withdrawal) as api:
                app, request, _ = _book(api, send_estimate=_electronic_estimate, before_cd=_withdrawal_before_cd)
                _mark_fixture(withdrawal, request)
                result = _views(api, withdrawal, app, request, "booked_withdrawal", verify_native=_verify_withdrawal)
                scenarios.append(result)
    finally:
        if saved is None:
            os.environ.pop("RDD_REVIEW_REF_KEY", None)
        else:
            os.environ["RDD_REVIEW_REF_KEY"] = saved
    decision_results = None
    if full_decisions:
        witnessed = run_witnesses()
        decision_results = _decision_results(witnessed)
        for result in decision_results:
            if result["status"] == "failed":
                print(f"{result['decision']}: {result['reason']}", file=sys.stderr, flush=True)
    if (
        _reviewer_identity() != (identity, digest)
        or input_hash() != source
        or (
            full_decisions
            and (_git("rev-parse", "HEAD") != revision or _git("status", "--porcelain", "--untracked-files=all"))
        )
    ):
        raise ValueError("portfolio inputs changed during verification")
    vmi_proof = (
        {"booked_home vmi": "recorded application receipt and purchase coverage; monitoring remains restricted"}
        if lock["contract_version"] == "1.2"
        else {}
    )
    return {
        "bundle": lock["bundle_id"],
        "lock": digest,
        "reviewer": identity,
        "los": source,
        "issues": issues,
        "rows": [row for rows, _ in scenarios for row in rows],
        "auditor": {rows[0]["case"]: audit for rows, audit in scenarios},
        "native_checks": {
            "booked_home hpml": "matched spread inputs and classification",
            "booked_home hmda": "same scoped APR and APOR; no filed or locked register inferred",
            **vmi_proof,
            "booked_farm elig": "recorded LLC and production facts; relied path and lender type remain absent",
            "booked_farm ybs": "eligible experience, boundary review, and no native run without attestation",
            "booked_farm terr": "synthetic operations address and modeled 2026-12-13 charter; peer roster unknown",
            "booked_farm hvcre": "synthetic diagnostic small-loan rule; additional collateral and ADC remain unproved",
            "booked_withdrawal esign": "scoped receipt/effect and blocked electronic send; record inventory unresolved",
        },
        "decision_results": decision_results
        if decision_results is not None
        else [
            {
                "decision": "D04",
                "status": "partial",
                "evidence": "scoped withdrawal and blocked send; queue and same-day wire order unresolved",
            },
            {
                "decision": "D03",
                "status": "partial",
                "evidence": "separate requested, approved and booked amounts, notice and acceptance",
            },
            {
                "decision": "D06",
                "status": "partial",
                "evidence": "booked sole producer: eligible, crossing, and missing attestation; age and income held",
            },
            {
                "decision": "D20",
                "status": "partial",
                "evidence": "same-source HPML parity and distinct TRID and ECOA source events",
            },
        ],
    }


def render(report):
    evaluated = {row["domain"] for row in report["rows"] if row["state"] in OBSERVED}
    missing = [key for key in DOMAINS if key not in evaluated]
    lines = [
        "# Local joined portfolio evidence",
        "",
        "The linked cases use real local HTTP and deterministic reviewers. Both signed-in audiences agree on the "
        "decision commitments. The review leaves the synthetic databases unchanged.",
        "Disabling the local helper returned a private unavailable state without changing the database.",
        "The booked farm uses the explicitly marked March synthetic diagnostic routes; its partial ELIG input "
        "does not establish eligibility or current legal authority. Its territory projection models the sealed "
        "2026-12-13 charter as unchanged in March and records an explicit synthetic operations address; "
        "peer institutions and correspondence remain unknown.",
        "The separate withdrawal fixture records receipt and effect, observes electronic-send refusal, and "
        "continues with an in-person disclosure. Wire 1.1 does not carry withdrawal times and no queue is modeled.",
        "",
        f"- Foundation bundle: `{report['bundle']}`",
        f"- Shared lock SHA-256: `{report['lock']}`",
        f"- Reviewer revision: `{report['reviewer']}`",
        f"- LOS witness input SHA-256: `{report['los']}`",
        f"- Issue identities checked: {report['issues']}",
        f"- Domains that returned native results: {', '.join(key for key in DOMAINS if key in evaluated)}",
        f"- Domains requiring additional fixtures: {', '.join(missing) or 'none'}",
        "- Comparisons: "
        + ", ".join(
            f"{row['case']} {row['domain']} {row['comparison']}"
            for row in report["rows"]
            if row["comparison"] in {"match", "conflict", "different_scope"}
        ),
        "- Native evidence checks: "
        + ", ".join(f"{case} {result}" for case, result in report["native_checks"].items()),
        "- Auditor states: " + ", ".join(f"{key} {state}" for key, state in report["auditor"].items()),
        "",
        "The released fixture inventory identifies D01–D25. The local run exercised these witnesses:",
        "",
        *[
            f"- {row['decision']} ({row['status']}) — "
            + (f"{row['witness']}; {row['evidence_scope']}; {row['hold']}" if "witness" in row else row["evidence"])
            for row in report["decision_results"]
        ],
        "",
        "Residual holds remain as stated above.",
        "",
    ]
    columns = ("case", "domain", "state", "coverage", "comparison", "reason")
    csv_file = io.StringIO(newline="")
    writer = csv.writer(csv_file, lineterminator="\n")
    writer.writerow(columns)
    for row in report["rows"]:
        writer.writerow(row.get(key, "") for key in columns)
    return ("\n".join(lines), csv_file.getvalue())


def require_full_acceptance(report):
    """Protect the unscoped operator gate from an incomplete portfolio."""
    evaluated = {row["domain"] for row in report["rows"] if row["state"] in OBSERVED}
    missing = sorted(set(DOMAINS) - evaluated)
    if missing:
        raise ValueError("full joined evidence is missing native results for: " + ", ".join(missing))
    if "booked_home hpml" not in report["native_checks"] and not any(
        row["comparison"] == "match" for row in report["rows"]
    ):
        raise ValueError("full joined evidence lacks a proven like-for-like comparison")
    gate = subprocess.run(
        [os.environ["RDD_REVIEW_PYTHON"], "scripts/check_rdd_coverage.py", "--strict"],
        cwd=os.environ["RDD_REVIEW_ROOT"],
        capture_output=True,
        timeout=80,
    )
    if gate.returncode:
        raise ValueError(f"Compliance strict reconciliation is held: {gate.stderr.decode().strip()}")
    if [row["decision"] for row in report["decision_results"] if row["status"] == "verified"] != list(DECISIONS):
        raise ValueError("the full case run must exercise D01 through D25 in the native readers")
