"""Dated rate-review policy, separate legal scope and written notice evidence."""

from __future__ import annotations

import hashlib
import json
from datetime import date, datetime, time
from pathlib import Path
from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE
from los.errors import ControlError
from los.params import release_evidence
from los.rules import determinations
from los.suite_data import read_los_policy_adoption, read_los_setting
from los.workflow.events import events_of

KEYS = (
    "lender.d02.each_borrower_courtesy",
    "lender.d02.formal_notice_separate",
    "lender.d02.unknown_scope_hold",
)
WRITTEN = {"in_person", "us_mail", "courier", "electronic"}
BORROWERS = {"applicant", "co_applicant", "borrower", "co_borrower"}


def _sealed(rt, relative):
    """Read one file only when the active binding and manifest authenticate it."""
    bundle, status, _ = release_evidence(rt.conn, [])
    if not bundle or status != "matched":
        return None
    root = Path(__file__).resolve().parents[3]
    try:
        lock = json.loads((root / "suite.lock.json").read_bytes())
        manifest_bytes = (root / "suite_data/manifest.json").read_bytes()
        if hashlib.sha256(manifest_bytes).hexdigest() != lock["manifest_sha256"]:
            return None
        manifest = json.loads(manifest_bytes)
        entries = [item for item in manifest["core"]["files"] if item["path"] == relative]
        if len(entries) != 1:
            return None
        raw = (root / "suite_data" / relative).read_bytes()
        if len(raw) != entries[0]["bytes"] or hashlib.sha256(raw).hexdigest() != entries[0]["sha256"]:
            return None
        return raw
    except (OSError, ValueError, KeyError, TypeError):
        return None


def policy(rt, day: date) -> str:
    """Select D02 on the event date. Unknown or altered release data holds."""
    if rt.conn.execute("SELECT 1 FROM rdd_binding WHERE singleton=1").fetchone() is None:
        return "historical"
    if _sealed(rt, "config/lending.json") is None:
        return "unknown"
    expected = (
        "each borrower by closing including TILA courtesy",
        "separate legal recipient and formal disclosure",
        "review when TILA scope unknown",
    )
    selected = [
        read_los_policy_adoption(rt.conn, key, day, unit="none", selector="event_date", value_type="text")
        for key in KEYS
    ]
    bundles = {item.bundle_id for item in selected}
    if len(bundles) != 1 or not next(iter(bundles)):
        return "unknown"
    if all(item.status == "before_adoption" for item in selected):
        return "historical"
    if (
        all(item.status == "active" and item.selected is not None for item in selected)
        and tuple(item.selected.value for item in selected) == expected
    ):
        return "active"
    return "unknown"


def borrowers(rt, app):
    """Return current borrowers only when each application role is known."""
    rows = rt.conn.execute("SELECT id, party_id FROM application_party WHERE application_id=?", (app,)).fetchall()
    found = set()
    for row in rows:
        role = rt.store.get("application_party", row["id"], "role")
        if role is None or role.value in (None, "Unknown"):
            return None
        if role.value in BORROWERS:
            found.add(row["party_id"])
    return found or None


def request_scope(rt, app):
    """Bind the send to the exact requests and current AR-03 determinations."""
    requests = [
        row[0] for row in rt.conn.execute("SELECT id FROM credit_request WHERE application_id=? ORDER BY rowid", (app,))
    ]
    return {
        request: {
            rule: (item.determination_id if (item := determinations.current(rt.conn, rule, request)) else None)
            for rule in ("AR-01", "AR-03")
        }
        for request in requests
    }


def differential_rates(rt, day):
    """Read the local rate policy only when a bound release agrees with it."""
    found = rt.params.get("offers_differential_rates", day)
    if found is None:
        return None
    if rt.conn.execute("SELECT 1 FROM rdd_binding WHERE singleton=1").fetchone():
        bundle, status, _ = release_evidence(
            rt.conn, [{"name": "offers_differential_rates", "as_of": day.isoformat(), "version": str(found[1])}]
        )
        if status != "matched":
            return None
        selected = read_los_setting(
            rt.conn,
            "policy.native.offers_differential_rates",
            day,
            unit="none",
            selector="effective_date",
            value_type="boolean",
        )
        if (
            selected is None
            or selected.bundle_id != bundle
            or type(selected.value) is not bool
            or selected.value != found[0]
        ):
            return None
    return found[0] if type(found[0]) is bool else None


