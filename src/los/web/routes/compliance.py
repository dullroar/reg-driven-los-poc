"""Compliance screens: determinations, deadlines, events, tasks and fees.

Every act is one operation. The two panels of the application overview get their data from `PANELS`.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request

from los.web.deps import (
    UserDep,
    date_time,
    error_context,
    money,
    operate,
    rate,
    redirect,
    render,
    require_operation,
    stop_error_context,
    yes_no,
)
from los.web.routes.applications import _known_names, plain, words

router = APIRouter()

# An event type that has no name in a data file and whose code holds a word that the glossary does not permit.
EVENT_WORDS = {"state_changed": "Status changed"}
SYSTEM_USER = "system"
EVENT_SYSTEM_ACTORS = {
    "flood_duty_opened": "flood-duty-registry",
    "flood_duties_assessed": "flood-duty-registry",
}


# ------------------------------------------------------------------------------------------------ helpers


def _fail(outcome) -> HTTPException:
    """A page error for an outcome that has no page. Never a trace."""
    return HTTPException(status_code=outcome.status, detail=error_context(outcome)["message"])


def _data(outcome) -> dict:
    if not outcome.ok:
        raise _fail(outcome)
    return outcome.data


def _posted(form: Any) -> dict[str, str]:
    return {key: text.strip() for key, text in form.items() if isinstance(text, str)}


def _application(request: Request, application_id: str) -> tuple[dict, dict[str, str]]:
    """The overview of the application and the name of each of its records, by ID."""
    overview = _data(operate(request, "applications.get", path={"application_id": application_id}))
    return overview, _known_names(request, overview)


def _worded(error: dict | None, known: dict[str, str]) -> dict | None:
    """An error of an operation in the words of the screen."""
    if not error:
        return error
    blockers = [{**item, "text": plain(item.get("text"), known)} for item in error.get("blockers") or []]
    message = plain(error["message"], known).replace("a gate blocks this act", "A gate stops this act.")
    return {**error, "message": message, "blockers": blockers}


def _entity(request: Request, entity: str) -> dict:
    """The attributes of an entity, by name. Empty for a restricted entity: the screen shows none of its values."""
    outcome = operate(request, "catalog.entity", path={"entity": entity})
    if not outcome.ok or outcome.data.get("restricted"):
        return {}
    return {item["attribute"]: item for item in outcome.data["attributes"]}


def _value(value: Any, attribute: dict, known: dict[str, str]) -> str:
    """The value of a fact in the form of its type (screen standard, part 3)."""
    if value is None or value == "":
        return "Not recorded"
    # The list of the reports of a decision holds only IDs. The screen gives the count.
    if isinstance(value, list) and value and all(isinstance(i, dict) and "credit_report_id" in i for i in value):
        return f"{len(value)} credit report{'' if len(value) == 1 else 's'}"
    kind = attribute.get("type", "")
    text = str(value)
    if kind == "Code":
        labels = {code["code"]: code["label"] for code in attribute.get("codes", [])}
        return plain(labels.get(text) or words(text))
    if kind == "Money":
        return money(None, value)
    if kind == "Rate":
        return rate(None, value)
    if kind in ("Bool", "Tri"):
        return yes_no(None, value)
    if kind == "Timestamp":
        return date_time(None, value)
    if kind == "Id":
        return known.get(text, "A record")
    return plain(text, known)


def _fact(request: Request, key: str, fact_id: Any, known: dict[str, str]) -> dict:
    """One fact that a rule read. `key` is `entity:id:attribute`; `fact_id` names the version that the rule read."""
    entity, _, rest = key.partition(":")
    entity_id, _, name = rest.rpartition(":")
    attribute = _entity(request, entity).get(name)
    record = words(entity)
    if entity_id in known:
        record = f"{record}: {known[entity_id]}"
    label = plain(attribute["label"]) if attribute else words(name)
    if (entity, name) == ("collateral", "state"):
        label = "Property jurisdiction"
    item = {"record": record, "label": label, "history": ""}
    if attribute is None:
        return {**item, "value": "Not shown"}
    outcome = operate(request, "facts.history", path={"entity": entity, "entity_id": entity_id, "attribute": name})
    if not outcome.ok:
        return {**item, "value": "Not shown"}
    found = next((row["value"] for row in outcome.data["items"] if str(row["fact_id"]) == str(fact_id)), None)
    item["history"] = f"/e/{entity}/{entity_id}/{name}/history"
    if attribute.get("type") == "Record":
        from los.web.routes.facts import shown

        return {**item, "value": shown(found, attribute, known)}
    return {**item, "value": _value(found, attribute, known)}


def _parameter(request: Request, name: str, version_id: Any) -> dict:
    """The value of the version of a parameter that a rule read."""
    label = plain(words(name.replace(".", " ")))
    if str(version_id).startswith("annual:"):
        return {"label": label, "value": "See the annual tables"}
    outcome = operate(request, "parameters.history", path={"name": name})
    versions = outcome.data["versions"] if outcome.ok else []
    found = next((item for item in versions if str(item["parameter_version_id"]) == str(version_id)), None)
    if found is None:
        return {"label": label, "value": ""}
    unit = str(found.get("unit") or "")
    value = str(found["value"])
    if found.get("type") == "Money" or unit == "USD":
        value = money(None, value)
    elif value.lower() in ("true", "false"):
        value = yes_no(None, value)
    else:
        value = plain(f"{value} {unit}".strip())
    return {"label": label, "value": f"{value}, from {str(found['effective_from'])[:10]}"}


def _outcomes_on_file(request: Request, item: dict) -> list[str]:
    """The outcomes that are on file for the rule of a determination.

    No operation gives the outcomes that a rule can give. Thus the form offers each outcome that a determination
    of this rule has, on this and on each other application.
    """
    if item["rule_id"] == "G-03":
        return ["late_demo_exception"] if item["outcome"] == "late_joint_intent" and not item["superseded_at"] else []
    found = {item["outcome"], *(row["outcome"] for row in item["earlier_versions"])}
    found.update(row["outcome"] for row in item["overrides"])
    listed = operate(request, "applications.list")
    for application in listed.data["items"] if listed.ok else []:
        outcome = operate(request, "determinations.list", path={"application_id": application["application_id"]})
        for row in outcome.data["items"] if outcome.ok else []:
            if row["rule_id"] == item["rule_id"]:
                found.update((row["outcome"], row["effective_outcome"]))
    return sorted(found, key=words)


# ------------------------------------------------------------------------------------------------ panels


def determinations_panel(request: Request, application_id: str) -> dict:
    """The data of the panel `20_determinations.html`."""
    outcome = operate(request, "determinations.list", path={"application_id": application_id})
    if not outcome.ok:
        return {"application_id": application_id, "items": [], "error": error_context(outcome)["message"]}
    return {"application_id": application_id, "items": outcome.data["items"], "error": ""}


def deadlines_panel(request: Request, application_id: str) -> dict:
    """The data of the panel `30_deadlines.html`."""
    outcome = operate(request, "deadlines.list", path={"application_id": application_id})
    if not outcome.ok:
        return {
            "application_id": application_id,
            "legal": [],
            "internal_warnings": [],
            "earliest_consummation": {"date": None, "rows": []},
            "conditions": [],
            "condition_events": [],
            "error": error_context(outcome)["message"],
        }
    data = outcome.data
    duties = [
        row
        for row in data["legal"]
        if row["deadline_rule_id"] in {"DL-14b", "DL-16", "DL-16 not closed"}
        and row["status"] in {"open", "met", "missed"}
    ]
    options: dict[str, Any] = {"duties": [], "versions": [], "copies": []}
    user = getattr(request.state, "user", {})
    if duties and set(user.get("roles", ())) & {"loan_officer", "customer_service_rep", "compliance"}:
        events = operate(request, "events.list", path={"application_id": application_id})
        if events.ok:
            records = list(reversed(events.data["items"]))
            versions = [event for event in records if event["event_type"] == "EV-08"]
            names = {event["event_id"]: number for number, event in enumerate(versions, start=1)}
            related = {event["event_id"] for event in records if event["event_type"] == "valuation_copies_delivered"}
            options = {
                "duties": [row for row in duties if row["satisfied_by_event_id"] not in related],
                "versions": [{**event, "number": names[event["event_id"]]} for event in versions],
                "copies": [
                    {**event, "number": names[event["payload"]["version_event_id"]]}
                    for event in records
                    if event["event_type"] == "appraisal_copy_delivered"
                    and event["payload"].get("version_event_id") in names
                ],
            }
    flood_options = []
    flood_labels = {
        row["deadline_id"]: row["flood_scope"]["label"]
        for row in data["legal"]
        if row["deadline_rule_id"] == "DL-26" and row.get("flood_scope")
    }
    if flood_labels and set(user.get("roles", ())) & {"loan_officer", "compliance"}:
        result = operate(request, "flood.determination_completion_options", path={"application_id": application_id})
        if result.ok:
            flood_options = [
                {**item, "building_label": flood_labels.get(item["deadline_id"], item["building_label"])}
                for item in result.data["items"]
                if item.get("forms")
            ]
    return {
        "application_id": application_id,
        "error": "",
        "valuation_evidence": options,
        "flood_evidence": flood_options,
        "typed_flood": bool(flood_labels),
        **data,
    }


PANELS = {"20_determinations.html": determinations_panel, "30_deadlines.html": deadlines_panel}


# ------------------------------------------------------------------------------------------------ determinations


def _list_page(request: Request, application_id: str, *, error=None, status_code: int = 200):
    data = _data(operate(request, "determinations.list", path={"application_id": application_id}))
    overview, known = _application(request, application_id)
    return render(
        request,
        "compliance/determinations.html",
        status_code=status_code,
        error=_worded(error, known),
        application_id=application_id,
        app=overview,
        known=known,
        items=data["items"],
    )


@router.get("/applications/{application_id}/determinations")
async def determinations_page(request: Request, application_id: str, _user: UserDep):
    return _list_page(request, application_id)


@router.post("/applications/{application_id}/determinations/run")
async def determinations_run(request: Request, application_id: str, _user: UserDep):
    outcome = operate(request, "determinations.run", path={"application_id": application_id}, body={})
    if outcome.ok:
        count = len(outcome.data["changes"])
        return redirect(f"/applications/{application_id}", flash=f"The rules ran again. Changed outcomes: {count}.")
    return _list_page(request, application_id, error=error_context(outcome), status_code=outcome.status)


def _scoped_determination(request: Request, application_id: str, determination_id: str, override_id: str = "") -> dict:
    """Only act on a determination of this application's current subjects, including older versions."""
    listed = _data(operate(request, "determinations.list", path={"application_id": application_id}))["items"]
    item = _data(operate(request, "determinations.get", path={"determination_id": determination_id}))
    if not any(
        current["rule_id"] == item["rule_id"]
        and current["subject_id"] == item["subject_id"]
        and current["subject_entity"] == item["subject_entity"]
        for current in listed
    ) or (override_id and not any(str(row["override_id"]) == override_id for row in item["overrides"])):
        raise HTTPException(status_code=404, detail="Determination or override not found for this application.")
    return item


