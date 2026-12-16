# D15 recorded inputs and remaining boundary

The adopted D15 policy in the [lender decision record](../../plans/archive/rdd-origination/reference/lender-decisions.md)
uses two distinct screens: agricultural allocated request proceeds and
agricultural documented aggregate credit, each over one half. The exact 50%
case and conflicting or missing measures go to specialist review. This is a
fictional lender screen, not a legal threshold or a Regulation Z or HMDA
purpose determination. [12 CFR 613.3005](https://www.govinfo.gov/content/pkg/CFR-2025-title12-vol7/xhtml/CFR-2025-title12-vol7-part613.html)
is the related legal source; the policy does not resolve its interpretation.

`tests/review/test_d15_recorded_scope.py` uses normal `create_application`,
`add_credit_request`, `create_row` and `record_facts` operations in a synthetic
local database. Recorded applicant-stated allocations sum exactly to $100,000;
$50,000 agricultural is exactly 50%, while $50,000.01 is one cent above.
Those are calculations over recorded inputs, not a D15 reader or an approval.
A separate dated financial statement records $80,000 agricultural and $20,000
nonagricultural income. Existing AR-11's information-only income share is
0.8000; its recorded farming posture is an underwriter classification, not
an independently calculated result from this share. Neither income amount is
an aggregate-credit amount or denominator. The loan's recorded rank-one
repayment-source description is applicant-stated, not independently verified.

The `eligibility_case` mapper currently transfers only the scoped borrower
facts and transaction date. It has no field evidence for either D15 numerical
measure, independent specialist judgment or separately verified repayment
source. The native ELIG `total_credit_primarily_agricultural` is a boolean;
a single request allocation cannot establish it. Therefore no D15 comparison
or positive paired native finding is claimed. The registry's D15 rows remain
held. The minimum missing acts are a dated and scoped aggregate-credit inventory
with agricultural attribution, amounts, exclusions and completeness; an
independent recorded judgment bound to the current versions of both measures;
and independently supported repayment-source and verified need/capacity records
for other-needs credit. Their semantics, source linkage and review authority
must be designed before adding a production mapping. No current operation in
this witness authenticates such records. The existing ELIG wire must not infer
missing fields from income share, a request-only percentage or an empty search.

## Scoped worksheet and independent review

The local `d15.record_worksheet` and `d15.review_screen` operations now
record append-only events for one request. A worksheet identifies an
application-linked document with a content hash and matching effective date,
exact agricultural and total credit amounts, and an explicit completeness
assertion. An incomplete worksheet may record both amounts as unknown. This
is a fictional worksheet assertion; the system does not authenticate its
contents or independently establish that the claimed population is complete.
The attester and independent reviewer must be different authorized underwriter
or compliance users. The reviewer explicitly chooses supported or uncertain.

The review records both current allocation fact versions and the selected
verified lender policy rows. Only complete worksheet and request measures,
both strictly above one half, plus a supported independent judgment yield
`screen_met`. Equality, both measures below one half or uncertain judgment yields
`specialist_review`; conflicting measures, missing facts, incomplete worksheets
or unavailable policy yield `held`. This screen is neither eligibility nor an approval. A new
worksheet, corrected document metadata, changed allocation facts or changed
policy selection holds the old review until independently reviewed again.
The screen does not verify repayment, other-needs capacity, part-time approval,
or independently reconcile the recorded credit inventory. No fields are
mapped to the native ELIG wire and the mapping registry stays held.

## Narrow setting reconciliation

The request-proceeds and aggregate-credit rows are mapped only to the
fictional lender's explicitly documented D15 worksheet operation. The
installed Foundation 1.1 lock is
`9cb23b7a47e86d4ea260634ff69b21ecdff5207c5ab7271e383309c3b189f020`;
its two selected rows start on 2027-03-03. The normal `_policy` reader checks
all three selected row values against that authenticated release and records
the bundle and row IDs. A separate re-sealed synthetic release test changes
each of the three values or moves its start date, and tests missing projection
and the preceding date. The request and aggregate measures each have equality
and one-cent-above tests through the recorded review operation.

The synthetic interpretation of the borderline row keeps missing or invalidated
inputs in `held` and separately marks independent specialist review required.
Equality requires specialist review; conflicting measures hold the screen and
require that review. A screen
review is not a completed specialist review: no completion act is modeled,
and status never asserts one. Other D15 obligations, evidence authenticity and
the ELIG/native comparison remain held. The tests do not prove any borrower or worksheet facts outside their
synthetic scope.
