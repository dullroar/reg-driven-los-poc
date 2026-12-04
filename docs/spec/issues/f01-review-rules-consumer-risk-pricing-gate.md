---
id: f01-review-rules-consumer-risk-pricing-gate
spec_ids: [AR-18, DL-30, G-05]
kind: gap
status: open
---

## What the specification says

DL-30 puts the notice after communication of the approval and before consummation. Section 7.3 lists the mandatory duties at G-05 but omits DL-30.

## The problem

Section 7.2 does not say which event proves communication of the approval. The generic `risk_based_pricing_notice_sent` event can meet DL-30 before an approval notice is on file. The closing gate follows the list in G-05 and does not check DL-30.

## What this step did

The review recorded the gap. It did not treat a credit decision record as proof that the decision was communicated. The current condition is tracked but does not enforce the timing or stop consummation.

## Proposed change to the specification

Name the event and evidence that prove communication of the approval. Require the system to accept a DL-30 completion only after that communication. Add DL-30 to G-05 and specify how to handle more than one credit request on an application.
