# Container audit

done-on: 2026-12-12
open-defects: 0

The audit built `Dockerfile.demo` from a clean, separate clone of `plan/demo-correctness` at `66e5748df36adaf47f7bfce7dfce5e8c6497f515`. The copy contained the verified revision 4 specification. The image was tagged `los-demo:audit-66e5748df36a`, measured 483,526,805 bytes, and had ID `sha256:a120be4832ea5bf504ddbe322a1bef71d0400b671bec45b9e9b5f7cd2fe3f0fa`.

## Launcher and resets

- `launch/start-los-demo.sh` started the locally built image with `LOS_DEMO_IMAGE`. The health check became healthy. Docker reported UID 10001, the named volume mounted at `/data`, and the host port bound to `127.0.0.1:8000`.
- Before each walk, `launch/reset-los-demo.sh` supplied a fresh demonstration and the public clock returned March 3, 2027. The browser ran `python3 scripts/dev.py run -- python tools/capture_screens.py --walk <name> --url http://127.0.0.1:8000`.
- The stop launcher shut down the audit instance. The audit container and its fictional data volume were removed. The built image is available locally.

## Walks

| Walk | Result after reset |
| --- | --- |
| Appraiser | Pass |
| Compliance Specialist | Pass |
| Credit Analyst | Pass |
| Customer Service Representative | Pass |
| Examiner | Pass |
| Loan Officer | Pass |
| Sample | Pass |
| Other roles | Pass |

All eight walks used the same build. The audit found zero container defects. The [V01 retest](./final-checks.md) records the wider system test and the separate nine-stop tour. The [revision 4 follow-ups](./code-defects.md) record deferred product paths. Human usability remains unverified.
