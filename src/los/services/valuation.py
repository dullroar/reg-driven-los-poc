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
    from los.suite_data import read_los_policy_adoption

    policy = read_los_policy_adoption(
        rt.conn, "lender.d10.rate_set_limit", day, unit="none", selector="rate_set_date", value_type="text"
    )
    if policy.bundle_id != bundle or (
        policy.status != "before_adoption"
        and (
            policy.status != "active"
            or policy.selected is None
            or policy.selected.source != "D10"
            or policy.selected.value != "limit at rate set"
        )
    ):
        raise FactError("Verify the released limit-at-rate-set policy before recording a county limit.")
    from los.controls import checked_dated_policy

    for key, expected in (
        ("lender.d10.property_area_units", "verified applicable area and unit count"),
        ("lender.d10.verified_sources", "verified annual source and no arbitrary override"),
    ):
        if not checked_dated_policy(rt, key, day, selector="event_date", expected=expected):
            raise FactError("The dated FHFA source selection policy needs review.")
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


def _snapshot(rt: Runtime, valuation_id: str) -> tuple[str, str]:
    facts = {
        k: v
        for k, v in rt.store.current("valuation", valuation_id).items()
        if k not in {"relied_on_for_decision", "copies_delivered"}
    }
    return (
        json.dumps({k: v.value for k, v in facts.items()}, default=str, sort_keys=True),
        json.dumps({k: v.fact_id for k, v in facts.items()}, sort_keys=True),
    )


def _requests(rt: Runtime, collateral_id: str, application_id: str) -> str:
    rows = rt.conn.execute(
        "SELECT DISTINCT r.id FROM credit_request r JOIN collateral_link l ON l.credit_request_id = r.id "
        "WHERE r.application_id = ? AND l.collateral_id = ? ORDER BY r.rowid",
        (application_id, collateral_id),
    )
    return json.dumps([row[0] for row in rows])


@implements("016", "053")
def _d08_policy(rt: Runtime, keys: tuple[str, ...]) -> dict[str, Any] | None:
    """Select D08 at the act date; prior adoption keeps the native path."""
    from los.rules.sources import DatabaseSource
    from los.suite_data import read_los_policy_adoption, read_los_setting

    source = DatabaseSource(rt.conn, rt.catalog, rt.params)
    if source.binding_status() == "legacy":
        return None
    if source.binding_status() != "matched":
        raise FactError("The dated valuation policy needs review.")
    expected = {
        "assigned_independent_evaluator": "assigned independent evaluator only",
        "successor_lineage": "retain original reason evidence document effective date and prior version",
        "material_review": "Value calculation or method change reopens affected underwriting and delivery reviews.",
        "independent_clerical_review": "independent classification before narrow clerical timing",
        "escalate_appraisal": (
            "Qualified independent USPAP appraisal for material market disruption, unusual property without "
            "reliable local comparisons, or a documented material collateral dispute."
        ),
        "valuation_date_independence": (
            "Every evaluation has an effective value date and independence from origination approval "
            "and financial interest."
        ),
        "secured_real_estate_evaluation": "Require at least the prescribed evaluation for new secured real estate.",
        "stricter_legal_trigger": "Preserve any stricter legal trigger.",
        "board_bank_approvals": "Board adoption and required bank approvals remain unverified unless proved.",
    }
    day = rt.clock.today()
    rows = [
        read_los_policy_adoption(
            rt.conn, "lender.d08." + key, day, unit="none", selector="event_date", value_type="text"
        )
        for key in keys
    ]
    if all(row.status == "before_adoption" and row.bundle_id == source.matched_release() for row in rows):
        return None
    if not all(
        row.status == "active"
        and row.selected is not None
        and row.selected.bundle_id == source.matched_release()
        and row.selected.value == expected[key]
        for key, row in zip(keys, rows, strict=True)
    ):
        raise FactError("The dated valuation policy needs review.")
    board = read_los_setting(
        rt.conn, "policy.native.cev_board_adoption", day, unit="none", selector="event_date", value_type="object"
    )
    if (
        board is None
        or board.bundle_id != source.matched_release()
        or board.authority_class != "synthetic_demo_profile"
        or board.value != {"record_id": "BRD-2026-CEV-01", "synthetic_demo_profile": True}
    ):
        raise FactError("The synthetic board policy record needs review.")
    return {
        "policy_rows": [row.selected.row_id for row in rows],
        "bundle_id": source.matched_release(),
        "as_of": day.isoformat(),
        "board_record": board.value["record_id"],
        "board_authority_class": board.authority_class,
        "bank_approval": "review",
        "market_disruption_and_unusual_collateral": "review",
    }


