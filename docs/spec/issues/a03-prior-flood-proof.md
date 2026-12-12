---
id: a03-prior-flood-proof
spec_ids: [DL-26, DL-27, DL-28, DL-29]
kind: gap
status: deferred
---

## What the specification says

Section 7.2 requires a valid flood determination and notice when a denial is
reversed. It permits reuse only when the applicable conditions are met.

## The problem

The condition event can hold a note or document ID, but it does not identify
the credit request, property and transaction it proves. The flood record does
not separately verify the basis on the SFHDF and later applicable map changes.
The N-06 snapshot holds a property description, not a transaction identity.
The current record cannot establish all the conditions for prior-act reuse.

## What this step did (the working assumption, the more restrictive reading)

The prior occurrence stays in history. The new occurrence remains open for
review when the prior record cannot prove the current duty. A fresh act uses
the normal evidence path. The code does not treat a recent date, address or
plain event as proof of the missing facts.

## Proposed change to the specification

Define typed, scoped evidence for the original SFHDF and its basis, the
applicable map update check, the transaction and the lender, and for the
borrower notice and receipt. Define how staff verify reuse for each kind of
transaction. Review against 42 USC 4104b(e), the interagency SFHDF Q&A 4,
and 12 CFR 614.4955.

## Resolution

Deferred. The checked SFHDF note supports the stated reuse conditions, but the current record cannot prove them for each transaction. Keep the new occurrence open when scoped proof is missing. Counsel must confirm the separate notice and receipt evidence before a reuse workflow is specified.
