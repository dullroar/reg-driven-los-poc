# The APR calculation covers regular periods only

Step: c01-calc. Specification: requirement 050, Regulation Z Appendix J.

## Gap

`los.calc.apr.apr` assumes one advance at the start and regular unit periods. The payments come at periods 1, 2, ... n.

It does not cover:

- an odd first period (the first payment is not one full period after the advance);
- an odd last payment or irregular periods;
- several advances (for example, a construction loan).

## Reading that was built

The more restrictive reading: the function accepts only the regular case. A caller must not use it for the cases above. A later step must add them before the product supports such loans.
