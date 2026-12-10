"""Positive prohibited-term and unresolved-evidence assessment for covered MLA credit."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Assessment:
    violations: tuple[str, ...]
    review: tuple[str, ...]


def assess(data):
    """Assess only §232.8, assuming applicability was independently established."""
    violations, review = set(), set()

    def require_false(key, cite):
        value = data.get(key)
        if value is True:
            violations.add(cite)
        elif value is not False:
            review.add(cite)

    for key, cite in (
        ("waiver_legal_recourse", "232.8(b)"),
        ("mandatory_arbitration", "232.8(c)"),
        ("onerous_legal_notice", "232.8(c)"),
        ("unreasonable_legal_action_notice", "232.8(d)"),
        ("prepayment_prohibited", "232.8(h)"),
        ("prepayment_penalty", "232.8(h)"),
    ):
        require_false(key, cite)

    rollover = data.get("same_creditor_rollover")
    if rollover is True:
        payday = data.get("payday_creditor")
        bank = data.get("bank_savings_or_credit_union")
        prior = data.get("prior_covered")
        action = data.get("rollover_action")
        if payday is False or bank is True or prior is False and action in ("renew", "refinance"):
            pass
        elif prior is False:
            review.add("232.8(a)")
        elif payday is True and bank is False and prior is True:
            violations.add("232.8(a)")
        else:
            review.add("232.8(a)")
    elif rollover is not False:
        review.add("232.8(a)")

    access = data.get("account_access")
    if access == "none":
        pass
    elif access in ("eft", "direct_deposit", "post_extension_security"):
        cap = data.get("mapr_within_limit")
        if cap is False:
            violations.add("232.8(e)")
        elif (
            cap is not True
            or data.get("other_law_permits") is not True
            or (access == "eft" and data.get("eft_is_repayment") is not True)
            or (access == "direct_deposit" and data.get("deposit_is_eligibility_condition") is not True)
            or (
                access == "post_extension_security"
                and (
                    data.get("account_established_with_credit") is not True
                    or data.get("funds_deposited_after_extension") is not True
                )
            )
        ):
            review.add("232.8(e)")
    elif access in ("voluntary_check", "voluntary_eft"):
        if data.get("borrower_controls_payment") is not True or (
            access == "voluntary_eft" and data.get("other_law_permits") is not True
        ):
            review.add("232.8(e)")
    elif access in ("remote_check", "postdated_controlled"):
        violations.add("232.8(e)")
    else:
        review.add("232.8(e)")

    title = data.get("vehicle_title_security")
    bank = data.get("bank_savings_or_credit_union")
    if title is True:
        if bank is False:
            violations.add("232.8(f)")
        elif bank is not True:
            review.add("232.8(f)")
    elif title is not False:
        review.add("232.8(f)")

    allotment = data.get("required_allotment")
    if allotment is True:
        society = data.get("military_or_service_relief_society")
        if society is False:
            violations.add("232.8(g)")
        elif society is not True:
            review.add("232.8(g)")
    elif allotment is not False:
        review.add("232.8(g)")

    review.difference_update(violations)
    return Assessment(tuple(sorted(violations)), tuple(sorted(review)))
