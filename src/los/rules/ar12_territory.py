"""AR-12 Territory (specification Part II, section 5; requirement 090; 12 CFR 614.4070).

| Operations financed                                   | Outcome                |
| Wholly within the chartered territory                 | in_territory           |
| Headquarters inside, operations partly outside        | notice_required        |
| Headquarters outside, operations partly inside        | concurrence_required   |
| Wholly outside the chartered territory                | board_policy_required  |

Subject: an application. The rule classifies the principal applicant: the party of
`notice_recipient_party_id`, else the party of the first `application_party` row (in ID order) with the
role `applicant` or `borrower`.

Reads: `address_type` and `county_fips` of each address of that party; `party_kind` only when the party has
no headquarters address and the rule needs one; the record that the outcome needs
(`territory_notice_sent_on`, `territory_concurrence_received_on`, `territory_board_policy_basis`); and the
parameter `chartered_territory` (a set of 5-digit county codes).

Headquarters: the `headquarters` address; for an individual with none, the `residence` address.
Operations: each `operations` address; with none, the headquarters is the one operation.

The rule only reports if the record is on file (`record_on_file`). Gate G-03 and deadline DL-33 decide
what a missing record blocks.
"""

from collections.abc import Container
from datetime import date

from los.rules.base import INDETERMINATE, MissingFact, Result, RuleContext, rule
from los.spec import implements

IN_TERRITORY = "in_territory"
NOTICE_REQUIRED = "notice_required"
CONCURRENCE_REQUIRED = "concurrence_required"
BOARD_POLICY_REQUIRED = "board_policy_required"
OUTCOMES = (IN_TERRITORY, NOTICE_REQUIRED, CONCURRENCE_REQUIRED, BOARD_POLICY_REQUIRED, INDETERMINATE)

PRINCIPAL_ROLES = ("applicant", "borrower")
CITES = ("12 CFR 614.4070(a)", "12 CFR 614.4070(b)", "12 CFR 614.4070(c)")


