# Native review mappings

These fragments describe the currently implemented fields, not completed regime
coverage. Each row names the LOS record or authenticated policy row, scope,
conversion, evidence and missing-data treatment. Semicolons in the source
column indicate multiple inputs needed for one derived field. Dates use the
institution time zone unless the field is a recorded date. Evidence carries
opaque source and version references, effective and recorded instants, and the
selected request reference; no underlying name, address, document body or
protected monitoring value is transmitted.

ECOA intake receipt and TRID sixth-item receipt are separate source events even
when their calendar dates coincide. An accepted counteroffer remains the
original ECOA action after the loan is later booked. A six-item TRID application
without consummation is `missing/pending_event`; the native schema requires a
consummation date. The March lending-limit base and APOR projection are the
explicitly documented synthetic release assumptions, not proof of a real
institution's capital or a public March APOR observation.

TERR, HVCRE and HMDA remain held. MLA has a narrow booked mortgage
projection: a ready TRID case proves the same request's real-property
collateral, and a ready HPML case supplies 1–4-unit principal-dwelling and
recorded lien evidence. The selected request and all source references must
match. It sends only the opaque case ID, review date and secured-dwelling
fact. It does not send borrower status, MAPR, credit reports or monitoring
answers. A missing or ambiguous source holds the entire MLA case. The HPML
source mapper currently also requires its supported pricing and APOR evidence,
so an unavailable APOR can hold MLA even when a dwelling exists. The native
MLA evaluator applies the residential mortgage exception in [32 CFR
232.3(f)(2)(i) and (k)](https://www.ecfr.gov/current/title-32/section-232.3);
the projection does not decide covered-borrower status or other MLA duties.


For an original counteroffer, a uniquely bound written combined N-01 that
passes the LOS recipient, send, content and rendering checks supplies both
counteroffer notification and adverse-action notice dates from one event.
The paired ECOA wire transmits those observed dates, not the content proof;
content findings remain limited to evidence the wire actually carries. An
explicit refusal transition on the sole selected decision maps to accepted
false; expiration and a missing response do not. [Comment 9(a)(1)-6](https://www.consumerfinance.gov/rules-policy/regulations/1002/2026-06-30/interp-9/)
explains when a compliant combined notice can avoid a second notice. The offer
expiry and the regulatory counteroffer notice interval remain separate.
The offline replay `scripts/verify_rdd_d03.py` requires `RDD_REVIEW_ROOT`,
`RDD_REVIEW_REVISION`, and `RDD_REVIEW_PYTHON`; it checks the clean reviewer
revision and identical lock before using an explicitly synthetic March mode.
It creates local ephemeral fixtures and a private loopback server. It does not
establish a current-law policy or prove an unmodeled notice-content field.

VMI has a partial dwelling projection using the same scoped MLA and HPML
facts. Its evaluation date is the review clock, not an application date.
With an installed 1.2 release only, an actual application receipt may supply
a separate dated selector. One fully allocated purchase of the same collateral
and an explicitly primary natural-person applicant may also be projected from
facts recorded by receipt; an explicitly recorded co-applicant is carried as
present. Ambiguous or missing facts remain omitted. No monitoring answers or
request status are sent, and restricted monitoring data must not be described
as absent. Ordinary source selection remains constrained by the released dates;
March synthetic assumptions require explicit diagnostic selection. An
unavailable HPML source also holds this VMI projection. The separate 1–4-unit
definition is in [12 CFR 1002.13(a)(2)](https://www.ecfr.gov/current/title-12/section-1002.13).

The mappings establish only the recorded fields listed in the fragments. A
ready case can still have open applicability, compliance and notice questions.
The native evaluator owns those conclusions.

HMDA uses the fictional institution's recorded OI-01 reporter setting as an
institutional assertion, not independent proof of regulatory status. The CFPB's
[definition of financial institution](https://www.consumerfinance.gov/rules-policy/regulations/1003/2/)
and [transaction exclusions](https://www.consumerfinance.gov/rules-policy/regulations/1003/3/)
include distinct criteria; this mapping does not calculate them or establish
2027 legal authority. It sends a FIG-59 spread only from a locked local register
row with matched pricing lineage and APR/APOR scope. A lock is not a filing or
submission. Editable rows, annual originations and originator identifiers are
not inferred or transmitted. The synthetic March APOR route remains explicitly
labeled by the existing fixture.

The TERR March fixture records a synthetic operations address in its one named
county and models the sealed December 13 charter table as unchanged. This is
a derived fixture input, not proof of a 2027 charter, a peer roster, or peer
correspondence. Ordinary unmarked requests omit the geographic classification.
The governing source remains the release's dated 12 CFR 614.4070 snapshot; this
fixture does not assert legal continuity beyond that snapshot.

HVCRE uses the recorded single collateral and originated amount, leaving ADC
purpose, project valuation and reclassification absent. The official [2024
Federal Register FCA rule](https://www.govinfo.gov/content/pkg/FR-2024-04-10/pdf/FR-2024-04-10.pdf)
describes the land or improved-real-property element and the exclusion for
loans originated below $500,000. The synthetic March reviewer reports the
small-loan rule for the recorded $425,000 fixture; that diagnostic result is not
proof of 2027 legal continuity or of complete collateral evidence.

The separate D04 withdrawal fixture records scoped receipt and effect,
verifies that the later electronic Closing Disclosure is refused, and then
uses an in-person disclosure. No electronic send queue is modeled. ESIGN 1.1
carries withdrawal dates but not times, so same-day ordering and the complete
electronic-record inventory remain unresolved by the native case. [15 USC
7001(c)](https://uscode.house.gov/us/usc/119-124/t15/s7001/) distinguishes
withdrawal receipt and implementation; the lender's immediate-stop choice is
a separate operational policy, not a statutory clock.
The withdrawal projection selects the authenticated
`lender.d04.separate_receipt_effect` row `d04-separate-receipt-effect` on the
local receipt date. Its active supported value requires separately recorded
receipt and effect for the selected person and notice class. A verified
pre-adoption event retains the historical projection; changed, missing or
unbound policy omits the projection and leaves the recorded act intact. This
does not change the paper fallback or establish a queue or delivery outcome.
