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

TERR, HVCRE, VMI and HMDA remain held. MLA has a narrow booked mortgage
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
