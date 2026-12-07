# Review findings: data-controls

The batch did not return a draft. This review checked the catalog and codes, fact entry and history, parameter versions, monitoring access and report fields, interface controls, and retention clocks. It checked the report gate and the operations that the report screens call. Notice content and rule thresholds that do not belong to this area stay with their review steps.

### R1 The HMDA quarter can retain an excluded row

- Kind: code
- Specification: 080 and G-08, Part II sections 7.2 and 7.3. “Every final action in the quarter has a complete, validated register row or a documented exclusion”.
- Code: `src/los/reports/hmda.py`, `build_quarter` and `document_exclusion`. The build used `INSERT OR REPLACE` on reportable rows only. An exclusion did not remove a row.
- Problem: A request that stops being reportable, or has a documented exclusion, can still appear in the locked register.
- Test: Build a reportable row. Change AR-08 to excluded and verify that the gate blocks until a new build removes the row. Also document an exclusion for a built row and verify that the locked register does not contain it.
- Confidence: high

### R2 The HMDA report includes monitoring information outside its scope

- Kind: code
- Specification: 108 and 123, Part I section E and Part II section 3.8. HMDA uses “Applicant and co-applicant ethnicity, race, sex and age”. Marital status is “Reg B monitoring only”.
- Code: `src/los/reports/hmda.py`, `build_row` and the applicant selection. The report copied every field that `monitoring.read` returned and accepted almost every party role.
- Problem: The register can contain marital status and data from a party that is only an authorized signer.
- Test: Record marital status and sex for the applicant, and sex for an authorized signer. The report has the applicant's sex only.
- Confidence: high

### R3 An unresolved HPML result can pass HMDA row validation

- Kind: code
- Specification: DT-1 and G-08, Part II sections 3.9 and 7.3. “`indeterminate` is treated as the most restrictive outcome for gating.”
- Code: `src/los/reports/hmda.py`, `build_row` and `validate_row`. The expression `ar05 == HPML` gave false for an unresolved result and removed the need for a spread.
- Problem: The row validation treated an unresolved determination as a negative result.
- Test: Give a complete reportable row an indeterminate AR-05 result. The HPML value is not false and G-08 refuses the row.
- Confidence: high

### R4 A document can acquire the wrong application and disposal date

- Kind: code
- Specification: RR-1 and 082, Part II section 9. “A document that no event cites has no application and is kept”.
- Code: `src/los/retention.py`, `_application_of_document`. It used `evidence_document_ids LIKE ?`.
- Problem: SQL pattern characters in a document ID can match a different ID. The uncited document can then appear on a disposal report.
- Test: Cite only `DX1` and ask for a report that would include a cited document with ID `D_1`. Do not list `D_1`.
- Confidence: high

### R5 The large-business retention period uses the wrong event

- Kind: code
- Specification: RR-1 and 082, Part II section 9. The 60 days for business with revenue over $1 million run from “Notification of action taken”, and a written request must come “within that time”.
- Code: `data/reference/retention_rules.csv`, `ecoa_business_large`, used `notification`. In `src/los/retention.py`, `_large_business_date` tested only the end of the request window.
- Problem: A notice of incompleteness can start the 60 days. A request before the action notice can also extend the period.
- Test: Keep the record after only an incompleteness notice. After an action notice, keep it for 60 days if the only request predates that notice.
- Confidence: high

### R6 A general fact edit can set the recorded application action

- Kind: code
- Specification: WF-2, Part II section 6.1. Entry to an action state “sets `action_taken` exactly once”. Section 3.3 gives the action and its date the same trigger.
- Code: `src/los/operations/facts.py`, `record_facts`, and `src/los/services/facts.py`, `record_facts`. Both action fields were in the general write path.
- Problem: A user could set an action without a workflow transition or change an action after it was recorded.
- Test: A fact edit for either action field returns an error and does not change the stored value.
- Confidence: high

### R7 A compensating control can be used by its own approver

- Kind: code
- Specification: IC-2 and 200, Part II section 10 and Part I section F. “Incompatible duties are enforced by the system”.
- Code: `src/los/controls.py`, `check_duty_pair` and `has_compensating_control`. The check looked only at application and duty pair.
- Problem: A control approved earlier by another user can remain effective when that approver later performs both duties.
- Test: Record a control with a third approver. Have that approver do both duties. Refuse the second duty.
- Confidence: high

### R8 HMDA collateral lineage can point to another property

