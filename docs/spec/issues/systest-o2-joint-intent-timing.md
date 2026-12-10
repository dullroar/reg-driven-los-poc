---
id: systest-o2-joint-intent-timing
spec_ids: [G-03, G-05, "055"]
kind: gap
status: applied
---
## What the specification says

Requirement 055 asks for joint intent at application, and for signing authority before execution. The attribute `joint_intent_evidence` records how and when the applicants stated the intent, signed or recorded at application. In section 7.3, G-05 (consummation) needs joint-intent evidence on file. G-03 (credit decision) does not name it.

## The problem

Regulation B (12 CFR 1002.7(d)(1)) needs the evidence of joint intent at the time of application. The only gate that checks it is G-05. A loan can get a credit decision with two applicants and no evidence. A user can then add the evidence late, just before closing. The specification does not say which gate must check it first. It also does not say if evidence that is dated after the application is acceptable.

## What this step did (the working assumption, the more restrictive reading)

The code is not changed. G-05 blocks when an application has two or more applicants and `joint_intent_evidence` is empty. G-03 does not check it. This step built no new reading, because a new check changes the gate conditions of the specification.

## Proposed change to the specification

Add the evidence of joint intent to the conditions of G-03 that apply to a decision to offer credit. Keep the check of G-05. Do not apply it to a denial, so that the denial and its notice are not blocked. State what date the evidence must have.

## Resolution

Applied in revision 4 under owner decision D-3 and implemented in `a08-joint-intent`. G-03 requires joint intent before an offer if two or more distinct applicants are on file. It does not hold a denial or its notice. G-05 makes its own check.

The modeled record identifies the applicants who affirmed joint intent, the method, the original evidence date and the document or record reference. The product compares the evidence date to the institution's local application date. Staff can record genuine application-day evidence later. A signature on a note or a joint financial statement does not show joint intent. See [official comment 7(d)(1)-3](https://www.consumerfinance.gov/rules-policy/regulations/1002/7/#7-d-1-Interp-3).

Only an approved two-person override of a current finding of later intent can clear the demo offer condition. It does not verify the legal fact, give a green Reg B mark, or clear closing. A change in the evidence, applicant roster or application date cannot inherit an earlier approval. An offer that relies on the exception records the exact override ID in EV-10.