@rule("AR-12", subject="application", depends_on=(), version="2", outcomes=OUTCOMES)
@implements("AR-12", "090")
def territory(ctx: RuleContext, application_id: str) -> Result:
    party_id = _principal_applicant(ctx, application_id)
    if party_id is None:
        return Result(
            INDETERMINATE,
            rationale="The application has no principal applicant, so the rule cannot locate the operations.",
            cites=CITES,
            missing_facts=(f"application:{application_id}:notice_recipient_party_id",),
        )

    by_type = _addresses_by_type(ctx, party_id)
    binding = ctx.binding_status()
    if binding == "review":
        raise MissingFact("setting", "binding", "matched_release")
    if binding == "legacy":
        chartered = ctx.param("chartered_territory")
    else:
        selected = ctx.setting(
            "policy.native.chartered_territory", unit="none", selector="effective_date", value_type="table"
        )
        if selected is None:
            return _d05_scope_candidate(ctx, application_id, party_id)
        if not selected.value or any(
            not isinstance(row, dict)
            or not isinstance(row.get("county_fips"), str)
            or len(row["county_fips"]) != 5
            or not row["county_fips"].isdigit()
            for row in selected.value
        ):
            raise MissingFact("setting", "policy.native.chartered_territory", "verified_dated_row")
        chartered = {row["county_fips"] for row in selected.value}
        legal_row = ctx.setting(
            "terr.chartered_territory.conditions", unit="none", selector="event_date", value_type="object"
        )

    # Without an operations address, the headquarters is the one operation.
    headquarters: str | None = None
    operation_ids = by_type.get("operations", [])
    if operation_ids:
        operations = [ctx.fact("address", address_id, "county_fips") for address_id in operation_ids]
    else:
        headquarters = _headquarters_county(ctx, party_id, by_type, chartered)
        if headquarters is None:
            return _no_address(party_id)
        operations = [headquarters]

    # A property named in a use of proceeds is financed, not just pledged
    # (f02-review-rules-fca-financed-location).
    operations_counties = sorted(set(operations) | _financed_property_counties(ctx, application_id))
    outside_counties = [county for county in operations_counties if county not in chartered]

    if not outside_counties:
        # Where the applicant lives does not matter when all operations are inside (614.4070(a)).
        known = headquarters if headquarters is not None else _known_headquarters(ctx, party_id, by_type)
        return _legal_result(
            ctx,
            application_id,
            legal_row if binding == "matched" else None,
            Result(
                IN_TERRITORY,
                details=_details(known, operations_counties, outside_counties, True, ctx),
                rationale="All financed operations are inside the chartered territory.",
                cites=CITES,
            ),
        )

    if len(outside_counties) == len(operations_counties):
        known = headquarters if headquarters is not None else _known_headquarters(ctx, party_id, by_type)
        on_file = _text_on_file(ctx.fact("application", application_id, "territory_board_policy_basis", default=None))
        return _legal_result(
            ctx,
            application_id,
            legal_row if binding == "matched" else None,
            Result(
                BOARD_POLICY_REQUIRED,
                details=_details(known, operations_counties, outside_counties, on_file, ctx),
                rationale="All financed operations are outside the chartered territory, so credit needs board policy "
                f"under 614.4070(c). The board policy basis is {'on file' if on_file else 'not on file'}.",
                cites=CITES,
            ),
        )

    # Operations are partly inside and partly outside: the headquarters decides notice or concurrence.
    if headquarters is None:
        headquarters = _headquarters_county(ctx, party_id, by_type, chartered)
    if headquarters is None:
        return _no_address(party_id)

    if headquarters in chartered:
        on_file = _occurred(
            ctx.fact("application", application_id, "territory_notice_sent_on", default=None), ctx.as_of
        )
        return _legal_result(
            ctx,
            application_id,
            legal_row if binding == "matched" else None,
            Result(
                NOTICE_REQUIRED,
                details=_details(headquarters, operations_counties, outside_counties, on_file, ctx),
                rationale=f"The headquarters is inside the territory and operations in {', '.join(outside_counties)} "
                f"are outside, so the other institutions must get notice. The notice is "
                f"{'on file' if on_file else 'not on file'}.",
                cites=CITES,
            ),
        )

    on_file = _occurred(
        ctx.fact("application", application_id, "territory_concurrence_received_on", default=None), ctx.as_of
    )
    return _legal_result(
        ctx,
        application_id,
        legal_row if binding == "matched" else None,
        Result(
            CONCURRENCE_REQUIRED,
            details=_details(headquarters, operations_counties, outside_counties, on_file, ctx),
            rationale=f"The headquarters ({headquarters}) is outside the territory and some operations are inside, so "
            f"the other institutions must concur. The concurrence is {'on file' if on_file else 'not on file'}.",
            cites=CITES,
        ),
    )


