"""Versioned project interpretation of creditor reasons for notice and HMDA reporting.

Credit score factors are not decisions. The factor linkage applies only when the
creditor actually adopts the corresponding reason in its decision. FIG category 3
for these synthetic factors is a project interpretation, not an official crosswalk.
"""

from dataclasses import dataclass

VERSION = "denial-reason-mapping-v1"


@dataclass(frozen=True)
class Reason:
    fig_code: str | None
    notice_text: str | None = None
    factor_code: str | None = None
    other_text: str | None = None


REASONS = {
    "credit_history": Reason("3"),
    "collateral_value": Reason("4"),
    "repayment_capacity": Reason(None),
    "insufficient_information": Reason(None),
    "ineligible_borrower_part_613": Reason(None),
    "out_of_territory": Reason("9", other_text="Outside the chartered territory"),
    "lending_limit": Reason("9", other_text="The requested credit would exceed the lender's lending limit."),
    "delinquency": Reason("3", "One or more accounts have payments that are past due", "delinquency"),
    "collection_or_public_record": Reason(
        "3", "The report shows a collection account or a public record", "collection_or_public_record"
    ),
    "high_revolving_use": Reason(
        "3", "The balances on revolving accounts are high in relation to the limits", "high_revolving_use"
    ),
    "recent_delinquency": Reason("3", "A payment was late in the last twelve months", "recent_delinquency"),
    "many_balances": Reason("3", "Too many accounts have a balance", "many_balances"),
    "recent_inquiries": Reason("3", "There are many recent requests for the credit report", "recent_inquiries"),
    "short_history": Reason("3", "The credit history is short", "short_history"),
    "high_installment_balance": Reason(
        "3", "The balances on installment loans are high in relation to the loan amounts", "high_installment_balance"
    ),
    "few_account_types": Reason("3", "There are few types of credit accounts", "few_account_types"),
}
