---
id: f03-review-deadlines-condition-roles
spec_ids: [DL-17, DL-26, DL-28, DL-34, G-05]
kind: gap
status: applied
---
## Resolution

Applied (revision 2). New table 7.4 gives the working role of each act and requires a note or a document. The waiver keeps its own path. The institution must still confirm the roles; the table is marked **[P]**. See also `f07-review-api-act-roles`.


## What the specification says

Section 7.2 says that a user with the role for the act records a plain condition event. The event must have a document or note as evidence.

## The problem

The generic operation lists the condition names but does not enforce a role for each act. It also does not require the note. The specification does not give the role-to-condition map.

## What this step did (the working assumption, the more restrictive reading)

Do not add new acts to the generic operation. The operation still excludes waiting-period waivers. Keep the existing path for the headless scenario until roles are defined.

## Proposed change to the specification

Name the roles that may record each condition. Require a note or a document reference and validate the condition on that path. Keep the waiver on its separate path. Review with the operations and API step.
