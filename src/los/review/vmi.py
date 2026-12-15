"""Project non-sensitive dwelling evidence without monitoring responses."""

from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE
from los.review.snapshot import _instant


def dwelling_case(mla, hpml, request_ref, now):
    """Reuse scoped residential evidence; leave monitoring applicability open."""
    if mla is None or hpml is None:
        return None
    try:
        mla_slot, mla_evidence = mla
        hpml_slot, hpml_evidence = hpml
        if any(slot.get("state") != "ready" for slot in (mla_slot, hpml_slot)):
            return None
        if mla_slot.get("domain") != "mla" or hpml_slot.get("domain") != "hpml":
            return None
        mc, hc = mla_slot["case"], hpml_slot["case"]
        if (
            mc.get("case_id") != request_ref
            or mc.get("secured_by_dwelling") is not True
            or hc.get("secured_by_principal_dwelling") is not True
            or type(hc.get("units")) is not int
            or not 1 <= hc["units"] <= 4
        ):
            return None

        def one(records, domain, field):
            found = [item for item in records if item.get("domain") == domain and item.get("field") == field]
            if len(found) != 1:
                raise ValueError("missing or ambiguous source")
            item = found[0]
            if item.get("subject_ref") != request_ref or item.get("request_ref") != request_ref:
                raise ValueError("source scope mismatch")
            effective, recorded = _instant(item["effective_at"]), _instant(item["recorded_at"])
            if effective > recorded or recorded > now:
                raise ValueError("source chronology invalid")
            if not item.get("source_ref") or not item.get("source_version"):
                raise ValueError("source identity missing")
            return item

        fields = (
            (mla_evidence, "mla", "/case_id", "/case_id"),
            (mla_evidence, "mla", "/review_date", "/evaluation_date"),
            (mla_evidence, "mla", "/secured_by_dwelling", "/secured_by_dwelling"),
            (hpml_evidence, "hpml", "/secured_by_principal_dwelling", "/principal_residence"),
            (hpml_evidence, "hpml", "/units", "/dwelling_units"),
        )
        evidence = [
            {**one(records, domain, source), "domain": "vmi", "field": target, "meaning": "other"}
            for records, domain, source, target in fields
        ]
        clock = next(item for item in evidence if item["field"] == "/evaluation_date")
        if (
            mc["review_date"] != now.astimezone(ZoneInfo(INSTITUTION_ZONE)).date().isoformat()
            or clock.get("event") != "review"
            or clock.get("unit") != "date"
            or _instant(clock["effective_at"]) != now
            or _instant(clock["recorded_at"]) != now
        ):
            return None
        if next(item for item in evidence if item["field"] == "/dwelling_units").get("unit") != "count":
            return None
        case = {
            "case_id": request_ref,
            "evaluation_date": mc["review_date"],
            "secured_by_dwelling": True,
            "principal_residence": True,
            "dwelling_units": hc["units"],
        }
        return {"domain": "vmi", "state": "ready", "case": case}, evidence
    except (KeyError, TypeError, ValueError):
        return None


def application_scope(rt, application, request, request_ref, now, secret, receipt):
    """Project only affirmative, contemporaneous purchase and primary-person facts."""
    from decimal import Decimal

    from los.review.snapshot import _ref

    try:
        if not receipt or receipt.value.utcoffset() is None or _instant(receipt.collected_at) > now:
            return {}, []
        cutoff = receipt.value
        if cutoff > _instant(receipt.collected_at) or cutoff > now:
            return {}, []
        values, evidence = {}, []

        def facts(entity, ident, names):
            result = [rt.store.get(entity, ident, name) for name in names]
            if any(item is None or _instant(item.collected_at) > cutoff for item in result):
                raise ValueError("source unavailable at receipt")
            return result

        def emit(field, inputs):
            identity = ":".join(sorted(str(item.fact_id) for item in inputs))
            latest = max(_instant(item.collected_at) for item in inputs).isoformat()
            values[field] = True
            evidence.append(
                {
                    "domain": "vmi",
                    "field": "/" + field,
                    "subject_ref": request_ref,
                    "request_ref": request_ref,
                    "source_type": "derived",
                    "source_ref": _ref(secret, "vmi-facts", identity),
                    "source_version": _ref(secret, "vmi-facts-version", identity),
                    "effective_at": latest,
                    "recorded_at": latest,
                    "event": "other",
                    "purpose": "other",
                    "meaning": "other",
                    "unit": "none",
                }
            )

        allocations = rt.conn.execute(
            "SELECT id FROM purpose_allocation WHERE credit_request_id=?", (request,)
        ).fetchall()
        links = rt.conn.execute(
            "SELECT collateral_id FROM collateral_link WHERE credit_request_id=?", (request,)
        ).fetchall()
        if len(allocations) == len(links) == 1:
            try:
                use, target, amount = facts(
                    "purpose_allocation",
                    allocations[0]["id"],
                    ("use_of_proceeds", "property_improved_or_acquired", "amount"),
                )
                (requested,) = facts("credit_request", request, ("requested_amount",))
                if (
                    use.value == "purchase_dwelling"
                    and target.value == links[0]["collateral_id"]
                    and isinstance(amount.value, Decimal)
                    and amount.value.is_finite()
                    and amount.value > 0
                    and amount.value == requested.value
                ):
                    emit("primarily_purchase_or_refinance", (use, target, amount, requested))
            except (TypeError, ValueError):
                pass
        links = rt.conn.execute(
            "SELECT id, party_id FROM application_party WHERE application_id=?", (application,)
        ).fetchall()
        candidates = []
        roles = []
        for link in links:
            try:
                (role,) = facts("application_party", link["id"], ("role",))
                roles.append(role)
                if role.value != "applicant":
                    continue
                liability, signs = facts("application_party", link["id"], ("liability", "signs_note"))
                if liability.value == "primary" and signs.value is True:
                    (kind,) = facts("party", link["party_id"], ("party_kind",))
                    candidates.append((kind, role, liability, signs))
            except (TypeError, ValueError):
                return values, evidence
        if len(candidates) == 1 and candidates[0][0].value == "individual":
            emit("applicant_natural_person", candidates[0])
        co = [role for role in roles if role.value == "co_applicant"]
        if co:
            emit("co_applicant_present", co)
        return values, evidence
    except (AttributeError, KeyError, TypeError, ValueError):
        return {}, []