def written_send(rt, app, event, *, cutoff=None):
    """Validate the event and each current borrower's stored written communication."""
    expected = borrowers(rt, app)
    payload = event.payload
    ids = payload.get("communication_ids")
    if (
        not expected
        or payload.get("notice_id") != "N-05"
        or payload.get("method") not in WRITTEN
        or not isinstance(ids, list)
        or not ids
        or not all(isinstance(item, str) for item in ids)
        or len(set(ids)) != len(ids)
        or event.occurred_at > rt.clock.now()
        or event.recorded_at > rt.clock.now()
        or (cutoff and (event.occurred_at > cutoff or event.recorded_at > cutoff))
    ):
        return False
    if not request_scope(rt, app) or payload.get("request_scope") != request_scope(rt, app):
        return False
    if not any(
        received.event_id < event.event_id
        and received.occurred_at <= event.occurred_at
        and received.recorded_at <= event.recorded_at
        for received in events_of(rt, app, "EV-01")
    ):
        return False
    try:
        if datetime.fromisoformat(payload["sent_at"]) != event.occurred_at:
            return False
        received = set()
        for communication_id in ids:
            row = rt.conn.execute(
                "SELECT * FROM communication WHERE communication_id=?", (communication_id,)
            ).fetchone()
            if (
                row is None
                or row["application_id"] != app
                or row["template_id"] != "N-05"
                or row["method"] != payload["method"]
                or datetime.fromisoformat(row["sent_at"]) != event.occurred_at
                or datetime.fromisoformat(row["created_at"]) != event.recorded_at
                or json.loads(row["data_snapshot"]).get("rate_review_request_scope") != payload["request_scope"]
                or row["created_by"] != event.recorded_by
                or hashlib.sha256(row["content"].encode()).hexdigest() != row["content_sha256"]
            ):
                return False
            if row["method"] == "electronic":
                from los.notices.send import _delivery_evidence

                expected_ids = set(_delivery_evidence(rt, app, row["recipient_party_id"], "N-05", event.occurred_at))
                linked_ids = {
                    item[0]
                    for item in rt.conn.execute(
                        "SELECT evidence_id FROM communication_electronic_evidence WHERE communication_id=?",
                        (communication_id,),
                    )
                }
                if not expected_ids or expected_ids != linked_ids:
                    return False
            received.add(row["recipient_party_id"])
        return received == expected
    except (ControlError, KeyError, TypeError, ValueError):
        return False


def historical_request_notice(rt, app):
    """Retain the old operating rule only for old applications and their old requests."""
    if policy(rt, rt.clock.today()) != "active" or differential_rates(rt, rt.clock.today()) is not True:
        return False
    application = rt.conn.execute("SELECT created_at FROM application WHERE id=?", (app,)).fetchone()
    requests = rt.conn.execute("SELECT created_at FROM credit_request WHERE application_id=?", (app,)).fetchall()
    if application is None or not requests:
        return False
    try:
        for row in (application, *requests):
            created = datetime.fromisoformat(row["created_at"])
            if (
                created.utcoffset() is None
                or created > rt.clock.now()
                or policy(rt, created.astimezone(ZoneInfo(INSTITUTION_ZONE)).date()) != "historical"
            ):
                return False
    except (TypeError, ValueError):
        return False
    return any(written_send(rt, app, event) for event in events_of(rt, app, "notice_sent:N-05"))


