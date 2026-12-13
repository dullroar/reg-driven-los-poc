---
id: audit-esign-delivery-evidence
spec_ids: ["N-R3", "N-R2", "DL-01", "DL-05"]
kind: gap
status: open
---

## What the specification says

N-R3 requires prior electronic consent for notice delivery to a natural person.
The prior model stores a party, time and method. A communication stores the
consent ID and exact content. It does not record the consumer disclosures,
access test, withdrawal, material change or retainability.

## The problem

The consent-only row does not show the conditions for an electronic record to
satisfy a consumer writing requirement. It does not show agreement of an entity
or an individual on a business transaction. The application can have more
than one electronic recipient. A later change or withdrawal can affect a
future delivery, but must not erase an earlier delivery.

## What this step did

The product records append-only application and recipient scoped evidence for
agreement, consumer consent, withdrawal, material change and delivery. It links
the evidence used to each new electronic communication. A sourced agreement
and a notice-specific retainability assessment are a conservative institution
condition for each electronic send. For an individual with consumer or unknown
purpose, the product also requires the prior statements, affirmative consent,
electronic confirmation and demonstrated access, with the notice and form in
the recorded scope. A material change requires a revised hardware statement,
withdrawal rights and a later confirmation. A withdrawal stops future sends.
When all request purposes are determined business or agricultural, the
consumer disclosure test is not applied. A missing purpose uses the consumer
safeguards. The product does not infer that a legal representative or a mixed
application is outside consumer scope.

The evidence is a staff assertion with a source reference. The product does
not inspect the referenced source or test the actual file, hardware, statement
text or consumer's screen. The `required_statement_complete` assertion covers
the paper option, withdrawal rights and consequences, consent scope, contact
and withdrawal procedures, and paper-copy terms. A material-change event means
that a material risk was assessed; it is not inferred from a version number.
The separate hardware statement assertion covers access and retention
requirements. The form is a recorded identifier, not a verified file format. A missing or
negative retainability assessment holds delivery; it is not a declaration that
15 U.S.C. 7001(e) itself imposes an independent duty.

Legacy rows remain readable and linked to their original communications. A
bare historical consent is insufficient for a new electronic send. The product
holds a send when it lacks proof; it does not change a past communication or
say an earlier contract is invalid. Paper delivery remains available. The
recorded statement and confirmation timestamps must establish their order;
same-time statements and consent do not establish it. New evidence may not
use a future occurrence time.

## Proposed change

Counsel and the institution should review the evidence model, its source
verification and the scope of the agreement and retainability controls.
Confirm how to record an electronic application exception under 12 CFR
1002.4(d)(2), the presence of a sufficient nonelectronic delivery, legal
representatives, the timing of withdrawal implementation, and notices or
records excluded by 15 U.S.C. 7003. The demo holds the unsupported electronic
route; it does not generate exempt records or infer a waiver. Review whether an
application containing multiple credit requests needs a request-specific
consumer scope. The present conservative application-wide rule requires the
consumer safeguards when any request is consumer or unresolved.

[15 U.S.C. 7001 and 7006](https://uscode.house.gov/us/usc/t15/chapter96.html)
distinguish consumer disclosures, withdrawal and record retention. Section
7001(e) states that legal effect may be denied. The historical
[12 CFR 609.950, 2025 edition](https://www.govinfo.gov/content/pkg/CFR-2025-title12-vol7/xhtml/CFR-2025-title12-vol7-sec609-950.html)
described agreement of all parties. The [2023 final rule, effective 2025-01-01](https://www.govinfo.gov/content/pkg/FR-2023-12-11/pdf/2023-27102.pdf)
revised part 609 and removed its repeated E-SIGN rules. This step treats the
separate agreement check as LOS policy, not a current § 609.950 duty.
