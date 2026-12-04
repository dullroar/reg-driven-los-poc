# h05a: the new entities need catalog rows outside `touches`

## Problem

Step `h05a-decision-services` stores three new entities in the fact store:

- `underwriting_standard_result`
- `underwriting_exception`
- `compensating_control_request`

The fact store refuses an entity that the catalog does not have (`FactStore._check_entity`). It also needs a key table
for the entity (`FactStore.set` reads `SELECT 1 FROM <entity> WHERE id = ?`). `init_db` makes the key tables from the
catalog entities only. The schema files must not change.

The catalog reads entity rows from `data/reference/entities.csv` and from `data/reference/entities.d/*.csv`.
Neither path is in `touches` of the step. The step may write only `attributes.d/h05a-decision-services.csv`.
An attribute row for an entity that has no entity row fails the catalog check.

## Need

One new file `data/reference/entities.d/h05a-decision-services.csv` with the columns
`entity,parents,spec_section,restricted,description` and these rows:

- `underwriting_standard_result`, parent `application_id`, section 3.11, `N`.
- `underwriting_exception`, parent `application_id`, section 3.11, `N`.
- `compensating_control_request`, parent `application_id`, section 10, `N`.

The orchestrator must add `data/reference/entities.d/h05a-decision-services.csv` to `touches`.
No other change is needed in the plan. The work is then as the step file says.

## Choice made

No code written. The step stops as blocked. Building around the limit (for example, a table in the schema or
a free-form store outside the fact store) would break a rule of the step.
