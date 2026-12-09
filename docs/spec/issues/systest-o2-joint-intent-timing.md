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

Applied in revision 4 under owner decision D-3. The specification records the policy and the distinct source predicates. Implementation and tests follow in the named product step. See `plans/demo-correctness/records/a01-source-audit.md` for qualifications and counsel questions.
