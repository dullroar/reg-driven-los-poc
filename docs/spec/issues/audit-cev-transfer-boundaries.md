---
id: audit-cev-transfer-boundaries
spec_ids: ["016", "046", "053", AR-13, G-03]
kind: gap
status: open
---

## What the specification says

AR-13 selects an evaluation type for each collateral link. Requirement 053
requires evaluator qualification and independence. The valuation record has
an effective date, value basis and credential. Section 3.5 requires an
independence attestation at completion.

## The problem

The caution flag alone does not record the five-factor assessment without the
subject real estate or the actual basis for the credit decision. A credential
alone does not prove competence for the assignment. A completion may omit the
value date or value basis. A later credit decision can name the evaluator after
completion; the present service check does not recheck that later decision.
The current evaluator user-to-party link can identify a documented decider, but
it does not prove independence when a user has no linked party.

## What this step did

For a claimed caution exception, AR-13 reads the assessment on the collateral
link. It requires a nonempty reference and affirmative conclusions on the
five-factor assessment without that property and the actual other support.
A missing assessment leaves the ordinary appraisal requirement in place and
names the missing fact. A recorded negative does not establish the exception.
The reference is a staff-entered reference; this step does not authenticate
its document or evaluate the five credit factors. The separate statutory lien
exception is not inferred from the caution claim. This is an operational
assessment, not proof that a regulation was violated.

The service refuses completion when a recorded decision on a linked application
names a user whose linked party is the evaluator. It keeps the existing more
restrictive independence rule for all property classes. It does not prove the
identity of users without a linked party, or prevent a later decision by that
party. The separate control at the decision path needs review.

The service still accepts a credential without assignment-specific competence
evidence, and can complete without a value date or value basis. The effective
value date is not the report or completion date. These omissions need an
institution decision about evidence and workflow. They are not a conclusion
that an existing valuation lacks competence or a date in its underlying report.
The product does not inspect the report or verify licenses, USPAP compliance,
market value, FCA-required appraisals, or the statutory loan-to-value limit.

The business-loan claim accepts a documented FCA borrower category even
when AR-01 says consumer. The sibling decision excludes consumer-purpose
credit from that exception. AR-01 is a Regulation Z classification; its
relationship to the FCA business-loan decision needs counsel and institution
review. The existing LOS decision in `systest-o4-consumer-repayment-source`
does not infer the FCA category from Regulation Z purpose alone.

The gate continues to accept legacy valuations with no recorded kind. An
explicit non-appraisal kind cannot meet an appraisal-required determination.
The absent-kind case remains an evidence limit for the owner to resolve.

## Proposed change

[12 CFR 614.4240(a), (b), (w), 614.4250(a), 614.4255, 614.4260(c),
and 614.4267(b)](https://www.govinfo.gov/content/pkg/CFR-2025-title12-vol7/xhtml/CFR-2025-title12-vol7.html)
state the caution definition, evaluation content, independence and competence
requirements. Counsel and the institution must decide the evidence and review
for competence, valuation content and the later-decision conflict. They must
also decide whether to require an identified appraisal kind for older records.
The 2025 CFR is a dated source; verify the law for the transaction date.
