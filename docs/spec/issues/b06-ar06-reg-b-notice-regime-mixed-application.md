---
id: b06-ar06-reg-b-notice-regime-mixed-application
spec_ids: ["AR-06", "060", "061", "062", "063"]
kind: unclear
status: applied
---
## What the specification says

An application can hold more than one credit request. One request can be for consumer purposes. Another can be for agricultural or business purposes. Rule AR-06 gives one notice regime for the application.

## The problem

The specification does not say which regime governs a mixed application. It does not say what an application with no borrower party gives.

## What this step did

The most protective regime governs. If any credit request has AR-01 outcome `consumer`, the outcome is `regime_a`, and the rule does not test revenue. An application with no borrower party gives `indeterminate`: an empty revenue test must not give `regime_c`. For `regime_c`, each borrower party must have revenue over the breakpoint. Revenue at or below the breakpoint for one party gives `regime_b`. No lawyer reviewed this reading.

## Proposed change

Add the reading to AR-06 and mark it as an assumption that counsel must confirm.

## Resolution

Applied. AR-06 has a new paragraph with the reading, marked **[U]**: adopted for the proof of concept; counsel to confirm.
