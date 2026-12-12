"""Record request-scoped guarantee evidence without changing historical facts."""

from datetime import date
from decimal import ROUND_DOWN, Decimal, InvalidOperation

from los.db.connection import transaction
from los.errors import FactError
from los.rules.engine import guarantee_facts, run_rules
from los.services.facts import application_of, create_row, record_facts
from los.spec import implements
from los.workflow.events import record_event, register_event_type

register_event_type("guarantee_recorded", "A guarantee was recorded or changed.")
CENT = Decimal("0.01")


def _document(rt, value):
    if (
        not isinstance(value, str)
        or not value
        or not rt.conn.execute("SELECT 1 FROM document WHERE id = ?", (value,)).fetchone()
    ):
        raise FactError("Give an existing supporting document.")


def _iso(value):
    if isinstance(value, date):
        return
    try:
        if not isinstance(value, str) or date.fromisoformat(value).isoformat() != value:
            raise ValueError
    except ValueError:
        raise FactError("Give a valid date in YYYY-MM-DD form.") from None


def _evidence_date(rt, value):
    _iso(value)
    day = date.fromisoformat(value) if isinstance(value, str) else value
    if day > rt.clock.today():
        raise FactError("Evidence cannot be dated after the institution date.")


def _source_fact(rt, fact_id, party, *, allow_stale=False):
    if not isinstance(fact_id, str) or not fact_id.isdecimal() or int(fact_id) <= 0:
        raise FactError("Give the current exposure fact for the named party.")
    row = rt.conn.execute(
        "SELECT * FROM fact WHERE fact_id = ? AND entity = 'party' AND entity_id = ? "
        "AND attribute = 'existing_exposure' AND (? OR superseded_at IS NULL)",
        (fact_id, party, allow_stale),
    ).fetchone()
    if row is None:
        raise FactError("Give the current exposure fact for the named party.")


def _normalize(values):
    normalized = dict(values)
    for name, keys in (
        ("coverage_base", ("provider_exposure_fact_id", "protected_exposure_fact_id")),
        ("same_terms_evidence", ("protected_exposure_fact_id",)),
    ):
        if isinstance(normalized.get(name), dict):
            entry = dict(normalized[name])
            for key in keys:
                if key in entry and (
                    (type(entry[key]) is int and entry[key] > 0)
                    or (isinstance(entry[key], str) and entry[key].isdecimal() and int(entry[key]) > 0)
                ):
                    entry[key] = str(int(entry[key]))
            normalized[name] = entry
    return normalized


