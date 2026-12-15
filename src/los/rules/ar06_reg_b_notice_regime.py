"""AR-06 Regulation B notice regime (specification Part II, section 5).

| Condition                                                          | Outcome                          |
| AR-01 is `consumer` for any credit request of the application      | regime_a, 12 CFR 1002.9(a)(1)    |
| No consumer request and a purpose is not decided or no request exists | indeterminate                 |
| Business or agricultural credit, a borrower has revenue at or      | regime_b, 12 CFR 1002.9(a)(3)(i) |
| below the breakpoint in the preceding fiscal year                  |                                  |
| Business or agricultural credit, each borrower has revenue over    | regime_c, 12 CFR 1002.9(a)(3)(ii)|
| the breakpoint                                                     |                                  |

Regime A: written notice within 30 days, with reasons or the right to reasons. Regime B: the same 30-day clock;
the action may be stated orally. Regime C: notice within a reasonable time; written reasons only on a written
request. 12 CFR 617.7300 requires a prompt written notice with specific reasons for each adverse credit decision,
so for this institution the floor is a written notice with reasons in all three regimes. The regime still controls
the timing and the record retention.

Subject: an application. Reads: the AR-01 outcome of each credit request of the application; `role` of each
`application_party` row; `gross_revenue_prior_fy` of each borrower party; the parameter
`reg_b_business_revenue_breakpoint`.
"""

from los.rules.base import INDETERMINATE, UNKNOWN, Result, RuleContext, rule
from los.spec import implements

REGIME_A = "regime_a"
REGIME_B = "regime_b"
REGIME_C = "regime_c"
OUTCOMES = (REGIME_A, REGIME_B, REGIME_C, INDETERMINATE)

BORROWER_ROLES = {"applicant", "co_applicant", "borrower", "co_borrower"}
CONSUMER = "consumer"
BUSINESS_PURPOSES = ("agricultural", "business_commercial")

# The 30 days of 12 CFR 1002.9(a)(1)(i) and (a)(3)(i). It is a fixed period of the regulation and not a
# threshold of this rule. The deadline rows (DL-08, DL-09) carry the clock; this value only informs the screens.
REG_B_NOTICE_DAYS = 30

CITES = (
    "12 CFR 1002.9(a)(1)",
    "12 CFR 1002.9(a)(3)(i)",
    "12 CFR 1002.9(a)(3)(ii)",
    "12 CFR 617.7300",
)


def _details(notice_days: int | None, party_ids: list[str]) -> dict[str, object]:
    """The details that gates, screens and reports read. The FCA floor holds for each regime."""
    return {
        "written_notice_with_reasons_floor": True,
        "notice_days": notice_days,
        "revenue_tested_party_ids": sorted(party_ids),
    }


def _borrower_party_ids(ctx: RuleContext, application_id: str) -> list[str]:
    """Return each party with a borrower role on the application, once, in the order of the rows."""
    party_ids: list[str] = []
    for link_id in ctx.children("application", application_id, "application_party"):
        if ctx.fact("application_party", link_id, "role") in BORROWER_ROLES:
            party_id = ctx.parent("application_party", link_id, "party")
            if party_id not in party_ids:
                party_ids.append(party_id)
    return party_ids


def _selected(ctx: RuleContext, key: str, *, unit: str, value_type: str):
    selected = ctx.setting(key, unit=unit, selector="event_date", value_type=value_type)
    if selected is None or ctx.binding_status() != "matched" or selected.bundle_id != ctx.matched_release():
        return None
    return selected


def _provenance(ctx: RuleContext) -> list[dict[str, str]]:
    return [
        {
            "key": s.key,
            "row_id": s.row_id,
            "bundle_id": s.bundle_id,
            "as_of": s.as_of,
            "source": s.source,
            "selector": s.selector,
            "unit": s.unit,
            "start": s.start,
            "end": s.end,
        }
        for s in ctx.setting_reads
    ]


