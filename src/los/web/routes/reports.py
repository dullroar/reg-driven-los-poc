"""Compliance screens: restricted monitoring data, the HMDA register, reports, lineage and retention.

Every act is one operation. The monitoring page has no role check of its own: the operation and the store decide,
and the store logs a refused attempt before the page answers 403.
"""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Request, Response

from los.operations.local_time import local_date
from los.web.deps import (
    UserDep,
    date_time,
    error_context,
    money,
    operate,
    rate,
    redirect,
    render,
    stop_error_context,
    yes_no,
)
from los.web.routes.applications import words
from los.web.routes.compliance import _data, _posted, _worded
from los.web.routes.facts import (
    SOURCE_WORDS,
    VERIFICATION_WORDS,
    entity_words,
    parameter_label,
    record_name,
    records,
    say,
    shown,
    structured,
)

router = APIRouter()
NAV = [
    (
        "Compliance",
        "/reports",
        ["compliance", "examiner"],
        "Monitoring information, the HMDA register, reports and lineage.",
    )
]

RESTRICTED_ENTITY = "monitoring_information"
# The words of `regulatory_reports.csv` for a regime with no report, and the words of the screen. The glossary
# does not allow "file" for an application.
NO_FILED_REPORT = "No filed report. The examiner reads the loan files."
NO_FILED_REPORT_WORDS = "No filed report. The examiner reads the application records."
REPORT_LINKS = {
    "/reports/hmda": "HMDA register",
    "/reports/ybs": "Young, beginning and small farmers",
    "/reports/board": "Report to the board",
    "/reports/retention": "Retention",
}
ONLY_COMPLIANCE = "Only a Compliance Specialist can read monitoring information. The attempt is on the access log."
ACTION_WORDS = {"read": "Read", "write": "Record"}

# The fields of a register row: the head of each column, in words.
HMDA_LABELS = {
    "application_id": "Application",
    "credit_request_id": "Credit request",
    "action_taken": "Action taken",
    "action_date": "Action date",
    "loan_amount": "Loan amount",
    "loan_purpose": "Loan purpose",
    "uli": "ULI",
    "application_date": "Application date",
    "action_taken_external": "Action taken, code of the register",
    "business_purpose_flag": "Business purpose",
    "occupancy": "Occupancy",
    "lien_status": "Lien position",
    "census_tract": "Census tract",
    "hpml": "Higher-priced mortgage loan",
    "rate_spread": "Rate spread",
    "income_thousands": "Income, in thousands of USD",
    "monitoring": "Monitoring information",
}
HMDA_MAIN = ("application_id", "credit_request_id", "action_taken", "action_date", "loan_amount", "loan_purpose")

KIND_WORDS = {
    "determination_override": "Override of a determination",
    "decision_exception": "Underwriting exception",
    "compensating_control": "Compensating control",
}
DETAIL_WORDS = {
    "rule_id": "Rule",
    "original_outcome": "Outcome of the rule",
    "outcome": "Outcome of the override",
    "reason": "Reason",
    "requested_by": "Asked for by",
    "requested_on": "Asked for on",
    "approved_by": "Approved by",
    "approved_on": "Approved on",
    "refused_by": "Refused by",
    "refused_at": "Refused at",
    "refusal_reason": "Reason for refusal",
    "status": "Decision status",
    "authority": "Authority",
    "number": "Exception number",
    "exception": "Exception",
    "duty_pair": "Duties",
}
# The IDs of the records of a report item. A person does not need them.
HIDDEN_DETAILS = ("override_id", "decision_id", "control_id")
RETENTION_WORDS = {
    "ecoa_consumer": "ECOA, consumer credit",
    "ecoa_business": "ECOA, business credit",
    "ecoa_business_large": "ECOA, large business credit",
    "ecoa_hold": "ECOA, hold",
    "trid_evidence": "TRID evidence",
    "closing_disclosure": "Closing Disclosure",
    "reg_z_other": "Regulation Z, other",
    "hmda_register": "HMDA register",
    "flood_form": "Flood determination form",
    "flood_notice_receipt": "Receipt of the flood notice",
    "credit_review_file": "Credit review",
    "appraisal_exemption": "Appraisal exemption",
    "origination_snapshot": "Origination snapshot",
}


