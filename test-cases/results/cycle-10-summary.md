# Cycle 10: audit transfer integration

The two cases use synthetic records and ordinary local HTTP operations. On 2026-12-12 the focused run passed both cases with 187 checks and 144 API calls. The independent full synthetic run passed 70 of 70 cases across 3,483 API calls; C10-01 had 153 checks and C10-02 had 34. The public `applications.list` operation returned 99 system applications, including 7 booked and 12 denied. A fresh joined demo preparation and list returned 29 applications.

- C10-01 runs the existing HPML booking workflow and checks that Regulation Z coverage and HPML classification coexist on the same request. The examiner comparison's pricing fact identity and recorded time agree with the independent determination-lineage endpoint. The scoped consummation event and loan fact identify the same instant. The separate locked HMDA comparison is not run because this case does not lock its Q2 register.
- C10-02 leaves the request's RESPA transaction basis unrecorded. The examiner names that exact missing fact and reports the unavailable consummation and locked-register comparisons as not run; no comparison is presented as a conflict.

These cases demonstrate bounded evidence, not a complete filing or a legal conclusion. The dedicated examiner API regressions separately exercise locked HMDA matches, conflicts, ambiguity and retained clock semantics. No external provider or filing is used.
