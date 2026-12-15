"""Conservative C05 draft: support a proved narrow dwelling lien, hold other scope in review."""

from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE
from los.rules import mla_asset_purchase_draft, mla_personal_scope, respa_property, respa_transaction
from los.rules.base import INDETERMINATE, Result, RuleContext, rule
from los.rules.mla_order_period import longer_than_thirty_days
from los.spec import implements


@rule(
    "AR-21",
    subject="credit_request",
    depends_on=("AR-01",),
    outcomes=("not_covered", "covered", INDETERMINATE),
    version="2",
)
@implements("AR-21", "240", "241")
def mla_coverage(ctx: RuleContext, request: str) -> Result:
    binding = ctx.binding_status()
    order_days = 30
    policy_active = False
    source_status = "legacy" if binding == "legacy" else "unavailable"
    policy_unavailable = False
    if binding != "legacy":
        if binding != "matched":
            return Result(
                INDETERMINATE, details={"basis": "release_unavailable"}, rationale="The release binding needs review."
            )
        expected = {
            "permitted_source": "documented timely permitted source",
            "covered_person_scope": "exact covered person",
            "simulator_not_safe_harbor": "own fictional simulator is not a safe harbor",
            "stale_or_unclear_review": "specialist review",
            "own_method_not_relied_on": "Do not rely on the institution own method for the demonstration.",
        }
        policy = [
            ctx.setting(f"lender.d24.{key}", unit="none", selector="event_date", value_type="text") for key in expected
        ]
        if any(row is not None for row in policy) and any(
            row is None or row.value != value for row, value in zip(policy, expected.values(), strict=True)
        ):
            policy_unavailable = True
        policy_active = any(row is not None for row in policy)
        selected = ctx.setting("mla.active_duty.order_period", unit="day", selector="event_date", value_type="integer")
        if selected is not None and type(selected.value) is int and selected.value >= 30:
            order_days = selected.value
            source_status = "available"
        else:
            order_days = None

    def scope_details(**items):
        if binding == "matched":
            items["legal_source_status"] = source_status
            if selected is not None:
                items["order_period_source"] = {
                    "row_id": selected.row_id,
                    "bundle_id": selected.bundle_id,
                    "as_of": selected.as_of,
                    "days": selected.value,
                }
            if policy_unavailable:
                items["policy_status"] = "unavailable"
        return items

    purpose = ctx.raw_outcome("AR-01", request).outcome
    if purpose in ("agricultural", "business_commercial"):
        return Result(
            "not_covered",
            details=scope_details(basis="nonconsumer_primary_purpose"),
            rationale="The recorded primary purpose is business or agricultural.",
            cites=("32 CFR 232.3(f)(1)",),
        )
    # A documented individual cooperative interest can secure a dwelling even
    # when it is not attached to real property. This reads only the property
    # evidence, not Regulation X coverage or its geographic exceptions.
    record = ctx.fact("credit_request", request, "respa_property_basis", default=None)
    if isinstance(record, dict):
        evidence_date = respa_transaction.iso_date(record.get("as_of_date"))
        if (
            record.get("request_id") == request
            and isinstance(record.get("source"), str)
            and record["source"].strip()
            and evidence_date is not None
            and evidence_date <= ctx.as_of
            and ctx.documented_request_fact(request, "respa_property_basis", record)
        ):
            scope = respa_property.current_scope(ctx, request)
            if record.get("scope_snapshot") == scope and respa_property.valid_shape(record, scope):
                for item in record["liens"]:
                    current = scope[item["collateral_link_id"]]
                    position = current["lien_position"]
                    if (
                        item.get("mode") == "present"
                        and item.get("structure_type") == "individual_cooperative"
                        and item.get("individual_occupancy_interest") is True
                        and current.get("has_structure") == "Y"
                        and type(position) is int
                        and position > 0
                    ):
                        return Result(
                            "not_covered",
                            details=scope_details(
                                basis="cooperative_dwelling_lien", collateral_link_id=item["collateral_link_id"]
                            ),
                            rationale="The documented lien secures an individual cooperative dwelling interest.",
                            cites=("32 CFR 232.3(f)(2)(i)",),
                        )
    for link in ctx.children("credit_request", request, "collateral_link"):
        collateral = ctx.parent("collateral_link", link, "collateral")
        position = ctx.fact("collateral_link", link, "lien_position", default=None)
        kind = ctx.fact("collateral", collateral, "collateral_type", default=None)
        present = ctx.fact("collateral", collateral, "has_structure", default=None)
        units = ctx.fact("collateral", collateral, "residential_units", default=None)
        if (
            type(position) is int
            and position > 0
            and kind == "dwelling_1_4"
            and present == "Y"
            and type(units) is int
            and 1 <= units <= 4
        ):
            return Result(
                "not_covered",
                details=scope_details(basis="dwelling_lien", collateral_link_id=link),
                rationale="The credit is secured by an interest in a one-to-four-unit dwelling.",
                cites=("32 CFR 232.3(f)(2)(i)",),
            )
    if purpose != "consumer":
        return Result(
            INDETERMINATE,
            details={"basis": "primary_purpose_unresolved"},
            rationale="The primary purpose needs review.",
            missing_facts=(f"determination:AR-01:{request}",),
            cites=("32 CFR 232.3(f)(1)",),
        )
    installment_threshold = 4
    if binding == "matched":
        compliance_day = ctx.as_of
        compliance_date_basis = "evaluation_provisional"
        loans = ctx.children("credit_request", request, "loan")
        if loans:
            dates = set()
            for loan in loans:
                actual = ctx.fact("loan", loan, "consummated_at", default=None)
                if not isinstance(actual, datetime) or actual.tzinfo is None or actual.utcoffset() is None:
                    return Result(
                        INDETERMINATE,
                        details={"basis": "transaction_date_unavailable"},
                        rationale="Loan date needs review.",
                    )
                dates.add(actual.astimezone(ZoneInfo(INSTITUTION_ZONE)).date())
            if len(dates) != 1 or next(iter(dates)) > ctx.as_of:
                return Result(
                    INDETERMINATE,
                    details={"basis": "transaction_date_unavailable"},
                    rationale="Loan date needs review.",
                )
            compliance_day = dates.pop()
            compliance_date_basis = "actual_consummation"
        else:
            expected = ctx.fact("credit_request", request, "expected_closing_date", default=None)
            if expected is not None:
                if type(expected) is not date:
                    return Result(
                        INDETERMINATE,
                        details={"basis": "transaction_date_unavailable"},
                        rationale="Loan date needs review.",
                    )
                compliance_day = expected
                compliance_date_basis = "expected_closing_provisional"
        installments = ctx.setting(
            "mla.consumer_credit.installments",
            unit="none",
            selector="event_date",
            value_type="object",
            as_of=compliance_day,
        )
        compliance = ctx.setting(
            "mla.compliance_dates", unit="none", selector="event_date", value_type="object", as_of=compliance_day
        )
        safe_harbor = ctx.setting(
            "mla.covered_borrower.safe_harbor_timing",
            unit="none",
            selector="event_date",
            value_type="object",
            as_of=compliance_day,
        )
        try:
            definition = installments.value
            if (
                definition["installments_operator"] != "gt"
                or definition["alternative"] != "finance_charge"
                or compliance.value["event"] != "consummated_or_account_established"
            ):
                raise ValueError
            installment_threshold = int(definition["installments"])
            effective = datetime.fromisoformat(compliance.value["general_date"]).date()
            if installment_threshold < 0 or compliance_day < effective:
                raise ValueError
            timing = safe_harbor.value
            if int(timing["before_initiation_or_application_days"]) < 0 or int(timing["firm_offer_response_days"]) < 0:
                raise ValueError
        except (AttributeError, KeyError, TypeError, ValueError):
            return Result(
                INDETERMINATE, details={"basis": "source_unavailable"}, rationale="Dated MLA scope needs review."
            )
    app = ctx.parent("credit_request", request, "application")
    primary = set()
    for link in ctx.children("application", app, "application_party"):
        role = ctx.fact("application_party", link, "role", default=None)
        liability = ctx.fact("application_party", link, "liability", default=None)
        if role in ("applicant", "co_applicant", "borrower", "co_borrower") and liability == "primary":
            primary.add(ctx.parent("application_party", link, "party"))
    events = ctx.mla_draft_events(app, request)
    purchase = next((e for e in reversed(events) if e["kind"] == "mla_purchase_attested_draft"), None)
    if purchase and mla_asset_purchase_draft.proves(ctx, request, purchase["payload"]):
        rate_evidence = next((e for e in reversed(events) if e["kind"] == "mla_mapr_attested_draft"), None)
        if (
            purchase["payload"].get("purpose") == "personal_property_purchase"
            and rate_evidence
            and mla_asset_purchase_draft.financed_nonpurchase_review(ctx, request, rate_evidence["payload"])
        ):
            return Result(
                INDETERMINATE,
                details={
                    "basis": "purchase_financed_cost_review",
                    "purchase_event_id": purchase["id"],
                    "mapr_event_id": rate_evidence["id"],
                },
                rationale="Financed nonpurchase costs conflict with the purchase-only evidence and need review.",
                cites=("32 CFR 232.3(f)(2)(iii)",),
            )
        return Result(
            "not_covered",
            details=scope_details(basis="purchased_secured_property", purchase_event_id=purchase["id"]),
            rationale="The documented credit purchases the same personal property securing it.",
            cites=("32 CFR 232.3(f)(2)(ii)", "32 CFR 232.3(f)(2)(iii)"),
        )
    tx = next((e for e in reversed(events) if e["kind"] == "mla_transaction_attested_draft"), None)
    checks = [e for e in events if e["kind"] in ("mla_check_attested_draft", "mla_fictional_bureau_indicator")]
    latest = {}
    for event in checks:
        latest[event["payload"].get("party_id")] = event
    consumers = []
    if (
        tx
        and mla_personal_scope.same_scope(ctx, request, tx["payload"])
        and (
            mla_personal_scope.cash_out_proved(ctx, request, tx["payload"])
            or mla_personal_scope.current(ctx, request, tx["payload"], installment_threshold=installment_threshold)
        )
        and tx["payload"].get("consumer_credit") is True
        and tx["payload"].get("reg_z_disclosures_apply") is True
    ):
        for party in sorted(primary):
            item = {"party_id": party, "status": "unknown", "safe_harbor": "not_established"}
            if ctx.fact("party", party, "party_kind", default=None) != "individual":
                consumers.append(item)
                continue
            own = next(
                (
                    e
                    for e in reversed(events)
                    if e["kind"] == "mla_own_status_attested_draft" and e["payload"].get("party_id") == party
                ),
                None,
            )
            if own and not policy_active and not policy_unavailable and order_days is not None:
                try:
                    start = datetime.fromisoformat(own["payload"]["order_start"])
                    end = datetime.fromisoformat(own["payload"]["order_end"])
                    day = datetime.combine(ctx.as_of, time.min, ZoneInfo(INSTITUTION_ZONE))
                    if (
                        start.tzinfo
                        and end.tzinfo
                        and longer_than_thirty_days(start, end, minimum_days=order_days)
                        and start <= day
                        and end >= day + timedelta(days=1)
                        and own["payload"].get("authority") in ("title_10", "title_14", "title_32")
                    ):
                        item.update(
                            status="covered",
                            status_event_id=own["id"],
                            source_confidence="staff_attestation_not_independently_authenticated",
                        )
                except (ValueError, KeyError, TypeError):
                    pass
            spouse = next(
                (
                    e
                    for e in reversed(events)
                    if e["kind"] == "mla_spouse_status_attested_draft" and e["payload"].get("party_id") == party
                ),
                None,
            )
            if (
                spouse
                and not policy_active
                and not policy_unavailable
                and order_days is not None
                and item["status"] == "unknown"
            ):
                try:
                    p = spouse["payload"]
                    rs, re, start, end = (
                        datetime.fromisoformat(p[key])
                        for key in ("relationship_start", "relationship_end", "order_start", "order_end")
                    )
                    day = datetime.combine(ctx.as_of, time.min, ZoneInfo(INSTITUTION_ZONE))
                    if (
                        p.get("relationship") == "spouse"
                        and p.get("authority") in ("title_10", "title_14", "title_32")
                        and all(x.tzinfo and x.utcoffset() is not None for x in (rs, re, start, end))
                        and rs <= day
                        and start <= day
                        and re >= day + timedelta(days=1)
                        and end >= day + timedelta(days=1)
                        and longer_than_thirty_days(start, end, minimum_days=order_days)
                    ):
                        item.update(
                            status="covered",
                            status_event_id=spouse["id"],
                            source_confidence="staff_attestation_not_independently_authenticated",
                        )
                except (ValueError, KeyError, TypeError):
                    pass
            check = latest.get(party)
            if (
                item["status"] == "unknown"
                and check
                and check["payload"].get("method") in ("simulation", "fictional_bureau")
                and check["payload"].get("result") == "covered"
            ):
                item.update(status="covered_simulation", check_event_id=check["id"])
            consumers.append(item)
        actual = next((item for item in consumers if item["status"] == "covered"), None)
        if actual:
            return Result(
                "covered",
                details={
                    **actual,
                    "consumers": consumers,
                    "transaction_event_id": tx["id"],
                    **(
                        {"compliance_date": compliance_day.isoformat(), "compliance_date_basis": compliance_date_basis}
                        if binding == "matched"
                        else {}
                    ),
                },
                rationale="Staff documented a covered consumer using the institution's own method.",
                cites=("32 CFR 232.3(g)", "32 CFR 232.5(a)"),
            )
        simulated = next((item for item in consumers if item["status"] == "covered_simulation"), None)
        if simulated:
            return Result(
                INDETERMINATE,
                details=scope_details(
                    **{
                        **simulated,
                        "consumers": consumers,
                        "basis": "fictional_only",
                        "transaction_event_id": tx["id"],
                    }
                ),
                rationale="Fictional screening indicates a covered consumer; real status is unverified.",
                cites=("32 CFR 232.3(f)", "32 CFR 232.5"),
            )
    if consumers:
        return Result(
            INDETERMINATE,
            details=scope_details(
                basis="policy_unavailable"
                if policy_unavailable
                else "source_unavailable"
                if order_days is None
                else "unresolved",
                consumers=consumers,
                transaction_event_id=tx["id"],
            ),
            rationale="Each consumer status needs evidence.",
            cites=("32 CFR 232.3(g)", "32 CFR 232.5"),
        )
    return Result(
        INDETERMINATE,
        details=scope_details(
            basis="policy_unavailable"
            if policy_unavailable
            else "source_unavailable"
            if order_days is None
            else "unresolved"
        ),
        rationale="Military lending coverage and the consumer status need evidence.",
        missing_facts=(f"credit_request:{request}:mla_transaction_evidence",),
        cites=("32 CFR 232.3(f)", "32 CFR 232.5"),
    )
