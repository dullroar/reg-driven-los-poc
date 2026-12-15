---
id: 07g-local-transport
status: done
depends_on: [07f-setting-binding]
touches:
  - src/los/review/transport.py
  - tests/review/test_transport.py
gate: python3 scripts/dev.py test tests/review/test_transport.py
lane: none
requirements: [R3]
claimed_by: codex cli-default
claimed_at: "2026-12-14T02:57:54Z"
evidence: gate passed 2026-12-14 (driver-verified)
---

# Bound the local review subprocess and its pipes

Extract the independent process and pipe portion of 17-client.
Keep the original 17 gate, mapping, schema validation and freshness
requirements. No API or UI invokes the process at this step.

Use only deployment-controlled absolute executable and working
directory with the fixed Python module command in the shared
contract. Send a single bounded request through stdin. Read both
pipes with strict byte limits and a monotonic 10-second default
cutoff. Close pipes, terminate and reap the child on failures,
including oversize or timeouts. No shell, payload arguments,
inherited provider credentials, data files, remote calls or retries.
Return bytes or a small scoped failure reason without echoing
child output. This step does not validate JSON or legal evidence.

Test the actual local process with disposable synthetic module
fixtures, including successful exchange, missing installation,
startup failure, nonzero exit, timeout, output limits on both
pipes, pipe pressure, no inherited environment secret and no
retry. Verify cleanup and no loan file. Retain supported local
offline operation.

## Resume notes

The local transport sends one bounded byte request to the fixed module using only the two deployment paths. It drains the pipes concurrently and uses a monotonic deadline. It returns bytes or a scoped failure code. Failure kills the process group and reaps the child. The environment does not inherit credentials or Python paths.

Synthetic subprocess tests cover pipe pressure, input closure, timeout, descendant and oversize cleanup, missing installation, failure without retry and environment isolation. The transport does not validate responses or enforce an operating-system network sandbox. It uses POSIX pipe selectors and process groups; native Windows support needs a separate implementation. Step 17 owns schema, role, identity and freshness checks.
