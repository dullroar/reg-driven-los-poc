"""Record documentary borrower and exposure assessments on a credit request."""

from datetime import date

from los.db.connection import transaction
from los.errors import FactError
from los.operations.registry import Call, NotFound, operation
from los.services.facts import create_row
from los.spec import implements
from los.types import new_id


def _request(call):
    key = call.path["credit_request_id"]
    row = call.rt.conn.execute("SELECT application_id FROM credit_request WHERE id=?", (key,)).fetchone()
    if not row:
        raise NotFound("There is no such credit request.")
    return row["application_id"]


def _supported(value):
    return isinstance(value, dict) and all(
        isinstance(value.get(k), str) and value[k].strip() for k in ("source", "reason")
    )


@operation(
    "risk_assessments.record",
    "POST",
    "/credit-requests/{credit_request_id}/risk-assessments",
    summary="Record scoped borrower and exposure assessment",
    roles=("underwriter",),
    body={
        "rated_party_id": "Id",
        "pd_grade": "Int",
        "analysis": "Object",
        "ucs_class": "Text?",
        "ucs_basis": "Object?",
        "facility_lgd_tier": "Text?",
        "lgd_basis": "Object?",
    },
)
@implements("042")
def record(call: Call) -> dict:
    application = _request(call)
    party = call.body["rated_party_id"]
    rows = call.rt.conn.execute(
        "SELECT id FROM application_party WHERE application_id=? AND party_id=?", (application, party)
    ).fetchall()
    if not any(
        (fact := call.rt.store.get("application_party", row["id"], "role"))
        and fact.value in {"applicant", "co_applicant", "borrower", "co_borrower"}
        for row in rows
    ):
        raise FactError("The rated party must be an applicant on this request's application.")
    grade = call.body["pd_grade"]
    if type(grade) is not int or str(grade) not in {
        c.code for c in call.rt.catalog.codes("credit_decision.risk_rating")
    }:
        raise FactError("Select a whole-number grade in the decision grade catalog.")
    analysis = call.body["analysis"]
    if not isinstance(analysis, dict) or not all(
        isinstance(analysis.get(k), str) and analysis[k].strip() for k in ("source", "document_id", "assessed_on")
    ):
        raise FactError("A dated documentary analysis and source are required.")
    if analysis.get("credit_request_id") != call.path["credit_request_id"] or analysis.get("rated_party_id") != party:
        raise FactError("The documented analysis must attest the same request and borrower.")
    try:
        assessed = date.fromisoformat(analysis["assessed_on"])
        if assessed.isoformat() != analysis["assessed_on"] or assessed > call.rt.clock.today():
            raise ValueError
    except ValueError:
        raise FactError("The assessment date must be a current or past ISO date.") from None
    if not call.rt.conn.execute("SELECT 1 FROM document WHERE id=?", (analysis["document_id"],)).fetchone():
        raise FactError("The documented analysis must be recorded.")
    ucs, ucs_basis = call.body.get("ucs_class"), call.body.get("ucs_basis")
    tier, lgd_basis = call.body.get("facility_lgd_tier"), call.body.get("lgd_basis")
    if (
        ucs is not None
        and (not call.rt.catalog.has_code("credit_risk_assessment.ucs_class", ucs) or not _supported(ucs_basis))
    ) or (ucs is None and ucs_basis is not None):
        raise FactError("Actual exposure classification requires its own supported basis.")
    if (
        tier is not None
        and (
            not call.rt.catalog.has_code("credit_risk_assessment.facility_lgd_tier", tier) or not _supported(lgd_basis)
        )
    ) or (tier is None and lgd_basis is not None):
        raise FactError("An uncalibrated loss tier requires its own supported basis.")
    with transaction(call.rt.conn):
        key = create_row(
            call.rt,
            "credit_risk_assessment",
            by=call.user["user_id"],
            parents={"credit_request_id": call.path["credit_request_id"]},
            entity_id=new_id(),
        )
        values = {
            "rated_party_id": party,
            "pd_grade": str(grade),
            "analysis_document_id": analysis["document_id"],
            "analysis_basis": analysis,
        }
        if ucs is not None:
            values["ucs_class"] = ucs
            values["ucs_classification_basis"] = ucs_basis
        if tier is not None:
            values["facility_lgd_tier"] = tier
            values["facility_lgd_basis"] = lgd_basis
        analysis_fields = {"rated_party_id", "pd_grade", "analysis_document_id", "analysis_basis"}
        for attr, value in values.items():
            scope = {"as_of_date": assessed, "supporting_document_id": analysis["document_id"]}
            call.rt.store.set(
                "credit_risk_assessment",
                key,
                attr,
                value,
                source="document" if attr in analysis_fields else "staff_observed",
                collected_by=call.user["user_id"],
                **(scope if attr in analysis_fields else {}),
            )
    return {"assessment_id": key}


@operation(
    "risk_assessments.list",
    "GET",
    "/credit-requests/{credit_request_id}/risk-assessments",
    summary="Read scoped borrower and exposure assessments",
    roles=("loan_officer", "customer_service_rep", "underwriter", "approver", "closer", "compliance", "examiner"),
)
def list_assessments(call: Call) -> dict:
    """List distinct assessments, with missing documentary assessment evidence marked for review."""
    _request(call)
    request_id = call.path["credit_request_id"]
    rows = call.rt.conn.execute(
        "SELECT id,created_by,created_at FROM credit_risk_assessment WHERE credit_request_id=? ORDER BY rowid",
        (request_id,),
    ).fetchall()
    code_set = "credit_decision.risk_rating"
    result = []
    for row in rows:
        facts = call.rt.store.current("credit_risk_assessment", row["id"])

        def value(name, snapshot=facts):
            return snapshot[name].value if name in snapshot else None

        grade = value("pd_grade")
        party_id = value("rated_party_id")
        analysis = value("analysis_basis")
        supported = (
            isinstance(grade, str)
            and grade.isascii()
            and grade.isdigit()
            and call.rt.catalog.has_code(code_set, grade)
            and party_id is not None
            and isinstance(analysis, dict)
            and analysis.get("credit_request_id") == request_id
            and analysis.get("rated_party_id") == party_id
            and value("analysis_document_id") is not None
            and analysis.get("document_id") == value("analysis_document_id")
        )
        result.append(
            {
                "assessment_id": row["id"],
                "recorded_by": row["created_by"],
                "recorded_at": row["created_at"],
                "rated_party_id": party_id,
                "pd_grade": int(grade) if supported else None,
                "assessment_status": "recorded" if supported else "needs_review",
                "ucs_class": value("ucs_class") if supported else None,
                "facility_lgd_tier": value("facility_lgd_tier") if supported else None,
                "analysis": analysis,
                "ucs_basis": value("ucs_classification_basis"),
                "lgd_basis": value("facility_lgd_basis"),
            }
        )
    return {"items": result}
