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

from los.rules.base import INDETERMINATE, Result, RuleContext, rule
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
    chartered = ctx.param("chartered_territory")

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
        return Result(
            IN_TERRITORY,
            details=_details(known, operations_counties, outside_counties, True),
            rationale="All financed operations are inside the chartered territory.",
            cites=CITES,
        )

    if len(outside_counties) == len(operations_counties):
        known = headquarters if headquarters is not None else _known_headquarters(ctx, party_id, by_type)
        on_file = _text_on_file(ctx.fact("application", application_id, "territory_board_policy_basis", default=None))
        return Result(
            BOARD_POLICY_REQUIRED,
            details=_details(known, operations_counties, outside_counties, on_file),
            rationale="All financed operations are outside the chartered territory, so credit needs board policy "
            f"under 614.4070(c). The board policy basis is {'on file' if on_file else 'not on file'}.",
            cites=CITES,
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
        return Result(
            NOTICE_REQUIRED,
            details=_details(headquarters, operations_counties, outside_counties, on_file),
            rationale=f"The headquarters is inside the territory and operations in {', '.join(outside_counties)} "
            f"are outside, so the other institutions must get notice. The notice is "
            f"{'on file' if on_file else 'not on file'}.",
            cites=CITES,
        )

    on_file = _occurred(
        ctx.fact("application", application_id, "territory_concurrence_received_on", default=None), ctx.as_of
    )
    return Result(
        CONCURRENCE_REQUIRED,
        details=_details(headquarters, operations_counties, outside_counties, on_file),
        rationale=f"The headquarters ({headquarters}) is outside the territory and some operations are inside, so "
        f"the other institutions must concur. The concurrence is {'on file' if on_file else 'not on file'}.",
        cites=CITES,
    )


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


def _details(headquarters: str, operations: list[str], outside: list[str], record_on_file: bool) -> dict:
    return {
        "headquarters_county": headquarters,
        "operations_counties": sorted(operations),
        "outside_counties": sorted(outside),
        "record_on_file": record_on_file,
    }


def _no_address(party_id: str) -> Result:
    return Result(
        INDETERMINATE,
        rationale="The principal applicant has no headquarters, residence or operations address with a county.",
        cites=CITES,
        missing_facts=(f"party:{party_id}:address",),
    )
