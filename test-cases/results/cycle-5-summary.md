# System test cycle 5 and credit structure checkpoint

2026-12-10. The [generated run](./cycle-5-run.md) records each actual result. The
[case catalog](../README.md) describes the five tests added after [cycle 4](./cycle-4-summary.md).

| Result | Count |
| --- | --- |
| Earlier tests through HTTP | 47 passed unchanged |
| New credit structure cases | 5 passed |
| Shared fictional HTTP run | 52 of 52 cases passed, 2,432 calls |
| Strict rule and acceptance identifiers | 153 of 153 done |
| Part I requirements | 194 built and 31 deferred, 225 total |
| Browser walks | 7 role aids and the sample passed |

The whole-loan checks use the ordinary API in one fictional database. They neither write directly
to the database nor submit notices or reporting files outside the product.

- **Guarantee.** The case demonstrates partial exposure, an ending date and preserved history. It
  does not assert that every other guarantee or federal exclusion is established.
- **Office and originator.** The case locks a new Q4 register and checks the serialized annual
  draft row at FIG position 95. Staff reassignment and a later originator profile edit cannot
  change that row. The file is a draft, not a submission or an external registry check.
- **Classification.** Booking adds exactly $425,000 to the farm bucket and total. A later change
  updates the live fact without changing the stored booking result. The separate demonstration
  report reconciles $315,000 farm and $186,000 unclassified to $501,000 in original booked
  principal. It does not measure today's exposure.
- **HVCRE.** The authorized June act follows the March booking and uses May observed cash flow.
  The test checks refusal, the evidence IDs and the original 150% result. The supported current
  100% result applies only to the documented ordinary corporate example. Separate controlled
  checks ensure an approved override can put the current classification in review without
  erasing the earlier reclassification or presenting its weight as current.
- **Rating.** The case uses grade 11 and two different limits in the real workflow. A separate
  controlled case tests grades 11 and 12 against the same ceiling of 11. Neither the nominal
  mapping nor an old numeric loss grade assigns the facility an actual classification or loss tier.
