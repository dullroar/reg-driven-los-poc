"""Valuation: order a valuation, complete it, and mark the one that the decision relies on.

Specification Part II section 3.5 (`VALUATION`), requirements 016, 037, 053 and 054. Completion records EV-08, which
starts the ECOA copy clock.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from datetime import date, datetime
from hashlib import sha256
from pathlib import Path
from typing import Any
from xml.etree import ElementTree
from zipfile import BadZipFile, ZipFile

from los.db.connection import transaction
from los.errors import FactError
from los.rules.engine import run_rules
from los.runtime import Runtime
from los.services.facts import application_of, create_row, record_facts
from los.spec import implements
from los.workflow.events import events_of, record_event

OBSERVED = "staff_observed"
THIRD_PARTY = "third_party"
EVALUATOR = "evaluator"
# The kinds that are not the work of an evaluator. Each other kind, and no kind, is.
DATA_ENTRY_KINDS = frozenset({"applicant_estimate", "purchase_price", "avm"})
INDEPENDENCE_CITATION = "12 CFR 614.4255"
NO_TARGET_CITATION = "12 CFR 614.4250(a)(7)"
CREDENTIAL_CITATION = "12 CFR 614.4260(b)"


def _fhfa_limit(year: int, county: str, units: int) -> tuple[str, str]:
    """Read one row from the pinned FHFA workbook after checking its bytes."""
    if (
        not isinstance(county, str)
        or len(county) != 5
        or not county.isdigit()
        or type(units) is not int
        or units not in (1, 2, 3, 4)
    ):
        raise FactError("The selected year, county or unit count is not supported.")
    try:
        root = Path(__file__).resolve().parents[3]
        lock = json.loads((root / "suite.lock.json").read_text())
        index_bytes = (root / "suite_data" / "authorities" / "index.json").read_bytes()
        if sha256(index_bytes).hexdigest() != lock["authority_sha256"]:
            raise ValueError("authority index digest mismatch")
        index = json.loads(index_bytes)
        request_id = f"fhfa-county-{year}"
        records = [record for record in index["requests"] if record.get("request_id") == request_id]
        if len(records) != 1:
            raise ValueError("county source is missing or ambiguous")
        record = records[0]
        digest = record["sha256"]
        if (
            record.get("status") != "acquired"
            or record.get("format") != "xlsx"
            or record.get("issuer") != "Federal Housing Finance Agency"
            or record.get("legal_effective_date") != f"{year}-01-01"
            or index["aliases"].get(request_id) != digest
            or len(digest) != 64
            or any(c not in "0123456789abcdef" for c in digest)
        ):
            raise ValueError("county source metadata is invalid")
        path = root / "suite_data" / "authorities" / "objects" / digest
        data = path.read_bytes()
        if sha256(data).hexdigest() != digest:
            raise ValueError("workbook digest mismatch")
        from io import BytesIO

        with ZipFile(BytesIO(data)) as workbook:
            ns = {"x": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
            strings_root = ElementTree.fromstring(workbook.read("xl/sharedStrings.xml"))
            strings = ["".join(node.itertext()) for node in strings_root.findall("x:si", ns)]
            sheet = ElementTree.fromstring(workbook.read("xl/worksheets/sheet1.xml"))
            matches = []
            for row in sheet.findall("x:sheetData/x:row", ns)[2:]:
                cells = {}
                for cell in row.findall("x:c", ns):
                    value = cell.findtext("x:v", namespaces=ns)
                    if value is not None:
                        cells[cell.attrib["r"].rstrip("0123456789")] = (
                            strings[int(value)] if cell.get("t") == "s" else value
                        )
                if cells.get("A", "").zfill(2) + cells.get("B", "").zfill(3) == county:
                    matches.append(cells.get("FGHI"[units - 1]))
            if len(matches) != 1 or not matches[0] or not matches[0].isdigit():
                raise ValueError("county row is missing or ambiguous")
            return matches[0], digest
    except (OSError, ValueError, KeyError, IndexError, ElementTree.ParseError, BadZipFile) as error:
        raise FactError(f"The pinned FHFA county table cannot supply this limit: {error}") from None


def record_hpml_limit(rt: Runtime, request: str, collateral: str, *, by: str) -> int:
    """Resolve and record the dated FHFA limit for the current property and pricing."""
    row = rt.conn.execute("SELECT application_id FROM credit_request WHERE id = ?", (request,)).fetchone()
    linked = rt.conn.execute(
        "SELECT 1 FROM collateral_link WHERE credit_request_id = ? AND collateral_id = ?", (request, collateral)
    ).fetchone()
    if not row or not linked:
        raise FactError("Select collateral linked to the request.")
    from los.params import release_evidence

    bundle, status, _ = release_evidence(rt.conn, [])
    if status != "matched" or not bundle:
        raise FactError("The active verified release does not match this checkout.")
    county = rt.store.get("collateral", collateral, "county_fips")
    units = rt.store.get("collateral", collateral, "residential_units")
    rows = rt.conn.execute("SELECT id FROM pricing_terms WHERE credit_request_id = ?", (request,)).fetchall()
    rates = [
        (fact.value, r[0]) for r in rows if (fact := rt.store.get("pricing_terms", r[0], "rate_set_date")) is not None
    ]
    if not county or not units or not rates or not all(isinstance(day, date) for day, _ in rates):
        raise FactError("Record the county, residential units and rate set date first.")
    day, pricing = max(rates)
    if day > rt.clock.today():
        raise FactError("The rate set date cannot be in the future.")
    amount, digest = _fhfa_limit(day.year, county.value, units.value)
    value = {
        "collateral_id": collateral,
        "county_fips": county.value,
        "units": units.value,
        "year": day.year,
        "rate_set_date": day.isoformat(),
        "pricing_terms_id": pricing,
        "amount": amount,
        "source_sha256": digest,
        "bundle_id": bundle,
    }
    with transaction(rt.conn):
        saved = rt.store.set(
            "credit_request",
            request,
            "hpml_limit_evidence",
            value,
            source="system_derived",
            collected_by=by,
            as_of_date=rt.clock.today(),
            change_reason="Select FHFA county limit",
        )
        run_rules(rt, row["application_id"], by=by)
    return saved.fact_id


def record_hpml_prior_sale_review(rt: Runtime, request: str, evidence: dict, *, by: str) -> int:
    """Record a written source review against the exact current resale facts."""
    with transaction(rt.conn):
        return _record_hpml_prior_sale_review(rt, request, evidence, by=by)


def _record_hpml_prior_sale_review(rt: Runtime, request: str, evidence: dict, *, by: str) -> int:
    row = rt.conn.execute("SELECT application_id FROM credit_request WHERE id = ?", (request,)).fetchone()
    if row is None or not isinstance(evidence, dict) or not by:
        raise FactError("Select a request and identify the reviewer.")
    application = row["application_id"]
    collateral = evidence.get("collateral_id")
    if (
        not isinstance(collateral, str)
        or not rt.conn.execute(
            "SELECT 1 FROM collateral_link WHERE credit_request_id = ? AND collateral_id = ?", (request, collateral)
        ).fetchone()
    ):
        raise FactError("Select collateral linked to this credit request.")
    sale, contract, rationale = (evidence.get(k) for k in ("sale_document_id", "contract_document_id", "rationale"))
    linked = {
        e.payload.get("document_id")
        for e in events_of(rt, application, "application_document_recorded")
        if e.occurred_at <= rt.clock.now() and e.recorded_at <= rt.clock.now()
    }
    if not all(isinstance(v, str) and v.strip() for v in (sale, contract, rationale)) or not {sale, contract} <= linked:
        raise FactError("Link the written prior-sale and agreement records and describe the review.")
    for document_id in {sale, contract}:
        if not rt.conn.execute("SELECT 1 FROM document WHERE id = ?", (document_id,)).fetchone():
            raise FactError("Each supporting record must exist on this application.")
        expiry = rt.store.get("document", document_id, "expires_at")
        received = rt.store.get("document", document_id, "received_or_generated_at")
        if expiry is not None and (not isinstance(expiry.value, date) or expiry.value < rt.clock.today()):
            raise FactError("A supporting record has expired.")
        if received is not None and (not isinstance(received.value, datetime) or received.value > rt.clock.now()):
            raise FactError("A supporting record cannot postdate the review.")
    if any(type(evidence.get(key)) is not bool for key in ("written_sources_reviewed", "conflicting_information")):
        raise FactError("Record whether written sources were reviewed and whether information conflicts.")
    fields = ("seller_acquisition_date", "contract_date", "seller_acquisition_price", "contract_price")
    facts = {field: rt.store.get("collateral", collateral, field) for field in fields}
    if any(facts[field] is None for field in fields[:2]):
        raise FactError("Record both the seller acquisition and agreement dates before review.")
    if facts["seller_acquisition_price"] is not None and type(evidence.get("sale_price_is_actual")) is not bool:
        raise FactError("Record whether the seller acquisition price is actual, not an estimate.")
    versions = {field: str(fact.fact_id) for field, fact in facts.items() if fact is not None}
    document_fields = ("document_type", "received_or_generated_at", "expires_at", "verification_status", "hash")
    document_versions = {
        doc: {
            field: str(fact.fact_id) if (fact := rt.store.get("document", doc, field)) is not None else None
            for field in document_fields
        }
        for doc in {sale, contract}
    }
    pricing_rows = rt.conn.execute("SELECT id FROM pricing_terms WHERE credit_request_id = ?", (request,)).fetchall()
    pricing_versions = {
        row[0]: {
            field: str(fact.fact_id) if (fact := rt.store.get("pricing_terms", row[0], field)) is not None else None
            for field in ("rate_set_date", "rate_spread", "note_rate", "rate_type", "apr")
        }
        for row in pricing_rows
    }
    value = {
        "application_id": application,
        "request_id": request,
        "collateral_id": collateral,
        "document_id": sale,
        "contract_document_id": contract,
        "rationale": rationale,
        "written_sources_reviewed": evidence["written_sources_reviewed"],
        "conflicting_information": evidence["conflicting_information"],
        "sale_price_is_actual": evidence.get("sale_price_is_actual"),
        "as_of_date": rt.clock.today().isoformat(),
        "attested_by": by,
        "fact_versions": versions,
        "document_versions": document_versions,
        "pricing_versions": pricing_versions,
    }
    with transaction(rt.conn):
        saved = rt.store.set(
            "credit_request",
            request,
            "hpml_prior_sale_evidence",
            value,
            source="document",
            collected_by=by,
            as_of_date=rt.clock.today(),
            supporting_document_id=sale,
            change_reason="Prior sale source review",
        )
        run_rules(rt, application, by=by)
    return saved.fact_id


def _applications(rt: Runtime, collateral_id: str) -> list[str]:
    found = application_of(rt, "collateral", collateral_id)
    if not found:
        raise FactError(f"The collateral '{collateral_id}' is not linked to an application.")
    return found


def _collateral_of(rt: Runtime, valuation_id: str) -> str:
    row = rt.conn.execute("SELECT collateral_id FROM valuation WHERE id = ?", (valuation_id,)).fetchone()
    if row is None:
        raise FactError(f"The valuation '{valuation_id}' does not exist.")
    return row[0]


@implements("053")
def has_other_role(rt: Runtime, collateral_id: str, party_id: str) -> bool:
    """True when the party has a part in the credit or the property. Such a party is not independent.

    That is each role but `evaluator` on an application that holds the collateral, and an owner of the collateral.
    """
    owners = rt.store.get("collateral", collateral_id, "owner_party_ids")
    if owners is not None and party_id in (owners.value or []):
        return True
    for application_id in application_of(rt, "collateral", collateral_id):
        decisions = rt.conn.execute(
            "SELECT id FROM credit_decision WHERE application_id = ?", (application_id,)
        ).fetchall()
        for decision in decisions:
            deciders = rt.store.get("credit_decision", decision[0], "decided_by")
            for user_id in deciders.value if deciders is not None and isinstance(deciders.value, list) else ():
                user = rt.conn.execute("SELECT party_id FROM app_user WHERE user_id = ?", (user_id,)).fetchone()
                if user is not None and user[0] == party_id:
                    return True
        links = rt.conn.execute(
            "SELECT id FROM application_party WHERE application_id = ? AND party_id = ?", (application_id, party_id)
        ).fetchall()
        for link in links:
            role = rt.store.get("application_party", link[0], "role")
            if role is None or role.value != EVALUATOR:
                return True
    return False


def _check_independent(rt: Runtime, collateral_id: str, party_id: str) -> None:
    if has_other_role(rt, collateral_id, party_id):
        raise FactError(
            "This party has a part in the application or credit decision, or owns the property. "
            "Select an independent evaluator"
            f" ({INDEPENDENCE_CITATION}).",
            spec_ids=("053",),
        )


@implements("053")
def _check_confirmations(facts: Mapping[str, Any]) -> None:
    """Refuse the result of an evaluator with no credential or with a confirmation that is not true.

    The values must be part of this completion. A value that another act stored before does not count.
    """
    missing = []
    if facts.get("independence_attestation") is not True:
        missing.append(
            "Confirm that you had no part in the credit decision and have no interest in the property "
            f"({INDEPENDENCE_CITATION})."
        )
    if facts.get("no_target_value_certification") is not True:
        missing.append(f"Certify that no target value was given ({NO_TARGET_CITATION}).")
    if facts.get("credential") in (None, "", "none"):
        missing.append(f"Select the credential of the evaluator ({CREDENTIAL_CITATION}).")
    if missing:
        raise FactError(" ".join(missing), spec_ids=("053",))


def _value(facts: Mapping[str, Any], attribute: str) -> Any:
    fact = facts.get(attribute)
    return None if fact is None else fact.value


@implements("016", "053")
def order_valuation(rt: Runtime, collateral_id: str, *, by: str, evaluator_party_id: str) -> str:
    """Make a `valuation` for a collateral. The ordering user is the `collected_by` of its first fact.

    The evaluator must have no other part in the application (see `has_other_role`).
    """
    applications = _applications(rt, collateral_id)
    _check_independent(rt, collateral_id, evaluator_party_id)
    with transaction(rt.conn):
        valuation_id = create_row(rt, "valuation", by=by, parents={"collateral_id": collateral_id})
        record_facts(rt, "valuation", valuation_id, {"evaluator_party_id": evaluator_party_id}, by=by, source=OBSERVED)
        for application_id in applications:
            run_rules(rt, application_id, by=by)
    return valuation_id


@implements("016", "053", "054")
def complete_valuation(rt: Runtime, valuation_id: str, facts: Mapping[str, Any], *, by: str) -> None:
    """Store the result of a valuation, set `completed_at` and record EV-08 for each application.

    `completed_at` is the clock time unless `facts` has it. A valuation of the kind `appraisal` or `valuation`, or
    with no kind, needs an independent evaluator, the credential and the two confirmations in `facts`.
    """
    collateral_id = _collateral_of(rt, valuation_id)
    applications = _applications(rt, collateral_id)
    values = dict(facts)
    stored = rt.store.current("valuation", valuation_id)
    kinds = {kind for kind in (_value(stored, "valuation_kind"), values.get("valuation_kind")) if kind}
    if not kinds or not kinds <= DATA_ENTRY_KINDS:
        evaluator = values.get("evaluator_party_id") or _value(stored, "evaluator_party_id")
        if evaluator:
            _check_independent(rt, collateral_id, evaluator)
        _check_confirmations(values)
    values.setdefault("completed_at", rt.clock.now())
    with transaction(rt.conn):
        record_facts(rt, "valuation", valuation_id, values, by=by, source=THIRD_PARTY)
        for application_id in applications:
            record_event(
                rt,
                application_id,
                "EV-08",
                by=by,
                occurred_at=values["completed_at"],
                payload={"valuation_id": valuation_id},
            )
        for application_id in applications:
            run_rules(rt, application_id, by=by)


@implements("037")
def mark_relied_on(rt: Runtime, valuation_id: str, *, by: str) -> None:
    """Flag the valuation as the one that the decision relies on. The other valuations become false."""
    collateral_id = _collateral_of(rt, valuation_id)
    applications = _applications(rt, collateral_id)
    others = [
        row[0]
        for row in rt.conn.execute(
            "SELECT id FROM valuation WHERE collateral_id = ? AND id <> ? ORDER BY id", (collateral_id, valuation_id)
        )
    ]
    with transaction(rt.conn):
        for other in others:
            record_facts(
                rt,
                "valuation",
                other,
                {"relied_on_for_decision": False},
                by=by,
                source=OBSERVED,
                change_reason="Another valuation is relied on.",
            )
        record_facts(
            rt,
            "valuation",
            valuation_id,
            {"relied_on_for_decision": True},
            by=by,
            source=OBSERVED,
            change_reason="This valuation is relied on.",
        )
        for application_id in applications:
            run_rules(rt, application_id, by=by)
