---
id: rdd-hpml-applicable-limit
spec_ids: [AR-05, DL-15]
kind: unclear
status: open
---

## What the specification says

AR-05 identifies higher-priced mortgage loans. DL-15 tracks the appraisal notice.
See [12 CFR 1026.35](https://www.consumerfinance.gov/rules-policy/regulations/1026/35/).

## The problem

The national baseline is not necessarily the applicable limit for a property.
The current LOS does not establish the applicable area and product limit. It can
select the wrong spread threshold when the principal is above the baseline but
not above a higher applicable limit. The notice may also have a later
determination trigger. The existing early trigger does not prove that later
trigger. Counsel must confirm the applicable reading and historical dates.

## What this step did

The pinned synthetic comparison is recorded for later verification. For 2026,
a $900,000 principal and 2.000 point spread selected 2.500 and `not_hpml` in
the LOS with a provisional baseline. For 2027, a $400,000 principal and 2.000
point spread selected 1.500 and `hpml` locally. In both comparisons,
Compliance held for a missing applicable limit. These local results do not
establish the applicable limit or resolve the legal question.

## Proposed change

Step 06 must preserve the current holds and the existing boundary tests. It
must use dated, sourced product and area limits and retain the selected row and
rate-set date. It must record a later determination event and its evidence
before using that event for DL-15. A missing, ambiguous or out-of-window limit
must remain review required. Preserve the distinct consummation-year appraisal
exemption selector. Do not infer a legal finding from an operational hold.
