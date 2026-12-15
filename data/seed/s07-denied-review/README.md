# s07: denied application and credit review

A farmer asked for an operating loan of 400000.00. The institution denied it on 2027-04-01. The applicant
received the notice of action on 2027-04-05.

Acceptance tests: AT-16 and AT-17.

The seed holds the denied application, the denial decision and its historical EV-10. The acceptance test
records these later events:

- Event EV-11: the applicant receives the notice of action on 2027-04-05.
- The written review request arrives on 2027-05-05. It is timely. A request on 2027-05-06 is out of time: the
  institution logs it and creates no committee task.
- The committee meets on 2027-06-01. The meeting notice is due by 2027-05-17. The decision is due by
  2027-07-01.

A demonstration should record the receipt of the notice, then the review request, and show the deadlines.

The fictional planned closing date is 2027-03-15; it is not an actual consummation.
