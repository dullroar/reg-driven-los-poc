---
gist: "Read me when: you update the audit-transfer reader proof, regulatory reporting guide or compliance-file evidence."
---

# Audit-transfer proof and boundaries

The LOS catalog has 15 live regime IDs in `data/reference/regimes.csv`. The
source audit covered 18 sibling regimes and a separate auditor. Those are inputs
to the transfer, not additional LOS regime IDs. `data/reference/regulatory_reports.csv`
has 15 regime rows and two institutional rows. HMDA and YBS are the two report
families; both are partial. The YBS report is a booked-loan subset, selected by
booking date, not an annual portfolio filing. The funding FCB or ACB receives
association data and aggregates it for FCA.

The compliance file separates an exact same-source comparison, a conflict, missing
evidence and a check not run. A check that did not run is not a pass. Differences
in legal scope, dates or transaction stages do not establish a conflict. The
limited supported comparison checks current AR-05 against its exact retained
pricing fact and a locked HMDA row for the same request and source version.
The consummation check compares one request-scoped EV-16 occurrence with that
request’s single loan consummation fact, retaining event, loan and fact IDs and
times. Unscoped or ambiguous records are not run. `docs/spec/issues/audit-cross-regime-evidence.md` records the
remaining comparisons and policy questions.

A stored event or document does not independently authenticate an external act.
Open issues also include YBS normal income and entity history, territory institution
scope, lending-limit inventory, monitoring inquiries and other legal or institution
choices. Read the specific issue before extending a control. The source model's
conclusions and waivers do not automatically decide the LOS scope.

The current joined verification belongs in the stable system-test result under
`test-cases/results/`. Reader documents link there, not to a plan or an archive.
Older cycle counts are historical. Do not present them as current totals. The
public specification gist is synchronized only through the operator workflow.

The shared Foundation 1.1 release has an 18-domain directory and a separate
policy auditor. The legacy dashboard count is not that directory. The March
booked witness covers a synthetic APOR projection, one native HPML outcome,
and missing-agent auditor behavior. The full joined proof and strict reader
coverage remain open. See `docs/rdd-demo-assumptions.md` and the stable witness.
