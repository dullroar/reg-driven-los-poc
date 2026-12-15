# D19 default calendar compatibility

The reference projection checks the matched lender configuration and LOS
projection for these fictional lender rows, each effective from 2027-03-03:

- `lender.d19.creditor_open_days` / `d19-creditor-open-days`: Monday through Friday.
- `lender.d19.holidays_closures` / `d19-holidays-closures`: exclude observed holidays and dated office closures.
- `lender.d19.precise_calendar_separate` / `d19-precise-calendar-separate`: keep precise business and calendar days separate.

It accepts only the supported single known row and checks the native default
calendar with a synthetic office-closure date and the released holiday reference.
The precise legal-holiday projection is checked separately. A changed, missing,
duplicate or inconsistent source or projection is rejected at projection time.
The normal calendar can still read a standalone reference folder without a
release. The test closure is not evidence of an institution's actual closure.

These are compatibility checks for the adopted default; they do not apply the
2027 adoption to earlier events, establish legal authority for a date, establish
actual closures, or decide corrected-disclosure lineage or automatic reset.
The other D19 settings and the strict inventory retain their separate holds.
