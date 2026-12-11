"""Concurrent requests use two SQLite connections for one attributed task."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from los.operations import call_operation, open_session
from tests.api.test_decisions import APP, set_status


def test_task_concurrent_identical_requests_reuse_one_open_row(api, db_path):
    set_status(db_path, "underwriting")
    barrier = Barrier(2)

    def request():
        with open_session(db_path) as rt:
            barrier.wait(timeout=10)
            return call_operation(
                rt,
                "u-uw1",
                "tasks.request_role",
                path={"application_id": APP},
                body={"gate_id": "G-03", "blocker_code": "G03_ORGANIZATION_MISSING"},
            )

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(request) for _ in range(2)]
        results = [future.result(timeout=30) for future in futures]
    assert [item.status for item in results] == [200, 200]
    assert results[0].data["task_id"] == results[1].data["task_id"]
    items = api.get(f"/applications/{APP}/tasks", "u-uw1").json()["items"]
    assert sum(item["kind"] == "role_request" for item in items) == 1
