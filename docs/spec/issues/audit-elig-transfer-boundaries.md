---
id: audit-elig-transfer-boundaries
spec_ids: ["AR-10", "AR-11", "G-03", "G-05", "083", "085", "088", "089"]
kind: gap
status: open
---

## What the specification says

AR-10 lists eligibility classes and the processing or marketing paths of
12 CFR 613.3010(a). AR-11 lists farmer credit scope and G-03 requires a
resolved result. The specification does not define evidence for each path or
the legal entity file duties at the time a loan is made.

## The problem

[12 CFR 613.3010](https://www.govinfo.gov/content/pkg/CFR-2025-title12-vol7/xhtml/CFR-2025-title12-vol7-part613.html)
requires regular throughput and sets separate conditions for each path.
A producer may finance a processing operation only under an applicable path.
The source audit interprets this condition for each financing purpose and
asks counsel to confirm. It also reads paragraph (d) as a policy obligation
for each legal entity, including an entity that is a producer. The duty to
document applies at or before the loan is made; an absent document before
that time is not itself a proved violation.

The LOS records a principal borrower, not a full eligibility determination for
each borrowing legal entity. It has no filed plan and intent, institution
policy version, or loan-making-time evidence for processing entities. The new
path-5 assessment is an underwriter record with identifiers and conclusions;
the rule does not authenticate the reference, connect the named eligible
borrower and operation to independent source records, or prove the board's
policy procedures. A positive path-2 or path-3 owner throughput share does
not prove that the owners supply that share regularly. Path 4 has the same
regularity limit. The record cannot compare two distinct accounts of regular
production. A processing purpose that is missing, or that is recorded only
as a business activity classification, is not established by the specific
use-of-proceeds guard. A recorded negative borrower-throughput conclusion
holds the farmer processing allocation for review; it does not decide whether
another legal-entity path could support that transaction.

The direct-lender POC does not model title III or similar-entity participation.
It must not infer either route from a code value. Rural home eligibility uses
recorded principal-residence and moderately-priced facts, not a separately
recorded current rural residence or a value with recognized-source support.
It does not distinguish another loan on the same home from a loan on another
home. A qualifying visa is a selected classification; the rule does not inspect
the visa's authority to own property or operate or manage a business.

The recorded farming posture is not independently calculated from income,
time and management. AR-11 does not check the district processing-loan
portfolio limit, which its code assumes the funding bank tracks.

The recorded part-time posture does not show whether the borrower meets the
preferred position conditions, whether total credit is primarily agricultural,
or why restricted other credit is needed. The code marks business-commercial
uses outside its current defined scope and cannot recognize a business mortgage
from the broad purpose class alone. The source treats mortgages and family needs
in the preferred position and asks counsel to confirm the treatment of a
borrower whose business is essentially other than farming. A discrepancy is
not a finding that a legal violation has occurred.

## What this step did

The current AR-10 now requires a positive owner throughput share for its
majority and control paths. It checks a documented path-5 assessment, its
identity fields and both share alternatives. A known negative conclusion does
not establish that path, and missing support remains indeterminate. Another
supported path can still qualify.

AR-11 checks a recorded processing use and a per-allocation conclusion that
the borrower regularly supplies some throughput. Unknown is indeterminate;
known negative is an outside-scope allocation for review. G-03 holds an
offer or closing on a recorded outside-scope allocation. A restricted
legacy posture without details or allocations stays unresolved. Current
allocations can supply the narrow check when legacy details are absent. It still permits an authorized denial.
These actions do not establish the unmodeled documentation or other routes.

## Proposed change

Define and validate the processing entity, eligible borrower and operation
links, source documents, regular throughput, eligibility paths and the policy
and plan evidence at the loan-making event. Reassess those records at the
appropriate offer and closing entry points. Decide the treatment of unrecorded
processing uses and activity classification. Define rural-home residence,
price evidence and same-home rules. Confirm the preferred part-time and
entity readings with counsel and update the specification and public gist
through the operator workflow.

The `pm_direct_extension_assessment` record uses `reference`,
`eligible_borrower_id`, `borrower_operation_id`,
`created_for_borrower_and_would_not_exist_without`,
`supports_borrower_through_value_added`, `functionally_integrated`,
`regular_receipt`, `borrower_share_of_operation_throughput`, and
`operation_share_of_borrower_output`. The two shares are ratios from zero
to one. They have different denominators and satisfy the alternative tests
of paragraph (a)(5)(iv). The IDs and reference are recorded assertions, not
independently authenticated links.