def _validate(rt, request, provider, protected, values, *, allow_stale=False):
    base = values.get("coverage_base")
    required = {
        "obligation_id",
        "outstanding_amount",
        "as_of",
        "provider_exposure_fact_id",
        "already_in_provider_exposure",
    }
    if not isinstance(base, dict) or not required <= base.keys():
        raise FactError("Give the identified obligation and its complete coverage evidence.")
    if not isinstance(base["obligation_id"], str) or not base["obligation_id"].strip():
        raise FactError("Identify the covered obligation.")
    obligation = base["obligation_id"]
    if (
        obligation != request
        and not rt.conn.execute(
            "SELECT 1 FROM loan WHERE id = ? AND credit_request_id = ?", (obligation, request)
        ).fetchone()
    ):
        raise FactError("The obligation must be the selected request or its booked loan.")
    _evidence_date(rt, base["as_of"])
    if type(base["already_in_provider_exposure"]) is not bool:
        raise FactError("Confirm whether the liability is already included in provider exposure.")
    _source_fact(rt, base["provider_exposure_fact_id"], provider, allow_stale=allow_stale)
    if "protected_exposure_fact_id" in base:
        _source_fact(rt, base["protected_exposure_fact_id"], protected, allow_stale=allow_stale)
        if type(base.get("within_protected_exposure")) is not bool:
            raise FactError("Confirm whether the liability is in protected exposure.")
    try:
        amount = Decimal(str(base["outstanding_amount"]))
        if not amount.is_finite() or amount < 0:
            raise ValueError
    except (InvalidOperation, ValueError):
        raise FactError("Give a valid outstanding amount.") from None
    if not any(key in values for key in ("covered_amount", "covered_percent")):
        raise FactError("Give a covered amount or percentage.")
    for key in ("covered_amount", "covered_percent"):
        if key in values:
            try:
                number = Decimal(str(values[key]))
                if not number.is_finite() or number < 0 or (key == "covered_percent" and number > 1):
                    raise ValueError
            except (InvalidOperation, ValueError):
                raise FactError("Give a valid covered amount or percentage.") from None
    if "covered_amount" in values:
        covered = Decimal(str(values["covered_amount"]))
        if covered > amount:
            raise FactError("The covered amount exceeds the documented outstanding obligation.")
        if "covered_percent" in values:
            share = (amount * Decimal(str(values["covered_percent"]))).quantize(CENT, rounding=ROUND_DOWN)
            if covered != share:
                raise FactError("The covered amount and percentage do not agree.")
    _document(rt, values.get("document_id"))
    _iso(values.get("effective_date"))
    if values.get("end_date"):
        _iso(values["end_date"])
        if values["end_date"] <= values["effective_date"]:
            raise FactError("The end date must be after the effective date.")
    signature = values.get("signature_evidence")
    keys = {
        "document_id",
        "applicant_qualifies",
        "additional_liability_needed",
        "applicant_selected_provider",
        "creditor_required",
        "business_role",
        "relationship",
    }
    if not isinstance(signature, dict) or not keys <= signature.keys():
        raise FactError("Give the complete signature evidence.")
    _document(rt, signature["document_id"])
    for key in (
        "applicant_qualifies",
        "additional_liability_needed",
        "applicant_selected_provider",
        "creditor_required",
    ):
        if type(signature[key]) is not bool:
            raise FactError("Signature evidence needs explicit answers.")
    if signature["business_role"] not in (
        None,
        "partner",
        "officer",
        "director",
        "closely_held_shareholder",
    ) or signature["relationship"] not in ("spouse", "other", "none"):
        raise FactError("Choose a supported relationship and business role.")
    if signature["applicant_qualifies"] and signature["additional_liability_needed"]:
        raise FactError("The signature evidence conflicts about the need for additional liability.")
    rows = rt.conn.execute(
        "SELECT id, from_party_id, to_party_id FROM party_relationship WHERE (from_party_id = ? AND to_party_id = ?) "
        "OR (from_party_id = ? AND to_party_id = ?)",
        (provider, protected, protected, provider),
    ).fetchall()
    relationships = {
        fact.value for row in rows if (fact := rt.store.get("party_relationship", row[0], "relationship_type"))
    }
    if ("spouse_of" in relationships) != (signature["relationship"] == "spouse"):
        raise FactError("The spouse relationship and signature evidence need review.")
    basis = values.get("signature_basis")
    if basis == "needed_additional_party":
        if signature["relationship"] == "spouse" and signature["creditor_required"]:
            raise FactError("The creditor cannot require the applicant's spouse as the additional party.")
        if (
            signature["applicant_qualifies"]
            or not signature["additional_liability_needed"]
            or not signature["applicant_selected_provider"]
        ):
            raise FactError("The evidence does not establish the selected additional party basis.")
    elif basis == "voluntary":
        if signature["creditor_required"]:
            raise FactError("A creditor-required signature is not voluntary.")
    elif basis == "permitted_business_relationship":
        role = signature["business_role"]
        role_types = {
            "partner": "general_partner_of",
            "officer": "officer_of",
            "director": "director_of",
            "closely_held_shareholder": "owns",
        }
        directed_roles = {
            fact.value
            for row in rows
            if row["from_party_id"] == provider and row["to_party_id"] == protected
            if (fact := rt.store.get("party_relationship", row["id"], "relationship_type"))
        }
        if not role or role_types[role] not in directed_roles:
            raise FactError("Give an independently recorded qualifying business relationship.")
        kind = rt.store.get("party", protected, "party_kind")
        if kind is None or kind.value != "legal_entity":
            raise FactError("The protected party must be a documented business entity.")
        if role == "closely_held_shareholder":
            closely_held = rt.store.get("party", protected, "closely_held")
            if closely_held is None or closely_held.value != "Y":
                raise FactError("The shareholder basis needs a documented closely held business.")
    elif basis == "unknown":
        if signature["creditor_required"]:
            raise FactError("A creditor-required guarantee needs an established signature basis.")
    else:
        raise FactError("Choose a supported signature basis.")
    same = values.get("same_terms_evidence")
    if same is not None:
        required_same = {
            "decision_reference",
            "terms_reference",
            "document_id",
            "assessed_without_guarantee",
            "same_basic_terms",
            "as_of",
            "protected_exposure_fact_id",
        }
        if (
            not isinstance(same, dict)
            or not required_same <= same.keys()
            or same["assessed_without_guarantee"] is not True
            or same["same_basic_terms"] is not True
        ):
            raise FactError("Give the complete documented same-terms assessment.")
        if not all(isinstance(same[k], str) and same[k].strip() for k in ("decision_reference", "terms_reference")):
            raise FactError("Identify the decision and terms assessed.")
        _document(rt, same["document_id"])
        _evidence_date(rt, same["as_of"])
        _source_fact(rt, same["protected_exposure_fact_id"], protected, allow_stale=allow_stale)
    exclusion = values.get("federal_exclusion_evidence")
    if exclusion is not None:
        required_exclusion = {
            "document_id",
            "authority_reference",
            "full_faith_and_credit",
            "terms_compliance_established",
            "unenforceability_evidence",
            "covers_attributable_portion",
            "as_of",
        }
        if not isinstance(exclusion, dict) or not required_exclusion <= exclusion.keys():
            raise FactError("Give complete federal exclusion evidence.")
        if (
            any(
                exclusion[k] is not True
                for k in ("full_faith_and_credit", "terms_compliance_established", "covers_attributable_portion")
            )
            or exclusion["unenforceability_evidence"] is not False
        ):
            raise FactError("The federal exclusion is not established.")
        if not isinstance(exclusion["authority_reference"], str) or not exclusion["authority_reference"].strip():
            raise FactError("Identify the federal authority.")
        _document(rt, exclusion["document_id"])
        _evidence_date(rt, exclusion["as_of"])


