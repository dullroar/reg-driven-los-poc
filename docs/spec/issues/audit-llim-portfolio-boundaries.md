---
id: audit-llim-portfolio-boundaries
spec_ids: ["AR-15", "044", "045", "G-03"]
kind: gap
status: open
---

## What the specification says

AR-15 compares each borrower's existing exposure and attributed obligations,
including the proposed commitment, with the association lending limit. Its
`existing_exposure` is a stand-in for a portfolio query. G-03 stops an offer
when the rule is unresolved or over the limit. A denial has separate conditions.

## The problem

The product has no independently scoped recorded file total to reconcile
against AR-15's calculated total. The party exposure is an aggregate, not a
list of each loan and its statutory exclusions. An empty relationship or
scoped-guarantee query can mean no rows are recorded; it does not establish
that a complete portfolio and relationship review occurred. The database does
not distinguish those cases. A new self-attested empty-list flag would not
prove that the portfolio was searched.

For a guarantee, a source may claim its liability is already in the provider's
exposure. Distinct supported guarantees claimed included can exceed that entire
exposure. The two assertions then conflict. Two aggregates can also include the
same independently attributed obligation. The present inputs do not prove all
accounting treatment needed to subtract such an overlap safely.

## What this step did

AR-15 version 2 compares non-exempt, independently scoped, deduplicated included
guarantees to the exact recorded provider exposure. When they exceed it, the
rule names both amounts and holds as indeterminate; it does not call a recorded
fact missing. A valid same-terms or federal exclusion is assessed separately
before this comparison. A demonstrated over-limit own exposure remains an
over-limit lower bound when other needed exposure is missing or inconsistent;
the result identifies the lower bound and retains any missing reference.
G-03 retains the existing stop. An exception or failed permission is not by
itself a finding that the lending limit was exceeded.

Duplicate request scope is counted once, but no unsupported amount is silently
subtracted from an independently attributed party's aggregate. Independent
control and interdependence remain separate. Existing checks that require
review of a guarantee's unsupported interdependence evidence stay in force.
The product does not prove that any listed guarantee or recorded amount is the
complete portfolio, or that a nonzero balance was not already excluded.

Risk grading is separate from the lending-limit calculation. The scoped risk
assessment records a borrower PD grade and, only with its own supported basis,
a facility or exposure classification. Neither a lending-limit outcome nor an
absent classification establishes the other. See [FCA risk identification guidance](https://www.fca.gov/bank-oversight/guidance-faqs/risk-identification).

## Proposed change

An owner should select an authoritative portfolio and related-party inventory,
its as-of date and source versions, and an accounting basis for overlap and
partial statutory exclusions. Provide an auditable reconciliation rather than
another unexplained aggregate or a reviewed Boolean. Counsel should confirm
the applicable attribution and exclusion choices.

The source follow-up applies the 2012-07-01 transition to qualifying preexisting
commitments under 12 CFR 614.4361(b), with counsel to confirm its conditions.
The present LOS path models a new origination; it does not decide whether an
advance on a grandfathered commitment, a merger extension or a violation plan
is permitted. Existing historical balances still belong in the portfolio
input. Later servicing, merger-period advances and the board's violation-plan
and concentration-policy duties are not checked merely by AR-15. A failed
permission alone is distinct from a proved over-limit total. See [12 CFR
614.4350–614.4362](https://www.govinfo.gov/content/pkg/CFR-2025-title12-vol7/xhtml/CFR-2025-title12-vol7-part614.html).
