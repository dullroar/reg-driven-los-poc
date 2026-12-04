# s04: young, beginning and small (YBS) family

A young farmer and a parent both sign the note with primary liability. They ask for 120000.00 for equipment.
A third family member guarantees the loan. The expected closing date is 2027-06-14.

Acceptance tests: AT-10 and AT-11.

- The gross cash farm income of the two primary obligors is 200000.00 and 160000.00. The total is 360000.00,
  which is not under 350000.00, so `small` is false. The guarantor has 900000.00. A guarantor never counts.
- One signer is born on 1991-06-15. On 2027-06-14 the age is 35, so `young` is true. AR-14 gives `ybs`.
- On 2027-06-15 the age is 36 and `young` is false. The acceptance test changes `expected_closing_date`
  and runs the rules again. AR-14 then gives `not_ybs`.

A demonstration should open the details of AR-14: the three flags and the income total.
