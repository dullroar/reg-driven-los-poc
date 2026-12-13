---
id: audit-hmda-transfer-boundaries
spec_ids: ["AR-08", "G-08", "080", "108", "109", "127"]
kind: gap
status: open
---

## What the specification says

AR-08 decides HMDA reportability and its result contributes to monitoring
information collection. G-08 checks final actions and locks one quarter. The
annual FIG file is a draft until its applicable validation is complete.

## The problem

AR-08 excludes a fiduciary transaction without distinguishing an application
from an origination. The source audit identifies two plausible readings for a
non-originated application. A state and county can conflict even if each is
syntactically valid. A missing reverse-mortgage fact cannot establish the
applicable rate-spread treatment. The FIG permits negative annual income, in
thousands of dollars, but the result must still be a valid integer.

## What this step did

G-08 holds a consistent non-originated fiduciary exclusion for review. A
consistent originated action needs a request-linked system-derived loan
consummation time matching an EV-16 event. When that event identifies requests,
the request must be in its scope. Another AR-08 exclusion remains independent.
Compliance may use the existing documented exclusion workflow to resolve the
hold. That free-text record is not an independently verified legal conclusion;
a reviewer could repeat the disputed fiduciary claim. Locked snapshots and
past filings are not rewritten. Intake AR-08 and independent Regulation B
monitoring remain unchanged. Counsel and the institution must decide the
prospective collection and non-originated exclusion reading.

The export retains the selected collateral's five-digit county fact and its
lineage. A partial `V716-prefix` check compares the state against the first two
county digits using the pinned Census 2020 state codes. The 2027 FIG's complete
V716 remains not run: this table does not prove that the county exists, that
an address lies within it, or that a location is within an institution's MSA.
When the state table is absent the partial check also remains not run. The
Census state table and outlying-area codes are dated 2020; update and review
their applicability for a filing year before treating them as current.

A missing reverse flag remains unknown. For an originated or approved record,
a numeric rate spread is withheld until reverse status is known unless an
independent condition establishes `NA`. A locked row keeps its stored fact and
lineage. FIG edit V654 accepts signed integer income or `NA` and requires `NA`
when affordable multifamily units are numeric. This is format review, not a
substitute for evidence that `NA` applies.

## Proposed change

Counsel must decide the fiduciary application and intake collection questions,
and the institution should improve the documented exclusion review record.
Use an authoritative filing-year county/geocoding dataset before implementing
all of V716 or deciding address, tract and MSA consistency. Confirm any
unmodeled conditional `NA` cases from the official interpretation and the
filing-year guide. Appendix B collection is not established solely by a
formatted FIG cell. Continue separate Regulation B monitoring tests.

Sources: [2026 FIG income and V654](https://ffiec.cfpb.gov/documentation/fig/2026/overview),
[2027 FIG V716](https://ffiec.cfpb.gov/documentation/fig/2027/overview),
[CFPB Regulation C interpretations](https://www.consumerfinance.gov/rules-policy/regulations/1003/interp-3/),
and [Appendix B](https://www.consumerfinance.gov/rules-policy/regulations/1003/b/).
The pinned state-prefix table transcribes the [2020 Census state codes](https://www2.census.gov/geo/docs/reference/codes2020/national_state2020.txt)
and the compact-associated-state entries from the [Census ANSI reference](https://www.census.gov/library/reference/code-lists/ansi.html).