def _period(request: Request, start: str, end: str) -> dict[str, str]:
    """The period of a report. The default is the year of the clock date up to the clock date."""
    about = operate(request, "system.about")
    today = (local_date(about.data["now"]) or "") if about.ok else ""
    return {"period_start": start or (today[:4] + "-01-01" if today else ""), "period_end": end or today}


def _role_names(request: Request) -> dict[str, str]:
    outcome = operate(request, "system.roles")
    return {item["role"]: item["label"] for item in outcome.data["items"]} if outcome.ok else {}


def _codes(request: Request, code_set: str) -> dict[str, str]:
    outcome = operate(request, "catalog.code_set", path={"code_set": code_set})
    return {item["code"]: item["label"] for item in outcome.data["items"]} if outcome.ok else {}


def _attributes(request: Request, entity: str) -> dict[str, dict]:
    outcome = operate(request, "catalog.entity", path={"entity": entity})
    return {item["attribute"]: item for item in outcome.data["attributes"]} if outcome.ok else {}


# ------------------------------------------------------------------------------------------------ index


def _catalog_row(item: dict) -> dict:
    """One row of the catalog in the words of the screen."""
    address = item["where"] if item["where"].startswith("/") else ""
    link = ""
    if address.startswith("/compliance/dashboard"):
        link = "Compliance dashboard"
    elif address:
        link = REPORT_LINKS.get(address, "Open the report")
    report = NO_FILED_REPORT_WORDS if item["report"] == NO_FILED_REPORT else item["report"]
    reason = "" if address else item["where"]
    return {**item, "report": report, "address": address, "link": link, "reason": reason}


@router.get("/reports")
async def reports_index(request: Request, _user: UserDep):
    catalog = [_catalog_row(item) for item in _data(operate(request, "reports.catalog"))["items"]]
    listed = _data(operate(request, "applications.list"))["items"]
    open_ids = {
        item["application_id"] for item in _data(operate(request, "applications.list", query={"open": "true"}))["items"]
    }
    statuses = _codes(request, "AppStatus")
    applications = [
        {
            "application_id": item["application_id"],
            "name": record_name(request, item["application_id"], "application"),
            "status": statuses.get(item["status"]) or words(item["status"]),
            "is_open": item["application_id"] in open_ids,
        }
        for item in listed
    ]
    return render(
        request,
        "reports/index.html",
        applications=applications,
        regime_rows=[row for row in catalog if row["regime_id"]],
        other_rows=[row for row in catalog if not row["regime_id"]],
    )


# ------------------------------------------------------------------------------------------------ monitoring


def _overview(request: Request, application_id: str) -> dict:
    return _data(operate(request, "applications.get", path={"application_id": application_id}))


def _parties(request: Request, overview: dict) -> list[dict]:
    """Each party of the application one time, with its name."""
    found = {
        party["party_id"]: party.get("legal_name") or record_name(request, party["party_id"], "party")
        for party in overview["parties"]
        if party.get("role") != "evaluator"  # an evaluator is not an applicant
    }
    return [{"party_id": party_id, "name": name} for party_id, name in found.items()]


def _monitoring_values(request: Request, values: dict) -> list[tuple[str, str]]:
    attributes = _attributes(request, RESTRICTED_ENTITY)
    known = records(request)["names"]
    return [
        (
            say(attributes[name]["label"]) if name in attributes else words(name),
            _category_words(name, value) or shown(value, attributes.get(name, {}), known),
        )
        for name, value in values.items()
    ]


def _category_words(name: str, value: Any) -> str:
    """The names of the categories of ethnicity or race, or nothing for another value."""
    if name not in CATEGORIES or not isinstance(value, dict):
        return ""
    labels = CATEGORIES[name][1]
    return ", ".join(labels.get(code, words(code)) for code in value.get("categories", []))


def _monitoring_page(request: Request, application_id: str, party_id: str, *, error=None, status_code: int = 200):
    parties = _parties(request, _overview(request, application_id))
    values = None
    if party_id:
        outcome = operate(
            request, "monitoring.get", path={"application_id": application_id}, query={"party_id": party_id}
        )
        if outcome.ok:
            values = _monitoring_values(request, outcome.data["values"])
        else:
            error, status_code = error_context(outcome), outcome.status
            if status_code == 403:
                error["message"] = ONLY_COMPLIANCE
    return render(
        request,
        "reports/monitoring.html",
        status_code=status_code,
        error=error,
        application_id=application_id,
        application_name=record_name(request, application_id, "application"),
        parties=parties,
        party_name=next((p["name"] for p in parties if p["party_id"] == party_id), "Not found"),
        values=values,
    )


