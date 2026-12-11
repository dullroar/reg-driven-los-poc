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