def _detail_page(request: Request, application_id: str, determination_id: str, *, error=None, status_code=200):
    item = _scoped_determination(request, application_id, determination_id)
    overview, known = _application(request, application_id)
    missing = []
    for key in item["missing_facts"]:
        entity, _, rest = key.partition(":")
        name = rest.rpartition(":")[2]
        if entity == "determination":  # `determination:<rule>:<subject>`: an earlier rule has no outcome
            missing.append(f"The outcome of {rest.partition(':')[0]}")
            continue
        attribute = _entity(request, entity).get(name)
        missing.append(plain(attribute["label"]) if attribute else plain(words(name or key), known))
    others = []
    for key, value in item["outcomes_read"].items():
        rule_id, _, subject_id = key.partition(":")
        others.append({"rule_id": rule_id, "subject": known.get(subject_id, ""), "outcome": value})
    roles = operate(request, "system.roles")
    role_names = {row["role"]: row["label"] for row in roles.data["items"]} if roles.ok else {}
    overrides = [
        {**row, "authority": ", ".join(role_names.get(part, part) for part in (row["authority"] or "").split(", "))}
        for row in item["overrides"]
    ]
    return render(
        request,
        "compliance/determination.html",
        status_code=status_code,
        error=_worded(error, known),
        application_id=application_id,
        app=overview,
        known=known,
        d=item,
        facts=[_fact(request, key, fact_id, known) for key, fact_id in item["facts_read"].items()],
        missing=missing,
        parameters=[_parameter(request, name, version) for name, version in item["params_read"].items()],
        others=others,
        overrides=overrides,
        outcomes=[] if overview["is_final"] else _outcomes_on_file(request, item),
    )


