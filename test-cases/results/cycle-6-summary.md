# System test cycle 6 and consumer credit checkpoint

2026-12-10. The [generated run](./cycle-6-run.md) records the results of one fictional system test.
It passed all 56 cases with 2,600 API calls. The four new cases use the public HTTP API.

- **Regulation X coverage.** A documented purchase mortgage is covered. A documented agricultural operating loan is exempt. Counseling remains an independent duty.
- **Military Lending Act rate.** A covered borrower is refused a modeled offer above the 36 percent limit.
- **Military Lending Act dwelling exception.** A documented covered-member home loan meets the modeled dwelling-secured exception.

The evidence and notices are fictional. A preview is not a delivery. The tests do not contact a Department or bureau service, prove a statutory safe harbor, or submit a filing. The AT-55 timing oracle is a controlled rule test, not a verified external lookup. Initial escrow analysis and its statement remain deferred to step `t07-escrow-estimate`.
