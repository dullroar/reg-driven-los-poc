# V01 reconciliation in progress

2026-12-12. The revision 3 item numbers refer to the follow-up issue named in the plan. The expected results below come from that issue and the revision 4 specification. A case reference identifies only the stated result. It does not prove every branch of the item.

| Item | Independent HTTP evidence or remaining work |
| --- | --- |
| 1 | DC-D10 proves a second building opens a separate DL-26 duty and the first act cannot meet it. Add a case for the AR-18 change of notice type and an earlier send. |
| 2 | DC-F03 expects separate DL-30 duties for two credit requests. |
| 3 | DC-F03 expects one duty per consumer and request and checks individual score content. Add the permitted same-address score-free route. |
| 4 | Add a case for the no-score section 1022.74(f) notice and its qualifications. |
| 5 | N-12 and N-13 trace markers are a static trace result. Add HTTP results for both notice routes; DC-F03 covers N-13 with scores. |
| 6 | RC-05 checks specific denial reasons. Add independent expected FIG codes and sample wording for the adopted key factors. |
| 7 | DC-D09 checks the staff author of the narrative and its retention on the decision. Add the replacement-by-decider branch. |
| 8 | DC-D09 checks the application and consumer on the report receipt event and excludes score and tax ID from the payload. |
| 9 | CB-03 checks FIG position 95. Add independent applicant-role and institution transmittal assertions. |
| 10 | Add a case with a named used report and a different party's flagged report, then check AR-17 and the notice. |
| 11 | DC-F06 checks missing party and request. Add the request-without-party branch if the public interface can construct it. |
| 12 | CB-03 checks that the annual file remains draft and checks position 95. Add independent position and code assertions for the remaining changed FIG results. Do not claim full FIG validation. |
| 13 | DC-R13 checks separate refusal authority, retained reason, reviewer and time, unchanged outcome and refusal of later approval. |
| 14 | Add explicit HTTP assertions for the default prompt target, the on-time and missed statuses, due date and reason. |
| 15 | Add HTTP assertions for DL-25, DL-30 and the AR-18 task after the qualifying notice and for reversal. DC-D07 separately checks future flood duties. |
| 16 | DC-F08 compares two roles' reasons and citations. Add HTTP checks of representative official links; the separate browser tour does not cover every citation. |
| 17 | Add an HTTP case for the section 609(g) timing route and the separate ordinary pricing-notice timing. |
| 18 | Add explicit DL-24 and DL-25 assertions after denial and withdrawal. |
| 19 | DC-F04 expects borrower rights to remain applicable when AR-09 is not required and checks the missed notice and actual-receipt clock. |

The eight review findings and owner decisions also need a result-by-result reconciliation against the specification. Existing cases DC-F01 through DC-F08, DC-D02 through DC-D10, CB-02 through CB-06, CC-01 through CC-04 and CT-01 through CT-05 are starting points, not proof that every changed result is covered.

Two public-interface limits are already reproduced by cycle 4 and remain material. DC-F02 receives HTTP 422 when it attempts a later appraisal completion and confirms that no new EV-08 exists. Thus it cannot create a genuine later clerical revision to test that positive result over HTTP. DC-F07 records external annual filing evidence but has no public reporting-year trigger to create the DL-32 occurrence. See the linked issue records in the cycle 4 summary. Do not treat controlled tests as independent HTTP evidence for these paths.