@router.get("/applications/{application_id}/determinations/{determination_id}")
async def determination_page(request: Request, application_id: str, determination_id: str, _user: UserDep):
    return _detail_page(request, application_id, determination_id)


@router.post("/applications/{application_id}/determinations/{determination_id}/override")
async def override_request(request: Request, application_id: str, determination_id: str, _user: UserDep):
    _scoped_determination(request, application_id, determination_id)
    posted = _posted(await request.form())
    body = {"outcome": posted.get("outcome", ""), "reason": posted.get("reason", "")}
    outcome = operate(
        request, "determinations.request_override", path={"determination_id": determination_id}, body=body
    )
    if outcome.ok:
        return redirect(
            f"/applications/{application_id}/determinations/{determination_id}",
            flash="The override was requested. Another user must approve it.",
        )
    return _detail_page(
        request, application_id, determination_id, error=error_context(outcome), status_code=outcome.status
    )


@router.post("/applications/{application_id}/determinations/{determination_id}/overrides/{override_id}/approve")
async def override_approve(
    request: Request, application_id: str, determination_id: str, override_id: str, _user: UserDep
):
    _scoped_determination(request, application_id, determination_id, override_id)
    posted = _posted(await request.form())
    body = {"authority": posted["authority"]} if posted.get("authority") else {}
    outcome = operate(request, "determinations.approve_override", path={"override_id": override_id}, body=body)
    if outcome.ok:
        return redirect(
            f"/applications/{application_id}/determinations/{determination_id}", flash="The override was approved."
        )
    return _detail_page(
        request, application_id, determination_id, error=error_context(outcome), status_code=outcome.status
    )


