---
id: f01-review-rules-consumer-risk-pricing-gate
spec_ids: [AR-18, DL-30, G-05]
kind: gap
status: applied
---
## Resolution

Applied (revision 2). Section 7.2 names the event that proves communication of the approval (the send of EV-11) and the DL-30 reading. Section 7.3 adds DL-30 to G-05. The code does not check DL-30 at the closing gate yet; the follow-up is in `g01-spec-revision-2-code-followups.md`.

Built later (step `d06-score-notices`): gate G-05 checks DL-30. The notices N-12 and N-13 exist, and their send records the DL-30 event. The preview and send operations give them to a client with no screen. See `d06-score-notices.md`.


## What the specification says

DL-30 puts the notice after communication of the approval and before consummation. Section 7.3 lists the mandatory duties at G-05 but omits DL-30.

## The problem

Section 7.2 does not say which event proves communication of the approval. The generic `risk_based_pricing_notice_sent` event can meet DL-30 before an approval notice is on file. The closing gate follows the list in G-05 and does not check DL-30.

## What this step did

The review recorded the gap. It did not treat a credit decision record as proof that the decision was communicated. The current condition is tracked but does not enforce the timing or stop consummation.

## Proposed change to the specification

Name the event and evidence that prove communication of the approval. Require the system to accept a DL-30 completion only after that communication. Add DL-30 to G-05 and specify how to handle more than one credit request on an application.
