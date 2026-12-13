# Territory transfer record

The source is sibling commit `04769ee018c048758029502b0461c92fd1ddcf46`,
`plans/regaudit/reference/audits/terr.md` and the approved `regaudit-terr`
plan and specification. The 2025 GovInfo text of 12 CFR 614.4070(a)–(d)
provides the source for the loan duties. Section 616.6200 addresses leases.
The source owner chose an open condition before the loan is made and a separate
lease classification. The LOS has no lease or purchase origination route, so
this transfer records those boundaries rather than adding a transaction type.
No source finding was waived.

- **TERR-F01 — fixed for missing evidence.** AR-12 reports a file indicator,
  not a breach. G-03 retains its offer stop. The report marks the AR-12 file
  stop and the G-05 scoped review as attention before and after consummation.
  `test_territory_missing_file_evidence_is_review_before_and_after_closing`
  covers both. EV-16 is actual consummation, not a universal proved loan-made
  date; the open issue records that boundary and the need to establish a breach.
- **TERR-F02 — outside LOS.** No lease workflow exists. The issue names
  12 CFR 616.6200 and the source's separate lease treatment.
- **TERR-F03 — covered by scope.** AR-12 selects one notice or concurrence
  branch and does not report the other as missing. `test_a_concurrence_date_is_not_the_record_for_a_notice`
  and `test_a_notice_date_is_not_the_record_for_a_concurrence` cover the distinction.
- **TERR-F04 — fixed at closing.** A linked, documented review names the
  financed counties and each identified institution. N-11 recipient rows or
  individual concurrence timestamps must support the applicable branch. See
  the G-05 regression tests and `audit-terr-scope-and-timing` for the universe
  discovery limit.
- **TERR-F05 — fixed for future aggregate dates.** A future date is not a
  completed file indicator. `test_future_territory_date_is_not_a_completed_file_record`
  tests each branch. The generic aggregate date remains distinct from the scoped
  review. Planned closing does not prove that a loan was made.
- **TERR-F06 — institution control and open reading.** The notice must be
  shown before closing as a conservative operating control. Section 614.4070(b)
  does not supply that deadline. The issue records the counsel question.
- **TERR-F07 — outside LOS.** The LOS does not purchase loans. The issue names
  the separate FDIC purchase notice and additional financing boundary.
- **TERR-F08 — source wording scope.** The sibling catalog and narrator are not
  LOS components. AR-12 and G-05 use the applicable notice or concurrence and
  the issue records the bank and/or association policy question.
- **TERR-F09 — fixed for the LOS file gap.** The G-05 blocker requests scoped
  review, rather than claiming a missing fact is a proved legal breach. A known
  adverse historical act needs further legal timing evidence, recorded in the issue.
- **TERR-F10 — open evidence boundary.** The LOS cannot prove that no similar
  lender exists. An empty set does not clear the hold. The issue records the
  institution finding and its support as an owner and counsel question.
- **TERR-F11 — tests added.** Rule future dates, generic stop, scoped concurrence,
  changed product, board conditions, two N-11 recipients and report milestones
  have regressions. The generic stop alone passed G-05 at baseline.
- **TERR-F12 — LOS mapping.** The existing regime status decision governs the
  mark. A territory file or scope gap is attention, not a proved violation;
  other milestone controls retain their existing marks.
- **TERR-F13 — open readings.** The issue records similar credit, the complete
  institution set, the more restrictive partial concurrence and financed
  operations readings, policy authority and scope. The direct-lender LOS does
  not decide title III or part 619 definitions.

`territory_review` is recorded by the generic application fact service, with a
supporting document linked to the same application. A compliance user who records
it identifies the single request, borrower, form, product, counties, institutions,
review timestamp and each concurrence timestamp. Wholly outside reviews also
record the no-significant-shift, designation and monitoring conclusions. For notice,
each linked institution needs an N-11 whose retained content matches the current
single request. A different request, changed content, missing recipient, missing
review or incomplete evidence holds G-05. Discovery, multi-request reviews,
empty institution sets and portfolio monitoring remain explicit issue boundaries.
The scoped concurrence regression writes it through the `facts.record` operation.
It exercises proposed backdated instants before and after the review, an equal
occurrence time, and an actual EV-16. The notice regression sends N-11 through
the existing service and holds when a later identified institution has no send.
The stale-legacy regression rechecks a persisted v1 in-territory result.

AR-12 is version 2 because a future date no longer reports a completed file.
Prior determinations remain in history. G-05 rechecks a persisted application
classification against the current facts, including older AR-12 versions. The
original G-03 board-policy completion oracle remains in place.

The fresh-database synthetic HTTP checkpoint on accepted revision `c4a480c6`
passed all 68 cases with 3,341 API calls on 2026-12-12. It ran offline on a
loopback server outside the sandbox.

The full suite on the same revision passed lint and format checks, 26 catalog
tests, 5,165 other tests and 23 subtests. It ran offline outside the sandbox.