def _held(ctx: RuleContext, key: str, party_ids: list[str]) -> Result:
    details = _details(None, party_ids)
    policies = {
        "lender.d03.combined_notice": "counteroffer reasons and review rights at decision",
        "lender.d03.independent_counteroffer_clock": "track acceptance expiry content and delivery independently",
        "lender.d03.separate_amounts": "requested and approved separately",
        "lender.d03.written_all_business_sizes": "written for all business sizes",
    }
    rows = [(name, _selected(ctx, name, unit="none", value_type="text")) for name in policies]
    details["reduced_approval_policy"] = (
        "selected" if all(row is not None and row.value == policies[name] for name, row in rows) else "review"
    )
    details["setting_evidence"] = _provenance(ctx)
    return Result(
        INDETERMINATE,
        details=details,
        rationale="The dated Regulation B notice evidence needs review. "
        "The institution's written-reasons floor remains in effect.",
        cites=CITES,
        missing_facts=(f"setting:{key}:verified_dated_row",),
    )


@rule("AR-06", subject="application", depends_on=("AR-01",), outcomes=OUTCOMES)
@implements("AR-06", "060", "061", "062", "063")
def reg_b_notice_regime(ctx: RuleContext, application_id: str) -> Result:
    result = _reg_b_notice_regime(ctx, application_id)
    if ctx.binding_status() != "matched" or result.outcome not in (REGIME_A, REGIME_B, REGIME_C):
        return result
    details = dict(result.details)
    missing = list(result.missing_facts)
    policies = {
        "lender.d03.independent_counteroffer_clock": "track acceptance expiry content and delivery independently",
        "lender.d03.written_all_business_sizes": "written for all business sizes",
    }
    states = []
    for key, expected in policies.items():
        adoption = ctx.policy_adoption(key, unit="none", selector="event_date", value_type="text")
        if adoption.status == "before_adoption" and adoption.bundle_id == ctx.matched_release():
            states.append("before_adoption")
        elif (
            adoption.status == "active"
            and adoption.bundle_id == ctx.matched_release()
            and adoption.selected is not None
            and adoption.selected.value == expected
        ):
            states.append("active")
        else:
            states.append("review")
            missing.append(f"setting:{key}:verified_dated_policy")
    if states != ["before_adoption"] * len(policies):
        details["d03_policy_status"] = "selected" if states == ["active"] * len(policies) else "review"
    if result.outcome == REGIME_C:
        for key, field in (
            ("ecoa.business_notice.reasons_request_days", "reasons_request_days"),
            ("policy.native.regime_c_notice_days", "institution_notice_days"),
        ):
            row = _selected(ctx, key, unit="day", value_type="integer")
            if row is None or type(row.value) is not int or row.value < 1:
                missing.append(f"setting:{key}:verified_dated_row")
            else:
                details[field] = row.value
        details["setting_evidence"] = _provenance(ctx)
    return Result(
        result.outcome, details=details, rationale=result.rationale, cites=result.cites, missing_facts=tuple(missing)
    )