def _d05_scope_candidate(ctx: RuleContext, application_id: str, party_id: str) -> Result:
    """Keep a scoped policy observation separate from the missing legal decision."""
    policies = _d05_policies(ctx)
    policy = policies["lender.d05.peer_search_scope"]
    review = ctx.fact("application", application_id, "territory_review", default=None)
    requests = ctx.children("application", application_id, "credit_request")
    scope = "review"
    expected = "Same borrower class and credit purpose, including different terms or collateral."
    if policy is not None and policy.value == expected and len(requests) == 1 and isinstance(review, dict):
        request = requests[0]
        form = ctx.fact("credit_request", request, "credit_form", default=None)
        product = ctx.fact("credit_request", request, "product_id", default=None)
        institutions, counties = review.get("institution_ids"), review.get("counties")
        if (
            review.get("application_id") == application_id
            and review.get("credit_request_id") == request
            and review.get("borrower_party_id") == party_id
            and form is not None
            and product is not None
            and review.get("credit_form") == form
            and review.get("product_id") == product
            and isinstance(counties, list)
            and counties
            and all(isinstance(x, str) and x for x in counties)
            and isinstance(institutions, list)
            and all(isinstance(x, str) and x for x in institutions)
            and len(set(institutions)) == len(institutions)
            and review.get("institutions_complete") is True
            and isinstance(review.get("reviewed_by"), str)
            and bool(review["reviewed_by"].strip())
            and isinstance(review.get("reviewed_at"), str)
        ):
            scope = "attested_identity_matches"
    return Result(
        INDETERMINATE,
        details={
            "d05_scope_observation": scope,
            "d05_clearance": "review_required",
            "d05_policy_missing": [key for key, row in policies.items() if row is None],
            "settings": [
                {
                    key: getattr(row, key)
                    for key in ("bundle_id", "key", "row_id", "source", "as_of", "start", "end", "unit", "selector")
                }
                for row in ctx.setting_reads
            ],
        },
        rationale=(
            "The stated peer search is a partial policy observation. Charter, independent review "
            "and event order remain open."
        ),
        missing_facts=("setting:policy.native.chartered_territory:verified_dated_row",),
    )


_D05_VALUES = {
    "lender.d05.dated_charter": "require dated charter evidence",
    "lender.d05.peer_search_scope": "Same borrower class and credit purpose, including different terms or collateral.",
    "lender.d05.each_peer_notice_concurrence": (
        "written notice or affirmative concurrence from each applicable institution before loan"
    ),
    "lender.d05.policy_authorization": "Require applicable board policy and each legally required authorization.",
    "lender.d05.silence_is_not_concurrence": "true",
}


def _d05_policies(ctx: RuleContext) -> dict:
    """Read each dated policy and reject unsupported interpretations."""
    rows = {}
    for key, expected in _D05_VALUES.items():
        row = ctx.setting(key, unit="none", selector="event_date", value_type="text")
        rows[key] = row if row is not None and row.value == expected else None
    return rows


def _legal_result(ctx: RuleContext, application_id: str, legal_row, candidate: Result) -> Result:
    supported = {
        "fdic_purchase": "separate notice and subsequent financing conditions",
        "headquarters_and_operations_inside_partial_outside": "notice_to_all_similar_credit_institutions",
        "headquarters_outside_partial_inside": "concurrence_of_similar_credit_institutions",
        "wholly_outside": "policy authorization, no significant shift, concurrence, designation and monitoring",
    }
    if ctx.binding_status() == "matched" and (legal_row is None or legal_row.value != supported):
        return Result(
            INDETERMINATE,
            details={**candidate.details, "candidate_territory": candidate.outcome},
            rationale="The charter screen is a candidate; the dated territorial authority needs review.",
            missing_facts=("setting:terr.chartered_territory.conditions:verified_dated_row",),
        )
    if ctx.binding_status() == "matched" and candidate.outcome != IN_TERRITORY:
        bundle = ctx.matched_release()
        missing = []
        states = []
        for key, expected in _D05_VALUES.items():
            adoption = ctx.policy_adoption(key, unit="none", selector="event_date", value_type="text")
            if adoption.status == "before_adoption" and bundle and adoption.bundle_id == bundle:
                states.append("before_adoption")
                continue
            row = ctx.setting(key, unit="none", selector="event_date", value_type="text")
            if not (
                adoption.status == "active"
                and bundle
                and adoption.bundle_id == bundle
                and row is not None
                and row.bundle_id == bundle
                and row.value == expected
            ):
                missing.append(f"setting:{key}:verified_dated_row")
            else:
                states.append("active")
        if not missing and states and all(state == "before_adoption" for state in states):
            return candidate
        review = ctx.fact("application", application_id, "territory_review", default=None)
        if not isinstance(review, dict) or review.get("institutions_complete") is not True:
            missing.append(f"application:{application_id}:territory_review")
        candidate.details["d05_review"] = {
            "status": "review_required",
            "missing_facts": missing,
            "reason": "Independent territorial evidence and authorization require review.",
        }
    return candidate


