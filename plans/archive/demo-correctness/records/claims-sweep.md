# Claims sweep

Date: 2026-12-09. Ran `python3 scripts/trace.py matrix`. The matrix lists catalog-only Part I claims below. The requirement text is the complete Part I title and timing. A catalog entry can be sufficient for a data requirement but not for an act or determination. The dispositions assess the full requirement, not a keyword. Requirement 177 is included separately for D-1.

| ID | Part I requirement and timing | Matrix evidence | Disposition |
|---|---|---|---|
| 077 | Closing-cost tolerance calculations; at closing and during applicable cure period | `data/reference/attributes.csv` | Not built; scheduled `t04-tolerance`. Deferred row records the exception; matrix still prints done because it gives catalog evidence precedence. Do not treat that output as proof until t04 removes the deferral. |
| 152 | Standard Flood Hazard Determination Form; before covered transaction | `data/reference/attributes.csv` | Data requirement: catalog records `sfhdf_document_id`; no separate calculation is asserted by this title. DL-26 is a distinct duty. |
| 162 | Private flood insurance acceptance determination; before closing | `data/reference/attributes.csv` | Not built: catalog stores `private_policy_basis` but does not determine acceptance. Deferred. |
| 165 | Flood determination and insurance monitoring arrangements; origination | `data/reference/attributes.csv` | Data requirement: catalog records vendor, date and life-of-loan tracking. This title does not assert an automated monitoring service. |
| 168 | Address discrepancy detection and resolution; during applicable credit report processing | `data/reference/attributes.csv` | Not built: catalog stores notice and resolution but no detection or resolution process. Deferred. |
| 207 | Interest accrual basis and calculation parameters; at booking | `data/reference/attributes.csv` | Data requirement: `src/los/workflow/decision.py` and `src/los/workflow/terms.py` record accrual basis and terms. The title requires parameters, not an interest calculation. |
| 177 | Taxpayer identification number; applicable documentation deadline | `data/reference/attributes.csv` | D-1: encryption and full display security review not built; existing deferred row records the owner decision. Facts display masks values; plain-text storage remains. |
