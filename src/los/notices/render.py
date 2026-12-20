"""Render a notice from its template and build the data that N-01, N-02 and N-03 print.

Specification Part II section 8 (N-01 to N-03, N-R1) and 3.10. A notice is a versioned template and a
data snapshot. `render` uses `StrictUndefined`: a value that the data lacks is an error, never an empty
space. A notice with a blank in it must not go to an applicant.

N-R1: the data of N-01 comes from the decision record only. `notice_of_action_data` takes no free text.
The reasons are codes of the code set `DenialReason`; the label of the code is what prints.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader, StrictUndefined

from los.errors import ControlError, FactError
from los.rules import determinations
from los.runtime import Runtime
from los.services.institution import institution_name
from los.spec import implements

TEMPLATE_DIR = Path(__file__).resolve().parent / "templates"
FREE_REPORT_DAYS = 60  # 15 U.S.C. 1681m(a)(3)(C): the statute sets it, so it is not a parameter.
ADVERSE_DECISIONS = ("approve_reduced", "counteroffer", "deny")
CONTENT_REQUIRED = "content_required"
_VERSION_LINE = re.compile(r"\A\{#\s*version:\s*(\S+?)\s*#\}[ \t]*\r?\n?")

_ACTION_STATEMENTS = {
    "approve": "Your application for credit was approved.",
    "approve_reduced": (
        "Your application for credit was approved for a smaller amount than you asked for. "
        "This is a counteroffer and also an adverse action on the amount that you asked for."
    ),
    "counteroffer": "Your application for credit was not approved as you asked. We make you a counteroffer.",
    "deny": "Your application for credit was denied.",
}

_ENVIRONMENT = Environment(
    loader=FileSystemLoader(str(TEMPLATE_DIR)),
    undefined=StrictUndefined,
    autoescape=False,  # plain text notices, not HTML
    keep_trailing_newline=True,
    trim_blocks=True,
    lstrip_blocks=True,
)


@dataclass(frozen=True)
class Rendered:
    """The result of a render: the exact text, the version of the template and the values printed."""

    text: str
    template_version: str
    data_snapshot: dict[str, Any]


def render(notice_id: str, data: dict[str, Any]) -> Rendered:
    """Render the template of a notice. Raise `FactError` for an unknown notice or a missing value."""
    name = f"{notice_id}.txt.j2"
    if not (TEMPLATE_DIR / name).is_file():
        raise FactError(f"The notice '{notice_id}' has no template.")
    source = (TEMPLATE_DIR / name).read_text(encoding="utf-8")
    found = _VERSION_LINE.match(source)
    if found is None:
        raise FactError(f"The template of '{notice_id}' has no version line at the top.")
    try:
        snapshot = json.loads(json.dumps(data, sort_keys=True, default=str))
        text = _ENVIRONMENT.get_template(name).render(**data)
    except Exception as error:  # noqa: BLE001 - Jinja raises several types for one cause: a bad value
        raise FactError(f"The notice '{notice_id}' cannot be rendered: {error}") from error
    return Rendered(text=text, template_version=found.group(1), data_snapshot=snapshot)


# -- data builders ----------------------------------------------------------------------------------


def _param(rt: Runtime, name: str) -> Any:
    if name == "ecoa_agency_name_address":
        from los.rules.sources import DatabaseSource
        from los.suite_data import read_los_setting

        source = DatabaseSource(rt.conn, rt.catalog, rt.params)
        if source.binding_status() != "legacy":
            selected = read_los_setting(
                rt.conn,
                "policy.native." + name,
                rt.clock.now().date(),
                unit="none",
                selector="effective_date",
                value_type="text",
            )
            if (
                selected is None
                or source.binding_status() != "matched"
                or selected.bundle_id != source.matched_release()
            ):
                raise ControlError(f"The parameter '{name}' has no verified dated value.")
            return selected.value
    found = rt.params.get(name, rt.clock.now().date())
    if found is None:
        raise ControlError(f"The parameter '{name}' is not set. The notice needs it.")
    return found[0]


def _creditor_name(rt: Runtime) -> str:
    name = institution_name(rt)
    if name is None:
        raise ControlError("The parameter 'institution_name' has no verified dated value.")
    return name


def _fact(rt: Runtime, entity: str, entity_id: str, attribute: str) -> Any:
    fact = rt.store.get(entity, entity_id, attribute)
    if fact is None or fact.value == "Unknown":
        raise FactError(f"The notice needs {entity}.{attribute} of '{entity_id}'. It is not on file.")
    return fact.value


def _ranked_reasons(rt: Runtime, raw: Any) -> list[dict[str, Any]]:
    """Return `[{rank, code, label}]` in rank order. Only codes of `DenialReason` are accepted (N-R1).

    An item is a code, or a record with `code` and `rank`. Any other key of a record (a free text, for
    example) is not read. A list of codes has the rank of its order.
    """
    items = list(raw) if isinstance(raw, list) else []
    entries: list[tuple[int, int, str]] = []
    for position, item in enumerate(items, start=1):
        code = item.get("code") if isinstance(item, dict) else item
        rank = item.get("rank", position) if isinstance(item, dict) else position
        if not isinstance(code, str) or not rt.catalog.has_code("DenialReason", code):
            raise FactError(f"'{code}' is not a code of the code set DenialReason.", spec_ids=("N-R1",))
        entries.append((int(rank), position, code))
    from los.denial_reasons import REASONS

    labels = {value.code: value.label for value in rt.catalog.codes("DenialReason")}
    labels.update({code: entry.notice_text for code, entry in REASONS.items() if entry.notice_text})
    return [{"rank": rank, "code": code, "label": labels[code]} for rank, _position, code in sorted(entries)]


def _used_for_notice(decision_id: str | None, details: Mapping[str, Any]) -> tuple[list[str], set[str]]:
    """Use the AR-17 union and refuse evidence from another decision or unresolved score use."""
    if decision_id is not None and details.get("decision_ids") and decision_id not in details["decision_ids"]:
        raise ControlError(
            "The AR-17 determination reads the credit reports of another decision. "
            "Send the notice of action of the latest decision.",
            spec_ids=("AR-17", "DT-1"),
        )
    if details.get("score_use_unknown_report_ids"):
        raise ControlError("Review the evidence of score use before sending the notice.", spec_ids=("AR-17", "DT-1"))
    return details.get("credit_report_ids", []), set(details.get("score_disclosure_ids", []))


def _fictional(name: Any) -> str:
    """The name of the credit bureau as a notice prints it (decision D-3, P-14)."""
    text = str(name)
    return text if "(fictional)" in text else f"{text} (fictional)"


def _key_factors(raw: Any, ordinary_maximum: int = 4, inquiry_maximum: int = 5) -> list[str]:
    """Keep up to four factors plus the inquiries factor when present."""
    factors = [str(item) for item in (raw if isinstance(raw, list) else [raw])]
    inquiries = next((item for item in factors if "inquir" in item.lower()), None)
    if inquiries is None:
        return factors[:ordinary_maximum]
    chosen = factors[:inquiry_maximum]
    return chosen if inquiries in chosen else [*factors[: inquiry_maximum - 1], inquiries]


def _fcra_notice_sources(rt: Runtime) -> tuple[int, int]:
    """Check distinct information and score-factor sources for a matched release."""
    from los.rules.sources import DatabaseSource
    from los.suite_data import read_los_setting

    source = DatabaseSource(rt.conn, rt.catalog, rt.params)
    if source.binding_status() == "legacy":
        return 4, 5
    rows = [
        read_los_setting(rt.conn, key, rt.clock.today(), unit="none", selector="event_date", value_type="object")
        for key in ("fcra.information_request.timing", "fcra.credit_score.maximum_key_factors")
    ]
    if source.binding_status() != "matched" or any(
        row is None or row.bundle_id != source.matched_release() for row in rows
    ):
        raise ControlError("The notice needs verified dated FCRA sources.")
    timing, factors = (row.value for row in rows)
    if timing != {
        "affiliate_disclosure_days": "30",
        "affiliate_disclosure_start": "request_receipt",
        "affiliate_request_days": "60",
        "affiliate_start": "notice_transmission",
        "third_party_disclosure": "reasonable_period",
        "third_party_request_days": "60",
        "third_party_start": "consumer_learns_of_action",
    }:
        raise ControlError("The notice needs reviewed information-request timing.")
    try:
        ordinary, inquiry = int(factors["ordinary_maximum"]), int(factors["maximum_with_enquiries"])
        if not 0 < ordinary <= inquiry <= 5:
            raise ValueError
    except (KeyError, ValueError, TypeError):
        raise ControlError("The notice needs a valid score-factor limit.") from None
    return ordinary, inquiry


@implements("173")
def _consumer_report_content(
    rt: Runtime,
    application_id: str,
    decision_id: str | None = None,
    recipient_party_id: str | None = None,
    valid_recipients: list[str] | None = None,
) -> dict[str, Any] | None:
    """Return the AR-17 content, or `None` when the determination says it is not required (DT-1: else stop)."""
    outcome = determinations.effective_outcome(rt.conn, "AR-17", application_id)
    if determinations.is_blocking(outcome):
        raise ControlError(
            "The AR-17 determination is missing or indeterminate. The notice of action must wait for it.",
            spec_ids=("AR-17", "DT-1"),
        )
    current = determinations.current(rt.conn, "AR-17", application_id)
    assert current is not None  # effective_outcome found a row
    if valid_recipients is None:
        from los.notices.send import recipients_of

        valid_recipients = recipients_of(rt, application_id)
    report_ids, score_ids = _used_for_notice(decision_id, current.details)
    if outcome != CONTENT_REQUIRED:
        return None
    ordinary_maximum, inquiry_maximum = _fcra_notice_sources(rt)
    reports = []
    for report_id in report_ids:
        report = rt.conn.execute("SELECT party_id FROM credit_report WHERE id = ?", (report_id,)).fetchone()
        if report is None or report["party_id"] not in valid_recipients:
            raise ControlError("Review the owner of each report used in the decision.", spec_ids=("AR-17", "DT-1"))
        if recipient_party_id is not None and report["party_id"] != recipient_party_id:
            continue
        scores = []
        for score_id in rt.conn.execute(
            "SELECT id FROM credit_score WHERE credit_report_id = ? ORDER BY rowid", (report_id,)
        ).fetchall():
            if score_id["id"] not in score_ids:
                continue
            sid = score_id["id"]
            factors = _fact(rt, "credit_score", sid, "key_factors")
            scores.append(
                {
                    "score": _fact(rt, "credit_score", sid, "score"),
                    "model_name": _fact(rt, "credit_score", sid, "model_name"),
                    "range_low": _fact(rt, "credit_score", sid, "range_low"),
                    "range_high": _fact(rt, "credit_score", sid, "range_high"),
                    "score_date": _fact(rt, "credit_score", sid, "score_date").isoformat(),
                    "key_factors": _key_factors(factors, ordinary_maximum, inquiry_maximum),
                }
            )
        reports.append(
            {
                "agency_name": _fictional(_fact(rt, "credit_report", report_id, "cra_name")),
                "agency_address": _fact(rt, "credit_report", report_id, "cra_address"),
                "agency_phone": _fact(rt, "credit_report", report_id, "cra_phone"),
                "scores": scores,
            }
        )
    return {"free_report_days": FREE_REPORT_DAYS, "reports": reports} if reports else None


@implements("N-01", "N-R1")
def notice_of_action_data(
    rt: Runtime, application_id: str, decision_id: str, *, recipient_party_id: str | None = None
) -> dict[str, Any]:
    """Build the data of N-01 from the decision record. It takes no free text (N-R1).

    Stops with `FactError` when the decision, or a value that the notice prints, is not on file. Stops with
    `ControlError` when the creditor address is not set or the AR-17 determination blocks (DT-1).
    """
    row = rt.conn.execute("SELECT application_id FROM credit_decision WHERE id = ?", (decision_id,)).fetchone()
    if row is None or row["application_id"] != application_id:
        raise FactError(f"The decision '{decision_id}' does not belong to the application '{application_id}'.")
    decisions = rt.conn.execute("SELECT id FROM credit_decision WHERE application_id = ?", (application_id,)).fetchall()
    if len(decisions) > 1:
        times = {item["id"]: rt.store.get("credit_decision", item["id"], "decided_at") for item in decisions}
        if all(times.values()) and times[decision_id].value < max(item.value for item in times.values()):
            raise ControlError("Send the notice of action of the latest decision.", spec_ids=("N-01",))
    from los.notices.send import recipients_of  # Local import avoids the send/render dependency cycle.

    recipients = recipients_of(rt, application_id)
    recipient = recipient_party_id if recipient_party_id is not None else recipients[0]
    if recipient not in recipients:
        raise FactError("The notice recipient is not a borrower recipient of this application.")
    decision = _fact(rt, "credit_decision", decision_id, "decision")
    reasons: list[dict[str, Any]] = []
    if decision in ADVERSE_DECISIONS:
        reasons = _ranked_reasons(rt, _fact(rt, "credit_decision", decision_id, "adverse_reasons"))
        if not reasons:
            raise FactError("An adverse decision needs at least one principal reason (N-01).", spec_ids=("N-R1",))
    from los.deadlines.engine import checked_trid_clock

    legacy_days = int(_param(rt, "review_request_days"))
    review_days = checked_trid_clock(rt, "DL-19", rt.clock.today(), legacy_days)
    if review_days is None:
        raise ControlError("The dated review request clock needs review.", spec_ids=("DL-19",))
    return {
        "action_statement": _ACTION_STATEMENTS[decision],
        "creditor_name": _creditor_name(rt),
        "creditor_address": _param(rt, "institution_address"),
        "ecoa_agency_name_address": _param(rt, "ecoa_agency_name_address"),
        "review_request_days": review_days,
        "reasons": reasons,
        "consumer_report": (
            _consumer_report_content(rt, application_id, decision_id, recipient, recipients)
            if decision in ADVERSE_DECISIONS
            else None
        ),
    }


def incomplete_cure_days(rt: Runtime, day) -> int:
    """Select the institution's cure period for the date of the written notice."""
    from los.rules.sources import DatabaseSource
    from los.suite_data import read_los_setting

    source = DatabaseSource(rt.conn, rt.catalog, rt.params)
    if source.binding_status() == "legacy":
        found = rt.params.get("incomplete_cure_days", day)
        value = int(found[0]) if found else None
    elif source.binding_status() == "matched":
        row = read_los_setting(
            rt.conn, "policy.native.incomplete_cure_days", day, unit="day", selector="event_date", value_type="integer"
        )
        value = row.value if row else None
    else:
        value = None
    if type(value) is not int or value <= 0:
        raise FactError("The dated incompleteness cure period needs review.", spec_ids=("N-02",))
    return value


@implements("N-02")
def incomplete_notice_data(rt: Runtime, items_needed: list[str], *, as_of=None) -> dict[str, Any]:
    """Build the data of N-02: the information needed and the period (parameter `incomplete_cure_days`)."""
    items = [item.strip() for item in items_needed if item and item.strip()]
    if not items:
        raise FactError("A notice of incompleteness lists the information needed.", spec_ids=("N-02",))
    return {
        "creditor_name": _creditor_name(rt),
        "items_needed": items,
        "cure_days": incomplete_cure_days(rt, as_of or rt.clock.today()),
    }


@implements("N-03")
def appraisal_notice_data(rt: Runtime) -> dict[str, Any]:
    """Build the data of N-03."""
    return {"creditor_name": _creditor_name(rt)}