@router.get("/applications/{application_id}/monitoring")
async def monitoring_page(request: Request, application_id: str, _user: UserDep, party_id: str = ""):
    return _monitoring_page(request, application_id, party_id)


def _log_reason(reason: str, known: dict[str, str]) -> str:
    if reason == "the role 'compliance' is required":
        return "Only a Compliance Specialist can read the values."
    return say(reason, known)


@router.get("/applications/{application_id}/monitoring/access-log")
async def access_log_page(request: Request, application_id: str, _user: UserDep):
    outcome = operate(request, "monitoring.access_log", path={"application_id": application_id})
    items, error = [], None
    if outcome.ok:
        known = records(request)["names"]
        roles = _role_names(request)
        for row in outcome.data["items"]:
            items.append(
                {
                    "at": row["at"],
                    "user": known.get(row["user_id"], "Not recorded"),
                    "roles": ", ".join(roles.get(role, words(role)) for role in row["roles"]),
                    "action": ACTION_WORDS.get(row["action"], words(row["action"])),
                    "party": known.get(row["party_id"], "Not recorded"),
                    "allowed": row["allowed"],
                    "reason": _log_reason(row["reason"], known),
                }
            )
    else:
        error = error_context(outcome)
    return render(
        request,
        "reports/access_log.html",
        status_code=200 if outcome.ok else outcome.status,
        error=error,
        application_id=application_id,
        application_name=record_name(request, application_id, "application"),
        items=items,
    )


# The aggregate categories of Regulation B. The product keeps ethnicity and race as lists of categories.
CATEGORIES = {
    "ethnicity": (
        "Ethnicity",
        {"hispanic_or_latino": "Hispanic or Latino", "not_hispanic_or_latino": "Not Hispanic or Latino"},
    ),
    "race": (
        "Race",
        {
            "american_indian_or_alaska_native": "American Indian or Alaska Native",
            "asian": "Asian",
            "black_or_african_american": "Black or African American",
            "native_hawaiian_or_other_pacific_islander": "Native Hawaiian or Other Pacific Islander",
            "white": "White",
        },
    ),
}


# The channel and the presence of the inquiry (`collection_context`). The lender decision D-23 makes them necessary.
CHANNELS = {
    "in_person": "In person",
    "mail": "Mail",
    "telephone": "Telephone",
    "online_video": "Online, with video",
    "online_no_video": "Online, with no video",
}
PRESENT = {"yes": True, "no": False}


def _context_value(posted: dict) -> dict[str, str]:
    """The collection context from the two fields of the form, in the form that the operation takes."""
    context: dict[str, Any] = {}
    if posted.get("context_channel"):
        context["channel"] = posted["context_channel"]
    if posted.get("context_present") in PRESENT:
        context["present"] = PRESENT[posted["context_present"]]
    return {"collection_context": json.dumps(context)} if context else {}


def _category_values(posted: dict) -> dict[str, str]:
    """The selected categories of each list, in the form that the operation takes."""
    chosen = {name: [code for code in codes if posted.get(f"{name}_{code}")] for name, (_, codes) in CATEGORIES.items()}
    return {name: json.dumps({"categories": found}) for name, found in chosen.items() if found}


def _record_page(request: Request, application_id: str, *, posted=None, error=None, status_code: int = 200):
    asked = _data(operate(request, "monitoring.should_request", path={"application_id": application_id}))
    overview = _overview(request, application_id)
    known = records(request)["names"]
    fields = [
        {**item, "label": say(item["label"])}
        for item in _attributes(request, RESTRICTED_ENTITY).values()
        if item["code_set"] and item["obligation_class"] != "D"
    ]
    return render(
        request,
        "reports/monitoring_record.html",
        status_code=status_code,
        error=_worded(error, known),
        application_id=application_id,
        application_name=record_name(request, application_id, "application"),
        is_final=overview["is_final"],
        asked=asked,
        basis=say(asked["basis"], known),
        parties=_parties(request, overview),
        # Not `fields`: `render` reads that name as the fields of an entity form.
        monitoring_fields=fields,
        categories=CATEGORIES,
        channels=CHANNELS,
        posted=posted or {},
    )


