---
id: d06-score-notices
spec_ids: [AR-18, DL-30, G-05]
kind: gap
status: deferred
---
## What the specification says

AR-18 gives a risk-based pricing notice, or the credit score disclosure exception. DL-30 sets the time of both. Section 8 lists the notices N-01 to N-11.

## The problem

1. Section 8 has no ID and no content list for the two notices.
2. Section 1022.74(d)(3) lets the credit score disclosure go out with the notice of section 609(g) of the FCRA, at or before consummation. That can be before the approval. DL-30 counts an event only after the approval is communicated.
3. One DL-30 event meets each DL-30 row of an application. Section 7.2 says that each credit request has its own row, but not that each one needs its own notice.
4. The specification does not say what to do for two or more consumers, for a report with no score, or for a change of the pricing after the notice.
5. The plain event `risk_based_pricing_notice_sent` can still be recorded with no notice in the system.
6. The text of section 609(g) is not in the reference files of this plan. The text of that part of N-13 is not verified. **[U]**
7. Section 1022.74(d)(1)(ii)(E) needs the distribution of scores. The credit bureau is fictional, so no real distribution exists.

## What this step did (the working assumption, the more restrictive reading)

- It used the IDs `N-12` (risk-based pricing notice) and `N-13` (credit score disclosure). `scripts/trace.py` accepts them.
- It kept the DL-30 rule: a notice that goes out before the approval is communicated does not count.
- It built a notice only when AR-18 has the matching outcome and the pricing terms name a report and a score. A report with no score gets no notice. The notice of section 1022.74(f) is not built.
- The notice prints the score of the pricing report, with the name of that person. It does not make a separate notice for each consumer.
- The system sends each notice only to the person whose score it prints. It sends no copy to another applicant, because the notice holds the score of one person. N-R2 permits a copy but does not demand it. This is different from the other notices, which go to the designated recipient.
- Thus a second consumer gets no notice from the system, and one send still meets DL-30. A user must give that notice in another way. G-05 does not check it.
- N-12 may be oral (12 CFR 1022.73(b)(1)). N-13 may not.
- The operations name no credit request. For an application with two or more credit requests, they refuse both notices.
- It kept the plain event as evidence of a notice that went out in another way.
- The bar graph of N-13 uses invented shares, which are constants in the code.
- Both notices use the retention class `ecoa_notice`.

## Proposed change to the specification

Add N-12 and N-13 to section 8, with the content of sections 1022.73(a) and 1022.74(d)(1)(ii). Say that DL-30 needs one notice for each credit request and each consumer. Say how a new pricing changes a met DL-30. Say if the score disclosure may count before the approval. Say if a plain event with no stored notice may meet DL-30.

## Resolution

Deferred: owner to decide. Revision 3 added the content of the two notices to section 8, with no new ID, because no code or test carries a marker for N-12 or N-13. It says that each consumer must get a notice (to check against § 1022.75(c)). The plain event stays accepted, as the reading "Act that meets a condition" of section 7.2 says. Code follow-ups: `s01-spec-revision-3-code-followups`, items 2 to 5.

Question: does a credit score disclosure that goes out before the approval is communicated meet DL-30? Section 1022.74(d)(3) permits that time; DL-30 does not count it. Options: (a) keep the present rule, and the lender sends the disclosure again after the approval; (b) give the score disclosure its own timing from section 1022.74(d)(3).