def _law_on(rt, day):
    """A source snapshot establishes its own date only, not legal continuity."""
    raw = _sealed(rt, "authorities/index.json")
    if raw is None:
        return False
    try:
        records = json.loads(raw)["records"]
        for section in ("7100", "7200"):
            found = [
                row for row in records if row.get("source", {}).get("id") == f"ecfr-12-cfr-617-{section}-2026-12-07"
            ]
            if len(found) != 1 or found[0]["source"]["issue_date"] != day.isoformat():
                return False
            source = _sealed(rt, "native/compliance/" + found[0]["path"])
            if source is None or hashlib.sha256(source).hexdigest() != found[0]["sha256"]:
                return False
        return True
    except (KeyError, TypeError, ValueError):
        return False


def _scope_outcome(rt, request, as_of):
    """Accept current determination facts only when their versions remain current."""
    current = determinations.current(rt.conn, "AR-03", request)
    if current is None or not current.outcomes_read:
        return "unknown"

    def fresh(item, seen):
        if item.determination_id in seen:
            return False
        seen.add(item.determination_id)
        if not item.facts_read and not item.outcomes_read:
            return False
        evaluated = datetime.fromisoformat(item.evaluated_at)
        if evaluated.utcoffset() is None or evaluated.astimezone(ZoneInfo(INSTITUTION_ZONE)).date() > as_of:
            return False
        for key, version in item.facts_read.items():
            entity, entity_id, attribute = key.split(":", 2)
            fact = rt.store.get(entity, entity_id, attribute)
            if fact is None or str(fact.fact_id) != str(version):
                return False
            collected = datetime.fromisoformat(fact.collected_at)
            if collected.utcoffset() is None or collected.astimezone(ZoneInfo(INSTITUTION_ZONE)).date() > as_of:
                return False
        if item.rule_id == "AR-01":
            recorded = {key.split(":", 2)[1] for key in item.facts_read if key.startswith("purpose_allocation:")}
            actual = {
                row[0]
                for row in rt.conn.execute(
                    "SELECT id FROM purpose_allocation WHERE credit_request_id=?", (item.subject_id,)
                )
            }
            if not actual or recorded != actual:
                return False
        if item.rule_id == "AR-03" and item.outcome in {"covered", "exempt_not_a_natural_person"}:
            recorded = {
                key.split(":", 2)[1]
                for key in item.facts_read
                if key.startswith("application_party:") and key.endswith(":role")
            }
            actual = {
                row[0]
                for row in rt.conn.execute(
                    "SELECT p.id FROM application_party p JOIN credit_request c ON c.application_id=p.application_id "
                    "WHERE c.id=?",
                    (item.subject_id,),
                )
            }
            if not actual or recorded != actual:
                return False
        for key, outcome in item.outcomes_read.items():
            rule, subject = key.split(":", 1)
            previous = determinations.current(rt.conn, rule, subject)
            if previous is None or previous.outcome != outcome or not fresh(previous, seen):
                return False
        return True

    try:
        if not fresh(current, set()):
            return "unknown"
    except (KeyError, TypeError, ValueError):
        return "unknown"
    if current.outcome == "covered":
        return "tila"
    if current.outcome in {"exempt_business_or_agricultural_purpose", "exempt_not_a_natural_person"}:
        return "non_tila"
    return "unknown"


def _sole_formal_recipient(rt, app):
    """A sole borrower with established primary liability needs no inferred designation."""
    parties = borrowers(rt, app)
    if parties is None or len(parties) != 1:
        return None
    party = next(iter(parties))
    rows = rt.conn.execute(
        "SELECT id FROM application_party WHERE application_id=? AND party_id=?", (app, party)
    ).fetchall()
    if len(rows) != 1:
        return None
    liability = rt.store.get("application_party", rows[0][0], "liability")
    return party if liability and liability.value == "primary" else None


