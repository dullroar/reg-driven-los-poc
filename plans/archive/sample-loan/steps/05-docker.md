---
id: 05-docker
status: done
depends_on: [04-page]
touches:
  - plans/sample-loan/records/docker.md
  - plans/sample-loan/steps/05-docker.md
lane: docker
agent: operator
gate: test -s plans/sample-loan/records/docker.md && grep -q "^result: pass$" plans/sample-loan/records/docker.md && grep -q "^application: A-2026-0002$" plans/sample-loan/records/docker.md
claimed_by: ""
claimed_at: ""
evidence: "2026-12-19: the gate command: pass. A container of the image from Dockerfile.demo answered for A-2026-0002. See records/docker.md."
---

# Prove that a container of the demonstration image serves the sample loan

This step needs Docker on the computer. An agent can do it when `docker info` passes. If Docker does not run, the operator does it.

`Dockerfile.demo` copies `data/` into the image, and `los demo` makes the database from the portfolio at the first start. So the image has the sample loan with no other change. This step proves it one time.

## Change

Run these commands from the root of the worktree. Use a port that is free. Do not use the container name `los-demo`: a person can have a demonstration with that name.

```bash
docker build -f Dockerfile.demo -t los-demo:sample-loan .
docker run -d --name los-sample-loan-check -p 127.0.0.1:8017:8000 los-demo:sample-loan
# Wait until http://127.0.0.1:8017/healthz answers. The first start makes the database.
curl -s "http://127.0.0.1:8017/api/v1/applications?q=A-2026-0002" -H "X-LOS-User: u-officer"
docker rm -f los-sample-loan-check
docker image rm los-demo:sample-loan
```

Write `plans/sample-loan/records/docker.md` with these lines, and no personal path or host name:

```text
result: pass
application: A-2026-0002
commit: <the short commit of the worktree>
date: <the date>
```

Add the status of the application and the names of the two applicants from the answer.

## Do not change

- Files outside `touches`. The `gate` command. `Dockerfile.demo` and the launchers.

## Done when

- The gate passes.

## Record

Set `status: done`. Fill `evidence` with the gate command, the result and the date.

## Result

- The image built from the worktree with `Dockerfile.demo`. The container was ready after 32 seconds.
- The API gave `A-2026-0002` with the status `closing_prep` and the two applicants. The help pages served an image of the walk `sample-loan`.
- The container and the image of the check are removed.
