---
id: h05a-decision-services-entities-not-in-touches
spec_ids: ["3.11", "CD-1", "CD-2"]
kind: improvement
status: deferred
---
## What the specification says

Section 3.11 and section 10 name underwriting results, exceptions and compensating controls.

## The problem

Step h05a stores three new entities (`underwriting_standard_result`, `underwriting_exception`, `compensating_control_request`). The catalog needs an entity row for each. The file `data/reference/entities.d/h05a-decision-services.csv` was not in `touches` of the step.

## What this step did

The step stopped as blocked. It built no work-around.

## Proposed change

Add the entity rows (parent `application_id`, sections 3.11 and 10, not restricted) in a step that lists the file in `touches`.

## Resolution

Deferred. This is a change to data, not to the specification. The orchestrator and a data step must add the file. This step may not change data.