def _principal_applicant(ctx: RuleContext, application_id: str) -> str | None:
    """Return the party that the rule classifies (architecture section 9)."""
    party_id = ctx.fact("application", application_id, "notice_recipient_party_id", default=None)
    if party_id:
        return party_id
    for link_id in sorted(ctx.children("application", application_id, "application_party")):
        if ctx.fact("application_party", link_id, "role") in PRINCIPAL_ROLES:
            return ctx.parent("application_party", link_id, "party")
    return None


def _financed_property_counties(ctx: RuleContext, application_id: str) -> set[str]:
    counties: set[str] = set()
    for request_id in ctx.children("application", application_id, "credit_request"):
        for allocation_id in ctx.children("credit_request", request_id, "purpose_allocation"):
            property_id = ctx.fact("purpose_allocation", allocation_id, "property_improved_or_acquired", default=None)
            if property_id:
                counties.add(ctx.fact("collateral", property_id, "county_fips"))
    return counties


def _addresses_by_type(ctx: RuleContext, party_id: str) -> dict[str, list[str]]:
    by_type: dict[str, list[str]] = {}
    for address_id in sorted(ctx.children("party", party_id, "address")):
        by_type.setdefault(ctx.fact("address", address_id, "address_type"), []).append(address_id)
    return by_type


def _headquarters_county(
    ctx: RuleContext, party_id: str, by_type: dict[str, list[str]], chartered: Container[str]
) -> str | None:
    """Return the county of the headquarters, or None when the party has no usable address."""
    address_ids = by_type.get("headquarters", [])
    # Only an individual can use the residence as the headquarters. Read the party kind only when needed.
    if not address_ids and by_type.get("residence") and ctx.fact("party", party_id, "party_kind") == "individual":
        address_ids = by_type["residence"]
    counties = sorted({ctx.fact("address", address_id, "county_fips") for address_id in address_ids})
    if not counties:
        return None
    # Several headquarters addresses: one outside counts, because concurrence is the stricter demand.
    outside = [county for county in counties if county not in chartered]
    return (outside or counties)[0]


def _known_headquarters(ctx: RuleContext, party_id: str, by_type: dict[str, list[str]]) -> str:
    """Return the county of a recorded headquarters for display. The outcome does not depend on it."""
    address_ids = by_type.get("headquarters", [])
    if not address_ids and ctx.fact("party", party_id, "party_kind", default=None) == "individual":
        address_ids = by_type.get("residence", [])
    for address_id in address_ids:
        county = ctx.fact("address", address_id, "county_fips", default=None)
        if county:
            return county
    return ""


def _text_on_file(value: object) -> bool:
    return value is not None and str(value).strip() != ""


def _occurred(value: object, as_of: date) -> bool:
    return isinstance(value, date) and value <= as_of


def _details(
    headquarters: str, operations: list[str], outside: list[str], record_on_file: bool, ctx: RuleContext
) -> dict:
    result = {
        "headquarters_county": headquarters,
        "operations_counties": sorted(operations),
        "outside_counties": sorted(outside),
        "record_on_file": record_on_file,
    }
    if ctx.binding_status() != "legacy":
        result["settings"] = [
            {
                key: getattr(row, key)
                for key in ("bundle_id", "key", "row_id", "source", "as_of", "start", "end", "unit", "selector")
            }
            for row in ctx.setting_reads
        ]
        result["d05_policy"] = "review_required"
    return result


def _no_address(party_id: str) -> Result:
    return Result(
        INDETERMINATE,
        rationale="The principal applicant has no headquarters, residence or operations address with a county.",
        cites=CITES,
        missing_facts=(f"party:{party_id}:address",),
    )
