# s05: lending limit with a related entity

Borrower A has 20000000.00 of existing exposure. A owns 0.30 of the voting stock of entity B. B has
7500000.00 of existing exposure. The control condition is met: an employee of A is the chief financial officer
of B. A asks for a new commitment of 3000000.00.

Acceptance tests: AT-12 and AT-13.

- The loans of B are attributed to A. The total with attributed loans is 27500000.00. With the new commitment
  it is 30500000.00.
- The limit is 15 percent of the lending limit base of 200000000.00, which is 30000000.00. AR-15 gives
  `over_limit`. A commitment of 2500000.00 gives `within_limit`.
- The parameter `lending_limit_base` is 200000000.00 in `data/reference/parameters/base.csv`, so the scenario
  needs no parameter change. If the base is changed, the acceptance test sets it again through the parameter
  change service on the test database. It does not change the reference file.

A demonstration should open the details of AR-15: the attributed party, the total and the limit. Then change the
requested amount to 2500000.00.

The fictional planned closing date is 2027-03-15; it is not an actual consummation.
