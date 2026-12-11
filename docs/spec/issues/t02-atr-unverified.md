---
id: t02-atr-unverified
spec_ids: [AR-22, AR-05, "038"]
kind: unclear
status: deferred
---
## What the specification says

AR-22 specifies ATR, portfolio QM, its annual points-and-fees parameters and the small-creditor asset test. AR-05 reads a supported QM result.

## The problem

The event that selects the points-and-fees year and the 2027 small-creditor asset threshold remain unverified. The HMDA filing code and format for DTI were not checked. The reference note infers the distinction between general ATR employment and credit history and the portfolio QM factors. The product does not model all agency or ATR-exempt QM criteria for the appraisal exemption.

## What this step did (the working assumption, the more restrictive reading)

Mark these boundaries **[U]**. Require review for unresolved year selection, a missing asset threshold, and unmodeled exemption criteria. Do not infer a QM appraisal exemption from ATR exemption. Apply the general ATR factors when covered.

## Proposed change to the specification

Have counsel verify the annual selection event, current asset threshold, filing format and the portfolio factor reading. Verify other QM criteria before automating their appraisal exemption.

## Resolution

Deferred to owner and counsel review. Later implementation must preserve review for unsupported criteria and must not invent a threshold or filing value.