def order_valuation(rt: Runtime, collateral_id: str, *, by: str, evaluator_party_id: str) -> str:
    """Make a `valuation` for a collateral. The ordering user is the `collected_by` of its first fact.

    The evaluator must have no other part in the application (see `has_other_role`).
    """
    applications = _applications(rt, collateral_id)
    _d08_policy(rt, ("assigned_independent_evaluator", "valuation_date_independence"))
    _check_independent(rt, collateral_id, evaluator_party_id)
    with transaction(rt.conn):
        valuation_id = create_row(rt, "valuation", by=by, parents={"collateral_id": collateral_id})
        record_facts(rt, "valuation", valuation_id, {"evaluator_party_id": evaluator_party_id}, by=by, source=OBSERVED)
        for application_id in applications:
            run_rules(rt, application_id, by=by)
    return valuation_id


@implements("016", "053", "054")
def complete_valuation(
    rt: Runtime, valuation_id: str, facts: Mapping[str, Any], *, by: str, document_id: str | None = None
) -> None:
    """Store the result of a valuation, set `completed_at` and record EV-08 for each application.

    `completed_at` is the clock time unless `facts` has it. A valuation of the kind `appraisal` or `valuation`, or
    with no kind, needs an independent evaluator, the credential and the two confirmations in `facts`.
    """
    collateral_id = _collateral_of(rt, valuation_id)
    applications = _applications(rt, collateral_id)
    policy = _d08_policy(
        rt,
        (
            "valuation_date_independence",
            "secured_real_estate_evaluation",
            "stricter_legal_trigger",
            "board_bank_approvals",
        ),
    )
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
        if rt.store.get("valuation", valuation_id, "completed_at") is not None:
            raise FactError("A completed valuation requires a revision with a reason for the change.")
        document_versions = "{}"
        if document_id:
            if not applications:
                raise FactError("The valuation has no linked application.")
            doc = rt.store.current("document", document_id)
            if (
                _value(doc, "document_type") != "appraisal_report"
                or any(not str(_value(doc, k) or "").strip() or _value(doc, k) == "Unknown" for k in ("source", "hash"))
                or not _value(doc, "received_or_generated_at")
                or _value(doc, "received_or_generated_at") > rt.clock.now()
                or _value(doc, "received_or_generated_at") > values["completed_at"]
            ):
                raise FactError("The source document needs a source, content hash and receipt time.")
            if any(
                not any(
                    e.payload.get("document_id") == document_id
                    for e in events_of(rt, app, "application_document_recorded")
                )
                for app in applications
            ):
                raise FactError("The source document must belong to each affected application.")
            document_versions = json.dumps({k: v.fact_id for k, v in doc.items()}, sort_keys=True)
        record_facts(rt, "valuation", valuation_id, values, by=by, source=THIRD_PARTY)
        snapshot, versions = _snapshot(rt, valuation_id)
        for application_id in applications:
            event = record_event(
                rt,
                application_id,
                "EV-08",
                by=by,
                occurred_at=values["completed_at"],
                payload={"valuation_id": valuation_id, **({"d08_policy": policy} if policy else {})},
                evidence=[document_id] if document_id else (),
            )
            rt.conn.execute(
                "INSERT INTO valuation_version VALUES (?, ?, ?, NULL, ?, ?, ?, ?, ?, ?, ?, ?, 'original')",
                (
                    event.event_id,
                    valuation_id,
                    application_id,
                    _requests(rt, collateral_id, application_id),
                    snapshot,
                    versions,
                    document_id,
                    document_versions,
                    "Original completion",
                    by,
                    rt.clock.now().isoformat(),
                ),
            )
        for application_id in applications:
            run_rules(rt, application_id, by=by)


