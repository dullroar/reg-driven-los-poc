---
id: c01-calc-apr-scope
spec_ids: ["050", "§ 1026.22"]
kind: gap
status: applied
---
## What the specification says

Requirement 050 says that the system derives the APR under Regulation Z (Appendix J).

## The problem

`los.calc.apr.apr` assumes one advance at the start and regular unit periods. The payments come at periods 1, 2, ... n. It does not cover:

- an odd first period (the first payment is not one full period after the advance);
- an odd last payment or irregular periods;
- several advances (for example, a construction loan).

## What this step did

The more restrictive reading: the function accepts only the regular case. A caller must not use it for the cases above.

## Proposed change

None to the specification text. A later code step must add the other cases before the product supports such loans.

## Resolution

Deferred. This is a limit of the code, not an error of the specification. A later calculation step must cover the irregular cases. Part III (the note after the table of OI-09 to OI-11) now says that the APR calculation covers regular periods only.

## Revision 4 specification resolution

The specification now requires the irregular and multiple-advance cases. The existing implementation limit remains until step `t05-apr-irregular` builds and verifies them.

## Dated APR implementation

The Appendix J equation accepts dated advance and payment positions. It uses a
linear factor for a fractional unit period. The pricing operation accepts an
`apr_schedule` record with a source, finance start date, gross and net advances,
payments, prepaid finance charges and the current rate, term and payment
frequency. The HTTP API sends the record as JSON text. Gross advances must equal principal. The sum of gross less net must
equal prepaid finance charges. The record must attest that all recorded finance
charges are prepaid; the current fee model does not separately identify payment
timing. Other fee arrangements need review. A changed input needs matching
schedule evidence.
The rate-set date is not the finance start date.

The dated pricing path supports repeated monthly or weekly unit periods when
the common period can be determined from the dates. It rejects an uncertain
unit, a payment before the last advance, a nonpositive flow, or a rate outside
its nonnegative bracket. These cases need review. It does not estimate
construction draws. The general accuracy function checks only the 1/8 and 1/4
point rules; mortgage-specific accuracy needs a separate assessment.

The student-loan example has two positive roots, about 32.04274468% and
922.11141229%. The explicit equation solver takes a bracket. The product path
requires all advance positions to precede all payment positions, so its
present-value ratio decreases and its bracketed root is unique. Appendix D
actuarial examples use the amounts stated for computation. The separate Volume I
table values are not verified by those checks.

The generic fact operation cannot write `apr_schedule`; the pricing operation
validates it. The current product cannot change a fee and replace its dated APR
schedule atomically. After dated evidence is recorded, it refuses an unclassified fee or a fee
change that changes the finance charge total. A classified non-finance fee can
be added or changed. This preserves the existing schedule and APR. A later workflow must support an atomic fee change and
repricing before these transactions can be edited.

A generic edit to a credit request can change its amount, term or frequency
without an atomic repricing. The stored APR and schedule describe the pricing
terms at their recorded inputs, not necessarily the later credit request. The
next pricing calculation checks those inputs and refuses stale evidence. A
later workflow must connect request amendments to repricing.
