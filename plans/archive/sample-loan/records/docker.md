---
gist: Proof that a container of the demonstration image serves the sample loan A-2026-0002.
---

# Docker proof of the sample loan

result: pass
application: A-2026-0002
commit: 687b8fc
date: 2026-12-19

- Image: `docker build -f Dockerfile.demo -t los-demo:sample-loan .` from the worktree of the plan.
- Container: published on `127.0.0.1:8017`. `/healthz` answered after 32 seconds.
- `GET /api/v1/applications?q=A-2026-0002` as `u-officer`: one application, status `closing_prep`, principal applicant `John Smith`, requested amount `425000.00`, loan officer `Olivia Oakridge`.
- `GET /api/v1/applications/<id>`: the parties are `John Smith` (applicant), `Mary Smith` (co-applicant) and `Prairie Benchmark Appraisal LLC` (evaluator).
- `GET /help/images/sample-loan/19-closer-closing-check.png`: status 200.
- The container and the image were removed after the check.
