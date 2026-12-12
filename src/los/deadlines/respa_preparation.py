"""Scratch §1024.12 assessment; only independently scoped evidence is input.

No writer, live fee guard, document authentication, or broader RESPA conclusion.
"""

from los.spec import implements

STATEMENTS = {"hud_1", "hud_1a", "respa_required_escrow", "tila_required"}


def _text(value):
    return isinstance(value, str) and bool(value.strip())


@implements("230")
def assess(record, request_id, fee_id, current_fee_versions):
    """Return prohibited, no_charge, or review; never infer from a generic fee label.

    Caller must validate actor, source document, request/fee membership, effective fact
    versions and the accuracy of the attestation. The source document ID by itself
    does not prove its contents or establish a lender/servicer identity.
    """
    if not isinstance(record, dict) or not isinstance(current_fee_versions, dict) or not current_fee_versions:
        return "review"
    if (
        record.get("request_id") != request_id
        or record.get("fee_id") != fee_id
        or not all(_text(record.get(k)) for k in ("payer_id", "document_id", "source"))
        or record.get("fee_versions") != current_fee_versions
    ):
        return "review"
    if record.get("charge_imposed") is False:
        return "no_charge"
    if record.get("charge_imposed") is not True or record.get("charge_purpose") != "preparation_or_distribution":
        return "review"
    if not isinstance(record.get("statement"), str) or record["statement"] not in STATEMENTS:
        return "review"
    if record.get("charged_by") == "servicer":
        return "prohibited"
    if record.get("charged_by") == "lender" and record.get("loan_scope") in (
        "federally_related_made_by_lender",
        "manufactured_home_purchase",
    ):
        return "prohibited"
    return "review"