@router.get("/applications/{application_id}/monitoring/record")
async def monitoring_record_page(request: Request, application_id: str, _user: UserDep):
    return _record_page(request, application_id)


@router.post("/applications/{application_id}/monitoring/record")
async def monitoring_record(request: Request, application_id: str, _user: UserDep):
    posted = _posted(await request.form())
    values = {key[2:]: text for key, text in posted.items() if key.startswith("v_") and text}
    values |= _category_values(posted)
    values |= _context_value(posted)
    body = {"party_id": posted.get("party_id", ""), "values": values}
    outcome = operate(request, "monitoring.record", path={"application_id": application_id}, body=body)
    if outcome.ok:
        return redirect(
            f"/applications/{application_id}/monitoring/record", flash="The monitoring information was recorded."
        )
    return _record_page(
        request, application_id, posted=posted, error=error_context(outcome), status_code=outcome.status
    )


# ------------------------------------------------------------------------------------------------ HMDA


def _hmda_value(request: Request, field: str, value: Any, codes: dict[str, dict]) -> str:
    known = records(request)["names"]
    if value is None or value == "" or value == {}:
        return "Not recorded"
    if field == "application_id":
        return record_name(request, value, "application")
    if field == "credit_request_id":
        return record_name(request, value, "credit_request")
    if field == "action_taken":
        return codes["action"].get(value) or words(value)
    if field == "loan_amount":
        return money(None, value)
    if field == "rate_spread":
        return rate(None, value)
    if field in ("hpml", "business_purpose_flag") and str(value).lower() in ("true", "false", "y", "n"):
        return yes_no(None, value)
    if field == "occupancy":
        return codes["occupancy"].get(value) or words(value)
    if field in ("loan_purpose", "business_purpose_flag"):
        return say(words(value))
    if field == "monitoring":
        attributes = codes["monitoring"]
        parts = []
        for party_id, values in value.items():
            items = "; ".join(
                f"{say(attributes.get(key, {}).get('label') or words(key))}: "
                f"{shown(item, attributes.get(key, {}), known)}"
                for key, item in values.items()
            )
            parts.append(f"{record_name(request, party_id, 'party')}: {items or 'Not recorded'}")
        return ". ".join(parts)
    if field in ("uli", "census_tract"):
        return str(value)
    return structured(value, known)


def _hmda_rows(request: Request, rows: list[dict]) -> list[dict]:
    codes = {
        "action": _codes(request, "ActionTaken"),
        "occupancy": {
            item["code"]: item["label"] for item in _attributes(request, "collateral")["occupancy"].get("codes", [])
        },
        "monitoring": _attributes(request, RESTRICTED_ENTITY),
    }
    found = []
    for row in rows:
        # A locked quarter holds no monitoring information for a role that cannot read it.
        others = [key for key in HMDA_LABELS if key not in HMDA_MAIN and (key != "monitoring" or key in row)]
        others += sorted(key for key in row if key not in HMDA_LABELS and key not in {"applicant_slots", "fig_values"})
        found.append(
            {
                "application_id": row.get("application_id"),
                "main": [_hmda_value(request, key, row.get(key), codes) for key in HMDA_MAIN],
                "others": [
                    (HMDA_LABELS.get(key, words(key)), _hmda_value(request, key, row.get(key), codes)) for key in others
                ],
            }
        )
    return found


def _hmda_problem(text: str, known: dict[str, str]) -> str:
    field, _, rest = text.partition(" ")
    if field in HMDA_LABELS:
        label = HMDA_LABELS[field]
        if rest == "is missing":
            return f"{label}: not recorded."
        if rest == "has a wrong check digit":
            return f"{label}: the check digit is wrong."
        if rest == "is not determined":
            return f"{label}: not determined."
    return say(text, known)


