"""B07 rating case: independent HTTP-only fictional application and evidence."""

from copy import deepcopy

from cases import case
from flows import build_consumer_home, set_clock
from harness import APPR1, APPR2, EXAM, OFFICER, UW1, Case

from data import LINDQVIST


@case("CB-06", "Documented risk assessment and delegated decision grade")
def rating_case(c: Case):
    set_clock(c, "2027-03-01T09:00:00-06:00")
    codes = c.ok(c.api.get("/catalog/code-sets/credit_decision.risk_rating", OFFICER), "read decision grade catalog")
    grades = {entry["code"] for entry in codes["items"]}
    c.expect(grades == {str(x) for x in range(1, 15)}, "the catalog contains exactly grades 1 through 14", grades)
    labels = {entry["code"]: entry.get("nominal_class") for entry in codes["items"]}
    c.expect(
        labels["11"] == "Substandard, viable" and labels["12"] == "Substandard, nonviable",
        "the nominal reference distinguishes grades 11 and 12 before any borrower assessment",
        labels,
    )
    persona = deepcopy(LINDQVIST)
    persona["borrowers"] = [persona["borrowers"][0]]
    persona["borrowers"][0]["party"].update({"legal_name": "Fictional Rating Applicant", "tax_id": "913-25-0974"})
    ids = build_consumer_home(c, persona)
    app, request, borrower = ids["app"], ids["request"], ids["primary"]
    source = c.ok(
        c.api.post("/documents", {"document_type": "other", "source": "Fictional signed rating analysis"}, OFFICER),
        "record a fictional analysis document",
    )["document_id"]
    analysis = {
        "source": "Fictional signed rating analysis",
        "document_id": source,
        "assessed_on": "2027-03-01",
        "credit_request_id": request,
        "rated_party_id": borrower,
    }
    body = {"rated_party_id": borrower, "pd_grade": 11, "analysis": analysis}
    path = f"/credit-requests/{request}/risk-assessments"
    first = c.ok(c.api.post(path, body, UW1), "record the scoped borrower assessment")
    rows = c.ok(c.api.get(path, EXAM), "examiner reads the assessment")["items"]
    row = next((item for item in rows if item["assessment_id"] == first["assessment_id"]), {})
    c.expect(
        row.get("rated_party_id") == borrower
        and row.get("pd_grade") == 11
        and row.get("recorded_by") == UW1
        and row.get("analysis", {}).get("document_id") == source
        and row.get("analysis", {}).get("assessed_on") == "2027-03-01",
        "the named borrower, analysis, date, grade and author remain attached",
        row,
    )
    c.expect(
        row.get("ucs_class") is None and row.get("facility_lgd_tier") is None,
        "the grade alone establishes no actual exposure class or loss tier",
        row,
    )
    c.expect(c.api.post(path, body, EXAM).status == 403, "the examiner cannot record an assessment")
    invalid = {**body, "pd_grade": 15}
    c.expect(c.api.post(path, invalid, UW1).status == 422, "grade 15 is not a value")
    c.ok(
        c.api.post(f"/applications/{app}/complete", {}, OFFICER), "complete the application for an independent decision"
    )
    decision = {"decision": "deny", "risk_rating": 11, "reasons": ["repayment_capacity"]}
    denied = c.api.post(f"/applications/{app}/decision", decision, APPR1)
    c.expect(
        denied.status == 403 and denied.error.get("code") == "control",
        "approver 1 cannot decide above the assigned grade 10 limit",
        denied.body,
    )
    accepted = c.ok(
        c.api.post(f"/applications/{app}/decision", decision, APPR2),
        "approver 2 decides within the assigned grade 13 limit",
    )
    saved = c.ok(c.api.get(f"/applications/{app}/decision", APPR2), "read the stored decision")
    c.expect(
        saved.get("decision_id") == accepted.get("decision_id") and str(saved.get("risk_rating")) == "11",
        "grade 11 is recorded on that decision",
        saved,
    )
    c.note(
        "The users have different delegations; this does not test one grade-11 threshold against grades 11 and 12. "
        "The analysis is a staff attestation, not independent signature verification."
    )