def _closing_instants(rt, app, requests, as_of):
    """Match each request's loan consummation fact to an application event."""
    events = [
        event
        for event in events_of(rt, app, "EV-16")
        if event.occurred_at.astimezone(ZoneInfo(INSTITUTION_ZONE)).date() <= as_of
        and event.occurred_at <= rt.clock.now()
        and event.recorded_at <= rt.clock.now()
    ]
    if not events:
        return None, False
    instants = []
    for request in requests:
        loans = rt.conn.execute(
            "SELECT id, created_at, created_by FROM loan WHERE credit_request_id=?", (request,)
        ).fetchall()
        if len(loans) != 1:
            return None, True
        fact = rt.store.get("loan", loans[0][0], "consummated_at")
        if not fact or not isinstance(fact.value, datetime) or fact.value.utcoffset() is None:
            return None, True
        matches = [event for event in events if event.occurred_at == fact.value]
        if len(matches) != 1:
            return None, True
        try:
            created = datetime.fromisoformat(loans[0]["created_at"])
            collected = datetime.fromisoformat(fact.collected_at)
            if (
                created < matches[0].recorded_at
                or collected < matches[0].recorded_at
                or loans[0]["created_by"] != matches[0].recorded_by
                or fact.collected_by != matches[0].recorded_by
            ):
                return None, True
        except (TypeError, ValueError):
            return None, True
        instants.append(fact.value)
    return (instants, False) if instants and len(set(instants)) == 1 else (None, True)


def assess(rt, app, *, as_of=None, due=None):
    """Return separate operational policy and legal scope with evidence limits."""
    now = as_of or rt.clock.today()
    requests = [row[0] for row in rt.conn.execute("SELECT id FROM credit_request WHERE application_id=?", (app,))]
    closings, closing_unknown = _closing_instants(rt, app, requests, now)
    scope_day = min(closings).astimezone(ZoneInfo(INSTITUTION_ZONE)).date() if closings else now
    if closings and due is None:
        due = scope_day
    policy_state = policy(rt, scope_day)
    rates = differential_rates(rt, scope_day)
    scopes = [_scope_outcome(rt, request, scope_day) for request in requests]
    if closing_unknown or not scopes or "unknown" in scopes or len(set(scopes)) > 1 or not _law_on(rt, scope_day):
        legal_scope = "unknown"
    elif all(scope == "tila" for scope in scopes):
        legal_scope = "not_applicable"
    else:
        legal_scope = "applicable" if rates is True else "not_applicable" if rates is False else "unknown"
    sends = events_of(rt, app, "notice_sent:N-05")
    cutoff = datetime.combine(min(now, due) if due else now, time.max, ZoneInfo(INSTITUTION_ZONE))
    if closings:
        cutoff = min(cutoff, *closings)
    proved = not closing_unknown and any(written_send(rt, app, event, cutoff=cutoff) for event in sends)
    late_written = (
        bool(closings)
        and not proved
        and any(event.occurred_at > min(closings) and written_send(rt, app, event) for event in sends)
    )
    if rates is False:
        courtesy = "not_applicable"
    elif rates is not True or policy_state == "unknown" or closing_unknown:
        courtesy = "review"
    elif proved:
        courtesy = "met"
    elif late_written:
        courtesy = "policy_exception"
    elif closings or due is None:
        courtesy = "review"
    elif now <= due:
        courtesy = "pending"
    else:
        courtesy = "review"
    legal = "not_applicable" if legal_scope == "not_applicable" else "review"
    formal = (
        "not_applicable"
        if legal_scope == "not_applicable"
        else ("sole_primary" if len(requests) == 1 and _sole_formal_recipient(rt, app) else "review_required")
    )
    # Courtesy recipients do not establish the separate legal designation.
    if legal_scope == "applicable" and len(requests) == 1 and proved and _sole_formal_recipient(rt, app):
        legal = "met"
    elif legal_scope == "applicable" and due is not None and now <= due:
        legal = "pending"
    return {
        "legal_scope": legal_scope,
        "legal_status": legal,
        "formal_recipient": formal,
        "formal_recipient_reason": (
            "Written designation by all borrowers, or its absence, is not established for multiple borrowers."
            if formal == "review_required" and borrowers(rt, app) and len(borrowers(rt, app)) > 1
            else "The formal recipient is not established."
            if formal == "review_required"
            else ""
        ),
        "courtesy_status": courtesy,
        "policy_status": policy_state,
        "due_date": due.isoformat() if due else None,
        "proof": "written" if proved else "unresolved",
    }