def revise_valuation(
    rt: Runtime,
    valuation_id: str,
    facts: Mapping[str, Any],
    *,
    by: str,
    predecessor_event_id: int,
    document_id: str,
    reason: str,
) -> list[int]:
    """Record an assigned evaluator's sourced successor, atomically with its version evidence."""
    if not reason.strip() or not document_id.strip():
        raise FactError("A revision needs a reason and a source document.")
    collateral_id = _collateral_of(rt, valuation_id)
    applications = _applications(rt, collateral_id)
    if not applications:
        raise FactError("The valuation has no linked application.")
    forbidden = {"completed_at", "evaluator_party_id", "relied_on_for_decision", "copies_delivered"}
    if not facts or forbidden.intersection(facts):
        raise FactError("Supply revised valuation content, without changing its evaluator or decision evidence.")
    required = {"valuation_kind", "value", "value_basis", "effective_date", "report_date", "approaches_used"}
    if any(facts.get(key) in (None, "", "Unknown") for key in required):
        raise FactError("The revised report needs its own value, dates, basis, kind and approaches.")
    _check_confirmations(facts)
    policy = _d08_policy(
        rt,
        (
            "assigned_independent_evaluator",
            "successor_lineage",
            "material_review",
            "independent_clerical_review",
            "escalate_appraisal",
            "valuation_date_independence",
            "board_bank_approvals",
        ),
    )
    if policy is not None:
        try:
            effective, report = (date.fromisoformat(str(facts[key])) for key in ("effective_date", "report_date"))
            if effective > report or report > rt.clock.today():
                raise ValueError
        except (TypeError, ValueError):
            raise FactError("The revised valuation dates need review.") from None
    with transaction(rt.conn):
        stored = rt.store.current("valuation", valuation_id)
        evaluator = _value(stored, "evaluator_party_id")
        user = rt.conn.execute("SELECT party_id FROM app_user WHERE user_id = ?", (by,)).fetchone()
        if not evaluator or user is None or user[0] != evaluator:
            raise FactError("Only the assigned evaluator can revise this valuation.")
        _check_independent(rt, collateral_id, evaluator)
        doc = rt.store.current("document", document_id)
        if (
            _value(doc, "document_type") != "appraisal_report"
            or any(
                not str(_value(doc, key) or "").strip() or _value(doc, key) == "Unknown" for key in ("source", "hash")
            )
            or not _value(doc, "received_or_generated_at")
        ):
            raise FactError("The source document needs a source, content hash and receipt time.")
        if _value(doc, "received_or_generated_at") > rt.clock.now():
            raise FactError("The source document cannot be received in the future.")
        prior = []
        current_snapshot, current_versions = _snapshot(rt, valuation_id)
        for app in applications:
            if not any(
                e.payload.get("document_id") == document_id for e in events_of(rt, app, "application_document_recorded")
            ):
                raise FactError("The source document must belong to each affected application.")
            row = rt.conn.execute(
                "SELECT * FROM valuation_version WHERE application_id = ? AND valuation_id = ? "
                "ORDER BY event_id DESC LIMIT 1",
                (app, valuation_id),
            ).fetchone()
            if row is None or row["fact_versions_json"] != current_versions:
                raise FactError("The current completed valuation lacks reliable version evidence; review it.")
            prior.append(row)
        if predecessor_event_id not in {row["event_id"] for row in prior}:
            raise FactError("This version has already changed; reload before revising it.")
        previous = json.loads(current_snapshot)
        proposed = json.loads(json.dumps(dict(facts), default=str))
        if all(previous.get(key) == value for key, value in proposed.items()):
            raise FactError("The submitted valuation is identical to the current version.")
        material_fields = {"valuation_kind", "value", "value_basis", "effective_date", "approaches_used"}
        materiality = (
            "material"
            if any(key in previous and previous[key] != proposed[key] for key in material_fields)
            else "review"
        )
        for attribute, value in facts.items():
            rt.store.set(
                "valuation",
                valuation_id,
                attribute,
                value,
                source=THIRD_PARTY,
                collected_by=by,
                supporting_document_id=document_id,
                change_reason=reason,
            )
        rt.store.set(
            "valuation",
            valuation_id,
            "completed_at",
            rt.clock.now(),
            source=THIRD_PARTY,
            collected_by=by,
            supporting_document_id=document_id,
            change_reason=reason,
        )
        rt.store.set(
            "valuation",
            valuation_id,
            "relied_on_for_decision",
            False,
            source=OBSERVED,
            collected_by=by,
            change_reason="A valuation revision requires renewed review.",
        )
        snapshot, versions = _snapshot(rt, valuation_id)
        document_versions = json.dumps({k: v.fact_id for k, v in doc.items()}, sort_keys=True)
        event_ids = []
        for row in prior:
            app = row["application_id"]
            event = record_event(
                rt,
                app,
                "EV-08",
                by=by,
                payload={"valuation_id": valuation_id, **({"d08_policy": policy} if policy else {})},
                evidence=[document_id],
            )
            rt.conn.execute(
                "INSERT INTO valuation_version VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    event.event_id,
                    valuation_id,
                    app,
                    row["event_id"],
                    _requests(rt, collateral_id, app),
                    snapshot,
                    versions,
                    document_id,
                    document_versions,
                    reason,
                    by,
                    rt.clock.now().isoformat(),
                    materiality,
                ),
            )
            event_ids.append(event.event_id)
        for app in applications:
            run_rules(rt, app, by=by)
        return event_ids


