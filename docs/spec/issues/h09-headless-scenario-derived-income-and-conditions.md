---
id: h09-headless-scenario-derived-income-and-conditions
spec_ids: ["AR-14", "097", "DL-03", "DL-26", "DL-34", "G-05"]
kind: improvement
status: applied
---
## What the specification says

AR-14 sets the flag "small" from the gross cash farm income of the primary obligors. The attribute `financial_statement.gross_cash_farm_income` is derived (class D) from the income lines.

Section 7 lists conditions before an act: for example the flood hazard determination (DL-26), the list of settlement providers (DL-03) and the lending limit check (DL-34). Gate G-05 blocks while a condition is open.

## The problem

The proof of the headless product (step h09) found two points that the specification does not name.

1. **No rule derives `gross_cash_farm_income`.** The specification says it is derived. It does not say which act or rule makes the value, or when. A client can not record it, because a derived attribute takes no keyed value. So AR-14 stays `indeterminate` for each application, and gate G-05 blocks on it.
2. **No act meets a condition.** The specification names the event that meets each condition, for example `flood_determination_completed`. It does not name the act of a person or a system that records the event. A client that has only the API can not meet DL-03, DL-26 or DL-34.

## What this step did (the working assumption, the more restrictive reading)

1. The test uses an override of the AR-14 determination. A second user approves it. The override says that the applicant has no farm income, so the flag "small" is true.
2. The step added the operation `deadlines.record_condition`. It records the plain event of a condition. It does not check that the act was done. It does not record the waiver of the waiting period (DL-R3).

## Proposed change to the specification

1. Say when and how the system derives `gross_cash_farm_income` from the income lines (the agricultural lines, with the ownership share of the party). Say what AR-14 does for a party that has no farm income.
2. For each condition, name the act that meets it, the role that does the act and the evidence that the act needs.

## Resolution

Applied. AR-14 (section 5) now says that the system derives `gross_cash_farm_income` from the income lines, and what happens with no value. Section 7.2 has a new reading: the plain event that a condition names meets it, recorded through `deadlines.record_condition`. Both are marked **[U]**.