@router.get("/reports/hmda/exclusions")
async def hmda_exclusions_page(request: Request, _user: UserDep):
    outcome = operate(request, "hmda.exclusions")
    data = _data(outcome)
    items = [
        {
            **item,
            "name": record_name(request, item["credit_request_id"], "credit_request"),
            "applications": [
                (aid, record_name(request, aid, "application"))
                for aid in records(request)["applications"].get(item["credit_request_id"], [])
            ],
        }
        for item in data["items"]
    ]
    return render(request, "reports/hmda_exclusions.html", items=items)


def _hmda_page(request: Request, quarter: str, *, error=None, status_code: int = 200):
    outcome = operate(request, "hmda.quarter", path={"quarter": quarter})
    if not outcome.ok:
        error, status_code = error_context(outcome), outcome.status
        if status_code == 403 and error["code"] != "role":
            error["message"] = "Only a Compliance Specialist can read an open quarter. You can read a locked quarter."
        data = {"quarter": quarter, "locked": False, "rows": [], "problems": []}
    else:
        data = outcome.data
    known = records(request)["names"]
    return render(
        request,
        "reports/hmda.html",
        status_code=status_code,
        error=_worded(error, known),
        quarter=quarter,
        readable=outcome.ok,
        locked=data["locked"],
        heads=[HMDA_LABELS[key] for key in HMDA_MAIN],
        rows=_hmda_rows(request, data["rows"]),
        choices=[
            (row["credit_request_id"], record_name(request, row["credit_request_id"], "credit_request"))
            for row in data["rows"]
        ],
        problems=[
            {
                "name": record_name(request, item["credit_request_id"], "credit_request"),
                "applications": [
                    (aid, record_name(request, aid, "application"))
                    for aid in records(request)["applications"].get(item["credit_request_id"], [])
                ],
                "problems": [_hmda_problem(text, known) for text in item["problems"]],
            }
            for item in data["problems"]
        ],
    )


# The names of the filing guide that the glossary does not allow on a screen, in the words of the screen.
GAP_NAMES = {
    (1, 10): "Contact Person's Office postal abbreviation",
    (2, 15): "Property location: postal abbreviation",
}


def _gap(item: dict) -> dict:
    """One gap in the words of the screen. The trace page of a deferred requirement gives its reason."""
    name = GAP_NAMES.get((item["record"], item["field_number"]), item["name"])
    reason = item["reason"].replace("its result", "its outcome")
    if (item["record"], item["field_number"]) in GAP_NAMES:
        reason = reason.replace("State", "postal abbreviation")
    return {**item, "name": name, "reason": reason}


def _hmda_validation(review: dict) -> dict:
    """Group edits outside the local review by the reason why they did not run."""
    not_run: dict[str, list[str]] = {}
    for entry in review["not_run"]:
        not_run.setdefault(entry["reason"], []).append(entry["edit"])
    return {**review, "not_run_groups": not_run}


def _register_years(request: Request, user: dict) -> list[dict]:
    """Each year that has register rows: its quarters and, when the user can make the file, the gaps of the file."""
    outcome = operate(request, "hmda.quarters")
    years: dict[str, list[dict]] = {}
    for item in outcome.data["items"] if outcome.ok else []:
        years.setdefault(item["year"], []).append(item)
    found = []
    for year, quarters in sorted(years.items(), reverse=True):
        draft = not all(item["locked"] for item in quarters)
        entry = {"year": year, "quarters": quarters, "draft": draft, "made": False, "gaps": []}
        # A draft reads the monitoring information of an open quarter. Only a Compliance Specialist can do that, and
        # a call by another role would put a refused attempt on the access log.
        if not draft or "compliance" in user["roles"]:
            made = operate(request, "hmda.lar_file", path={"year": year}, query={"draft": "true"} if draft else {})
            if made.ok:
                entry = {
                    **entry,
                    "made": True,
                    "gaps": [_gap(item) for item in made.data["gaps"]],
                    "redacted": made.data["redacted"],
                    "guide": made.data["guide"],
                    "is_draft": made.data["draft"],
                    "filing_review": made.data["filing_review"],
                    "validation": _hmda_validation(made.data["validation"]),
                }
        submission = operate(request, "hmda.external_submission", path={"year": year})
        if submission.ok:
            entry["submission"] = submission.data["submission"]
        found.append(entry)
    return found


def _choose_page(request: Request, user: dict, *, error=None, status_code: int = 200):
    return render(
        request,
        "reports/hmda_choose.html",
        status_code=status_code,
        error=error,
        years=_register_years(request, user),
    )