@implements("037")
def mark_relied_on(rt: Runtime, valuation_id: str, *, by: str) -> None:
    """Flag the valuation as the one that the decision relies on. The other valuations become false."""
    collateral_id = _collateral_of(rt, valuation_id)
    applications = _applications(rt, collateral_id)
    others = [
        row[0]
        for row in rt.conn.execute(
            "SELECT id FROM valuation WHERE collateral_id = ? AND id <> ? ORDER BY rowid", (collateral_id, valuation_id)
        )
    ]
    with transaction(rt.conn):
        revisions = rt.conn.execute(
            "SELECT v.* FROM valuation_version v WHERE v.valuation_id = ? AND v.predecessor_event_id IS NOT NULL "
            "AND v.event_id = (SELECT MAX(x.event_id) FROM valuation_version x "
            "WHERE x.application_id = v.application_id AND x.valuation_id = v.valuation_id)",
            (valuation_id,),
        ).fetchall()
        if revisions:
            _d08_policy(rt, ("material_review", "independent_clerical_review", "escalate_appraisal"))
            reviewer = rt.conn.execute("SELECT roles, party_id FROM app_user WHERE user_id = ?", (by,)).fetchone()
            evaluator = rt.store.get("valuation", valuation_id, "evaluator_party_id")
            if (
                reviewer is None
                or not {"underwriter", "approver"}.intersection(json.loads(reviewer["roles"]))
                or (evaluator is not None and reviewer["party_id"] == evaluator.value)
                or any(row["author"] == by for row in revisions)
            ):
                raise FactError("A separate underwriter or approver must review the revised valuation.")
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
        for revision in revisions:
            rt.conn.execute(
                "INSERT OR IGNORE INTO valuation_revision_review VALUES (?, ?, ?)",
                (revision["event_id"], by, rt.clock.now().isoformat()),
            )
        for application_id in applications:
            run_rules(rt, application_id, by=by)
