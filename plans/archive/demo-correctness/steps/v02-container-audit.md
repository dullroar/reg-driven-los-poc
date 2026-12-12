---
id: v02-container-audit
status: done
depends_on: [v01-retest]
touches:
  - plans/archive/demo-correctness/records
lane: none
gate: test -s plans/archive/demo-correctness/records/container-audit.md && grep -Fxq 'open-defects: 0' plans/archive/demo-correctness/records/container-audit.md
agent: operator
claimed_by: operator
claimed_at: "2026-12-12T13:45:14Z"
evidence: gate passed 2026-12-12 (operator step, driver-verified)
---

# Audit the container image (operator)

## Why

A loop agent cannot start a container. The orchestrator session does this step, as in plan `role-pilot`.

## Read first

- `plans/archive/role-pilot/records/container-audit.md`: the acts of the last audit and the form of the record.
- `docs/run-with-docker.md`.

## Change

- Clone `plan/demo-correctness` into a new folder. Build the image with `Dockerfile.demo`.
- Start the container as a tester does, with the launcher. Run each walk against the container, with a reset before each walk.
- Repair each defect in a repair step of this plan (`r01`, `r02`, ...), not by hand in the image.
- Write `plans/archive/demo-correctness/records/container-audit.md` with a line `done-on: <date>` and a line `open-defects: 0`, the commit, the size of the image and the result of each walk.
- The record makes no claim that a person tried a role (decision D-15).

## Done when

- Each walk passes against a container that was built from a clean clone.

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

## Resume notes

- 2026-12-12. The original gate used a single wildcard for the colon and space in the required `open-defects: 0` line. The audit passed all eight walks, but the gate rejected the required record format. It now checks that literal line and still requires a nonempty audit record.