@router.post("/applications/{application_id}/determinations/{determination_id}/overrides/{override_id}/refuse")
async def override_refuse(
    request: Request, application_id: str, determination_id: str, override_id: str, _user: UserDep
):
    _scoped_determination(request, application_id, determination_id, override_id)
    posted = _posted(await request.form())
    outcome = operate(
        request,
        "determinations.refuse_override",
        path={"override_id": override_id},
        body={"reason": posted.get("reason", "")},
    )
    if outcome.ok:
        return redirect(
            f"/applications/{application_id}/determinations/{determination_id}", flash="The override was refused."
        )
    return _detail_page(
        request, application_id, determination_id, error=error_context(outcome), status_code=outcome.status
    )


# ------------------------------------------------------------------------------------------------ events and tasks


def _event(event: dict) -> dict:
    """The name of the event type: a requirement ID, a notice that went out or came in, or words."""
    kind, _, notice_id = event["event_type"].partition(":")
    spec_id = kind if kind.startswith("EV-") else notice_id if notice_id.startswith("N-") else ""
    text = "" if kind.startswith("EV-") else EVENT_WORDS.get(kind) or plain(words(kind))
    actor = event["recorded_by"]
    by_system = actor == SYSTEM_USER or actor == EVENT_SYSTEM_ACTORS.get(kind)
    return {**event, "spec_id": spec_id, "text": text, "by_system": by_system}


def _event_groups(items: list[dict]) -> list[list[dict]]:
    groups: list[list[dict]] = []
    for item in items:
        if (
            item["event_type"] == "determinations_changed"
            and groups
            and groups[-1][-1]["event_type"] == item["event_type"]
        ):
            groups[-1].append(item)
        else:
            groups.append([item])
    return groups


@router.get("/applications/{application_id}/events")
async def events_page(request: Request, application_id: str, _user: UserDep):
    data = _data(operate(request, "events.list", path={"application_id": application_id}))
    items = [_event(item) for item in data["items"]]
    return render(request, "compliance/events.html", application_id=application_id, items=_event_groups(items))