@router.get("/reports/hmda")
async def hmda_choose(request: Request, user: UserDep, quarter: str = ""):
    if quarter:
        return redirect(f"/reports/hmda/{quarter.strip()}")
    return _choose_page(request, user)


@router.get("/reports/hmda/file/{year}")
async def hmda_file(request: Request, year: str, user: UserDep, draft: str = ""):
    outcome = operate(request, "hmda.lar_file", path={"year": year}, query={"draft": draft})
    if not outcome.ok:
        error = error_context(outcome)
        if outcome.status == 409:
            error["message"] = "Lock the four quarters of the year before you download the register data file."
        elif error["code"] == "restricted":
            error["message"] = "Only a Compliance Specialist can make a draft of an open quarter."
        return _choose_page(request, user, error=error, status_code=outcome.status)
    if outcome.data["filing_review"] == "unsupported_year":
        return _choose_page(
            request, user, error={"message": "No supported filing guide is available for this year."}, status_code=409
        )
    if outcome.data["filing_review"] == "source_unavailable":
        return _choose_page(
            request,
            user,
            error={"message": "The filing guide source needs review before this file can be made."},
            status_code=409,
        )
    return Response(
        outcome.data["content"].encode("utf-8"),
        media_type="text/plain; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{outcome.data["file_name"]}"'},
    )


@router.get("/reports/hmda/{quarter}")
async def hmda_page(request: Request, quarter: str, _user: UserDep):
    return _hmda_page(request, quarter)


@router.post("/reports/hmda/{quarter}/build")
async def hmda_build(request: Request, quarter: str, _user: UserDep):
    outcome = operate(request, "hmda.build", path={"quarter": quarter}, body={})
    if outcome.ok:
        return redirect(f"/reports/hmda/{quarter}", flash="The register rows were stored.")
    return _hmda_page(request, quarter, error=error_context(outcome), status_code=outcome.status)


@router.post("/reports/hmda/{quarter}/exclusions")
async def hmda_exclusion(request: Request, quarter: str, _user: UserDep):
    posted = _posted(await request.form())
    body = {"credit_request_id": posted.get("credit_request_id", ""), "reason": posted.get("reason", "")}
    outcome = operate(request, "hmda.document_exclusion", path={"quarter": quarter}, body=body)
    if outcome.ok:
        return redirect(f"/reports/hmda/{quarter}", flash="The exclusion is documented.")
    error = error_context(outcome)
    if outcome.status == 404:
        error["message"] = "Select a credit request."
    return _hmda_page(request, quarter, error=error, status_code=outcome.status)


@router.post("/reports/hmda/{quarter}/lock")
async def hmda_lock(request: Request, quarter: str, _user: UserDep):
    outcome = operate(request, "hmda.lock", path={"quarter": quarter}, body={})
    if outcome.ok:
        return redirect(f"/reports/hmda/{quarter}", flash="The register is locked.")
    error = stop_error_context(request, outcome, hmda=True)
    return _hmda_page(request, quarter, error=error, status_code=outcome.status)


# ------------------------------------------------------------------------------------------------ period reports


@router.get("/reports/classification")
async def classification_page(request: Request, _user: UserDep):
    outcome = operate(request, "reports.classification")
    if not outcome.ok:
        return render(request, "reports/classification.html", status_code=outcome.status, error=error_context(outcome))
    return render(
        request,
        "reports/classification.html",
        data=outcome.data,
        missing=[record_name(request, loan_id, "loan") for loan_id in outcome.data["missing_principal"]],
    )


@router.get("/reports/ybs")
async def ybs_page(request: Request, _user: UserDep, period_start: str = "", period_end: str = ""):
    period = _period(request, period_start, period_end)
    outcome = operate(request, "reports.ybs", query=period)
    error = _period_error(outcome)
    flags, unflagged = [], []
    if outcome.ok:
        heads = {
            "young": "Young",
            "beginning": "Beginning",
            "small": "Small",
            "any_flag": "One flag or more",
            "no_flag": "No flag",
        }
        flags = [(head, outcome.data[key]) for key, head in heads.items()]
        unflagged = [record_name(request, loan_id, "loan") for loan_id in outcome.data["unflagged"]]
    return render(
        request,
        "reports/ybs.html",
        status_code=200 if outcome.ok else outcome.status,
        error=error,
        period=period,
        d=outcome.data if outcome.ok else {},
        flags=flags,
        unflagged=unflagged,
    )