def _reg_b_notice_regime(ctx: RuleContext, application_id: str) -> Result:
    credit_request_ids = ctx.children("application", application_id, "credit_request")
    if not credit_request_ids:
        return Result(
            INDETERMINATE,
            details=_details(None, []),
            rationale="The application has no credit request, so the purpose of the credit is not known.",
            cites=CITES,
            missing_facts=(f"application:{application_id}:credit_request",),
        )

    purposes = {cr_id: ctx.outcome("AR-01", cr_id).outcome for cr_id in credit_request_ids}
    undecided = [cr_id for cr_id, purpose in purposes.items() if purpose not in BUSINESS_PURPOSES]
    if CONSUMER not in purposes.values() and undecided:
        return Result(
            INDETERMINATE,
            details=_details(None, []),
            rationale="The purpose (AR-01) of a credit request is not decided, so the notice regime is not known.",
            cites=CITES,
            missing_facts=tuple(f"determination:AR-01:{cr_id}" for cr_id in undecided),
        )
    notice_days = REG_B_NOTICE_DAYS
    counteroffer_days = None
    adverse_action_days = None
    if ctx.binding_status() != "legacy":
        timing = _selected(ctx, "ecoa.action_notice_timing", unit="none", value_type="object")
        if timing is None:
            return _held(ctx, "ecoa.action_notice_timing", [])
        try:
            data = timing.value
            if (
                data["unit"] != "calendar_day"
                or data["completed_application_trigger"] != "receipt_of_completed_application"
                or data["counteroffer_trigger"] != "notification_of_counteroffer"
                or data["counteroffer_condition"] != "not_expressly_accepted_or_used"
                or data["adverse_incomplete_or_existing_trigger"] != "adverse_action"
            ):
                raise ValueError("unsupported clock")
            for name in ("completed_application_days", "counteroffer_days", "adverse_incomplete_or_existing_days"):
                if not isinstance(data[name], str) or not data[name].isascii() or not data[name].isdigit():
                    raise ValueError("invalid clock")
            notice_days = int(data["completed_application_days"])
            counteroffer_days = int(data["counteroffer_days"])
            adverse_action_days = int(data["adverse_incomplete_or_existing_days"])
            if notice_days < 1 or counteroffer_days < 1 or adverse_action_days < 1:
                raise ValueError("invalid clock")
        except (TypeError, KeyError, ValueError):
            return _held(ctx, "ecoa.action_notice_timing", [])
    # Working assumption (issue b06-ar06-reg-b-notice-regime-mixed-application): when one credit request is
    # consumer credit, the most protective regime governs the whole application.
    if CONSUMER in purposes.values():
        return Result(
            REGIME_A,
            details={
                **_details(notice_days, []),
                **(
                    {
                        "counteroffer_days": counteroffer_days,
                        "adverse_action_days": adverse_action_days,
                        "setting_evidence": _provenance(ctx),
                    }
                    if counteroffer_days is not None
                    else {}
                ),
            },
            rationale=(
                "A credit request is for consumer purposes, so a written notice of action is due within "
                f"{notice_days} days, with the reasons or the right to get them."
            ),
            cites=CITES,
        )

    # Business or agricultural credit: the revenue of the borrowers selects regime B or C.
    party_ids = _borrower_party_ids(ctx, application_id)
    if not party_ids:
        # With no borrower, regime C would follow from an empty test. Regime C is the least protective, so the
        # rule does not decide.
        return Result(
            INDETERMINATE,
            details=_details(None, []),
            rationale="The application has no applicant or borrower, so no revenue can be tested.",
            cites=CITES,
            missing_facts=(f"application:{application_id}:application_party",),
        )

    revenues = {
        party_id: ctx.fact("party", party_id, "gross_revenue_prior_fy", default=UNKNOWN) for party_id in party_ids
    }
    if ctx.binding_status() == "legacy":
        revenue_breakpoint = ctx.param("reg_b_business_revenue_breakpoint")
    else:
        breakpoint = _selected(ctx, "ecoa.business_notice.revenue_boundary", unit="USD", value_type="decimal")
        if breakpoint is None or breakpoint.value < 0:
            return _held(ctx, "ecoa.business_notice.revenue_boundary", party_ids)
        revenue_breakpoint = breakpoint.value

    at_or_below = sorted(
        party_id for party_id, revenue in revenues.items() if revenue != UNKNOWN and revenue <= revenue_breakpoint
    )
    if at_or_below:
        party_id = at_or_below[0]
        return Result(
            REGIME_B,
            details={
                **_details(notice_days, party_ids),
                **(
                    {
                        "counteroffer_days": counteroffer_days,
                        "adverse_action_days": adverse_action_days,
                        "setting_evidence": _provenance(ctx),
                    }
                    if counteroffer_days is not None
                    else {}
                ),
            },
            rationale=(
                f"This is business or agricultural credit, and party {party_id} had gross revenue of "
                f"{revenues[party_id]} in the prior fiscal year, which is not over {revenue_breakpoint}. "
                f"Notice is due within {notice_days} days; FCA rules still require a written notice with reasons."
            ),
            cites=CITES,
        )

    missing = tuple(
        f"party:{party_id}:gross_revenue_prior_fy" for party_id in party_ids if revenues[party_id] == UNKNOWN
    )
    if missing:
        return Result(
            INDETERMINATE,
            details=_details(None, party_ids),
            rationale="Regime C requires revenue above the breakpoint for each borrower, but some revenue is missing.",
            cites=CITES,
            missing_facts=missing,
        )

    return Result(
        REGIME_C,
        details={
            **_details(None, party_ids),
            **({"setting_evidence": _provenance(ctx)} if counteroffer_days is not None else {}),
        },
        rationale=(
            f"This is business or agricultural credit, and each borrower had gross revenue over {revenue_breakpoint} "
            "in the prior fiscal year. Notice is due within a reasonable time; FCA rules still require a written "
            "notice with reasons."
        ),
        cites=CITES,
    )