def _tasks_page(request: Request, application_id: str, status: str, *, error=None, status_code: int = 200):
    data = _data(operate(request, "tasks.list", path={"application_id": application_id}, query={"status": status}))
    overview, known = _application(request, application_id)
    requests = {item["credit_request_id"] for item in overview["credit_requests"]}
    current = operate(request, "determinations.list", path={"application_id": application_id})
    current_items = current.data.get("items", []) if current.ok else []
    deadlines = operate(request, "deadlines.list", path={"application_id": application_id})
    legal = deadlines.data.get("legal", []) if deadlines.ok else []
    event_result = operate(request, "events.list", path={"application_id": application_id})
    event_items = event_result.data.get("items", []) if event_result.ok else []
    items = []
    for item in data["items"]:
        rule, _, subject = (item.get("ref") or "").partition(":")
        purpose = item["kind"] == "review_purpose_analysis" and rule == "AR-01" and subject in requests
        title = plain(item["title"], known)
        if purpose:
            title = title.replace("for request ", "for credit request ")
        determination = next(
            (
                d["determination_id"]
                for d in current_items
                if item["kind"] == "resolve_determination"
                and d["rule_id"] == rule
                and d["subject_id"] == subject
                and d["outcome"] == "indeterminate"
            ),
            None,
        )
        role_action = ""
        if item["kind"] == "role_request" and item.get("repair_operation") == "organizations.assign":
            role_action = f"/applications/{application_id}"
        elif item["kind"] == "role_request" and item.get("repair_operation") == "purpose_analysis.record":
            request_id = item.get("blocker_code", "").split(":", 2)[-1]
            if request_id in requests:
                role_action = f"/applications/{application_id}/credit-requests/{request_id}/purpose-analysis"
        items.append(
            {
                **item,
                "title": title,
                "purpose_request": subject if purpose else "",
                "review_determination": determination,
                "role_action": role_action,
                "duty_advice": _task_duty_advice(item, overview, legal, event_items),
            }
        )
    return render(
        request,
        "compliance/tasks.html",
        status_code=status_code,
        error=_worded(error, known),
        application_id=application_id,
        items=items,
        status=status,
    )


def _task_duty_advice(item: dict, overview: dict, legal: list[dict], events: list[dict]) -> str:
    """Only link an open task to a live, same-application recorded occurrence."""
    if item.get("status") != "open":
        return ""
    ref = str(item.get("ref") or "")
    kind = item.get("kind")
    if kind == "committee_review" and overview.get("status") == "under_review":
        relevant = [e for e in events if e.get("event_type") in ("EV-13", "committee_meeting_scheduled")]
        latest = max(relevant, key=lambda e: e.get("event_id", 0), default={})
        if latest.get("event_type") == "EV-13" and str(latest.get("event_id")) == ref:
            return "committee"
    if kind == "deadline_escalation" and any(
        str(d.get("deadline_id")) == ref
        and d.get("deadline_rule_id") == item.get("spec_id")
        and d.get("status") == "open"
        and d.get("class") == "M"
        for d in legal
    ):
        return "deadline"
    if kind == "respa_disclosure":
        rule, sep, event_id = ref.partition(":")
        if (
            sep
            and rule == item.get("spec_id")
            and any(
                d.get("deadline_rule_id") == rule
                and str(d.get("trigger_event_id")) == event_id
                and d.get("status") in ("open", "missed")
                and d.get("class") == "M"
                for d in legal
            )
        ):
            return "deadline"
    return ""


@router.get("/applications/{application_id}/tasks")
async def tasks_page(request: Request, application_id: str, _user: UserDep, status: str = "open"):
    return _tasks_page(request, application_id, status)


def _purpose_page(request: Request, application_id: str, credit_request_id: str, *, error=None, status_code=200):
    overview, known = _application(request, application_id)
    if credit_request_id not in {item["credit_request_id"] for item in overview["credit_requests"]}:
        raise HTTPException(status_code=404, detail="Credit request not found for this application.")
    facts = _data(operate(request, "facts.get", path={"entity": "credit_request", "entity_id": credit_request_id}))
    previous = facts["facts"].get("primary_purpose_analysis") or {}
    return render(
        request,
        "compliance/purpose_analysis.html",
        application_id=application_id,
        credit_request_id=credit_request_id,
        previous=previous.get("value"),
        error=_worded(error, known),
        status_code=status_code,
    )


@router.get("/applications/{application_id}/credit-requests/{credit_request_id}/purpose-analysis")
async def purpose_analysis_page(request: Request, application_id: str, credit_request_id: str, _user: UserDep):
    require_operation(request, "purpose_analysis.record")
    return _purpose_page(request, application_id, credit_request_id)