def _detail(request: Request, key: str, value: Any, roles: dict[str, str]) -> dict:
    known = records(request)["names"]
    item = {"label": DETAIL_WORDS.get(key, words(key)), "spec_id": "", "value": "Not recorded"}
    if value is None or value == "":
        return item
    if key == "rule_id":
        return {**item, "spec_id": value}
    if key == "refused_at":
        return {**item, "value": date_time(None, value)}
    if key in ("outcome", "original_outcome", "duty_pair"):
        return {**item, "value": say(words(value))}
    if key == "authority":
        return {**item, "value": ", ".join(roles.get(part, say(part, known)) for part in str(value).split(", "))}
    return {**item, "value": structured(value, known)}


def _period_error(outcome) -> dict | None:
    """The error of a period in the words of the form."""
    if outcome.ok:
        return None
    error = error_context(outcome)
    if outcome.status == 400:
        message = "To: select a date that is not before the date of From."
        if "as a date" in error["message"]:
            message = "Select a date for From and for To."
        error = {**error, "message": message, "fields": {}}
    return error


def _items_page(request: Request, outcome, template: str, period: dict[str, str]):
    roles = _role_names(request)
    items = []
    for row in outcome.data["items"] if outcome.ok else []:
        items.append(
            {
                "date": row["date"],
                "code": row["kind"],
                "kind": KIND_WORDS.get(row["kind"], words(row["kind"])),
                "subject": record_name(
                    request, row["subject"], "application", "credit_request", "collateral", "party", "loan"
                ),
                "applications": [
                    {"id": aid, "name": record_name(request, aid, "application")}
                    for aid in records(request)["applications"].get(row["subject"], [])
                ],
                "details": [
                    _detail(request, key, value, roles)
                    for key, value in row["details"].items()
                    if key not in HIDDEN_DETAILS
                ],
            }
        )
    return render(
        request,
        template,
        status_code=200 if outcome.ok else outcome.status,
        error=_period_error(outcome),
        period=period,
        items=items,
    )


@router.get("/reports/overrides")
async def overrides_page(request: Request, _user: UserDep, period_start: str = "", period_end: str = ""):
    period = _period(request, period_start, period_end)
    outcome = operate(request, "reports.overrides", query=period)
    return _items_page(request, outcome, "reports/overrides.html", period)


@router.get("/reports/board")
async def board_page(request: Request, _user: UserDep, period_start: str = "", period_end: str = ""):
    period = _period(request, period_start, period_end)
    outcome = operate(request, "reports.board", query=period)
    return _items_page(request, outcome, "reports/board.html", period)


def _retention_record(request: Request, item: dict) -> dict:
    """What the record is: the type of a document, or the notice of a sent notice."""
    found = {"kind": words(item["kind"]), "what": "Not recorded", "spec_id": ""}
    if item["kind"] == "communication":
        found["kind"] = "Sent notice"
        outcome = operate(request, "notices.communication", path={"communication_id": item["record_id"]})
        if outcome.ok:
            found["spec_id"] = outcome.data["notice_id"]
    else:
        outcome = operate(request, "facts.get", path={"entity": "document", "entity_id": item["record_id"]})
        fact = outcome.data["facts"].get("document_type") if outcome.ok else None
        if fact:
            attribute = _attributes(request, "document")["document_type"]
            found["what"] = shown(fact["value"], attribute, records(request)["names"])
    return found


@router.get("/reports/retention")
async def retention_page(request: Request, _user: UserDep):
    outcome = operate(request, "reports.retention")
    if not outcome.ok:
        message = "The report cannot be made. A record has a retention class that the retention rules do not hold."
        error = {**error_context(outcome), "message": message, "fields": {}}
        return render(request, "reports/retention.html", status_code=outcome.status, error=error, items=[], made=False)
    data = outcome.data
    items = []
    for item in data["items"]:
        classes = item["classes"].split(",") if isinstance(item["classes"], str) else item["classes"]
        items.append(
            {
                **_retention_record(request, item),
                "application_id": item["application_id"],
                "application": record_name(request, item["application_id"], "application"),
                "disposal_date": item["disposal_date"],
                "classes": ", ".join(RETENTION_WORDS.get(name, say(words(name))) for name in classes),
            }
        )
    return render(request, "reports/retention.html", items=items, made=True)


