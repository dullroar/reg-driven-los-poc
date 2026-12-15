"""Reject a named preparation charge on a loan made by the documented lender."""

from los.errors import FactError, WorkflowError
from los.rules import respa_lender
from los.rules.base import RuleContext, evaluate
from los.rules.respa_transaction import iso_date
from los.rules.sources import DatabaseSource
from los.spec import implements


class _FreshCoverage(DatabaseSource):
    """Read current facts and recompute dependencies without overrides or writes."""

    def __init__(self, rt):
        super().__init__(rt.conn, rt.catalog, rt.params)
        self.as_of = rt.clock.today()

    def outcome(self, rule_id, subject_id):
        return evaluate(rule_id, RuleContext(self, self.as_of), subject_id)


@implements("230")
def check_proposal(rt, app, request, proposal):
    if proposal is None:
        return
    required = {
        "document_id",
        "payer_party_id",
        "imposing_institution_id",
        "charged_by",
        "loan_scope",
        "statement",
        "charge_purpose",
    }
    if (
        not isinstance(proposal, dict)
        or set(proposal) != required
        or any(not isinstance(proposal[k], str) or not proposal[k].strip() for k in required)
    ):
        raise FactError("Document the payer, institution, role, loan scope, statement and purpose.")
    if (
        rt.conn.execute("SELECT 1 FROM document WHERE id=?", (proposal["document_id"],)).fetchone() is None
        or rt.conn.execute("SELECT 1 FROM party WHERE id=?", (proposal["payer_party_id"],)).fetchone() is None
    ):
        raise FactError("The source document and payer must exist.")
    if (
        proposal["charged_by"] not in ("lender", "servicer")
        or proposal["loan_scope"]
        not in ("federally_related_made_by_lender", "manufactured_home_purchase", "other", "unknown")
        or proposal["statement"]
        not in ("hud_1", "hud_1a", "respa_required_escrow", "tila_required", "other", "unknown")
        or proposal["charge_purpose"] not in ("preparation_or_distribution", "other", "unknown")
    ):
        raise FactError("Use supported role, scope, statement and purpose values.")
    if "unknown" in (proposal["loan_scope"], proposal["statement"], proposal["charge_purpose"]):
        raise WorkflowError("Review the documented fee purpose and scope before imposing it.")
    if proposal["statement"] == "other" or proposal["charge_purpose"] == "other":
        return
    if proposal["charged_by"] != "lender" or proposal["loan_scope"] != "federally_related_made_by_lender":
        raise WorkflowError("Review the imposing institution and transaction scope before imposing this fee.")
    basis = rt.store.get("credit_request", request, "respa_lender_basis")
    org = rt.store.get("application", app, "originating_institution_id")
    outcome = _FreshCoverage(rt).outcome("AR-20", request)
    value = basis.value if basis else None
    maker = proposal["imposing_institution_id"]
    volume_limit = None
    source = DatabaseSource(rt.conn, rt.catalog, rt.params)
    if source.binding_status() == "legacy":
        from decimal import Decimal

        volume_limit = Decimal("1000000")
    elif source.binding_status() == "matched" and isinstance(value, dict):
        event_day, evidence_day = iso_date(value.get("event_date")), iso_date(value.get("as_of_date"))
        if event_day and evidence_day and event_day <= evidence_day <= rt.clock.today():
            selected = source.setting(
                "respa.lender.annual_volume", event_day, unit="USD", selector="event_date", value_type="decimal"
            )
            if selected is not None and selected.value >= 0:
                volume_limit = selected.value
    if not (
        outcome.outcome == "covered"
        and org
        and org.value == maker
        and basis
        and basis.supporting_document_id
        and isinstance(value, dict)
        and value.get("request_id") == request
        and value.get("application_id") == app
        and value.get("document_id") == basis.supporting_document_id
        and isinstance(org.value, str)
        and any(
            limb.get("kind") in ("regulated_or_insured", "creditor_volume")
            and respa_lender._direct(limb, iso_date(value.get("as_of_date")), maker, volume_limit=volume_limit)
            for limb in value.get("limbs", [])
            if isinstance(limb, dict)
        )
    ):
        raise WorkflowError("Review the documented originating lender and its current connection to this request.")
    raise WorkflowError(
        "The documented charge for preparing or distributing this statement is prohibited under 12 CFR 1024.12.",
        spec_ids=("230",),
    )
