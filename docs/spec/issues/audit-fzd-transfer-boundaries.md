---
id: audit-fzd-transfer-boundaries
spec_ids: ["AR-16", "DL-26", "DL-27", "DL-28", "DL-29", "G-05", "G-06", "151", "157", "159", "162", "164"]
kind: gap
status: open
---

## What the specification says

AR-16 and the flood deadlines address flood determination, insurance, notice
and escrow at origination. Requirement 162 defers automated private policy
acceptance. The specification does not describe a scoped seller assurance or
the combined amount for pledged contents.

## The problem

[12 CFR part 614, subpart S](https://www.govinfo.gov/content/pkg/CFR-2025-title12-vol7/xhtml/CFR-2025-title12-vol7-part614.html)
and [87 FR 32826](https://www.govinfo.gov/content/pkg/FR-2022-05-31/html/2022-10414.htm)
provide the relevant duties and agency guidance. The source audit uses one
loan balance for building and pledged contents coverage. The LOS accepts a
single documented contents category in a named designated building. The
assessment is a staff record, not verified title, property location, source
limits or an authenticated valuation. A missing record retains the legacy
building-only behavior and is not proof that no contents are pledged. The
source decision treats positive cover for each category as sufficient for
its modeled split; counsel must confirm what amount is reasonable. An
association policy with pledged contents needs policy-level allocation review
before the system can determine whether a borrower supplement needs escrow.

The source reads 614.4955(e) as allowing satisfactory retained seller or
lessor assurance instead of a borrower receipt. The supported LOS action is
limited to a named designated applicant who is the purchaser or lessee and a
sale or lease on the same day as the proposed loan closing. The seller notice
and assurance dates and the transaction date are staff attestations. The
system does not read or authenticate the document contents. A transaction on
a different date needs a separate supported event and review. Servicer notice
and FEMA servicer-identity notice are independent. The seller assurance and
borrower receipt do not establish either. The LOS does not implement the FEMA
identity action or the source's own-servicer NFIP purchase shortcut. Changes of
servicer are servicing, outside this origination plan.

The source applies the private insurance amendment from 2019-07-01. The LOS is
an origination POC and does not decide historical acceptance under pre-2019
text. An explicit private policy now needs a version-bound staff acceptance
record at coverage gates; this is an evidence hold, not automated legal
acceptance. Staff can read fact versions and write the record through the
facts API, but there is no dedicated policy-review screen or authentication of
the cited source. Untyped historical policies keep their prior treatment and
must not be read as proved NFIP policies. The seller assurance record and
private-policy review must be checked against the actual files.

The LOS uses a 10-calendar-day institution lead target. The source treats a
shorter period as review, not an automatic statutory violation. A closing
hold under the target is a protective control and is not itself a legal
finding. Post-origination force placement, escrow payment frequency, and the
servicer's later acts are outside the current origination workflow. Current
flood determination fee logic and FEMA reporting need separate review.

## What this step did

AR-16 version 3 requires original note amount before the small-loan exemption
can be established and preserves independently proven exemptions. It
calculates one loan-wide minimum from building and explicitly scoped contents
caps. G-05 and G-06 check each designated building and scoped contents, a
single combined amount and private policy review. The insurance completion
fingerprint tracks the new evidence. A methodless legacy contents scope or
policy is not inferred from a dollar amount.

The new seller or lessor assurance action binds the document, recipient,
request, building, current DL-27 trigger, sale or lease and attested dates.
It uses the while-owned flood-notice retention class. G-05 rechecks the
10-day target against the attested transaction date and requires that date to
match the proposed loan closing. Ordinary actual N-06 receipt remains a
separate, preferred path. Neither path establishes servicer or FEMA notice.

## Proposed change

Define evidence and a supported workflow for multiple separately scoped
contents categories and association-policy allocation. Decide how to verify
NFIP and insurable-value caps, the property and the pledge. Define staff
identity, source-document and retained assessment controls for private policy
acceptance. Add an independently scoped servicer identity notice workflow and
confirm the own-servicer reading. Support seller assurances for transactions
with different sale or lease and loan dates only when the actual transaction
and its timing can be established. Confirm these readings with counsel and
update the specification and public gist through the operator workflow.
