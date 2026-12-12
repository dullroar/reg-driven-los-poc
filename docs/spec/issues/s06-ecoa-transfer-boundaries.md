---
id: s06-ecoa-transfer-boundaries
spec_ids: [AR-06, "055", "060", "061", "062", "063", DL-09, DL-09a, DL-10]
kind: unclear
status: deferred
---
## What the specification says

AR-06 selects the Regulation B notice regime. The notice rules require action or incompleteness notices, reasons, and joint-intent evidence. The institution requires a written notice with reasons for adverse decisions. It chose a combined counteroffer and adverse-action notice (OI-12).

## The problem

The workflow permits an incomplete file to return to intake or close after a cure window. It does not offer a decision to deny an incomplete file, so it does not model the separate 30-day clock after that adverse action. Section 1002.9(c)(1) applies its receipt clock to matters the applicant can complete. The model does not identify that distinction or informal oral requests. See [12 CFR 1002.9(a)(1)(ii) and (c)](https://www.consumerfinance.gov/rules-policy/regulations/1002/9/).

AR-06 uses borrower revenue without a separate fact for a start-up, individual applying for business credit, sole proprietorship, trade credit, or factoring. Official comment 9(a)(3)-1 distinguishes these. The institution must identify which routes it offers and how it will record them before relying on the result for such a case. The larger-business Regime C uses an institution parameter for reasonable time.

The system records an affirmation of joint intent. It does not decide whether an additional signature is improperly required, whether a state-law security instrument is necessary, or whether an age-based scoring system qualifies. It does not evaluate marital inquiries or prohibited-basis use. See [12 CFR 1002.7(d)](https://www.consumerfinance.gov/rules-policy/regulations/1002/7/) and [12 CFR 1002.6(b)](https://www.consumerfinance.gov/rules-policy/regulations/1002/6/). The institution must define source records and legal review for these duties. The primary-applicant decision and use of the documented notice recipient also need review for incomplete notices and third-party applications.

The product sends specific reasons in its written N-01. It does not implement a separate right-to-reasons disclosure path. The approved-application withdrawal option of section 1002.9(e), small-volume oral notification option, existing-account actions, and third-party application acceptance are not modeled as separate exceptions. This does not establish their absence from the institution's business.

## What this step did

A linked N-02 needs written delivery, identifiable missing items and the warning and period in its rendered content. A linked combined counteroffer notice needs a written N-01 tied to the decision and recipients with specific reasons and the required content. An unrelated decision ID cannot end that counteroffer's clock. Legacy unbound events remain historical assertions and do not prove their content. Current-template re-rendering is conservative: a valid historical template version that differs from the current one requires review. The notices do not establish that staff identified every missing item or selected the correct recipient.

The applicant cure window stays in the deadline table and drives the daily close. It no longer marks the creditor out of compliance merely because the applicant did not respond. The daily close rechecks linked notice proof and its stated response date, including pre-upgrade rows. Existing deficient DL-09a rows can remain in deadline views and the daily summary still counts an expired class M window among `missed_legal`; its aggregate count does not distinguish an applicant window from a creditor duty.

## Proposed change

Define the missing application, business, signature and evaluation facts and their evidence. Decide whether to support denial before completion and the exceptions above. Define how to verify historic notice versions and legacy events. Separate applicant windows in the daily summary without changing its arithmetic silently.

## Resolution

Deferred for institution and counsel review. The existing written notice floor and offer and closing gates remain in force. No exception is presumed from a missing fact.
