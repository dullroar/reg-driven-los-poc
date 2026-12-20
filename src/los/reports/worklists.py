"""The work lists of a user: the sections of each role of the user (finding F-15 of plan role-pilot).

A section has a title, a sentence that says what the list is, the columns and the rows. The module reads the
current facts, deadline rows, tasks and compliance marks. It writes nothing.

Readings of this module:

- An open application has no final status. A `denied` application is final.
  A notice that is still due on a final application stays on the list of the representative.
- A notice is due when an open legal deadline of the application ends with a notice or a copy (`NOTICE_STOPS`).
- The product records no recommendation. The standard results of the credit analyst are the recommendation.
- A loan with no disbursement waits for the funding authorizer. So does a disbursement with a payee that is not
  verified.
- A row of the appraiser has no amount, no status and no compliance mark.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import timedelta
from typing import Any
from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE
from los.deadlines.engine import Deadline, DeadlineRule, deadlines_of, load_rules
from los.reports import regimes
from los.runtime import Runtime
from los.workflow.states import is_terminal, status_of
from los.workflow.tasks import tasks_of

APPLICANT_ROLES = ("borrower", "applicant")
ANALYSIS_STATES = ("complete", "underwriting")
CLOSING_STATES = ("closing_prep", "consummated", "funded")
PROBLEM_MARKS = (regimes.OUT_OF_COMPLIANCE, regimes.ATTENTION)
LEGAL = "M"
NOT_BEFORE = "not_before"
# The stop events of a deadline rule that mean that a person got a notice, a disclosure or a copy.
NOTICE_STOPS = frozenset(
    {
        "EV-05",
        "EV-11",
        "revised_le_received",
        "notice_of_incompleteness_sent",
        "appraisal_notice_sent",
        "appraisal_copy_delivered",
        "settlement_provider_list_sent",
        "risk_based_pricing_notice_sent",
        "committee_notice_sent",
        "evaluator_list_provided",
        "respa_counseling_list_provided",
        "respa_referral_delivery_attested",
        "respa_x_documentary_provision",
    }
)
NOTICE_STOP_PREFIXES = ("notice_sent:", "notice_received:")
# Deadlines of a disclosure or a copy that no stop event ends.
NOTICE_RULES = frozenset({"DL-07a", "DL-07b", "DL-14b", "DL-16 not closed"})
ADDRESS_LINES = ("line1", "line2", "city")

Row = dict[str, Any]

COMMON_COLUMNS = (
    ("application_number", "Application number"),
    ("principal_applicant", "Principal applicant"),
    ("status", "Status"),
    ("worst_mark", "Compliance mark"),
)
APPRAISER_COLUMNS = (
    ("application_number", "Application number"),
    ("principal_applicant", "Principal applicant"),
    ("collateral", "Collateral"),
    ("property_address", "Property address"),
)


class _Reader:
    """The rows that more than one section reads. It reads each application once."""

    def __init__(self, rt: Runtime, user: dict[str, Any]) -> None:
        self.rt = rt
        self.user = user
        self.rules: dict[str, DeadlineRule] = {}
        self.notice_rules: set[str] = set()
        self.waiting: set[str] = set()
        for rule in load_rules(rt.reference_dir):
            self.rules[rule.spec_id] = rule
            if rule.method == NOT_BEFORE:
                self.waiting.add(rule.spec_id)
            elif rule.spec_id in NOTICE_RULES or any(
                stop in NOTICE_STOPS or stop.startswith(NOTICE_STOP_PREFIXES) for stop in rule.stops_on.split()
            ):
                self.notice_rules.add(rule.spec_id)
        self.regimes = regimes.load_regimes(rt.reference_dir)
        self._marks: dict[str, list[regimes.RegimeStatus]] = {}
        self.applications = [
            row["id"] for row in rt.conn.execute("SELECT id FROM application ORDER BY rowid").fetchall()
        ]
        # The IDs are random. The number gives a fixed order.
        self.applications.sort(key=lambda item: str(self.facts("application", item).get("application_number") or item))
        self.status = {application_id: status_of(rt, application_id) for application_id in self.applications}

    def facts(self, entity: str, entity_id: str) -> dict[str, Any]:
        return {name: fact.value for name, fact in self.rt.store.current(entity, entity_id).items()}

    def ids(self, sql: str, *args: str) -> list[str]:
        return [row[0] for row in self.rt.conn.execute(sql, args).fetchall()]

    def marks(self, application_id: str) -> list[regimes.RegimeStatus]:
        if application_id not in self._marks:
            self._marks[application_id] = regimes.regime_statuses(self.rt, application_id, self.regimes)
        return self._marks[application_id]

    def worst_mark(self, application_id: str) -> str:
        found = [item.mark for item in self.marks(application_id)]
        return min(found, key=regimes.MARKS.index, default=regimes.NOT_APPLICABLE)

    def principal_applicant(self, application_id: str) -> str | None:
        party_id = self.facts("application", application_id).get("notice_recipient_party_id")
        if not party_id:
            for link in self.rt.conn.execute(
                "SELECT id, party_id FROM application_party WHERE application_id = ? ORDER BY rowid", (application_id,)
            ).fetchall():
                if self.facts("application_party", link["id"]).get("role") in APPLICANT_ROLES:
                    party_id = link["party_id"]
                    break
        return self.facts("party", party_id).get("legal_name") if party_id else None

    def name_row(self, application_id: str) -> Row:
        """The cells that name an application. Each role may read them."""
        return {
            "application_id": application_id,
            "application_number": self.facts("application", application_id).get("application_number"),
            "principal_applicant": self.principal_applicant(application_id),
        }

    def row(self, application_id: str, **cells: Any) -> Row:
        return {
            **self.name_row(application_id),
            "status": self.status[application_id],
            "worst_mark": self.worst_mark(application_id),
            **cells,
        }

    def requests(self, application_id: str) -> list[str]:
        return self.ids("SELECT id FROM credit_request WHERE application_id = ? ORDER BY rowid", application_id)

    def amount(self, application_id: str) -> Any:
        """The sum of the requested amounts, or `None` when no credit request has one."""
        found = [self.facts("credit_request", item).get("requested_amount") for item in self.requests(application_id)]
        found = [item for item in found if item is not None]
        return sum(found) if found else None

    def loans(self, application_id: str) -> list[str]:
        return self.ids(
            "SELECT l.id FROM loan l JOIN credit_request c ON c.id = l.credit_request_id"
            " WHERE c.application_id = ? ORDER BY l.rowid",
            application_id,
        )

    def disbursements(self, loan_id: str) -> list[str]:
        return self.ids("SELECT id FROM disbursement WHERE loan_id = ? ORDER BY created_at, rowid", loan_id)

    def deadline(self, item: Deadline) -> Row:
        rule = self.rules.get(item.deadline_rule_id)
        return {
            "deadline_rule_id": item.deadline_rule_id,
            "title": rule.title if rule else item.deadline_rule_id,
            "due_at": item.due_at,
        }

    def open_legal_deadlines(self, application_id: str) -> list[Deadline]:
        """The open legal deadlines that can be missed by delay. A waiting date is not one of them."""
        return [
            item
            for item in deadlines_of(self.rt, application_id, "open")
            if item.cls == LEGAL and item.deadline_rule_id not in self.waiting
        ]

    def next_deadline(self, application_id: str) -> Row | None:
        dated = [item for item in self.open_legal_deadlines(application_id) if item.due_at]
        found = min(dated, key=lambda item: (item.due_at, item.deadline_id), default=None)
        return self.deadline(found) if found else None

    def prompt_notice_control(self, application_id: str) -> dict[str, Any]:
        """Summarize D01 institution targets separately from legal deadlines."""
        from los.deadlines.fca_notice_evidence import decision_notice_recipients, written_notice_sends
        from los.rules.sources import DatabaseSource
        from los.suite_data import read_los_policy_adoption
        from los.workflow.events import events_of

        result: dict[str, Any] = {
            "decision_target": "review",
            "dispatch": "review",
            "committee_dispatch": "not_applicable",
        }
        source = DatabaseSource(self.rt.conn, self.rt.catalog, self.rt.params)
        if source.binding_status() != "matched":
            return result
        now = self.rt.clock.now()
        complete = [
            event
            for event in events_of(self.rt, application_id, "EV-04")
            if event.occurred_at <= now and event.recorded_at <= now
        ]
        decisions = [
            event
            for event in events_of(self.rt, application_id, "EV-10")
            if event.occurred_at <= now and event.recorded_at <= now
        ]
        committee = [
            event
            for event in events_of(self.rt, application_id, "committee_decision_made")
            if event.occurred_at <= now and event.recorded_at <= now
        ]
        result["evidence_present"] = bool(complete or decisions or committee)
        if committee:
            result["committee_dispatch"] = "review_unlinked_notice"
        if not complete:
            return result
        completion = max(complete, key=lambda event: (event.occurred_at, event.event_id))
        completion_day = completion.occurred_at.astimezone(ZoneInfo(INSTITUTION_ZONE)).date()
        policy = [
            read_los_policy_adoption(
                self.rt.conn, key, completion_day, unit="day", selector="event_date", value_type="integer"
            )
            for key in ("lender.d01.decision_target_days", "lender.d01.outer_control_days")
        ]
        if not all(
            row.status == "active"
            and row.selected is not None
            and row.bundle_id == source.matched_release()
            and type(row.selected.value) is int
            and row.selected.value >= 0
            for row in policy
        ):
            result["decision_target"] = (
                "before_adoption" if all(row.status == "before_adoption" for row in policy) else "review"
            )
            return result
        target, outer = (row.selected.value for row in policy)
        if target > outer:
            return result
        result["target_due"] = (completion_day + timedelta(days=target)).isoformat()
        result["outer_due"] = (completion_day + timedelta(days=outer)).isoformat()
        later = [
            event
            for event in decisions
            if (event.occurred_at, event.event_id) >= (completion.occurred_at, completion.event_id)
        ]
        if not later:
            result["decision_target"] = (
                "late" if self.rt.clock.today() > completion_day + timedelta(days=target) else "pending"
            )
            result["outer_control"] = (
                "late" if self.rt.clock.today() > completion_day + timedelta(days=outer) else "pending"
            )
            return result
        decision = min(later, key=lambda event: (event.occurred_at, event.event_id))
        decision_day = decision.occurred_at.astimezone(ZoneInfo(INSTITUTION_ZONE)).date()
        result["decision_target"] = "met" if decision_day <= completion_day + timedelta(days=target) else "late"
        result["outer_control"] = "met" if decision_day <= completion_day + timedelta(days=outer) else "late"
        dispatch_policy = [
            read_los_policy_adoption(
                self.rt.conn, key, decision_day, unit="none", selector="event_date", value_type="text"
            )
            for key in ("lender.d01.decision_day_dispatch", "lender.d01.next_day_escalation")
        ]
        if not all(
            row.status == "active"
            and row.selected is not None
            and row.bundle_id == source.matched_release()
            and row.selected.value == value
            for row, value in zip(dispatch_policy, ("same decision day", "next day"), strict=True)
        ):
            return result
        decision_id = decision.payload.get("decision_id")
        recipients = decision_notice_recipients(self.rt, application_id, decision)
        if not isinstance(decision_id, str) or not recipients:
            return result
        sends = written_notice_sends(self.rt, application_id, decision_id)
        if not all(
            party in sends and sends[party].occurred_at <= now and sends[party].recorded_at <= now
            for party in recipients
        ):
            result["dispatch"] = "escalate" if self.rt.clock.today() > decision_day else "pending"
            return result
        sent_day = max(sends[party].occurred_at.astimezone(ZoneInfo(INSTITUTION_ZONE)).date() for party in recipients)
        result["dispatch"] = "same_day" if sent_day == decision_day else "escalate"
        return result

    def assigned(self, attribute: str, final_too: bool = False) -> list[str]:
        """The applications where the acting user has this assignment: the open ones, or all of them."""
        return [
            application_id
            for application_id in self.applications
            if (final_too or not is_terminal(self.status[application_id]))
            and self.facts("application", application_id).get(attribute) == self.user["user_id"]
        ]


# ------------------------------------------------------------------------------------------- the sections


def _officer(read: _Reader) -> list[Row]:
    rows = []
    for application_id in read.assigned("assigned_officer_user_id", final_too=True):
        tasks = tasks_of(read.rt, application_id)
        if is_terminal(read.status[application_id]):
            tasks = [task for task in tasks if task.kind == "respa_disclosure"]
            if not tasks:
                continue
        rows.append(read.row(application_id, next_deadline=read.next_deadline(application_id), open_tasks=len(tasks)))
    return rows


def _representative(read: _Reader) -> list[Row]:
    rows = []
    # A legal deadline does not end with the decision (owner decision, 2026-12-07).
    for application_id in read.assigned("assigned_csr_user_id", final_too=True):
        final = is_terminal(read.status[application_id])
        missing = read.status[application_id] == "incomplete"
        tasks = 0 if final else len(tasks_of(read.rt, application_id))
        notices = [
            read.deadline(item)
            for item in read.open_legal_deadlines(application_id)
            if item.deadline_rule_id in read.notice_rules
        ]
        prompt = read.prompt_notice_control(application_id)
        if (
            missing
            or tasks
            or notices
            or prompt.get("dispatch") in {"pending", "same_day", "escalate"}
            or prompt.get("decision_target") in {"pending", "late"}
            or (prompt.get("decision_target") == "review" and prompt.get("evidence_present"))
        ):
            rows.append(
                read.row(
                    application_id,
                    missing_items=missing,
                    open_tasks=tasks,
                    notices_due=notices,
                    prompt_notice_control=prompt,
                )
            )
    return rows


def _analyst(read: _Reader) -> list[Row]:
    today = read.rt.clock.today()
    zone = ZoneInfo(INSTITUTION_ZONE)
    rows = []
    for application_id in read.applications:
        purpose_reviews = [task for task in tasks_of(read.rt, application_id) if task.kind == "review_purpose_analysis"]
        if read.status[application_id] not in ANALYSIS_STATES and not purpose_reviews:
            continue
        completed = read.facts("application", application_id).get("completed_at")
        days = (today - completed.astimezone(zone).date()).days if completed else None
        rows.append(
            read.row(
                application_id,
                requested_amount=read.amount(application_id),
                days_since_complete=days,
                purpose_reviews=[
                    {"task_id": task.task_id, "ref": task.ref, "title": task.title} for task in purpose_reviews
                ],
            )
        )
    return rows


def _approver(read: _Reader) -> list[Row]:
    rows = []
    for application_id in read.applications:
        if read.status[application_id] != "underwriting":
            continue
        standards = read.ids("SELECT id FROM underwriting_standard_result WHERE application_id = ?", application_id)
        exceptions = read.ids("SELECT id FROM underwriting_exception WHERE application_id = ?", application_id)
        if standards or exceptions:
            amount = read.amount(application_id)
            rows.append(read.row(application_id, requested_amount=amount, exceptions=len(exceptions)))
    return rows


def _appraiser(read: _Reader) -> list[Row]:
    party_id = read.user.get("party_id")
    if not party_id:
        return []
    rows = []
    for found in read.rt.conn.execute("SELECT id, collateral_id FROM valuation ORDER BY rowid").fetchall():
        valuation = read.facts("valuation", found["id"])
        if valuation.get("evaluator_party_id") != party_id or valuation.get("completed_at") is not None:
            continue
        collateral = read.facts("collateral", found["collateral_id"])
        applications = read.ids(
            "SELECT DISTINCT c.application_id FROM collateral_link l JOIN credit_request c"
            " ON c.id = l.credit_request_id WHERE l.collateral_id = ? ORDER BY c.rowid",
            found["collateral_id"],
        )
        for application_id in applications:
            rows.append(
                {
                    **read.name_row(application_id),
                    "valuation_id": found["id"],
                    "collateral_id": found["collateral_id"],
                    "collateral": _collateral_text(read, collateral),
                    "property_address": _address_text(collateral.get("address")),
                }
            )
    rows.sort(key=lambda row: (row["application_id"], row["valuation_id"]))
    return rows


def _collateral_text(read: _Reader, facts: dict[str, Any]) -> str:
    kind = facts.get("collateral_type")
    return next((item.label for item in read.rt.catalog.codes("CollateralType") if item.code == kind), "Collateral")


def _address_text(address: Any) -> str | None:
    """One line of an address record, or `None` when the property has no address on file."""
    if not isinstance(address, dict):
        return None
    region = " ".join(str(address[key]) for key in ("state", "postal_code") if address.get(key))
    parts = [str(address[key]) for key in ADDRESS_LINES if address.get(key)]
    return ", ".join([*parts, region] if region else parts) or None


def _closer(read: _Reader) -> list[Row]:
    rows = []
    for application_id in read.applications:
        open_loans = [item for item in read.loans(application_id) if not read.facts("loan", item).get("booked_at")]
        if open_loans or read.status[application_id] in CLOSING_STATES:
            rows.append(read.row(application_id, loans_not_booked=len(open_loans)))
    return rows


def _funding_row(read: _Reader, application_id: str, loan_id: str, disbursement_id: str | None) -> Row:
    facts = read.facts("disbursement", disbursement_id) if disbursement_id else {}
    return read.row(
        application_id,
        loan_id=loan_id,
        disbursement_id=disbursement_id,
        amount=facts.get("amount"),
        payee=facts.get("payee"),
    )


def _unreleased(read: _Reader, loan_id: str) -> list[tuple[str, dict[str, Any]]]:
    found = [(item, read.facts("disbursement", item)) for item in read.disbursements(loan_id)]
    return [(item, facts) for item, facts in found if not facts.get("released_by")]


def _authorizer(read: _Reader) -> list[Row]:
    rows = []
    for application_id in read.applications:
        if is_terminal(read.status[application_id]):
            continue
        for loan_id in read.loans(application_id):
            if not read.disbursements(loan_id):
                rows.append(_funding_row(read, application_id, loan_id, None))
                continue
            rows.extend(
                _funding_row(read, application_id, loan_id, item)
                for item, facts in _unreleased(read, loan_id)
                if not facts.get("payee_verification")
            )
    return rows


def _releaser(read: _Reader) -> list[Row]:
    return [
        _funding_row(read, application_id, loan_id, item)
        for application_id in read.applications
        if not is_terminal(read.status[application_id])
        for loan_id in read.loans(application_id)
        for item, facts in _unreleased(read, loan_id)
        if facts.get("authorized_by")
    ]


def _compliance(read: _Reader) -> list[Row]:
    labels = {item.regime_id: item.short_label for item in read.regimes}
    rows = []
    for application_id in read.applications:
        problems = [
            {"regime_id": item.regime_id, "label": labels.get(item.regime_id, item.regime_id), "mark": item.mark}
            for item in read.marks(application_id)
            if item.mark in PROBLEM_MARKS
        ]
        if problems:
            rows.append(read.row(application_id, regimes=problems))
    return rows


@dataclass(frozen=True)
class _Section:
    section_id: str
    roles: tuple[str, ...]
    title: str
    description: str
    columns: tuple[tuple[str, str], ...]
    rows: Callable[[_Reader], list[Row]]


FUNDING_COLUMNS = (*COMMON_COLUMNS, ("amount", "Amount"), ("payee", "Payee"))

# The sections in the order of the roles. A user gets each section of one of the roles, once.
SECTIONS = (
    _Section(
        "officer",
        ("loan_officer",),
        "My open applications",
        "These are the open applications for which you are the loan officer.",
        (*COMMON_COLUMNS, ("next_deadline", "Next legal deadline"), ("open_tasks", "Open tasks")),
        _officer,
    ),
    _Section(
        "representative",
        ("customer_service_rep",),
        "Applications that wait for data or a notice",
        "These are your open applications with a missing item, an open task or a notice that is due.",
        (
            *COMMON_COLUMNS,
            ("missing_items", "Missing items"),
            ("open_tasks", "Open tasks"),
            ("notices_due", "Notices due"),
            ("prompt_notice_control", "Prompt notice control"),
        ),
        _representative,
    ),
    _Section(
        "analyst",
        ("underwriter",),
        "Applications to analyse",
        "These applications need credit analysis or review of a purpose analysis.",
        (
            *COMMON_COLUMNS,
            ("requested_amount", "Amount"),
            ("days_since_complete", "Days since complete"),
            ("purpose_reviews", "Purpose analysis reviews"),
        ),
        _analyst,
    ),
    _Section(
        "approver",
        ("approver",),
        "Decisions that wait for an approver",
        "These applications in underwriting have standard results or an exception on file.",
        (*COMMON_COLUMNS, ("requested_amount", "Amount"), ("exceptions", "Exceptions")),
        _approver,
    ),
    _Section(
        "appraiser",
        ("appraiser",),
        "Valuations to complete",
        "These valuations are ordered from you and are not complete.",
        APPRAISER_COLUMNS,
        _appraiser,
    ),
    _Section(
        "closer",
        ("closer",),
        "Applications to close and loans to book",
        "These applications are in closing or have a loan that is not booked.",
        (*COMMON_COLUMNS, ("loans_not_booked", "Loans not booked")),
        _closer,
    ),
    _Section(
        "authorizer",
        ("funding_authorizer",),
        "Disbursements that wait for authorization",
        "These loans have no disbursement, or a disbursement with a payee that is not verified.",
        FUNDING_COLUMNS,
        _authorizer,
    ),
    _Section(
        "releaser",
        ("funding_releaser",),
        "Disbursements that wait for release",
        "These disbursements are authorized and are not released.",
        FUNDING_COLUMNS,
        _releaser,
    ),
    _Section(
        "compliance",
        ("compliance", "examiner"),
        'Applications with a mark "Out of compliance" or "Attention"',
        "These applications have one regime or more with one of the two marks.",
        (*COMMON_COLUMNS, ("regimes", "Regimes with a mark")),
        _compliance,
    ),
)


def work_lists(rt: Runtime, user: dict[str, Any]) -> list[dict[str, Any]]:
    """The sections of the roles of `user` (`user_id`, `roles`, `party_id`). It writes nothing.

    Result: `[{"section_id", "title", "description", "columns": [{"key", "label"}], "rows"}]`.
    A role with no section (the administrator) adds nothing.
    """
    wanted = [item for item in SECTIONS if set(item.roles) & set(user["roles"])]
    if not wanted:
        return []
    read = _Reader(rt, user)
    sections = [
        {
            "section_id": item.section_id,
            "title": item.title,
            "description": item.description,
            "columns": [{"key": key, "label": label} for key, label in item.columns],
            "rows": item.rows(read),
        }
        for item in wanted
    ]
    for section, definition in zip(sections, wanted, strict=True):
        added = False
        for row in rt.conn.execute(
            "SELECT r.task_id,r.application_id,r.requester,r.target_role,r.repair_operation,r.blocker_code,t.title,"
            "COALESCE(u.display_name,r.requester) AS requester_name FROM role_task_request r "
            "JOIN task t ON t.task_id=r.task_id LEFT JOIN app_user u ON u.user_id=r.requester "
            "WHERE t.status='open' ORDER BY r.task_id"
        ):
            if row["target_role"] not in definition.roles or row["target_role"] not in user["roles"]:
                continue
            if not added:
                section["columns"].extend(
                    [
                        {"key": "requester_name", "label": "Requested by"},
                        {"key": "role_task_action", "label": "Requested action"},
                    ]
                )
                added = True
            app = row["application_id"]
            action_url = f"/applications/{app}"
            if row["repair_operation"] == "purpose_analysis.record":
                request = row["blocker_code"].split(":", 2)[-1]
                action_url = f"/applications/{app}/credit-requests/{request}/purpose-analysis"
            section["rows"].append(
                read.row(
                    app,
                    task_id=row["task_id"],
                    requested_by=row["requester"],
                    requester_name=row["requester_name"],
                    title=row["title"],
                    role_task_action=row["title"],
                    action_url=action_url,
                    repair_operation=row["repair_operation"],
                    next_deadline=read.next_deadline(app),
                    open_tasks=len(tasks_of(rt, app)),
                )
            )
    return sections
