"""Compliance screens: restricted monitoring data, the HMDA register, reports, lineage and retention.

Every act is one operation. The monitoring page has no role check of its own: the operation and the store decide,
and the store logs a refused attempt before the page answers 403.
"""

from __future__ import annotations

from fastapi import APIRouter, Request

from los.web.deps import UserDep, error_context, operate, redirect, render
from los.web.routes.compliance import _data, _posted

router = APIRouter()
NAV = [("Compliance", "/reports", ["compliance"], "Monitoring information, the HMDA register, reports and lineage.")]

RESTRICTED_ENTITY = "monitoring_information"


def _period(request: Request, start: str, end: str) -> dict[str, str]:
    """The period of a report. The default is the year of the clock date up to the clock date."""
    about = operate(request, "system.about")
    today = about.data["now"][:10] if about.ok else ""
    return {"period_start": start or (today[:4] + "-01-01" if today else ""), "period_end": end or today}


# ------------------------------------------------------------------------------------------------ index


@router.get("/reports")
async def reports_index(request: Request, _user: UserDep):
    applications = _data(operate(request, "applications.list"))
    return render(request, "reports/index.html", applications=applications.get("items", []))


# ------------------------------------------------------------------------------------------------ monitoring


def _parties(request: Request, application_id: str) -> list[dict]:
    return _data(operate(request, "applications.get", path={"application_id": application_id}))["parties"]


def _monitoring_page(request: Request, application_id: str, party_id: str, *, error=None, status_code: int = 200):
    parties = _parties(request, application_id)
    values = None
    if party_id:
        outcome = operate(
            request, "monitoring.get", path={"application_id": application_id}, query={"party_id": party_id}
        )
        if outcome.ok:
            values = outcome.data["values"]
        else:
            error, status_code = error_context(outcome), outcome.status
    return render(
        request,
        "reports/monitoring.html",
        status_code=status_code,
        error=error,
        application_id=application_id,
        parties=parties,
        party_id=party_id,
        values=values,
    )


@router.get("/applications/{application_id}/monitoring")
async def monitoring_page(request: Request, application_id: str, _user: UserDep, party_id: str = ""):
    return _monitoring_page(request, application_id, party_id)


@router.get("/applications/{application_id}/monitoring/access-log")
async def access_log_page(request: Request, application_id: str, _user: UserDep):
    outcome = operate(request, "monitoring.access_log", path={"application_id": application_id})
    if not outcome.ok:
        return render(
            request,
            "reports/access_log.html",
            status_code=outcome.status,
            error=error_context(outcome),
            application_id=application_id,
            items=[],
        )
    return render(request, "reports/access_log.html", application_id=application_id, items=outcome.data["items"])


def _record_page(request: Request, application_id: str, *, posted=None, error=None, status_code: int = 200):
    asked = _data(operate(request, "monitoring.should_request", path={"application_id": application_id}))
    entity = _data(operate(request, "catalog.entity", path={"entity": RESTRICTED_ENTITY}))
    fields = [a for a in entity["attributes"] if a["code_set"] and a["obligation_class"] != "D"]
    return render(
        request,
        "reports/monitoring_record.html",
        status_code=status_code,
        error=error,
        application_id=application_id,
        asked=asked,
        parties=_parties(request, application_id),
        fields=fields,
        posted=posted or {},
    )


@router.get("/applications/{application_id}/monitoring/record")
async def monitoring_record_page(request: Request, application_id: str, _user: UserDep):
    return _record_page(request, application_id)


@router.post("/applications/{application_id}/monitoring/record")
async def monitoring_record(request: Request, application_id: str, _user: UserDep):
    posted = _posted(await request.form())
    values = {key[2:]: text for key, text in posted.items() if key.startswith("v_") and text}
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


def _hmda_page(request: Request, quarter: str, *, error=None, status_code: int = 200):
    outcome = operate(request, "hmda.quarter", path={"quarter": quarter})
    if not outcome.ok:
        error, status_code = error_context(outcome), outcome.status
        data = {"quarter": quarter, "locked": False, "rows": [], "problems": []}
    else:
        data = outcome.data
    columns = sorted({key for row in data["rows"] for key in row})
    return render(
        request,
        "reports/hmda.html",
        status_code=status_code,
        error=error,
        columns=columns,
        quarter=quarter,
        **{"d": data},
    )


@router.get("/reports/hmda")
async def hmda_choose(request: Request, _user: UserDep, quarter: str = ""):
    if quarter:
        return redirect(f"/reports/hmda/{quarter.strip()}")
    return render(request, "reports/hmda_choose.html")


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
    return _hmda_page(request, quarter, error=error_context(outcome), status_code=outcome.status)


@router.post("/reports/hmda/{quarter}/lock")
async def hmda_lock(request: Request, quarter: str, _user: UserDep):
    outcome = operate(request, "hmda.lock", path={"quarter": quarter}, body={})
    if outcome.ok:
        return redirect(f"/reports/hmda/{quarter}", flash="The register is locked.")
    return _hmda_page(request, quarter, error=error_context(outcome), status_code=outcome.status)


# ------------------------------------------------------------------------------------------------ period reports


@router.get("/reports/ybs")
async def ybs_page(request: Request, _user: UserDep, period_start: str = "", period_end: str = ""):
    period = _period(request, period_start, period_end)
    outcome = operate(request, "reports.ybs", query=period)
    error = None if outcome.ok else error_context(outcome)
    flags = []
    if outcome.ok:
        flags = [(name, outcome.data[name]) for name in ("young", "beginning", "small", "any_flag", "no_flag")]
    return render(
        request,
        "reports/ybs.html",
        status_code=200 if outcome.ok else outcome.status,
        error=error,
        period=period,
        d=outcome.data if outcome.ok else {},
        flags=flags,
    )


def _items_page(request: Request, outcome, template: str, period: dict[str, str]):
    return render(
        request,
        template,
        status_code=200 if outcome.ok else outcome.status,
        error=None if outcome.ok else error_context(outcome),
        period=period,
        items=outcome.data["items"] if outcome.ok else [],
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


@router.get("/reports/retention")
async def retention_page(request: Request, _user: UserDep):
    data = _data(operate(request, "reports.retention"))
    return render(request, "reports/retention.html", items=data["items"])


# ------------------------------------------------------------------------------------------------ lineage


@router.get("/lineage/{determination_id}")
async def lineage_page(request: Request, determination_id: str, _user: UserDep):
    data = _data(operate(request, "reports.lineage", path={"determination_id": determination_id}))
    return render(request, "reports/lineage.html", d=data)
