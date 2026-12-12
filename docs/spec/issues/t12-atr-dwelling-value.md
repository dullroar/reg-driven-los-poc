---
id: t12-atr-dwelling-value
spec_ids: [AR-22, "038", G-03, G-05]
kind: unclear
status: deferred
---
## What the specification says

The creditor considers income or assets other than the value of the dwelling that secures the loan. See [12 CFR 1026.43(c)(2)(i)](https://www.consumerfinance.gov/rules-policy/regulations/1026/43/).

## The problem

A calculation component can identify its kind as assets, but a document reference does not establish whether the amount includes the securing dwelling value.

## What this step did

An income component may carry the optional boolean `securing_dwelling_value`. It means the component counts the value of the dwelling that secures this transaction as an asset. The ATR assessment rejects true or a malformed supplied value. Existing records without the field retain their documentary review. The field does not mean rental income from the dwelling.

## Proposed change

Decide whether the institution needs structured asset provenance for all components and how to verify it against source documents.

## Resolution

Deferred. Staff remain responsible for the source review when the field is absent.
