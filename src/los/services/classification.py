"""Record institution-local request classifications with their dated source."""

from datetime import date

from los.db.connection import transaction
from los.errors import FactError

FIELDS = {"industry_class", "commodity_class", "business_activity_class"}


def record_classifications(rt, credit_request_id, *, by, classifications, change_reason=None):
    if not isinstance(by, str) or not by.strip():
        raise FactError("A named actor is required.")
    if rt.conn.execute("SELECT 1 FROM credit_request WHERE id = ?", (credit_request_id,)).fetchone() is None:
        raise FactError("The credit request does not exist.")
    if not isinstance(classifications, dict) or not classifications or set(classifications) - FIELDS:
        raise FactError("Supply one or more supported classifications.")
    entries = {}
    for field, entry in classifications.items():
        if not isinstance(entry, dict) or set(entry) != {"code", "source", "effective_date"}:
            raise FactError("Each classification needs a code, source and effective date.")
        code, source, effective = entry["code"], entry["source"], entry["effective_date"]
        if not isinstance(code, str) or not rt.catalog.has_code(f"credit_request.{field}", code):
            raise FactError("The classification code is not supported.")
        if not isinstance(source, str) or not source.strip():
            raise FactError("The classification source is required.")
        try:
            day = date.fromisoformat(effective)
        except (ValueError, TypeError):
            raise FactError("The effective date is invalid.") from None
        if day > rt.clock.today():
            raise FactError("The effective date cannot be in the future.")
        entries[field] = {"code": code, "source": source.strip(), "effective_date": day.isoformat()}
    with transaction(rt.conn):
        prior = rt.store.get("credit_request", credit_request_id, "classification_basis")
        basis = dict(prior.value) if prior and isinstance(prior.value, dict) else {}
        for field, entry in entries.items():
            old_code = rt.store.get("credit_request", credit_request_id, field)
            old_basis = basis.get(field)
            changed = old_code is not None and (old_code.value != entry["code"] or old_basis != entry)
            if changed and (not isinstance(change_reason, str) or not change_reason.strip()):
                raise FactError("Give the factual reason for changing the classification.")
        for field, entry in entries.items():
            rt.store.set(
                "credit_request",
                credit_request_id,
                field,
                entry["code"],
                source="staff_observed",
                collected_by=by,
                change_reason=change_reason,
            )
            basis[field] = dict(entry)
        rt.store.set(
            "credit_request",
            credit_request_id,
            "classification_basis",
            basis,
            source="staff_observed",
            collected_by=by,
            change_reason=change_reason,
        )
    return {"ok": True, "credit_request_id": credit_request_id}
