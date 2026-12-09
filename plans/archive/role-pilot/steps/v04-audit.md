---
id: v04-audit
status: done
depends_on: [v03-container-audit]
touches:
  - plans/archive/role-pilot/records/audit.md
lane: none
gate: test -s plans/archive/role-pilot/records/audit.md && grep -q "^approved-on:.20" plans/archive/role-pilot/records/audit.md
agent: operator
claimed_by: operator
claimed_at: "2026-12-09T00:07:33Z"
evidence: gate passed 2026-12-09 (operator step, driver-verified)
---
# Owner: start the product as a tester, try each role, and approve

## What the owner does

1. Read `plans/archive/role-pilot/records/container-audit.md`, `plans/archive/role-pilot/records/final-checks.md` and `test-cases/results/cycle-3-summary.md`.
2. Start the product with a launcher of the folder `launch/`, as a tester does. Use an image that is built from the plan branch (the container audit record says how).
3. For each of the six job roles: open the job aid, and do two tasks or more.
4. Open the compliance dashboard. Find one application for each of the four marks. Go from a red mark to the regulation text.
5. Open the Swagger page (`/api/docs`) and `docs/data-dictionary.md`.
6. Read `docs/what-this-proves.md`. Decide if it says the truth.
7. Read the change log entry of revision 3 (`docs/spec/CHANGELOG.md`) and the issue files that step `s01-spec-revision-3` deferred for the owner. Decide each one now or later. A decision that changes the specification needs a specification revision and `python3 scripts/spec_sync.py push`.
8. Write `plans/archive/role-pilot/records/audit.md` with a line `approved-on: <date>` and any notes. Do not write a personal name.

## After the approval

These acts are for the owner, after the plan is merged. No agent does them.

- Publish the image: push a tag `v<version>`. The workflow `image.yml` builds and pushes the image. Make the package public in the settings of GitHub.
- Attach the launchers of the folder `launch/` to a release, so that a tester gets one file.

## Done when

- The record exists and has the line `approved-on: `.

## Record

2026-12-08: closed by the owner without the hands-on audit; see `plans/archive/role-pilot/records/audit.md`.

## Resume notes

(none)