# ------------------------------------------------------------------------------------------------ lineage


def _lineage(request: Request, node: dict, users: dict[str, str]) -> dict:
    """One determination with what it read, in the words of the screen."""
    known = records(request)["names"]
    facts = []
    for fact in node["facts"]:
        entity, _, rest = fact["key"].partition(":")
        entity_id, _, name = rest.rpartition(":")
        attributes = _attributes(request, entity)
        attribute = attributes.get(name, {})
        record = record_name(request, entity_id, entity)
        facts.append(
            {
                "record": entity_words(entity) if record == "A record" else f"{entity_words(entity)}: {record}",
                "label": "Property jurisdiction"
                if (entity, name) == ("collateral", "state")
                else say(attribute.get("label") or words(name)),
                "history": f"/e/{entity}/{entity_id}/{name}/history",
                "value": shown(fact["value"], attribute, known),
                "source": SOURCE_WORDS.get(fact["source"], words(fact["source"])),
                "collected_by": users.get(fact["collected_by"]) or say(words(fact["collected_by"])),
                "collected_at": fact["collected_at"],
                "verification": VERIFICATION_WORDS.get(fact["verification_status"])
                or words(fact["verification_status"]),
                "document": "On record" if fact["supporting_document_id"] else "No document",
            }
        )
    parameters = [
        {
            "label": parameter_label(item["name"]),
            "version": "Annual table" if str(item["version"]).startswith("annual:") else item["version"],
            "value": _parameter_value(request, item["name"], item["value"]),
            "effective_from": item["effective_from"],
            "approved_by": users.get(item["approved_by"]) or structured(item["approved_by"], known),
        }
        for item in node["parameters"]
    ]
    determination = node["determination"]
    return {
        "rule_id": determination["rule_id"],
        "subject": record_name(
            request, determination.get("subject_id"), "application", "credit_request", "collateral", "party", "loan"
        ),
        "outcome": say(words(determination["outcome"])),
        "evaluated_at": determination["evaluated_at"],
        "rationale": say(determination.get("rationale"), known),
        "facts": facts,
        "parameters": parameters,
        "earlier": [_lineage(request, item, users) for item in node["earlier"]],
    }


def _parameter_value(request: Request, name: str, value: Any) -> str:
    outcome = operate(request, "parameters.history", path={"name": name})
    kind = outcome.data["versions"][-1]["type"] if outcome.ok else ""
    if kind == "Money":
        return money(None, value)
    return structured(value, records(request)["names"])


@router.get("/lineage/{determination_id}")
async def lineage_page(request: Request, determination_id: str, _user: UserDep):
    data = _data(operate(request, "reports.lineage", path={"determination_id": determination_id}))
    known = records(request)["names"]
    return render(request, "reports/lineage.html", d=_lineage(request, data, known), determination_id=determination_id)


@router.post("/reports/hmda/{quarter}/recorded-rows")
async def hmda_recorded_row(request: Request, quarter: str, _user: UserDep):
    posted = await request.form()
    outcome = operate(
        request,
        "hmda.record_row_evidence",
        path={"quarter": quarter},
        body={"credit_request_id": posted.get("credit_request_id", "")},
    )
    if outcome.ok:
        return redirect(f"/reports/hmda/{quarter}", flash="The stored row evidence was recorded.")
    return _hmda_page(request, quarter, error=error_context(outcome), status_code=outcome.status)


@router.post("/reports/hmda/{year}/external-submission")
async def hmda_external_submission(request: Request, year: str, user: UserDep):
    posted = await request.form()
    fields = ("submitted_at", "issuing_agency", "acknowledgment", "certifier", "supporting_document")
    outcome = operate(
        request,
        "hmda.record_external_submission",
        path={"year": year},
        body={name: posted.get(name, "") for name in fields},
    )
    if outcome.ok:
        return redirect("/reports/hmda", flash="The external submission evidence was recorded.")
    return _choose_page(request, user, error=error_context(outcome), status_code=outcome.status)