def _scope(rt, app, request, provider, protected):
    if not rt.conn.execute(
        "SELECT 1 FROM credit_request WHERE id = ? AND application_id = ?", (request, app)
    ).fetchone():
        raise FactError("The credit request is not on this application.")
    for party in (provider, protected):
        if not rt.conn.execute("SELECT 1 FROM party WHERE id = ?", (party,)).fetchone():
            raise FactError("The named party does not exist.")
    matches = rt.conn.execute(
        "SELECT id FROM application_party WHERE application_id = ? AND party_id = ?", (app, protected)
    ).fetchall()
    if provider == protected or not any(
        (role := rt.store.get("application_party", row[0], "role"))
        and role.value in {"applicant", "co_applicant", "borrower", "co_borrower"}
        for row in matches
    ):
        raise FactError("Select a distinct provider and an obligor on this application.")


def _record_evidence(rt, enhancement_id, values, *, by, document_id, reason=None):
    for name, value in values.items():
        supporting = (
            value.get("document_id")
            if name in {"signature_evidence", "same_terms_evidence", "federal_exclusion_evidence"}
            and isinstance(value, dict)
            else document_id
        )
        record_facts(
            rt,
            "credit_enhancement",
            enhancement_id,
            {name: value},
            by=by,
            source="staff_observed",
            change_reason=reason,
            supporting_document_id=supporting,
        )


@implements("027")
def record(rt, app, request, provider, protected, values, *, by):
    """Record staff-attested evidence for one identified guarantee."""
    values = _normalize(values)
    _scope(rt, app, request, provider, protected)
    _validate(rt, request, provider, protected, values)
    expected = {
        **values,
        "provider_party_id": provider,
        "protected_party_id": protected,
        "enhancement_type": "guarantee",
    }
    rows = rt.conn.execute(
        "SELECT enhancement_id FROM credit_guarantee_scope WHERE credit_request_id = ? "
        "AND provider_party_id = ? AND protected_party_id = ?",
        (request, provider, protected),
    ).fetchall()
    for row in rows:
        current = rt.store.current("credit_enhancement", row["enhancement_id"])
        if set(current) == set(expected) and all(current[key].value == value for key, value in expected.items()):
            return row["enhancement_id"]
    with transaction(rt.conn):
        row_id = create_row(rt, "credit_enhancement", by=by, parents={"credit_request_id": request})
        rt.conn.execute(
            "INSERT INTO credit_guarantee_scope VALUES (?, ?, ?, ?)", (row_id, request, provider, protected)
        )
        with guarantee_facts(rt, row_id):
            _record_evidence(
                rt,
                row_id,
                {
                    **values,
                    "provider_party_id": provider,
                    "protected_party_id": protected,
                    "enhancement_type": "guarantee",
                },
                by=by,
                document_id=values["document_id"],
            )
        record_event(
            rt, app, "guarantee_recorded", by=by, payload={"guarantee_id": row_id, "credit_request_id": request}
        )
        for application_id in sorted({app, *application_of(rt, "party", provider, applicant_only=True)}):
            run_rules(rt, application_id, by=by)
    return row_id


def change(rt, app, enhancement_id, updates, reason, *, by):
    row = rt.conn.execute(
        "SELECT s.* FROM credit_guarantee_scope s JOIN credit_request r ON r.id = s.credit_request_id "
        "WHERE s.enhancement_id = ? AND r.application_id = ?",
        (enhancement_id, app),
    ).fetchone()
    if row is None:
        raise FactError("The guarantee is not on this application.")
    if not isinstance(reason, str) or not reason.strip():
        raise FactError("Give a reason for the change.")
    updates = _normalize(updates)
    forbidden = {"provider_party_id", "protected_party_id", "enhancement_type"}
    if forbidden.intersection(updates):
        raise FactError("The identity of a guarantee cannot change.")
    current = rt.store.current("credit_enhancement", enhancement_id)
    values = {key: fact.value for key, fact in current.items()}
    values.update(updates)
    _validate(
        rt,
        row["credit_request_id"],
        row["provider_party_id"],
        row["protected_party_id"],
        values,
        allow_stale=set(updates) == {"end_date"},
    )
    if all(key in current and current[key].value == value for key, value in updates.items()):
        return
    with transaction(rt.conn):
        with guarantee_facts(rt, enhancement_id):
            _record_evidence(rt, enhancement_id, updates, by=by, document_id=values["document_id"], reason=reason)
        record_event(
            rt,
            app,
            "guarantee_recorded",
            by=by,
            payload={"guarantee_id": enhancement_id, "credit_request_id": row["credit_request_id"]},
        )
        for application_id in sorted(
            {app, *application_of(rt, "party", row["provider_party_id"], applicant_only=True)}
        ):
            run_rules(rt, application_id, by=by)