@router.post("/applications/{application_id}/credit-requests/{credit_request_id}/purpose-analysis")
async def purpose_analysis_record(request: Request, application_id: str, credit_request_id: str, _user: UserDep):
    # Validate the URL association before writing through the shared operation.
    overview, _known = _application(request, application_id)
    if credit_request_id not in {item["credit_request_id"] for item in overview["credit_requests"]}:
        raise HTTPException(status_code=404, detail="Credit request not found for this application.")
    posted = _posted(await request.form())
    body = (
        {"confirm_previous": True}
        if posted.get("action") == "confirm"
        else {"conclusion": posted.get("conclusion", ""), "reasons": posted.get("reasons", "")}
    )
    outcome = operate(request, "purpose_analysis.record", path={"credit_request_id": credit_request_id}, body=body)
    if outcome.ok:
        return redirect(f"/applications/{application_id}/tasks", flash="The purpose analysis was recorded.")
    return _purpose_page(
        request, application_id, credit_request_id, error=error_context(outcome), status_code=outcome.status
    )


@router.post("/applications/{application_id}/tasks/{task_id}/close")
async def task_close(request: Request, application_id: str, task_id: str, _user: UserDep):
    listing = operate(request, "tasks.list", path={"application_id": application_id}, query={"status": "all"})
    if not listing.ok or not any(str(item["task_id"]) == task_id for item in listing.data["items"]):
        raise HTTPException(status_code=404, detail="There is no such task on this application.")
    outcome = operate(request, "tasks.close", path={"task_id": task_id}, body={})
    if outcome.ok:
        return redirect(f"/applications/{application_id}/tasks", flash="The task was closed.")
    return _tasks_page(request, application_id, "open", error=error_context(outcome), status_code=outcome.status)


@router.post("/applications/{application_id}/tasks/{task_id}/request-purpose-review")
async def task_request_purpose_review(request: Request, application_id: str, task_id: str, _user: UserDep):
    outcome = operate(
        request, "tasks.request_purpose_review", path={"application_id": application_id, "task_id": task_id}, body={}
    )
    if outcome.ok:
        return redirect(
            f"/applications/{application_id}/tasks", flash="The request was added to the Loan Officer work list."
        )
    return _tasks_page(request, application_id, "open", error=error_context(outcome), status_code=outcome.status)


# ------------------------------------------------------------------------------------------------ fees


def _fees_page(request: Request, application_id: str, *, posted=None, error=None, status_code: int = 200):
    overview, known = _application(request, application_id)
    types = _data(operate(request, "catalog.code_set", path={"code_set": "fee.fee_type"}))
    return render(
        request,
        "compliance/fees.html",
        status_code=status_code,
        error=_worded(error, known),
        application_id=application_id,
        app=overview,
        requests=overview["credit_requests"],
        fee_types=[(item["code"], item["label"]) for item in types["items"]],
        posted=posted or {},
    )


@router.get("/applications/{application_id}/fees")
async def fees_page(request: Request, application_id: str, _user: UserDep):
    return _fees_page(request, application_id)


def _fee_choice(value: str) -> bool | None:
    return {"yes": True, "no": False}.get(value)


@router.post("/applications/{application_id}/fees")
async def fee_charge(request: Request, application_id: str, _user: UserDep):
    posted = _posted(await request.form())
    body = {key: posted.get(key, "") for key in ("credit_request_id", "fee_type", "amount")}
    if posted.get("kind"):
        body["fee_evidence"] = {
            "kind": posted["kind"],
            "bona_fide": _fee_choice(posted.get("bona_fide", "")),
            "best_information": _fee_choice(posted.get("best_information", "")),
            "estimate_basis": posted.get("estimate_basis", ""),
        }
        if posted.get("no_list_evidence"):
            body["fee_evidence"]["no_list_evidence"] = posted["no_list_evidence"]
        if posted["kind"] == "service":
            body["fee_evidence"].update(
                {
                    "required": _fee_choice(posted.get("required", "")),
                    "may_shop": _fee_choice(posted.get("may_shop", "")),
                    "payee": posted.get("payee", ""),
                    "provider_name": posted.get("provider_name") or None,
                    "selected_by_consumer": _fee_choice(posted.get("selected_by_consumer", "")),
                    "service": posted.get("service", ""),
                }
            )
    outcome = operate(request, "fees.charge", path={"application_id": application_id}, body=body)
    if outcome.ok:
        return redirect(f"/applications/{application_id}/fees", flash="The fee was charged.")
    return _fees_page(
        request, application_id, posted=posted, error=stop_error_context(request, outcome), status_code=outcome.status
    )