- Kind: code
- Specification: IC-4, Part II section 10. “Pick any register or YBS value: lineage resolves to source documents.”
- Code: `src/los/reports/lineage.py`, `_hmda_value`, used the first collateral link. `src/los/reports/hmda.py`, the link selection, preferred a Regulation C dwelling.
- Problem: The register and its lineage can select different properties.
- Test: Link non-dwelling collateral first and a qualifying dwelling second. The reported census tract and its lineage both come from the dwelling.
- Confidence: high

### R9 HMDA income lineage can point to an older statement

- Kind: code
- Specification: IC-4, Part II section 10. “Every attribute on a regulatory report traces to fact versions through a determination.”
- Code: `src/los/reports/lineage.py`, `_hmda_value`, chose the first income fact in statement ID order. `src/los/reports/hmda.py` selected by statement period, then added and rounded the amounts.
- Problem: The lineage can show an amount that did not feed the register and can omit other inputs to the total.
- Test: Put an older income statement after a later statement in ID order. The lineage uses the newer statement and gives the same rounded value as the report.
- Confidence: high

### R10 Determination lineage can use a later result at the same clock time

- Kind: code
- Specification: IC-4 and Part II section 3.9. The inputs are “The fact versions and parameter versions used”.
- Code: `src/los/reports/lineage.py`, `_build`, looked up prior results using only the evaluation timestamp as a bound.
- Problem: Two runs can share a timestamp, especially with the demonstration clock. Lineage can show an input written after the determination.
- Test: Store a new AR-03 result at the same time as AR-05 but after it. AR-05 lineage still points to the earlier AR-03 result.
- Confidence: high

### R11 Approving a new parameter can revive the expired version

- Kind: code
- Specification: IC-7 and Part II section 1. Parameters are “effective-dated and versioned”.
- Code: `src/los/params.py`, `approve_change`, always set the prior end date to the day before the new start.
- Problem: A chronology gap can disappear after approval, so a lookup can report an old value on a date outside its original term.
- Test: Approve a May version when the old version expired in March. There is no effective version in April.
- Confidence: high

### R12 A malformed interface record can leave the batch open

- Kind: code
- Specification: IC-5, Part II section 10. “Interfaces carry record counts and control totals; mismatches hold the batch.”
- Code: `src/los/reports/interfaces.py`, `_total` and `receive_batch`. Indexing a non-record can raise `TypeError` instead of putting the batch on hold.
- Problem: When an amount cannot be read, the receiver cannot match the control total. It must hold the batch.
- Test: Receive one malformed record in a one-record batch. Its status becomes held.
- Confidence: high

### R13 The ULI validator refuses a supported short loan ID

- Kind: code
- Specification: 105, Part I section E. “Universal Loan Identifier (ULI), or permitted alternative”.
- Code: `src/los/reports/hmda.py`, `uli` and `check_uli`. The builder uses 20 LEI characters, 1 to 23 loan ID characters and two check digits. The validator started at 25 characters.
- Problem: A correctly generated ULI with a one- or two-character loan ID cannot pass validation.
- Test: Build a ULI with a one-character loan ID and verify its check digits.
- Confidence: high

### R14 The catalog cannot represent a pre-printed waiver

- Kind: code
- Specification: DL-R3 and Part II section 4. “a waiver that is a pre-printed form is refused”.
- Code: `data/reference/code_sets.csv`, `document.document_type`, did not list `preprinted_waiver_form`.
- Problem: This is the open data work recorded in `c20-spec-revision-1-preprinted-waiver-code`. A validated fact cannot carry the type that the waiver check must refuse.
- Test: The catalog accepts that document type. The existing waiver test still refuses to waive the waiting period for that type.
- Confidence: high

### R15 The report lineage contract does not define the source of a filed copy

- Kind: specification
- Specification: IC-4, Part II section 10. “Every attribute on a regulatory report traces to fact versions through a determination.”
- Code: `src/los/reports/lineage.py`, `lineage_of_report_value`, looks up current facts for the open register. The same report has a locked copy in `hmda_register_row`. Part II section 3.13 gives YBS flags a different, snapshot-based contract.
- Problem: The specification does not say how to trace direct fact copies, configuration values, report calculations and locked report copies. Current facts do not prove which versions supplied a locked copy.
- Test: Lock a register, then change its source facts. Lineage of the locked copy must identify the original versions. A direct fact copy must not be presented as though a rule produced it.
- Confidence: high
