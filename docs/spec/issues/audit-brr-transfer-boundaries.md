---
id: audit-brr-transfer-boundaries
spec_ids: ["079", "DL-18", "DL-20", "DL-21", "DL-22", "DL-23", "DL-24", "DL-25", "N-04", "N-05", "N-09"]
kind: gap
status: open
---

## What the specification says

Section 7.2 sets DL-25 when the institution offers more than one rate.
N-05 gives notice of the rate review right. DL-20 through DL-23 and 079
cover committee review. N-04 includes the stock risk statement.

## The problem

The sibling audit decisions read [12 CFR part 617](https://www.govinfo.gov/content/pkg/CFR-2025-title12-vol7/xhtml/CFR-2025-title12-vol7-part617.html)
and [69 FR 16455](https://www.govinfo.gov/content/pkg/FR-2004-03-30/pdf/04-6968.pdf)
as limiting the subpart C disclosure to loans not subject to TILA. They also
apply the single-loan recipient rule to N-05. The LOS applies DL-25 by
institution rate policy, without a TILA test. N-05 uses the general notice
recipient and send event. A bare event with no delivery method can meet the closing condition; it does
not independently establish a written notice, correct party or loan, or content.
An explicitly oral event no longer meets the live condition. On synchronization, a pre-closing DL-25 row marked met by an explicit
oral event is reopened. After consummation, the stored terminal row is kept;
its historical completion must be reviewed separately.
The existing owner decision in `e01-regime-status` assigns DL-25 its own
trigger. Counsel and the owner must decide the scope and recipient reading
before that decision changes.

The N-04 template states that required stock is at risk even when no new
purchase is listed. It does not establish whether the borrower holds prior
stock or participation certificates, and calls the risk statement required
stock. The sibling decision includes existing holdings and asks counsel to
confirm. The current data path does not establish that coverage.

Committee review records the request, schedule, evaluator list and decision.
It does not prove that a meeting took place, that the applicant could appear,
that requested evaluations were provided and considered, or that each listed
person was independent and approved. It permits a decision without a recorded
schedule. A recorded schedule from the current review cannot follow the
recorded decision, but a schedule alone is not proof of a meeting.

The LOS does not model a borrower-rights waiver, a secondary-market
sale or its designation, or later servicing and distressed-loan rights. Do not
infer a valid waiver or a loan-sale exclusion from the absence of such records.
The source paragraph (b) and (c) waiver rules are distinct. The source does not
require a counsel statement for a waiver under paragraph (b); paragraph (c)
has its own requirements. The loan-sale consent condition and the ban on a
loan conditioned on consent also need an explicit path if that product is added.

## What this step did

The missing rate-policy parameter now holds DL-25 open. N-05 rejects oral
sends, and the live condition ignores recorded oral sends. A recorded future
meeting in the current review stops an earlier committee decision. These
checks do not resolve the evidence and scope limits above.

## Proposed change

Decide the TILA and recipient scope for N-05 and the written evidence needed
at DL-25. Decide how to record stock holdings and the N-04 risk statement.
Define evidence and operational entry points for committee appearance,
independence, receipt and use of evaluations, and an actual meeting. Confirm
the source readings with counsel. Keep unknown facts distinct from violations,
and keep the current actual-receipt and decision-reversal controls.
