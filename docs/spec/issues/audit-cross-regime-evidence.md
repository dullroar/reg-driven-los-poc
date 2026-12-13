---
id: audit-cross-regime-evidence
spec_ids: ["AR-05", "080", "105", "IC-4", "MI-2"]
kind: unclear
status: deferred
---
## What the specification says

IC-4 records the source versions of a determination or report value. MI-2 restricts monitoring information. The sibling auditor applies institution consistency policy; it does not make a regulatory determination.

## The problem

The LOS is a shared fact and workflow model, not the sibling's set of independent case objects and agent records. Different application, decision, rate-set, consummation, delivery and record dates have different meanings. Different requests, persons, events, fact versions and historical or live values cannot be assumed to describe one fact. Different tests for a Regulation Z transaction, principal dwelling, ATR or HPML are not interchangeable. The absence of a projection or source is not a contradictory value.

The supported comparison uses AR-05's stored rate spread, the exact pricing fact version it names, and a locked HMDA spread with exactly one retained pricing source that is the same fact. It does not decide the lawful APR, APOR or tolerance, nor resolve which value is correct. A missing lock, lineage, numeric value or unique common source means the cross-report check did not run. Multiple captured pricing sources are not proof of which one the register selected. A record built before its purported source was collected is not comparable. A source version remains comparable even when later superseded because both projections cite that same version.

For consummation, the report compares the EV-16 occurrence with a loan's consummated instant only when a single event names the request in its tolerance snapshot and the request has one loan. The event ID, occurrence and record time, loan ID and current fact version are retained. An unscoped legacy event or multiple candidate records are not comparable.

The report lists configured determinations that have no current record and determinations with named missing facts. A missing current record can reflect lifecycle or scope, not a failed execution or a violation. No minimum count establishes completeness or a clean result. An unknown configured rule ID is different from a citation string that the existing resolver cannot link. The latter may be valid and needs review; duplicate strings are informational. The product has no separate registry of authority IDs equivalent to the sibling pack.

The source's same-event and shared-fact comparisons need an exact common identity and meaning in the LOS before they can be added. Farmer status and producer status can have different person or program scope. Reg Z, ATR, MLA and HMDA coverage have different conditions. Consumer credit requests, electronic delivery and consent require exact recipient, category, time and document lineage. ECOA decision inquiries differ from VMI monitoring requests. HPML appraisal copies, BRR electronic notices, YBS territory, RESPA open days, reverse mortgage variants and ECOA/FCRA notice duties cannot be treated as equivalent merely from labels. The existing E-SIGN, HPML and disclosure paths preserve their own occurrence and recipient evidence.

## What this step did

The existing compliance file and examiner view show the scoped event/loan comparison and matched or conflicting retained spread values, source fact and determination IDs, report quarter, build and lock times. They separately show missing facts, checks that did not run, unknown configured rule IDs, duplicate citations and citation strings the existing resolver cannot link. The comparison and visibility are institution evidence review, not an additional legal evaluator or a change to a regime mark. Restricted monitoring values are not read by these checks.

## Proposed change

The institution should identify further comparisons with canonical subject and event scope, source lineage, a shared meaning and an explicit policy. Counsel should review the regulatory assumptions recorded in the individual transfer issues. Review the completeness and authority-ID policy before adding a registry or a threshold for audit coverage.

## Resolution

Deferred. Preserve missing and uncomparable states without inventing a conflict or a legal conclusion.
